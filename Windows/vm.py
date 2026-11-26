import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import urllib.request
from seed import make_seed

HERE = Path(__file__).resolve().parent
DIR = Path(os.environ.get('PI_ATOLYESI_CACHE',Path.home()/'.pi-atolyesi'))
IMAGE_NAME = 'debian-13-genericcloud-arm64.qcow2'
BASE = 'https://cloud.debian.org/images/cloud/trixie/latest/'
IMAGE = Path(os.environ.get('PI_ATOLYESI_IMAGE', DIR/IMAGE_NAME))
def paths():
    override=os.environ.get('PI_ATOLYESI_QEMU')
    binary=override if override and Path(override).is_file() else shutil.which('qemu-system-aarch64')
    if os.name=='nt' and not binary:
        p=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'qemu/qemu-system-aarch64.exe'
        if p.is_file(): binary=str(p)
    candidates=[os.environ.get('PI_ATOLYESI_EFI',''),'/usr/share/qemu-efi-aarch64/QEMU_EFI.fd',
                '/usr/share/AAVMF/AAVMF_CODE.fd','/usr/share/qemu/edk2-aarch64-code.fd']
    if binary:
        folder=Path(binary).parent
        candidates.extend(str(p) for p in (folder/'share/edk2-aarch64-code.fd',folder/'edk2-aarch64-code.fd',folder/'share/qemu/edk2-aarch64-code.fd'))
    return binary,next((p for p in candidates if p and Path(p).is_file()),None)
def status():
    qemu,efi=paths()
    return dict(qemu=bool(qemu),efi=bool(efi),image=IMAGE.is_file())
