"""Install catalog-selected Debian packages onto a reusable ARM64 guest image."""
import base64
import contextlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import vm

PACKAGE_NAME = re.compile(r'[a-z0-9][a-z0-9+.-]{0,100}')
GENERATION = re.compile(r'arm64-tools-[a-f0-9]{32}\.qcow2')
LOCAL_LOCK = threading.Lock()


@contextlib.contextmanager
def cache_lock(cancel):
    """Serialize writers across processes and protect images as QEMU opens them."""
    vm.DIR.mkdir(parents=True, exist_ok=True)
    while not LOCAL_LOCK.acquire(timeout=.25):
        if cancel.is_set(): raise RuntimeError('İşlem durduruldu.')
    try:
        with open(vm.DIR/'tools.lock','a+b') as handle:
            if handle.tell()==0: handle.write(b' ');handle.flush()
            while True:
                if cancel.is_set(): raise RuntimeError('İşlem durduruldu.')
                try:
                    handle.seek(0)
                    if os.name=='nt':
                        import msvcrt
                        msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                    else:
                        import fcntl
                        fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
                    break
                except (BlockingIOError,PermissionError):
                    time.sleep(.25)
            try: yield
            finally:
                if os.name=='nt':
                    handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
                else: fcntl.flock(handle.fileno(),fcntl.LOCK_UN)
    finally:
        LOCAL_LOCK.release()


def base_id():
    stat=vm.IMAGE.stat()
    return [str(vm.IMAGE.resolve()),stat.st_size,stat.st_mtime_ns]


def current():
    try:
        data=json.loads((vm.DIR/'tools.json').read_text(encoding='utf-8'))
        if data['base']!=base_id() or not GENERATION.fullmatch(data['image']): return None
        if not (vm.DIR/data['image']).is_file(): return None
        if not isinstance(data['packages'],list) or not all(PACKAGE_NAME.fullmatch(p) for p in data['packages']): return None
        return data
    except (OSError,ValueError,KeyError,TypeError):
        return None


def installed_packages():
    state=current()
    return list(state['packages']) if state else []


def active_image():
    state=current()
    return vm.DIR/state['image'] if state else vm.IMAGE


class DebianMirror(BaseHTTPRequestHandler):
    """Expose signed Debian archives to the preparation guest via its host gateway."""
    def do_GET(self):
        if not re.fullmatch(r'/(debian|debian-security)/(?:[A-Za-z0-9_+.,:%~-]+/)*[A-Za-z0-9_+.,:%~-]+',self.path) or '..' in self.path:
            self.send_error(404); return
        try:
            req=urllib.request.Request('https://deb.debian.org'+self.path,headers={'User-Agent':'PiAtolyesi/1'})
            with urllib.request.urlopen(req,timeout=60) as response:
                self.send_response(response.status)
                for header in ('Content-Length','Content-Type','Last-Modified'):
                    if response.headers.get(header): self.send_header(header,response.headers[header])
                self.end_headers()
                shutil.copyfileobj(response,self.wfile,256*1024)
        except urllib.error.HTTPError as exc:
            self.send_error(exc.code)
        except (ConnectionResetError,BrokenPipeError):
            pass
        except OSError:
            try: self.send_error(502,'Debian ayna sunucusuna erisilemedi')
            except OSError: pass
    def log_message(self,*args): pass


INSTALL = '''import base64,json,os,subprocess,sys
from pathlib import Path
cfg=json.loads(Path('/run/pi-tools.json').read_text())
def tell(s):
    try:
        with open('/dev/ttyAMA0','wb',buffering=0) as serial:
            serial.write(('\\n'+s+'\\n').encode())
    except OSError:
        print(s,flush=True)
def apt(*args):
    command=['/usr/bin/apt-get','-o','Dir::Etc::sourcelist=/run/pi-tools.list',
             '-o','Dir::Etc::sourceparts=-','-o','Acquire::Languages=none',
             '-o','Acquire::Retries=2','-o','Acquire::http::Pipeline-Depth=0',
             '-o','Acquire::http::Timeout=60','-o','APT::Update::Error-Mode=any',*args]
    with open('/run/pi-tools.log','wb+') as log:
        proc=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,
                            env=dict(os.environ,DEBIAN_FRONTEND='noninteractive',LC_ALL='C.UTF-8'))
        if proc.returncode:
            log.seek(max(0,log.tell()-4500))
            raise RuntimeError(log.read().decode('utf-8','replace'))
try:
    web='http://10.0.2.2:'+str(cfg['port'])
    key=' [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] '
    Path('/run/pi-tools.list').write_text('deb'+key+web+'/debian trixie main\\n'+'deb'+key+web+'/debian-security trixie-security main\\n')
    tell('PIAPT_INDEX')
    apt('update')
    tell('PIAPT_INSTALL')
    apt('-y','--no-install-recommends','--no-remove','install',*cfg['packages'])
    apt('clean')
    result={'exitCode':0,'output':'Paket kurulumu tamamlandı.'}
except Exception as exc:
    result={'exitCode':1,'output':str(exc)}
os.sync()
tell('PIAPT_'+cfg['nonce']+' '+base64.b64encode(json.dumps(result).encode()).decode())
'''


