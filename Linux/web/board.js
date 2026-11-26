// Temsili üst görünüm. İşlemci davranışı çalışma ortamında belirlenir.
window.drawBoard = function(model, profile, ram) {
  const canvas = document.getElementById('board');
  const box = canvas.getBoundingClientRect();
  const dpi = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(box.width*dpi);
  canvas.height = Math.round(box.height*dpi);
  const c = canvas.getContext('2d');
  if (!c || !box.width) return;
  c.scale(dpi,dpi);
  const scale = Math.min(box.width/475,box.height/265);
  c.translate(box.width/2,box.height/2-2); c.scale(scale,scale); c.rotate(-0.045); c.translate(-160,-98);
  function rect(x,y,w,h,r,fill,stroke){
    c.beginPath(); c.moveTo(x+r,y); c.arcTo(x+w,y,x+w,y+h,r); c.arcTo(x+w,y+h,x,y+h,r);
    c.arcTo(x,y+h,x,y,r); c.arcTo(x,y,x+w,y,r); c.closePath();c.fillStyle=fill;c.fill();
    if(stroke){c.strokeStyle=stroke;c.lineWidth=1;c.stroke()}
  }
  function dot(x,y,r,color){c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.fillStyle=color;c.fill()}
  function label(t,x,y,color,size=8){c.fillStyle=color;c.font='600 '+size+'px ui-monospace,monospace';c.fillText(t,x,y)}
  const pi5 = model === '5';
  c.shadowColor='#244b4380';c.shadowBlur=13;c.shadowOffsetY=7;
  rect(0,0,320,200,12,'#126648','#316f58');c.shadowColor='transparent';
  rect(3,3,314,194,10,'#237a58','#81ad75');
  c.save();c.beginPath();c.rect(7,5,304,190);c.clip();
  // Copper traces drawn in banks along the board.
  for(let n=0;n<49;n++){
    const y=19+(n*29)%163, x=12+(n*17)%190;
    c.beginPath();c.moveTo(x,y);c.lineTo(x+19,y);c.lineTo(x+29,y+10);c.lineTo(x+63,y+10);
    c.strokeStyle=n%4?'#39865d':'#5b9c69';c.lineWidth=.8;c.stroke();
    dot(x+64,y+10,1.4,'#92a975');
  }c.restore();
  for(const [x,y] of [[13,13],[224,13],[13,187],[224,187]]){dot(x,y,6.7,'#d5b968');dot(x,y,3.5,'#495a50');}
  rect(23,6,191,17,2,'#192c28','#a6af80');
  for(let i=0;i<20;i++)for(let j=0;j<2;j++){rect(27+i*9.3,8+j*7,5.8,5.7,1,'#bca76a');rect(28+i*9.3,9+j*7,3,3,0,'#f3d797')}
  function port(x,y,w,h,name,insert){
    const g=c.createLinearGradient(x,y,x+w,y+h);g.addColorStop(0,'#cad2c9');g.addColorStop(.23,'#f0eee4');g.addColorStop(.44,'#a5afab');g.addColorStop(.65,'#cad1ca');g.addColorStop(1,'#889c95');
    rect(x+1,y+2,w,h,2,'#425c50');rect(x,y,w,h,2,g,'#79877f');
    if(insert){rect(x+w-6,y+2,5,h-4,0,insert);rect(x+3,y+4,6,3,0,'#737f77');rect(x+3,y+h-7,6,3,0,'#737f77')}
    if(name)label(name,x+6,y+h/2+2,'#3b4c44',6)
  }
  const ports=pi5?['ETH','USB 3','USB 2']:['USB 2','USB 3','ETH'];
  ports.forEach((n,i)=>port(267,10+i*59,59,pi5&&i===0||!pi5&&i===2?52:44,n,n==='USB 3'?'#376f98':'#39413c'));
  port(21,178,35,25,'USB-C');port(72,184,26,18,'');port(110,184,26,18,'');
  if(!pi5){rect(181,171,18,32,3,'#26302e','#7c9482');rect(180,195,20,9,2,'#323b37')}
  function chip(x,y,w,h,name,silver=false){
    rect(x-3,y-3,w+6,h+6,4,'#254f40');rect(x,y,w,h,3,silver?'#b6c4b9':'#273835',silver?'#e0e3d3':'#5b7365');
    c.save();if(w>50){label('BROADCOM',x+6,y+h/2-2,silver?'#42594d':'#b5c3b7',7);label(name,x+6,y+h/2+8,silver?'#42594d':'#c2cdbf',8)}
    else label(name,x+3,y+h/2+3,'#a3b9ac',7);c.restore();dot(x+4,y+4,1.3,silver?'#647a6f':'#8c9e91')
  }
  chip(76,53,67,55,profile.soc,true); chip(158,50,45,36,ram+' GB');chip(212,99,39,33,pi5?'RP1':'VL805');
  port(8,73,35,36,'RF');for(let j=0;j<2;j++)rect(pi5?150+j*20:46+j*166,pi5?145:110,8,40,1,'#e7e6c9','#5e7562');
  for(let i=0;i<45;i++){let x=13+(i*43)%241,y=31+(i*29)%139;
    if((x>58&&x<211&&y<111)||(x>199&&y>88&&y<138)||(x<48&&y>65&&y<117))continue;
    rect(x,y,7,3,0,'#d0cdb0');rect(x+2,y,3,3,0,'#8c8b68')}
  label('Raspberry Pi '+model,66,140,'#e0e8c9',13);label(pi5?'MODEL B  /  RP1':'MODEL B  /  BCM2711',67,152,'#c2d9b4',7);
};
