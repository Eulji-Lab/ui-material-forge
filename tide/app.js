'use strict';
const $=q=>document.querySelector(q);
const ko=new URLSearchParams(location.search).get('lang')==='ko';
const tr=(en,kr)=>ko?kr:en;
if(ko){
  document.documentElement.lang='ko';
  document.querySelectorAll('[data-ko]').forEach(e=>e.textContent=e.dataset.ko);
  $('#lang').textContent='English';$('#lang').href='?lang=en';$('#home').href='../?lang=ko';
  $('#word').ariaLabel='버튼 문구';$('#target').ariaLabel='화면';
}
$('#workflow').href=ko?'../?lang=ko#workflow':'../#workflow';
$('#more').onclick=e=>{
  const expanded=$('aside').classList.toggle('open');
  e.currentTarget.setAttribute('aria-expanded',expanded);
  e.currentTarget.textContent=expanded?tr('Less','접기'):tr('More','더 보기');
};
const sheet=new Image();
const palettes=[
  ['Lagoon','석호','#4edadb','#086379','#19374e','#102133'],
  ['Amethyst','자수정','#bb8cf9','#5b3198','#462b6e','#1f1940'],
  ['Coral','산호','#ff937b','#a92c43','#632e41','#2f182d'],
  ['Emerald','비취','#6ad395','#086953','#164a40','#0c2229'],
  ['Sapphire','사파이어','#62b5ff','#2549bb','#1e3d7a','#0c193d']
];
const screens=[tr('Pearl Market','진주 상점'),tr('Sea Chest','보물함'),tr('Refine','강화'),tr('Settings','설정'),tr('Daily gift','오늘의 선물')];
const actions=[tr('Buy','구매'),tr('Equip','장착'),tr('Upgrade','강화하기'),tr('Apply','적용'),tr('Claim','받기')];
const items=[
  ['pearl',tr('Moon pearl','달빛 진주'),45],
  ['shell',tr('Rose conch','장미 소라'),60],
  ['compass',tr('Compass','나침반'),90]
];
const prefNames=[tr('Show prices','가격 표시'),tr('Show levels','레벨 표시'),tr('Show hints','도움말 표시')];
const initState=()=>({coins:360,buy:0,pick:2,counts:[3,2,1],levels:[1,1,2],equipped:1,claimed:false,prefs:[true,true,true],pending:[true,true,true]});
let state=initState(),words=[...actions],theme=0,fx,frame;
const canvas=(name,cls='skin')=>'<canvas aria-hidden="true" class="'+cls+'" data-key="'+name+'"></canvas>';
const icon=i=>canvas(items[i][0],'icon');
const slot=i=>canvas('slot')+icon(i);
const container=(id,inner)=>'<section class="card" data-screen="'+id+'">'+canvas('panel')+'<h2 class="heading">'+screens[id]+'</h2>'+inner+'<button class="action" data-do="'+id+'">'+canvas('button')+'<span></span></button></section>';
function render(note=''){
  const s=state,p=s.pick,level=s.levels[p],fee=level*30;
  const offers=items.map(([,name,cost],i)=>'<button class="item" data-buy="'+i+'" aria-pressed="'+(s.buy===i)+'"><span class="slot">'+slot(i)+'</span>'+name+'<span>'+(s.prefs[0]?'✦ '+cost:'')+'</span></button>').join('');
  const inv=items.map(([,name],i)=>'<button class="slot" data-pick="'+i+'" aria-label="'+name+'" aria-pressed="'+(p===i)+'">'+slot(i)+'<span>×'+s.counts[i]+'</span></button>').join('');
  $('#first').innerHTML=container(0,'<div class="items">'+offers+'</div>')+
    container(1,'<div class="stock">'+inv+('<div class="slot empty">'+canvas('slot')+'</div>').repeat(3)+'</div><div class="itemInfo">'+items[p][1]+(s.prefs[1]?' · Lv. '+level:'')+(p===s.equipped?tr(' · Equipped',' · 장착 중'):'')+'</div>');
  const prefs=prefNames.map((name,i)=>'<button class="pref" data-pref="'+i+'" aria-pressed="'+s.pending[i]+'">'+name+'<b>'+(s.pending[i]?tr('On','켬'):tr('Off','끔'))+'</b></button>').join('');
  $('#rest').innerHTML=container(2,'<div class="slot hero">'+slot(p)+'</div><div class="strong">'+items[p][1]+'</div><small>Lv. '+level+' → '+(level+1)+' &nbsp; · &nbsp; ✦ '+fee+'</small>')+
    container(3,prefs)+container(4,canvas('pearl','icon hero')+'<div class="strong">'+(s.claimed?tr('Collected','받기 완료'):'+ 120 ✦')+'</div>');
  $('#balance').textContent='✦ '+s.coins;
  $('#notice').textContent=note||(s.prefs[2]?tr('Buy an item to add it to your chest.','아이템을 구매하면 보물함에 추가됩니다.'):'');
  document.querySelectorAll('[data-do]').forEach((b,i)=>{
    b.querySelector('span').textContent=words[i];
    b.disabled=[s.coins<items[s.buy][2],p===s.equipped,s.coins<fee,false,s.claimed][i];
  });
  document.querySelectorAll('.card canvas').forEach(c=>watch.observe(c));
  queuePaint();
}
$('#game').onclick=e=>{
  const b=e.target.closest('button');
  if(!b||b.disabled)return;
  let note='';
  const s=state,d=b.dataset;
  if(b.id==='restart')state=initState();
  else if(d.buy!==undefined)s.buy=+d.buy;
  else if(d.pick!==undefined)s.pick=+d.pick;
  else if(d.pref!==undefined)s.pending[d.pref]=!s.pending[d.pref];
  else switch(+d.do){
    case 0:s.coins-=items[s.buy][2];s.counts[s.buy]++;s.pick=s.buy;note=items[s.buy][1]+tr(' added to chest.',' 획득');break;
    case 1:s.equipped=s.pick;note=items[s.pick][1]+tr(' equipped.',' 장착 완료');break;
    case 2:s.coins-=s.levels[s.pick]*30;s.levels[s.pick]++;note=items[s.pick][1]+' · Lv. '+s.levels[s.pick];break;
    case 3:s.prefs=[...s.pending];note=tr('Preferences applied.','설정을 적용했습니다.');break;
    case 4:s.coins+=120;s.claimed=true;note=tr('Daily gift collected.','선물을 받았습니다.');break;
  }
  watch.disconnect();render(note);
  if(b.id!=='restart'){
    const k=Object.keys(d)[0];
    $('#game [data-'+k+'="'+d[k]+'"]').focus({preventScroll:true});
  }
};
const toRGB=hex=>hex.slice(1).match(/../g).map(n=>parseInt(n,16));
function paint(c){
  const key=c.dataset.key,[x,y,sw,sh]=tideAtlas.rects[key];
  const W=c.clientWidth,H=c.clientHeight;
  if(!W||!H)return;
  const ctx=c.getContext('2d'),isButton=key==='button',isPanel=key==='panel';
  if(!isButton&&!isPanel){
    if(c.dataset.drawn)return;
    c.width=sw;c.height=sh;
    ctx.drawImage(sheet,x,y,sw,sh,0,0,sw,sh);c.dataset.drawn='1';return;
  }
  const [l,t,r,b]=tideAtlas.insets[key];
  const f=isButton?H/sh:Math.min(.39,W/(l+r+100),H/(t+b+90));
  const caps=[l,t,r,b].map(n=>Math.round(n*f));
  const [L,T,R,B]=caps;
  const sx=[x,x+l,x+sw-r,x+sw],sy=[y,y+t,y+sh-b,y+sh];
  const dx=[0,L,W-R,W],dy=[0,T,H-B,H];
  const scale=2;
  c.width=W*scale;c.height=H*scale;
  ctx.scale(scale,scale);ctx.imageSmoothingQuality='high';
  for(let i=0;i<3;i++)for(let j=0;j<3;j++){
    const w=sx[i+1]-sx[i],h=sy[j+1]-sy[j];
    if(w&&h)ctx.drawImage(sheet,sx[i],sy[j],w,h,dx[i],dy[j],dx[i+1]-dx[i],dy[j+1]-dy[j]);
  }
  const v=palettes[theme],a=isButton?2:4;
  if(fx&&(theme||+$('#grain').value)){
    const ok=fx.paint(ctx,key,{caps,scale,top:toRGB(v[a]),bottom:toRGB(v[a+1]),face:.95,rim:0,grain:+$('#grain').value/155,shine:isButton?.04:0,period:28});
    if(!ok)throw new Error('Material failed for '+key);
  }
  if($('#guide').checked){
    ctx.strokeStyle='#98fffb';ctx.lineWidth=1.4;ctx.setLineDash([5,3]);
    ctx.beginPath();
    for(const x of [L,W-R]){ctx.moveTo(x,0);ctx.lineTo(x,H)}
    if(isPanel)for(const y of [T,H-B]){ctx.moveTo(0,y);ctx.lineTo(W,y)}
    ctx.stroke();
  }
  if(isButton){
    const text=c.nextElementSibling;
    text.style.transform='scale('+Math.min(1,(W-H*1.14)/text.offsetWidth)+')';
  }
}
function queuePaint(){
  cancelAnimationFrame(frame);
  frame=requestAnimationFrame(()=>document.querySelectorAll('.card canvas').forEach(paint));
}
const watch=new ResizeObserver(queuePaint);
function change(){
  $('#bw').value=$('#buttons').value+'%';$('#pw').value=$('#panels').value+'%';
  $('#tex').value=$('#grain').value+'%';
  $('#game').style.setProperty('--button',$('#bw').value);
  $('#game').style.setProperty('--width',$('#pw').value);
  $('#tone').value=tr(...palettes[theme]);
  document.querySelectorAll('#colors button').forEach((b,i)=>b.setAttribute('aria-pressed',i===theme));
  queuePaint();
}
for(const id of ['buttons','panels','grain','guide'])$('#'+id).oninput=change;
$('#target').onchange=()=>$('#word').value=words[+$('#target').value];
$('#word').oninput=e=>{
  const n=+$('#target').value;
  words[n]=e.target.value;
  $('[data-do="'+n+'"] span').textContent=words[n];queuePaint();
};
$('#reset').onclick=()=>{
  theme=0;words=[...actions];
  for(const id of ['buttons','panels','grain'])$('#'+id).value=$('#'+id).defaultValue;
  $('#guide').checked=false;
  $('#target').onchange();change();
  document.querySelectorAll('[data-do] span').forEach((s,i)=>s.textContent=words[i]);
};
async function loadReport(){
  const out=$('#results');
  try{
    const {before,after,parts,materials}=await (await fetch('kit/report.json')).json();
    const size=a=>a.size.join(' × ');
    const amount=((1-after.rgba8_bytes/before.rgba8_bytes)*100).toFixed(1);
    out.innerHTML='<strong>−'+amount+'%</strong> '+tr('base RGBA8','기본 RGBA8')+'<div>'+size(before)+' → '+size(after)+'</div>';
    for(const [key,name] of [['button',tr('Button','버튼')],['panel',tr('Panel','패널')]]){
      const p=parts[key],row=document.createElement('div');
      row.textContent=name+' · '+size({size:p.original})+' → '+size(p)+(p.selected?' ✓':tr(' retained',' 원본 유지'));out.append(row);
    }
    const m=document.createElement('div');m.textContent=tr('Materials','재질')+' + '+(materials.rgba8_bytes/1048576).toFixed(2)+' MiB';out.append(m);
  }catch{out.textContent=tr('Open the report to see the measurements.','보고서에서 측정값을 확인하세요.')}
}
async function init(){
  sheet.src='kit/atlas.png';await sheet.decode();
  try{fx=await ForgeMaterials.create(window.forgeMaterials)}catch(e){console.warn(e)}
  $('#materials').hidden=!fx;
  $('#status').textContent=fx?tr('One atlas · 5 panels · 5 buttons','아틀라스 1장 · 패널 5개 · 버튼 5개'):tr('Use WebGL 2 to edit materials.','재질 변경에는 WebGL 2가 필요합니다.');
  palettes.forEach(([en,kr,top,bottom],n)=>{
    const b=document.createElement('button');
    b.title=tr(en,kr);b.setAttribute('aria-label',b.title);b.style.background='linear-gradient('+top+','+bottom+')';
    b.onclick=()=>{theme=n;change()};$('#colors').append(b);
  });
  screens.forEach((name,n)=>$('#target').add(new Option(name,n)));
  $('#target').onchange();render();change();loadReport();
  await document.fonts.ready;queuePaint();
}
init();

