// Execute an ES module in an isolated worker with its original source lines.
self.onmessage = async ({data}) => {
  let output='',line=null,url='';
  function print(...args){
    const text=args.map(a=>{
      if(typeof a==='string')return a;
      try{return JSON.stringify(a)??String(a)}catch{return String(a)}
    }).join(' ')+'\n';
    output+=(text.slice(0,Math.max(0,131072-output.length)));
  }
  try{
    importScripts('acorn.js');
    self.acorn.parse(data.code,{ecmaVersion:'latest',sourceType:'module',locations:true});
    for(const method of ['log','info','warn','error','debug'])console[method]=print;
    const inputs=data.stdin.split(/\r?\n/);
    Object.assign(self,{PI_MODEL:data.model,PI_RAM_GB:data.ram,readline:()=>inputs.shift()??null});
    url=URL.createObjectURL(new Blob([data.code],{type:'text/javascript'}));
    self.postMessage({phase:'JavaScript çalışıyor…'});
    await import(url);
    self.postMessage({output,exitCode:0,line:null});
  }catch(error){
    if(error.loc)line=error.loc.line;
    else if(url){
      const entry=String(error.stack||'').split('\n').find(s=>s.includes(url+':'));
      const match=entry?.split(url+':')[1]?.match(/^(\d+):/);
      if(match)line=Number(match[1]);
    }
    self.postMessage({output:output+String(error),exitCode:1,line});
  }finally{if(url)URL.revokeObjectURL(url)}
};