def setup_seed(path,packages,port):
    nonce=secrets.token_hex(16)
    settings=json.dumps(dict(packages=packages,port=port,nonce=nonce))
    files=[dict(path='/run/pi-tools.py',permissions='0600',content=INSTALL),
           dict(path='/run/pi-tools.json',permissions='0600',content=settings)]
    config={'write_files':files,'runcmd':[['/usr/bin/python3','/run/pi-tools.py'],
                                        ['/usr/bin/systemctl','--no-block','poweroff']]}
    vm.seed_config(path,nonce,config,setup=True)
    return ('PIAPT_'+nonce+' ').encode()


def disk_tool():
    binary,_=vm.paths()
    sibling=Path(binary or '').parent/('qemu-img.exe' if os.name=='nt' else 'qemu-img')
    exe=str(sibling) if sibling.is_file() else shutil.which('qemu-img')
    if not exe: raise RuntimeError('Dil kurulumu için qemu-img gerekiyor. Debian/Ubuntu üzerinde qemu-utils paketini kur.')
    return exe


def prepare_packages(packages,cancel,update):
    if not isinstance(packages,(list,tuple)) or not packages or not all(isinstance(p,str) and PACKAGE_NAME.fullmatch(p) for p in packages):
        raise ValueError('Geçerli Debian paket adları gerekli.')
    requested=set(packages)
    with cache_lock(cancel):
        if not vm.IMAGE.is_file(): raise RuntimeError('Önce Debian ARM64 imajını indir.')
        old=current()
        already=set(old['packages']) if old else set()
        needed=sorted(requested-already)
        if not needed: return
        tool=disk_tool()
        qemu,efi=vm.paths()
        if not qemu or not efi: raise RuntimeError('QEMU ve ARM64 UEFI gerekiyor.')
        base=vm.DIR/old['image'] if old else vm.IMAGE
        with tempfile.TemporaryDirectory(dir=vm.DIR,prefix='pi-tools-') as directory:
            folder=Path(directory); image=folder/'tools.qcow2'; seed=folder/'seed.img'
            update('Kurulum diski hazırlanıyor…')
            with open(base,'rb') as inp, open(image,'wb') as out:
                while True:
                    if cancel.is_set(): raise RuntimeError('Kurulum durduruldu.')
                    block=inp.read(4*1024*1024)
                    if not block: break
                    out.write(block)
            if not old:
                cmd=subprocess.run([tool,'resize','-f','qcow2',str(image),'32G'],capture_output=True,text=True)
                if cmd.returncode: raise RuntimeError('Kurulum diski büyütülemedi. '+cmd.stderr)
            with ThreadingHTTPServer(('127.0.0.1',0),DebianMirror) as proxy:
                thread=threading.Thread(target=proxy.serve_forever,daemon=True);thread.start()
                try:
                    marker=setup_seed(seed,needed,proxy.server_port)
                    result=vm.boot(image,seed,folder/'serial.log','cortex-a72',1,cancel,update,marker,setup_port=proxy.server_port)
                finally:
                    proxy.shutdown();thread.join()
            if result['exitCode']: raise RuntimeError('Debian paket kurulumu başarısız.\n'+result['output'])
            if cancel.is_set(): raise RuntimeError('Kurulum durduruldu.')
            name='arm64-tools-'+secrets.token_hex(16)+'.qcow2'
            state=dict(image=name,packages=sorted(already|requested),base=base_id())
            metadata=folder/'tools.json'
            metadata.write_text(json.dumps(state),encoding='utf-8')
            os.replace(image,vm.DIR/name)
            try: os.replace(metadata,vm.DIR/'tools.json')
            except BaseException:
                (vm.DIR/name).unlink()
                raise
            if old:
                try: (vm.DIR/old['image']).unlink()
                except OSError: pass
