"""Executed once inside the guest by cloud-init."""
import base64
import json
import os
import pwd
import re
import resource
import signal
import subprocess
import tempfile
from pathlib import Path

def source_line(text, name, lang):
    file=re.escape(name)
    if lang=='python':
        frames=re.findall(r'File "(?:[^"\n]*/)?'+file+r'", line (\d+)',text)
        return int(frames[-1]) if frames else None
    extra={
        'rexx':r'Syntax error at line (\d+)',
        'lisp':r'Line:\s*(\d+),\s*Column:',
        'bc':file+r'\s+(\d+):[^\n]*\berror\b',
    }.get(lang)
    if extra and name in text:
        found=re.search(extra,text,re.I)
        if found:return int(found.group(1))
    compiler=re.search(file+r'(?::|\()(\d+)(?::\d+|,\d+)?\)?\s*:\s*(?:fatal )?error\b',text,re.I)
    if compiler:return int(compiler.group(1))
    patterns=[file+r':\s*(?:line\s+)?(\d+)',file+r'\((\d+)[,:)]',
              file+r'["\s,]+(?:on\s+)?line\s+(\d+)',
              r'(?:line|Line)\s+(\d+)\s+(?:of|in)\s+(?:file\s+)?["\x27]?'+file,
              r'(?:^|\n)(?:Parse|Runtime) error near line (\d+)']
    matches=[(m.start(),int(m.group(1))) for pattern in patterns for m in re.finditer(pattern,text,re.I)]
    if not matches:return None
    return sorted(matches)[-1 if lang in ('bash','sh') else 0][1]

def run(job):
    user=pwd.getpwnam('nobody')
    defaults={'python':dict(file='main.py',run=['/usr/bin/python3','-u','{file}']),
              'bash':dict(file='main.sh',run=['/bin/bash','{file}'])}
    spec=job.get('spec') or defaults[job['lang']]
    name,lang=spec['file'],job['lang']
    with tempfile.TemporaryDirectory(prefix='pi-atolyesi-') as directory:
        work=Path(directory)
        (work/name).write_text(job['code'],encoding='utf-8')
        (work/'input.txt').write_text(job.get('stdin',''),encoding='utf-8')
        (work/'pi_profile.py').write_text('import os\nmodel=os.environ["PI_MODEL"]\nram_gb=int(os.environ["PI_RAM_GB"])\n',encoding='ascii')
        os.chown(work,user.pw_uid,user.pw_gid)
        env=dict(PATH='/usr/local/bin:/usr/bin:/bin',LANG='C.UTF-8',LC_ALL='C.UTF-8',HOME=directory,
                 TMPDIR=directory,PI_MODEL=job['model'],PI_RAM_GB=str(job['ram']),PYTHONIOENCODING='utf-8',
                 GOCACHE=directory+'/.gocache',GOPATH=directory+'/.go',GOTOOLCHAIN='local')
        def limits():
            resource.setrlimit(resource.RLIMIT_FSIZE,(128*1024*1024,128*1024*1024))
            resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        def invoke(template,build,output):
            argv=[arg.replace('{file}',name).replace('{out}','./program') for arg in template]
            with open(os.devnull if build else work/'input.txt','rb') as inp:
                try:
                    proc=subprocess.Popen(argv,cwd=directory,env=env,stdin=inp,stdout=output,stderr=subprocess.STDOUT,
                        user=user.pw_uid,group=user.pw_gid,extra_groups=[],start_new_session=True,preexec_fn=limits)
                except FileNotFoundError:
                    output.write(('Çalıştırma aracı bulunamadı: '+argv[0]+'\n').encode());return 127
                try:
                    return proc.wait(timeout=180 if build else 45)
                except subprocess.TimeoutExpired:
                    output.write(('\n['+('Derleme' if build else 'Çalıştırma')+' süresi doldu.]').encode())
                    return 124
                finally:
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    proc.wait()
        with tempfile.TemporaryFile(buffering=0) as out:
            build=spec.get('build')
            result=invoke(build,True,out) if build else 0
            if result==0:result=invoke(spec['run'],False,out)
            out.seek(0);raw=out.read(65537)
        text=raw[:65536].decode('utf-8','replace')
        if len(raw)>65536:text+='\n[İlk 64 KiB gösterildi.]'
        line=source_line(text,name,lang) if result or lang in ('bash','sh','bc') else None
        if lang=='bc' and line and result==0:result=1
        return dict(output=text,exitCode=result,line=line)

if __name__=='__main__':
    job=json.loads(Path('/var/lib/pi-atolyesi/job.json').read_text())
    try:result=run(job)
    except Exception as exc:result=dict(output='Misafir ortamı başlatılamadı. '+str(exc),exitCode=1,line=None)
    message=base64.b64encode(json.dumps(result,ensure_ascii=False).encode())
    with open('/dev/ttyAMA0','wb',buffering=0) as serial:
        serial.write(b'\nPIRESULT_'+job['nonce'].encode()+b' '+message+b'\n')
