"""Pi Atölyesi loopback web app. Python 3.9+ standard library only."""
import argparse
import json
import secrets
import threading
import urllib.parse
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import vm
import catalog
import toolchains

HERE = Path(__file__).resolve().parent
WEB = HERE/'web' if (HERE/'web').is_dir() else HERE.parent/'dist'
PROFILES = json.loads((WEB/'profiles.json').read_text(encoding='utf-8'))
SESSION = secrets.token_urlsafe(32)
LOCK = threading.Lock()
jobs = {}

def start_job(action, req):
    if action in ('run','tools'):
        languages=catalog.load()
        lang=req.get('lang')
        if not isinstance(lang,str) or lang not in languages:raise ValueError('Geçersiz dil.')
        spec=languages[lang]
    if action=='run':
        key = req.get('modelKey')
        if not isinstance(key,str) or key not in PROFILES:
            raise ValueError('Geçersiz kart.')
        profile = PROFILES[key]
        ram = req.get('ram')
        if type(ram) is not int or ram not in profile['ram'] :
            raise ValueError('Seçilen model, RAM veya dil geçersiz.')
        if any(not isinstance(req.get(k,''),str) or len(req.get(k,''))>200000 for k in ('code','stdin')):
            raise ValueError('Kod veya girdi 200.000 karakteri aşıyor.')
        job = {k:req.get(k,'') for k in ('lang','code','stdin','ram')}
        missing=set(spec['packages'])-set(toolchains.installed_packages())
        if missing:raise ValueError('Önce seçili dilin araçlarını kur.')
        job.update(model=profile['name'],spec={k:spec.get(k) for k in ('file','build','run')})
    with LOCK:
        if any(not value['done'] for value in jobs.values()):
            raise RuntimeError('Bir işlem zaten sürüyor.')
        if len(jobs)>=8: jobs.pop(next(iter(jobs)))
        id_ = secrets.token_hex(12)
        item = jobs[id_] = dict(done=False,phase='Hazırlanıyor…',cancel=threading.Event(),result=None)
    def phase(message):
        with LOCK: item['phase']=message
    def worker():
        try:
            if action=='prepare':
                vm.download(item['cancel'],phase)
                result=dict(output='Debian imajı hazır. ARM64 Linux ile çalıştırabilirsin.',exitCode=0,line=None)
            elif action=='tools':
                toolchains.prepare_packages(spec['packages'],item['cancel'],phase)
                result=dict(output=spec['name']+' araçları hazır.',exitCode=0,line=None)
            else: result=vm.execute(job,profile,item['cancel'],phase)
        except Exception as exc:
            result=dict(output=str(exc),exitCode=130 if item['cancel'].is_set() else 1,line=None,stopped=item['cancel'].is_set())
        with LOCK: item.update(done=True,result=result)
    threading.Thread(target=worker,daemon=True).start()
    return id_

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(WEB),**kwargs)
    def list_directory(self,path): self.send_error(404)
    def local(self):
        return self.headers.get('Host') in ('127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port))
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        super().end_headers()
    def respond(self,payload,code=200):
        data=json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(data)))
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if not self.local(): return self.send_error(403)
        url=urllib.parse.urlsplit(self.path)
        if url.path=='/api/info': return self.respond(dict(token=SESSION,packages=toolchains.installed_packages(),**vm.status()))
        if url.path=='/api/languages': return self.respond(catalog.load())
        if url.path=='/api/job':
            id_=urllib.parse.parse_qs(url.query).get('id',[''])[0]
            with LOCK:
                item=jobs.get(id_); data={k:item[k] for k in ('phase','done','result')} if item else None
            return self.respond(data or {'error':'İşlem bulunamadı.'},200 if data else 404)
        if url.path.startswith('/api/'):return self.send_error(404)
        super().do_GET()
    def do_POST(self):
        if not self.local() or self.headers.get('X-Pi-Session')!=SESSION or self.headers.get('Origin') not in (None,'http://'+self.headers.get('Host','')):
            return self.respond({'error':'Yerel oturum geçersiz. Sayfayı yenile.'},403)
        if self.headers.get_content_type()!='application/json':return self.respond({'error':'JSON gerekli.'},415)
        try:
            length=int(self.headers.get('Content-Length','-1'))
            if not 0<=length<=1500000: return self.respond({'error':'İstek boyutu geçersiz.'},413)
            req=json.loads(self.rfile.read(length))
            if not isinstance(req,dict): raise ValueError('İstek nesnesi bekleniyor.')
            if self.path in ('/api/run','/api/prepare','/api/tools'): return self.respond({'id':start_job(self.path[5:],req)},202)
            if self.path=='/api/cancel':
                with LOCK:
                    item=jobs.get(str(req.get('id')))
                    if item:item['cancel'].set()
                return self.respond({'cancelled':bool(item)})
            return self.send_error(404)
        except (ValueError,TypeError) as exc: return self.respond({'error':str(exc)},400)
        except RuntimeError as exc: return self.respond({'error':str(exc)},409)
    def log_message(self,*args): pass

def main():
    parser=argparse.ArgumentParser(description='Pi Atölyesi')
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--port',type=int,default=None)
    args=parser.parse_args()
    if args.port is None:
        try: server=ThreadingHTTPServer(('127.0.0.1',8784),Handler)
        except OSError: server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    else: server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    url='http://127.0.0.1:'+str(server.server_port)+'/'
    print('Pi Atölyesi: '+url+'\nKapatmak için bu pencerede Ctrl+C kullan.',flush=True)
    if not args.no_browser: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        with LOCK:
            for item in jobs.values(): item['cancel'].set()
        server.server_close()
        # Give active VM cleanup time before the process leaves its background threads.
        for thread in threading.enumerate():
            if thread.name.startswith('Thread-') and thread is not threading.current_thread():thread.join(timeout=1)
if __name__=='__main__': main()
