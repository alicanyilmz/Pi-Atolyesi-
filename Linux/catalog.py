"""Language definitions consumed by both the browser and the ARM guest."""
import json
from pathlib import Path
import re

HOME_DIR=Path(__file__).resolve().parent
WEB=HOME_DIR/'web' if (HOME_DIR/'web').is_dir() else HOME_DIR.parent/'dist'
def load():
    result=json.loads((WEB/'languages.json').read_text(encoding='utf-8'))
    user_file=HOME_DIR/'dillerim.json'
    if user_file.is_file():
        for key,v in json.loads(user_file.read_text(encoding='utf-8')).items():
            if key in result or not re.fullmatch(r'[a-z][a-z0-9_-]{0,40}',key):raise ValueError('Dil kimliği geçersiz: '+key)
            if not isinstance(v,dict) or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.+-]{0,90}',v.get('file','')):raise ValueError('Dil dosya adı geçersiz.')
            if not all(isinstance(v.get(k),str) for k in ('name','sample')):raise ValueError('Dil adı ve örnek gerekli.')
            if not isinstance(v.get('packages'),list) or not all(isinstance(p,str) and re.fullmatch(r'[a-z0-9][a-z0-9+.-]*',p) for p in v['packages']):raise ValueError('Paket adı geçersiz.')
            for cmd in (v.get('build'),v.get('run')):
                if cmd is not None and (not isinstance(cmd,list) or not all(isinstance(a,str) for a in cmd)):raise ValueError('Dil komutları bir argüman dizisi olmalı.')
            if not v.get('run'):raise ValueError('Dil çalıştırma komutu gerekli.')
            result[key]={**v,'web':False}
    return result
