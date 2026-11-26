'use strict';
const el = (id) => document.getElementById(id);
const examples = {
  python: '# Seçilen kartı ve belleği oku.\nfrom pi_profile import model, ram_gb\n\nprint(f"Kart: {model}")\nprint(f"Bellek: {ram_gb} GB")\n\nfor adim in range(1, 4):\n    print(f"Test {adim} tamamlandı.")\n',
  bash: '# Seçilen kartı ve belleği oku.\nprintf "Kart: %s\\n" "$PI_MODEL"\nprintf "Bellek: %s GB\\n" "$PI_RAM_GB"\n\nfor adim in 1 2 3; do\n    echo "Test $adim tamamlandı."\ndone\n'
};
let profiles, languages, local = null, lang = 'python', size = 16, errorLine = null, active = null, busy = false;
const drafts = {...examples};
const safeLoad = (key) => {try{return localStorage.getItem('pi-atolyesi-v1-'+key)}catch{return null}};
const save = (key,val) => {try{localStorage.setItem('pi-atolyesi-v1-'+key,val)}catch{}};
const html = (s) => s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
function highlight(line){
  const pattern=/(#[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:import|from|for|in|if|else|elif|break|continue|while|def|return|try|except|raise|with|as|class|True|False|None|and|or|not|do|done|fi|then|function|case|esac)\b|\b\d+(?:\.\d+)?\b|\b(?:print|range|input|echo|printf|read|len|int|str)\b)/g;
  let out='',start=0;
  for(const m of line.matchAll(pattern)){
    const t=m[0];out+=html(line.slice(start,m.index));
    const cls=t[0]==='#'?'comment':/^["']/.test(t)?'string':/^\d/.test(t)?'number':/^(print|range|input|echo|printf|read|len|int|str)$/.test(t)?'call':'keyword';
    out+='<span class="'+cls+'">'+html(t)+'</span>';start=m.index+t.length;
  }
  return out+html(line.slice(start));
}
function syncScroll(){
  el('underlay').scrollTop=el('code').scrollTop; el('underlay').scrollLeft=el('code').scrollLeft;
  el('gutter').scrollTop=el('code').scrollTop;
}
function paint(){
  const lines=el('code').value.split('\n');
  el('underlay').innerHTML=lines.map((line,i)=>'<span class="codeline'+(i+1===errorLine?' errorline':'')+'">'+(highlight(line)||' ')+'</span>').join('');
  el('gutter').innerHTML=lines.map((_,i)=>'<div'+(i+1===errorLine?' class="errorline"':'')+'>'+(i+1)+'</div>').join('');
  syncScroll();position();
}
function position(){const s=el('code').value.slice(0,el('code').selectionStart);el('position').textContent='Satır '+s.split('\n').length+' · Sütun '+(s.length-s.lastIndexOf('\n'))}
function clearError(){errorLine=null;el('jumpWrap').hidden=true}
function resetResult(){
  clearError();el('output').textContent='Çıktı burada görünecek.';el('elapsed').textContent='';state('Hazır','idle');paint();
}
function goToError(){
  const editor=el('code');const lines=editor.value.split('\n');
  if(!errorLine||errorLine>lines.length)return;
  const start=lines.slice(0,errorLine-1).reduce((a,s)=>a+s.length+1,0);
  editor.focus();editor.setSelectionRange(start,start+lines[errorLine-1].length);
  editor.scrollTop=Math.max(0,(errorLine-1)*parseFloat(getComputedStyle(editor).lineHeight)-editor.clientHeight/3);
  syncScroll();position();
}
function state(text,kind){el('state').textContent=text;el('state').dataset.kind=kind}
function renderProfile(keep=false){
  const key=el('model').value,p=profiles[key];
  const preferred=keep?Number(safeLoad('ram-'+key)||el('ram').value||4):Number(safeLoad('ram-'+key)||4);
  el('ram').replaceChildren(...p.ram.map(n=>new Option(n+' GB',n)));
  el('ram').value=p.ram.includes(preferred)?String(preferred):'4';
  save('model',key);updateHardware();
}
function updateHardware(){
  const key=el('model').value,p=profiles[key],ram=el('ram').value;
  el('chip').textContent=p.core;el('freq').textContent=p.ghz;el('mem').textContent=ram+' GB '+p.memory;
  el('board').setAttribute('aria-label',p.name+', '+ram+' GB. Temsili üst görünüm.');
  drawBoard(key,p,ram);save('ram-'+key,ram);
}
function changeSize(delta){size=Math.max(13,Math.min(26,size+delta));document.documentElement.style.setProperty('--code-size',size+'px');el('size').textContent=size+' px';save('size',size);syncScroll()}
function setLanguage(){
  lang=el('language').value;
  const spec=languages[lang];el('filename').textContent=spec.file;el('filebadge').textContent=spec.file.split('.').pop();
  if(!spec.web){el('engine').value='arm';el('engine').options[0].disabled=true}
  else{if(el('engine').options[0].disabled && !local?.image)el('engine').value='web';el('engine').options[0].disabled=false}
  el('code').value=drafts[lang];el('code').setSelectionRange(0,0);save('lang',lang);resetResult();environment();
}
function environment(){
  const arm=el('engine').value==='arm';el('setup').hidden=true;
  let runnable=true,text='';
  if(!arm)text=(lang==='bash'?'Bash uyumlu kabuk':languages[lang].name)+' · Seçilen kart ve RAM profil bilgisi olarak sunulur.';
  else if(!local){text='ARM64 Linux için üstteki masaüstü paketini indirip bilgisayarında aç.';runnable=false}
  else{
    const components=[];if(!local.qemu)components.push('QEMU');if(!local.efi)components.push('ARM64 UEFI');
    if(components.length)text=components.join(' ve ')+' gerekiyor. Kurulum adımları paketteki KURULUM.txt içinde. ';
    if(!local.image){text+='İlk kullanımda Debian 13 ARM64 imajını indir.';el('setup').hidden=false;el('prepare').dataset.action='prepare';el('prepare').textContent='Debian imajını indir'}
    const missing=languages[lang].packages.filter(p=>!local.packages.includes(p));
    if(local.image&&missing.length&&local.qemu&&local.efi){
      text=languages[lang].name+' için ARM64 dil araçlarını bir kez kur. Kurulum internet gerektirir.';
      el('setup').hidden=false;el('prepare').dataset.action='tools';el('prepare').textContent='Dil araçlarını kur';
    }
    if(!text)text='Debian 13 ARM64 · Seçilen CPU ve RAM ile temiz bir sanal makine açılır.';
    runnable=local.qemu&&local.efi&&local.image&&!missing.length;
  }
  el('engineNote').textContent=text;
  el('run').disabled=!active&&(!runnable||busy);
}
function lock(on){
  busy=on;for(const id of ['model','ram','language','engine','prepare'])el(id).disabled=on;
  el('code').readOnly=on;el('stdin').readOnly=on;
  el('runText').textContent=on?'Durdur':'Çalıştır';el('run').classList.toggle('working',on);el('run').disabled=false;
  if(!on)environment();
}
async function api(path,body){
  const opts=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Pi-Session':local.token},body:JSON.stringify(body)};
  const res=await fetch('./api/'+path,{...opts,cache:'no-store'});const data=await res.json();
  if(!res.ok)throw Error(data.error||'Yerel sunucu yanıt vermedi.');return data;
}
function finish(task,result){
  if(active!==task)return;
  task.worker?.terminate();clearTimeout(task.timer);active=null;lock(false);
  el('elapsed').textContent=((performance.now()-task.start)/1000).toLocaleString('tr-TR',{maximumFractionDigits:1})+' sn';
  const failed=result.exitCode!==0;
  const reported=Number.isInteger(result.line)&&result.line>0&&result.line<=el('code').value.split('\n').length;
  state(result.stopped?'Durduruldu':failed?'Hata':reported?'Uyarı':'Tamamlandı',(failed||reported)&&!result.stopped?'error':'idle');
  el('output').textContent=result.output||(failed?'Program '+result.exitCode+' çıkış koduyla sonlandı.':'Program çıktı üretmeden tamamlandı.');
  if(reported){
    errorLine=result.line;el('jump').textContent='Satır '+errorLine+' · Editörde göster';el('jumpWrap').hidden=false;paint();goToError();
  }
}
async function localJob(task,action,data){
  const response=await api(action,data);
  task.id=response.id;
  if(active!==task){await api('cancel',{id:task.id});return}
  while(active===task){
    const status=await api('job?id='+encodeURIComponent(task.id));
    if(active!==task)return;
    if(status.done){
      if(action==='prepare'||action==='tools')local=await api('info');
      finish(task,status.result);return;
    }
    el('output').textContent=status.phase||'Hazırlanıyor…';
    await new Promise(resolve=>setTimeout(resolve,450));
  }
}
async function start(action='run'){
  if(active){
    const task=active;
    if(task.id){try{await api('cancel',{id:task.id})}catch(e){el('output').textContent=e.message;return}}
    finish(task,{exitCode:130,output:'İşlem durduruldu.',stopped:true});return;
  }
  if(el('run').disabled&&action==='run')return;
  const modelKey=el('model').value;
  const task={start:performance.now()};active=task;clearError();paint();lock(true);
  const job={code:el('code').value,lang,model:profiles[modelKey].name,modelKey,ram:Number(el('ram').value),stdin:el('stdin').value};
  el('elapsed').textContent='';el('output').textContent='Yorumlayıcı hazırlanıyor…';state('Çalışıyor','busy');
  try{
    if(action!=='run'||el('engine').value==='arm'){await localJob(task,action,job);return}
    const path='./vendor/'+(lang==='bash'?'shell':lang)+'/worker.js';
    const worker=new Worker(path);task.worker=worker;
    task.timer=setTimeout(()=>finish(task,{exitCode:124,output:'90 saniyelik çalışma süresi doldu. Program durduruldu.'}),90000);
    worker.onmessage=({data:r})=>{if(active!==task)return;if(r.phase){el('output').textContent=r.phase;return}finish(task,r)};
    worker.onerror=e=>finish(task,{exitCode:1,output:'Yorumlayıcı yüklenemedi. '+(e.message||'Sayfayı yenileyip tekrar dene.')});
    worker.postMessage(job);
  }catch(e){finish(task,{exitCode:1,output:String(e.message||e)})}
}
async function init(){
  profiles=await (await fetch('./profiles.json')).json();
  const saved=safeLoad('model');if(profiles[saved])el('model').value=saved;renderProfile();
  languages=await (await fetch('./languages.json')).json();
  if(['127.0.0.1','localhost'].includes(location.hostname)){
    try{const info=await api('info');if(info.token){local=info;languages=await api('languages');el('download').hidden=true;if(info.qemu&&info.efi&&info.image)el('engine').value='arm'}}catch{}
  }
  const groups=[document.createElement('optgroup'),document.createElement('optgroup')];
  groups[0].label='Tarayıcı ve ARM64 Linux';groups[1].label='ARM64 Linux · Masaüstü';
  for(const [id,spec] of Object.entries(languages).sort((a,b)=>a[1].name.localeCompare(b[1].name,'tr'))){
    groups[spec.web?0:1].append(new Option(spec.name,id));drafts[id]=safeLoad(id)??examples[id]??spec.sample;
  }
  el('language').replaceChildren(...groups);
  size=Number(safeLoad('size'))||16;changeSize(0);el('stdin').value=safeLoad('stdin')||'';
  const previous=safeLoad('lang');el('language').value=Object.hasOwn(languages,previous)?previous:'python';setLanguage();
  el('model').onchange=()=>{renderProfile();resetResult()};el('ram').onchange=()=>{updateHardware();resetResult()};
  el('language').onchange=setLanguage;el('engine').onchange=()=>{resetResult();environment()};
  el('code').addEventListener('input',()=>{drafts[lang]=el('code').value;save(lang,drafts[lang]);clearError();paint()});
  el('code').addEventListener('scroll',syncScroll);for(const ev of ['select','keyup','click'])el('code').addEventListener(ev,position);
  el('stdin').addEventListener('input',()=>save('stdin',el('stdin').value));
  el('smaller').onclick=()=>changeSize(-1);el('larger').onclick=()=>changeSize(1);el('jump').onclick=goToError;
  el('run').onclick=()=>start();el('prepare').onclick=()=>start(el('prepare').dataset.action||'prepare');
  el('help').onclick=()=>el('guide').showModal();el('closeHelp').onclick=()=>el('guide').close();
  window.addEventListener('resize',updateHardware);
  document.addEventListener('keydown',e=>{
    if((e.ctrlKey||e.metaKey)&&e.key==='Enter'&&!e.repeat&&!el('guide').open){e.preventDefault();if(!active)start()}
    if(e.target===el('code')&&e.key==='Tab'&&!e.shiftKey&&!busy){e.preventDefault();const t=e.target;t.setRangeText('    ',t.selectionStart,t.selectionEnd,'end');t.dispatchEvent(new Event('input'))}
  });
  environment();
}
init().catch(e=>{state('Açılamadı','error');el('output').textContent='Çalışma alanı yüklenemedi. '+e.message});
