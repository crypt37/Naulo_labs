// Woven cloth: every row is built from Dhaka-style bands (diamonds, zigzags, teeth, crosses).
// Each load picks a new seed, so each visit gets a new pattern.
{
const COLORS=['#34416f','#fbf8f1','#ecd6a4','#7f9fce','#dba99b','#a9c3de',
  '#232c52','#6b8bc0',                                                 // data-word: letter edge, and what replaces navy around it
  '#c08a35','#232c52','#3d63ad','#123f38','#23786b','#4c2352','#86498a'];// data-word: gold, then a dark and a mid thread each of blue, green, plum
const still=matchMedia('(prefers-reduced-motion: reduce)');
const rng=s=>()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};

function pattern(seed,rows){
  const r=rng(seed),pick=a=>a[r()*a.length|0],out=[];
  const shuffled=()=>{const a=[0,1,2,3,4,5];for(let i=5;i;i--){const j=r()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a};
  const P=pick([32,40,48]);
  const tri=(x,p)=>{x=((x%p)+p)%p;return Math.min(x,p-x)};           // 0 at the edge, p/2 in the middle
  const kinds={
    diamond(c){const h=P/2+1|0,m=h>>1;return[h,(x,y)=>{const d=P/2-tri(x,P)+Math.abs(y-m)*1.5;
      if(d<P/2)return c[1+(d/2.6|0)%4];const e=tri(x,P)+Math.min(y,h-1-y);return e<3?c[5]:c[0]}]},
    zig(c){return[9,(x,y)=>c[((y+tri(x,12))/2|0)%4]]},
    teeth(c){return[5,(x,y)=>tri(x,10)>y?c[0]:c[1]]},
    cross(c){return[9,(x,y)=>{const a=8-tri(x,16),b=Math.abs(y-4);return(a<1&&b<4)||(b<1&&a<4)?c[1]:a+b<3?c[2]:tri(x+8,16)>6&&b<2?c[3]:c[0]}]},
    stripe(c){return[2,(x,y)=>c[y]]},
  };
  let last='';
  while(out.length<rows){
    let k;do k=pick(['diamond','diamond','zig','cross','teeth']);while(k===last);last=k;
    for(const n of[k,'stripe']){const[h,f]=kinds[n](shuffled());for(let y=0;y<h;y++)out.push(x=>f(x,y))}
  }
  return out;
}

// data-word: maps the word onto the cloth: 1 inside a letter, 2 on its edge. The edge is the only navy outline there, so it stays readable.
function stitch(word,cols,rows){
  const k=4,c=document.createElement('canvas'),g=c.getContext('2d',{willReadFrequently:true});c.width=cols*k;c.height=rows*k;
  const font=n=>g.font=`750 ${n}px "Anek Devanagari",sans-serif`;
  font(100);let m=g.measureText(word);const size=Math.min(76*cols*k/m.width,58*rows*k/(m.actualBoundingBoxAscent+m.actualBoundingBoxDescent));
  font(size);m=g.measureText(word);
  g.fillText(word,(c.width-m.width)/2,(c.height+m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2);
  const px=g.getImageData(0,0,c.width,c.height).data,ink=new Uint8Array(cols*rows);
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){
    let a=0;for(let j=0;j<k;j++)for(let i=0;i<k;i++)a+=px[((y*k+j)*c.width+x*k+i)*4+3];
    ink[y*cols+x]=a>255*k*k/2;
  }
  return ink.map((v,i)=>v&&!(ink[i-1]&&ink[i+1]&&ink[i-cols]&&ink[i+cols])?2:v);
}

function cloth(cv){
  const kind=cv.dataset.cloth,strip=kind==='strip',hero=kind==='hero',word=cv.dataset.word,g=cv.getContext('2d');
  let seed=+cv.dataset.seed||Math.random()*2**32|0,W,H,S,cols,rows,bands,edge,row,col,raf=0,hot=new Map,prev=0,plain,threads,own;
  const starts=y=>{ // first woven column of a row: stepped border on desktop, full width otherwise
    if(!edge||y>=rows-11)return 0;
    const t=y%24;return edge+Math.min(t,24-t);
  };
  const cell=(x,y,c,a=1)=>{
    g.globalAlpha=a;g.fillStyle=COLORS[c];g.fillRect(x*S,y*S,S,S);
    g.fillStyle='rgba(35,44,82,.14)';g.fillRect(x*S,y*S+S-1,S,1);          // shadow between weft threads
    g.fillStyle='rgba(255,255,255,.2)';g.fillRect(x*S+((y&1)?0:S/2),y*S+1,S/2,1.5); // light catching each thread
    g.fillStyle='rgba(35,44,82,.07)';g.fillRect(x*S+((y&1)?S-1:S/2-1),y*S,1,S);g.globalAlpha=1;
  };
  const woven=(x,y)=>x>=starts(y)&&x<cols&&y>=0&&(y<row||y===row&&x<col);
  function warp(){ // loom threads waiting for the weave
    g.clearRect(0,0,W,H);g.fillStyle='rgba(52,65,111,.22)';
    for(let x=starts(0);x<cols;x++)g.fillRect(x*S+S/2,0,1,H);
  }
  const weave=n=>{while(n-->0&&row<rows){if(col<starts(row))col=starts(row);cell(col,row,bands[row](col));if(++col>=cols){col=0;row++}}};
  function frame(t){
    raf=0;const dt=Math.min(50,t-prev||16);prev=t;
    if(row<rows)weave(Math.ceil(cols*rows*.6*dt/4200));               // last 60% finishes in about 4s
    for(const[k,v]of hot){
      const x=k%4096,y=k/4096|0,left=v-dt/900;
      if(woven(x,y)){const c=bands[y](x);cell(x,y,c);if(left>0)cell(x,y,(c+2)%6,Math.min(1,left*1.6))}
      left>0?hot.set(k,left):hot.delete(k);
    }
    if(row<rows||hot.size)go();
  }
  const go=()=>{if(!raf)raf=requestAnimationFrame(frame)};
  let turn=Math.random()*3|0;
  const dress=()=>{ // the letters' own pattern: zigzags or diamonds small enough for the strokes, in the next colour family
    const d=9+2*(++turn%3),c=[d,d+1,d,8],P=12,tri=v=>Math.min(v%P,P-v%P),dia=turn&1;
    own=(x,y)=>c[((dia?tri(x)+tri(y):y+tri(x))/2|0)%4];
  };
  function start(animate){
    bands=pattern(seed,rows);
    if(word){dress();const ink=stitch(word,cols,rows);plain=bands.map(f=>x=>f(x)||7);bands=plain.map((f,y)=>x=>{const k=ink[y*cols+x];return k===2?6:k?own(x,y):f(x)});threads=[...ink.keys()].filter(i=>ink[i])}
    row=col=0;hot.clear();warp();
    weave(animate?cols*rows*.4:1e9);                                   // never blank, even before the first frame
    if(row<rows)go();
  }
  const fit=()=>{
    const w=cv.clientWidth,h=cv.clientHeight;if(!w||w===W&&h===H)return;
    const first=!W;W=w;H=h;const d=+cv.dataset.scale||Math.min(2,devicePixelRatio||1);cv.width=W*d;cv.height=H*d;g.setTransform(d,0,0,d,0,0);
    S=word?Math.max(3,Math.round(W/100)):+cv.dataset.cell||(strip?6:innerWidth>900?8:7);cols=Math.ceil(W/S);rows=Math.ceil(H/S);
    edge=hero&&innerWidth>900?Math.floor(cols*.55):0;
    start(first&&hero&&!still.matches);
  };
  fit();new ResizeObserver(fit).observe(cv);
  if(word)document.fonts.load('750 100px "Anek Devanagari"',word).then(()=>start(false)); // redraw once the Nepali font is in
  if(word){ // the cloth stays put while the word is pulled out and woven back in, thread by thread, forever
    let seen=false,paused=false,on=false,out=true,at=0,hold=2500,last=0,of;
    const step=t=>{
      if(!(on=seen&&!paused&&!still.matches))return;
      const dt=Math.min(50,t-last);last=t;
      if(of!==threads){of=threads;out=true;at=0;hold=2500}               // redrawn after a resize or font load
      if(hold>0)hold-=dt;
      else{
        for(let n=Math.ceil(threads.length*dt/(out?1600:2800));n--&&at<threads.length;at++){
          const x=threads[at]%cols,y=threads[at]/cols|0;cell(x,y,(out?plain:bands)[y](x));
        }
        if(at>=threads.length){
          at=0;out=!out;hold=out?2500:200;
          if(!out)dress();
        }
      }
      requestAnimationFrame(step);
    };
    const play=()=>{if(!on&&seen&&!paused){on=true;last=performance.now();requestAnimationFrame(step)}};
    new IntersectionObserver(([e])=>{seen=e.isIntersecting;play()}).observe(cv);
    const b=cv.parentElement.querySelector('button');
    b?.addEventListener('click',()=>{paused=!paused;b.title=b.ariaLabel=paused?'Play the weaving':'Pause the weaving';play()});
  }
  if(!hero)return;
  const host=cv.parentElement;
  host.addEventListener('pointermove',e=>{
    if(still.matches)return;
    const b=cv.getBoundingClientRect(),px=(e.clientX-b.left)/S|0,py=(e.clientY-b.top)/S|0;
    for(let y=-7;y<=7;y++)for(let x=-7;x<=7;x++)if(Math.abs(x)+Math.abs(y)<8&&woven(px+x,py+y))hot.set((py+y)*4096+px+x,1);
    go();
  });
  host.querySelector('.weave')?.addEventListener('click',()=>{seed=Math.random()*2**32|0;start(!still.matches)});
}
document.querySelectorAll('canvas[data-cloth]').forEach(cloth);

// Payslip example: 200 regular hours, 6 overtime hours at 1.5x, flat 5% deduction.
const rate=document.getElementById('rate');
if(rate){
  const rs=n=>'Rs. '+Math.round(n).toLocaleString('en-GB'),set=(id,v)=>document.getElementById(id).textContent=v;
  rate.addEventListener('input',()=>{
    const r=+rate.value,reg=200*r,ot=9*r,ded=Math.round((reg+ot)*.05);
    set('rate-out',rs(r));set('reg',rs(reg));set('ot',rs(ot));set('ded','− '+rs(ded));set('net',rs(reg+ot-ded));
    rate.setAttribute('aria-valuetext',rs(r)+' per hour');
  });
}

// Contact form: opens the visitor's own email app. Nothing is sent to or stored by this site.
const form=document.getElementById('contact-form');
form?.addEventListener('submit',e=>{
  e.preventDefault();
  const f=new FormData(form),status=form.querySelector('.status');
  if(!form.dataset.to){status.textContent='This form isn’t available yet. Please try again later.';return}
  const body=`${f.get('message')}\n\n${f.get('name')}\n${f.get('email')}`;
  location.href=`mailto:${form.dataset.to}?subject=${encodeURIComponent(f.get('topic'))}&body=${encodeURIComponent(body)}`;
  status.textContent='Your message is ready to send in your email app.';
});
}