def download(cancel, update):
    DIR.mkdir(parents=True,exist_ok=True)
    if IMAGE.is_file(): return
    target=IMAGE
    target.parent.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen(BASE+'SHA512SUMS',timeout=30) as response:
        lines=response.read(4*1024*1024).decode('ascii').splitlines()
    digest=next((m.group(1) for line in lines if (m:=re.fullmatch(r'([a-fA-F0-9]{128})\s+\*?(?:\./)?'+re.escape(IMAGE_NAME),line))),None)
    if not digest: raise RuntimeError('Debian imajı için SHA-512 kaydı bulunamadı.')
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as out:
            temp=Path(out.name); h=hashlib.sha512(); size=0
            with urllib.request.urlopen(BASE+IMAGE_NAME,timeout=45) as response:
                total=int(response.headers.get('Content-Length',0))
                while True:
                    if cancel.is_set(): raise RuntimeError('İndirme durduruldu.')
                    chunk=response.read(1024*1024)
                    if not chunk: break
                    h.update(chunk); out.write(chunk); size+=len(chunk)
                    update('Debian indiriliyor · '+(str(round(100*size/total))+'%' if total else str(size//1048576)+' MiB'))
        if h.hexdigest().lower()!=digest.lower(): raise RuntimeError('Debian imajının SHA-512 doğrulaması başarısız. İndirmeyi yeniden başlat.')
        os.replace(temp,target)
    finally:
        if temp is not None and temp.exists(): temp.unlink()
def seed_disk(path,job):
    nonce=secrets.token_hex(16)
    files=[]
    for name,blob in [('guest.py',(HERE/'guest.py').read_bytes()),('job.json',json.dumps({**job,'nonce':nonce}).encode())]:
        files.append(dict(path='/var/lib/pi-atolyesi/'+name,permissions='0600',encoding='b64',content=base64.b64encode(blob).decode()))
    config={'write_files':files,'runcmd':[['/usr/bin/python3','/var/lib/pi-atolyesi/guest.py'],
                                        ['/usr/bin/systemctl','--no-block','poweroff']]}
    seed_config(path, nonce, config)
    return ('PIRESULT_'+nonce+' ').encode()
def seed_config(path, nonce, config, setup=False):
    address = '10.0.2.15/24' if setup else '192.0.2.1/24'
    network = ('version: 2\nethernets:\n  ethernet0:\n    match:\n      driver: virtio_net\n'
               '    dhcp4: false\n    dhcp6: false\n    addresses: ['+address+']\n')
    make_seed(path, {'network-config': network.encode(), 'user-data': ('#cloud-config\n'+json.dumps(config)).encode(),
                     'meta-data': ('instance-id: pi-'+nonce+'\nlocal-hostname: pi-atolyesi\n').encode()})

def virtio(path,fmt,mode):
    escaped=str(Path(path).resolve()).replace(',',',,')
    return 'file='+escaped+',format='+fmt+',if=virtio,'+mode

def boot(image,seed,serial,cpu,ram,cancel,update,marker,setup_port=None):
    qemu,efi=paths()
    if not qemu or not efi:
        raise RuntimeError('QEMU ve ARM64 UEFI gerekiyor. Paketteki KURULUM dosyasına bak.')
    install=setup_port is not None
    if install:
        network='user,id=local,ipv6=off'
    else:
        network='hubport,id=local,hubid=0'
    command=[qemu,'-machine','virt,gic-version=3','-accel','tcg','-cpu',cpu,'-smp','4',
             '-m',str(ram*1024),'-bios',efi,'-drive',virtio(image,'qcow2','readonly=off' if install else 'snapshot=on'),
             '-drive',virtio(seed,'raw','readonly=on'),'-netdev',network,'-device','virtio-net-pci,netdev=local,romfile=',
             '-display','none','-monitor','none','-serial','stdio','-no-reboot']
    update('Araç kurulumu için ARM64 Linux açılıyor…' if install else 'ARM64 Linux açılıyor…')
    result=None
    duration=3600 if install else 480
    send_once=set()
    with open(serial,'wb') as log:
        proc=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        try:
            with open(serial,'rb') as stream:
                buffer=b''; end=time.monotonic()+duration
                while time.monotonic()<end:
                    if cancel.is_set(): raise RuntimeError('İşlem durduruldu.')
                    if serial.stat().st_size>20*1024*1024: raise RuntimeError('QEMU günlük sınırına ulaştı.')
                    data=stream.read(131072)
                    if data:
                        buffer=(buffer+data)[-524288:]
                        if not result:
                            match=re.search(re.escape(marker)+rb'([A-Za-z0-9+/=]+)\r*\n',buffer)
                            if match:
                                result=json.loads(base64.b64decode(match.group(1)).decode())
                                if not install: return result
                                update('Kurulum diski kapatılıyor…')
                        if not result:
                            if install:
                                phases=((b'PIAPT_INDEX','Debian paket listesi güncelleniyor…'),
                                        (b'PIAPT_INSTALL','Dil araçları ARM64 ortamına kuruluyor…'))
                            else: phases=((b'cloud-init','Debian açıldı · program hazırlanıyor…'),)
                            for signal,text in phases:
                                if signal not in send_once and signal in buffer:
                                    update(text);send_once.add(signal)
                        continue
                    if proc.poll() is not None:
                        if install and proc.returncode==0 and result is not None: return result
                        raise RuntimeError('QEMU sonucu iletmeden kapandı.\n'+buffer[-1800:].decode(errors='replace'))
                    time.sleep(.15)
            raise RuntimeError('QEMU zaman sınırına ulaştı. Kullanılabilir RAM, disk alanı ve kurulum sırasında internet bağlantısını kontrol et.')
        finally:
            if proc.poll() is None: proc.kill()
            proc.wait()

def execute(job,profile,cancel,update):
    if not IMAGE.is_file(): raise RuntimeError('Önce Debian imajını indir.')
    from toolchains import cache_lock, active_image
    with cache_lock(cancel), tempfile.TemporaryDirectory(prefix='pi-atolyesi-') as directory:
        folder=Path(directory); seed=folder/'seed.img'; marker=seed_disk(seed,job)
        return boot(active_image(),seed,folder/'serial.log',profile['cpu'],job['ram'],cancel,update,marker)
