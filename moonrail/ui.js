'use strict';
const stage=document.querySelector('#stage'), content=document.querySelector('#content');
const sheet=new Image();
sheet.src='assets/atlas.png';
const themeButton=document.querySelector('[data-action=theme]');
let materials, theme=new URLSearchParams(location.search).get('theme')==='aurora'?'aurora':'classic';
const aurora={
  board:{top:[30,86,100],bottom:[44,30,83],slant:.35,grain:.18,period:24},
  ticket:{top:[221,252,250],bottom:[201,209,250],slant:.15,grain:.20,period:23},
  red:{top:[126,70,169],bottom:[59,31,111],slant:.2,shine:.11},
  blue:{top:[34,135,123],bottom:[19,62,93],shine:.08}
};
function updateTheme(){
 themeButton.hidden=!materials;
 themeButton.setAttribute('aria-pressed',String(theme==='aurora'));
}
function fit(){
  const portrait=innerWidth/innerHeight<1.04;
  stage.classList.toggle('portrait',portrait);
  const scale=Math.min(innerWidth/stage.offsetWidth,innerHeight/stage.offsetHeight);
  stage.style.transform='translate(-50%,-50%) scale('+scale+')';
}
fit();
addEventListener('resize',fit);

// Slice in atlas coordinates. Every destination edge shares the same rounded boundary.
function paint(canvas){
  const name=canvas.dataset.art;
  const [x,y,w,h]=atlas.rects[name], cw=canvas.clientWidth,ch=canvas.clientHeight;
  const ctx=canvas.getContext('2d');
  canvas.width=cw*2;canvas.height=ch*2;
  ctx.imageSmoothingQuality='high';
  const [l,t,r,b]=atlas.insets[name]||[0,0,0,0];
  const factor=t?0.56:ch/h;
  const sx=[x,x+l,x+w-r,x+w],sy=[y,y+t,y+h-b,y+h];
  const dx=[0,Math.round(l*factor*2),cw*2-Math.round(r*factor*2),cw*2];
  const dy=[0,Math.round(t*factor*2),ch*2-Math.round(b*factor*2),ch*2];
  for(let i=0;i<3;i++)for(let j=0;j<3;j++){
    const sw=sx[i+1]-sx[i],sh=sy[j+1]-sy[j];
    if(sw&&sh)ctx.drawImage(sheet,sx[i],sy[j],sw,sh,dx[i],dy[j],dx[i+1]-dx[i],dy[j+1]-dy[j]);
  }
  delete canvas.dataset.material;
  if(materials && aurora[name]){
    const options=theme==='aurora'
      ? {face:.92,rim:.85,rimColor:[145,212,226],relief:.85,...aurora[name]}
      : {face:.36,rim:.42,rimColor:[199,154,85],segment:[0,.5],grain:.12};
    options.scale=2;
    options.caps=[dx[1]/2,dy[1]/2,cw-dx[2]/2,ch-dy[2]/2];
    if(materials.paint(ctx,name,options))canvas.dataset.material=theme;
  }
}
const art=(name,cls='')=>'<canvas aria-hidden="true" data-art="'+name+'" class="'+cls+'"></canvas>';
const stamp=id=>art('s'+id,'stamp');
const routes=Rail.routes;
let game=Rail.create(), selection=0, view='dispatch', previous='dispatch', current;
function action(label,key,style='blue'){
 return '<button class="cta" data-action="'+key+'">'+art(style,'skin')+label+'</button>';
}
function ticket(id){
 const r=routes[id];
 return '<button class="ticket" data-pick="'+id+'" aria-pressed="'+(selection===id)+'">'+
   art('ticket','skin')+stamp(id)+'<span class="info"><strong>'+r.name+'</strong><small>'+r.subject+
   '</small></span><span class="pay">'+art('coin')+r.reward+' G</span></button>';
}
function show(mode){
 view=mode;
 content.dataset.screen=mode;
 let title, body, footer, meta=game.day+'일차 <i>✦</i> 우표 '+game.delivered.length+' / 6 <i>✦</i> <span>'+art('coin')+game.coins+' G</span>';
 const home=action(game.finished?'종착역으로':'배달판으로','home');
 if(mode==='dispatch'){
  title='오늘의 배달';
  body='<div class="stack">'+game.offers.map(ticket).join('')+'</div>';
  footer=action('출발하기','go','red');
 }else if(mode==='album'){
  title='우표첩';
  body='<div class="gallery">'+routes.map(r=>game.delivered.includes(r.id)?
   '<button class="collect" data-read="'+r.id+'">'+stamp(r.id)+r.name+'</button>':
   '<div class="collect locked">'+stamp(r.id)+'미수집</div>').join('')+'</div>';
  footer=home;
 }else if(mode==='inbox'){
  title='편지함';
  body=game.delivered.length?'<div class="letterlist">'+game.delivered.slice().reverse().map(id=>
   '<button data-read="'+id+'">'+art('mail')+routes[id].recipient+'<small>'+routes[id].name+'  ›</small></button>').join('')+'</div>':
   '<div class="story">'+art('mail')+'<strong>아직 답장이 없어요</strong><p>첫 배달을 마치면 이곳에<br>받는 이의 답장이 도착해요.</p></div>';
  footer=home;
 }else if(mode==='arrival'||mode==='letter'){
  const r=routes[current],fresh=mode==='arrival';
  title=fresh?'배달 완료':'도착한 답장';
  meta=r.name+' <i>✦</i> '+r.subject;
  body='<div class="story">'+stamp(r.id)+'<strong>'+r.recipient+'의 답장</strong><p>'+r.letter+'</p>'+
    (fresh?'<div class="reward">'+art('coin')+'+'+r.reward+' G　·　우표 획득</div>':'')+'</div>';
  footer=fresh?action(game.finished?'종착역으로':'다음 날로','home','red'):action(previous==='album'?'우표첩으로':'편지함으로',previous);
 }else if(mode==='end'){
  title='마지막 정거장';
  body='<div class="story">'+art('wax')+'<strong>달빛 우체국 명예 역장</strong><p>여섯 통의 답장이 모였어요.<br>이제 역장님도 집으로 돌아갈 시간이에요.</p><small>우표첩에서 답장을 다시 읽을 수 있어요.</small></div>';
  footer=action('처음부터','reset');
 }
 content.innerHTML='<h2>'+art('banner','skin')+title+'</h2><div class="meta">'+meta+'</div>'+body+footer;
 content.querySelectorAll('canvas').forEach(paint);
 document.querySelectorAll('nav button:not([data-action=theme])').forEach(el=>el.setAttribute('aria-pressed',el.dataset.action===mode));
}
let nextAction=0;
stage.addEventListener('click',e=>{
 const btn=e.target.closest('button');
 if(!btn||!content.childElementCount)return;
 // A second click on a replaced button must not skip a reply or reset the album.
 if(btn.classList.contains('cta')&&performance.now()<nextAction)return;
 if(btn.classList.contains('cta'))nextAction=performance.now()+380;
 const {pick,read,action:key}=btn.dataset;
 if(key==='theme'){
  theme=theme==='classic'?'aurora':'classic';
  updateTheme();
  stage.querySelectorAll('canvas[data-material]').forEach(paint);
  return;
 }
 if(pick!==undefined){
  selection=Number(pick);
  content.querySelectorAll('[data-pick]').forEach(b=>b.setAttribute('aria-pressed',b===btn));
  return;
 }
 if(read!==undefined){
  current=Number(read); previous=view; show('letter');
 }else if(key==='go'&&view==='dispatch'){
  if(!game.deliver(selection))return;
  current=selection;selection=game.offers[0];show('arrival');
 }else if(key==='reset'){
  game=Rail.create();selection=0;show('dispatch');
 }else if(key==='home')show(game.finished?'end':'dispatch');
 else if(key==='inbox'||key==='album')show(view===key?(game.finished?'end':'dispatch'):key);
});
sheet.decode().then(async ()=>{
 try{materials=await window.ForgeMaterials.create(window.forgeMaterials)}
 catch(e){console.warn('기본 아틀라스를 사용합니다.',e)}
 updateTheme();
 stage.querySelectorAll('canvas').forEach(paint);
 show('dispatch');
}).catch(e=>{content.textContent='리소스를 열 수 없습니다.';console.error(e)});
