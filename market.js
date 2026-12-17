// The concept is never sampled. Every sprite below comes from one packed sheet.
(async function(){
 const $=q=>document.querySelector(q), lang=new URLSearchParams(location.search).get('lang')==='ko';
 const text=(en,ko)=>lang?ko:en;
 for(const a of document.querySelectorAll('[data-tide]'))a.href='tide/'+(lang?'?lang=ko':'');
 const stage=$('#market'), canvas=$('#painting'), c=canvas.getContext('2d');
 const sheet=new Image(), bg=new Image();
 sheet.src='tide/kit/atlas.png';bg.src='tide/sea.webp';
 await Promise.all([sheet.decode(),bg.decode(),document.fonts.load('bold 40px Moon')]);
 c.scale(2,2);c.imageSmoothingQuality='high';
 function sprite(key,x,y,w,h,scale=1){
   const [u,v,a,b]=tideAtlas.rects[key], [l,t,r,d]=tideAtlas.insets[key]||[0,0,0,0];
   const X=[x,x+Math.round(l*scale),x+w-Math.round(r*scale),x+w], Y=[y,y+Math.round(t*scale),y+h-Math.round(d*scale),y+h];
   const U=[u,u+l,u+a-r,u+a],V=[v,v+t,v+b-d,v+b];
   for(let i=0;i<3;i++)for(let j=0;j<3;j++){
     const sw=U[i+1]-U[i],sh=V[j+1]-V[j];
     if(sw&&sh)c.drawImage(sheet,U[i],V[j],sw,sh,X[i],Y[j],X[i+1]-X[i],Y[j+1]-Y[j]);
   }
 }
 function label(str,x,y,size,fill,max=400){
   c.save();c.font='bold '+size+'px Georgia, Moon, serif';c.fillStyle=fill;c.textBaseline='middle';c.textAlign='center';
   c.shadowColor='#061021';c.shadowBlur=6;c.shadowOffsetY=3;c.fillText(str,x,y,max);c.restore();
 }
 const items=[['pearl','Moon Pearl','달빛 진주',120],['shell','Rose Conch','장미 소라',180],['compass','Compass','나침반',240]];
 let selected=0,owned=new Set();
 function draw(){
   c.drawImage(bg,0,0,880,495);
   c.save();c.shadowColor='#061423bb';c.shadowBlur=42;c.shadowOffsetY=15;
   sprite('panel',164,84,552,372,.42);c.restore();
   // Fade a continuous enamel layer into the original rails, across all nine patches.
   const glaze=c.createRadialGradient(440,228,25,440,250,345);
   glaze.addColorStop(0,'#1d415b');glaze.addColorStop(1,'#0c192b');
   c.save();c.fillStyle=glaze;
   for(let j=0;j<16;j++){
     c.globalAlpha=.115;
     c.beginPath();c.roundRect(176+j,96+j,528-2*j,348-2*j,34);c.fill();
   }
   c.restore();
   sprite('pearl',405,38,70,73);
   label('✧   ──',274,136,18,'#dcad61');label('──   ✧',606,136,18,'#dcad61');
   label(text('PEARL MARKET','진주 상점'),440,135,30,'#ffe0a1',242);
   items.forEach(([key,en,ko,cost],i)=>{
     const x=278+i*162,hot=i===selected;
     c.save();
     if(hot){c.shadowColor='#61fbfc';c.shadowBlur=28;c.filter='grayscale(1) brightness(1.24)'}
     sprite('slot',x-68,173,136,136);c.restore();
     if(hot){c.save();c.globalCompositeOperation='multiply';c.fillStyle='#64fff7';c.beginPath();c.roundRect(x-67,174,134,134,17);c.fill();c.restore()}
     c.save();c.shadowColor=hot?'#8bffffb0':'#040c1a';c.shadowBlur=hot?35:15;
     const [, ,w,h]=tideAtlas.rects[key],width=Math.round(96*w/h);
     sprite(key,x-width/2,193,width,96);c.restore();
     label(text(en,ko),x,327,19,'#fff2d6');
     label(owned.has(i)?text('Owned','보유 중'):'◉ '+cost,x,350,17,'#f2ce86');
     const hit=stage.querySelectorAll('.pick')[i];
     hit.ariaLabel=text(en,ko)+' '+cost;hit.setAttribute('aria-pressed',String(hot));
   });
   const price=items[selected][3],action=owned.has(selected)?text('Owned','보유 중'):text('Buy for ◉ '+price,'◉ '+price+' 구매');
   sprite('button',326,376,228,46,46/141);
   label(action,440,400,19,'#fff4db',160);
   $('#purchase').ariaLabel=action;$('#purchase').disabled=owned.has(selected);
   $('#marketState').textContent=text(items[selected][1],items[selected][2])+' · '+action;
 }
 stage.querySelectorAll('.pick').forEach((el,i)=>el.onclick=()=>{selected=i;draw()});
 $('#purchase').onclick=()=>{owned.add(selected);draw()};
 $('#undoMarket').onclick=()=>{owned.clear();selected=0;draw()};
 $('#expandMarket').onclick=()=>{
   const large=$('#comparison').classList.toggle('stacked');
   $('#expandMarket').setAttribute('aria-pressed',String(large));
   $('#expandMarket').textContent=large?text('Fit both','한눈에 보기'):text('Enlarge','확대 비교');
 };
 draw();stage.dataset.ready='true';
})()

