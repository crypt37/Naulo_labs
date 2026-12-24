// Woven cloth: every row is built from Dhaka-style bands (diamonds, zigzags, teeth, crosses).
// Each load picks a new seed, so each visit gets a new pattern.
{
const COLORS=['#232c52','#ffffff','#ecd6a4','#3a5a9b','#a9c3de','#dbe6f2', // navy, white, sand, blue, sky, mist: the brand palette
  '#dba99b','#9cc5b0','#b9a5d0'];                                       // clay, sage, lilac: accent threads, never the main colour
const still=matchMedia('(prefers-reduced-motion: reduce)');
const rng=s=>()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};

// lead: colours that show up most. rest: colours that support them. grounds: what a band sits on, repeated to make it more likely.
const DARK={lead:[0,3],rest:[1,2,4],grounds:[0,0,0,3,3,3,1,2,4]},LIGHT={lead:[4],rest:[1,2,5],grounds:[4,4,4,5,5,1,2]};
const HOOK=['11111110','00000010','01111010','01001010','01000010','01111110','00000000'];
function pattern(seed,rows,{lead,rest,grounds}=DARK){
  const r=rng(seed),pick=a=>a[r()*a.length|0],out=[];
  const paint=()=>{ // c[0] is the ground and c[1] the main shape, so one of them is always a lead colour
    const g=pick(grounds),a=[...lead,...rest].filter(c=>c!==g);
    for(let i=a.length-1;i;i--){const j=r()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}
    if(!lead.includes(g)){const k=a.indexOf(pick(lead));[a[0],a[k]]=[a[k],a[0]]}
    const c=[g,...a,g].slice(0,5).concat(a[1]);
    if(r()<.4)c[pick([2,3])]=pick([6,7,8]);
    return c;
  };
  const P=pick([32,40,48]);
  const tri=(x,p)=>{x=((x%p)+p)%p;return Math.min(x,p-x)};           // 0 at the edge, p/2 in the middle
  const kinds={
    diamond(c){const h=P/2+1|0,m=h>>1;return[h,(x,y)=>{const d=P/2-tri(x,P)+Math.abs(y-m)*1.5;
      if(d<P/2)return c[1+(d/2.6|0)%4];const e=tri(x,P)+Math.min(y,h-1-y);return e<3?c[5]:c[0]}]},
    zig(c){return[9,(x,y)=>c[((y+tri(x,12))/2|0)%4]]},
    teeth(c){return[5,(x,y)=>tri(x,10)>y?c[0]:c[1]]},
    cross(c){return[9,(x,y)=>{const a=8-tri(x,16),b=Math.abs(y-4);return(a<1&&b<4)||(b<1&&a<4)?c[1]:a+b<3?c[2]:tri(x+8,16)>6&&b<2?c[3]:c[0]}]},
    temple(c){return[10,(x,y)=>{const t=(tri(x,24)>>1)+(y>>1);return t>8?c[3]:t>7?c[2]:t>5?c[1]:c[0]}]},               // stepped roofs
    drum(c){return[11,(x,y)=>{const a=10-tri(x,20),b=Math.abs(y-5);return a<b-1?c[2]:a<=b?c[1]:tri(x,20)+b<3?c[3]:c[0]}]}, // damaru, two triangles meeting
    star(c){return[13,(x,y)=>{const a=12-tri(x,24),b=Math.abs(y-6);return a+b<3?c[2]:Math.max(a,b)<5&&a+b<8||a+b<7?c[1]:tri(x,24)+b<3?c[3]:c[0]}]},
    lattice(c){return[13,(x,y)=>{const v=tri(x,12)+tri(y,12);return v===6?c[1]:v<2?c[2]:v>10?c[3]:c[0]}]},
    himal(c){const snow=[1,2,4].find(v=>v!==c[0]&&v!==c[1]);return[12,(x,y)=>{const f=11-tri(x,30)*.72,b=11-tri(x+15,30)*.46;return y>=f?(y<4+tri(x,2)?snow:c[1]):y>=b?c[2]:c[0]}]}, // snow-capped peaks
    hook(c){return[7,(x,y)=>HOOK[y][x%8]>0?c[1]:c[0]]},
    stripe(c){return[2,(x,y)=>c[y]]},
    bead(c){return[3,(x,y)=>y===1&&x>>1&1?c[1]:c[0]]},
  };
  const names=['diamond','diamond','diamond','zig','teeth','cross','temple','drum','star','lattice','himal','hook'];
  let last=[];
  while(out.length<rows){
    let k;do k=pick(names);while(last.includes(k));last=[k,last[0]];
    for(const n of[k,pick(['stripe','stripe','bead'])]){const[h,f]=kinds[n](paint());for(let y=0;y<h;y++)out.push(x=>f(x,y))}
  }
  return out;
}

// data-word: maps the word onto the cloth: 1 inside a letter, 2 on its edge. The edge is always navy and the cloth behind it light, so it stays readable.
function stitch(word,cols,rows,wide=76,tall=58){
  const k=4,c=document.createElement('canvas'),g=c.getContext('2d',{willReadFrequently:true});c.width=cols*k;c.height=rows*k;
  const font=n=>g.font=`750 ${n}px "Anek Devanagari",sans-serif`;
  font(100);let m=g.measureText(word);const size=Math.min(wide*cols*k/m.width,tall*rows*k/(m.actualBoundingBoxAscent+m.actualBoundingBoxDescent));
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
  const kind=cv.dataset.cloth,strip=kind==='strip',hero=kind==='hero',name=cv.dataset.name,hole=cv.dataset.hole,g=cv.getContext('2d');
  let word=cv.dataset.word;
  let seed=+cv.dataset.seed||Math.random()*2**32|0,W,H,S,cols,rows,bands,edge,row,col,raf=0,hot=new Map,prev=0,plain,threads,own,gaps,roam=false;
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
  const bare=(x,y)=>{g.clearRect(x*S,y*S,S,S);g.fillStyle='rgba(52,65,111,.3)';g.fillRect(x*S+S/2,y*S,1,S)}; // loom thread with nothing woven on it
  const woven=(x,y)=>x>=starts(y)&&x<cols&&y>=0&&(y<row||y===row&&x<col);
  function warp(){ // loom threads waiting for the weave
    g.clearRect(0,0,W,H);g.fillStyle='rgba(52,65,111,.22)';
    for(let x=starts(0);x<cols;x++)g.fillRect(x*S+S/2,0,1,H);
  }
  const weave=n=>{while(n-->0&&row<rows){if(col<starts(row))col=starts(row);const c=bands[row](col);c<0?bare(col,row):cell(col,row,c);if(++col>=cols){col=0;row++}}};
  function frame(t){
    raf=0;const dt=Math.min(50,t-prev||16);prev=t;
    if(row<rows)weave(Math.ceil(cols*rows*.6*dt/4200));               // last 60% finishes in about 4s
    if(roam&&t>rest)touch(cols*(.5+.42*Math.sin(t/3100)),rows*(.44+.26*Math.sin(t/1300))); // nobody is mending, so the loom tries
    for(const[k,v]of hot){
      const x=k%4096,y=k/4096|0,c=woven(x,y)?bands[y](x):-1,left=v-dt/(hole?2600:900);
      if(hole){if(woven(x,y))left>0?cell(x,y,plain[y](x)):c<0?bare(x,y):cell(x,y,c)} // a mended gap holds for a moment, then comes undone
      else if(woven(x,y)){cell(x,y,c);if(left>0)cell(x,y,(c+2)%5,Math.min(1,left*1.6))}
      left>0?hot.set(k,left):hot.delete(k);
    }
    if(row<rows||hot.size||roam)go();
  }
  const go=()=>{if(!raf)raf=requestAnimationFrame(frame)};
  let rest=0;
  const touch=(px,py)=>{px|=0;py|=0;const n=hole?Math.round(cols/18):7;
    for(let y=-n;y<=n;y++)for(let x=-n;x<=n;x++)if(Math.abs(x)+Math.abs(y)<=n&&woven(px+x,py+y)){
      const k=(py+y)*4096+px+x;
      if(!hole)hot.set(k,1);
      else if(gaps[(py+y)*cols+px+x]&&!(hot.get(k)>.5))hot.set(k,1+Math.random()*.6);
    }
    go();
  };
  let turn=Math.random()*30|0;
  const dress=()=>{ // the letters' own pattern: motifs small enough for the strokes. Two brand mixes, then one with an accent thread
    const m=++turn,c=[[0,3,0,2],[3,0,3,4],[0,3,0,6],[0,2,0,0],[3,0,3,2],[0,3,0,7]][m%6],P=12,tri=v=>Math.min(v%P,P-v%P);
    const f=[(x,y)=>(y+tri(x))/2,(x,y)=>(tri(x)+tri(y))/2,(x,y)=>(x+y)/2,(x,y)=>Math.abs(tri(x)-tri(y))/2,(x,y)=>(x/3&1)+(y/3&1)*2][m%5];
    own=(x,y)=>c[(f(x,y)|0)%4];
  };
  function start(animate){
    bands=pattern(seed,rows,word?LIGHT:DARK);                            // only light threads behind a word
    if(word){dress();const ink=stitch(word,cols,rows);plain=bands;bands=plain.map((f,y)=>x=>{const k=ink[y*cols+x];return k===2?0:k?own(x,y):f(x)});threads=[...ink.keys()].filter(i=>ink[i])}
    if(hole){ // data-hole: the word is left unwoven, and the bottom hangs loose as a fringe
      const ink=stitch(hole,cols,rows-8,88,80);gaps=new Uint8Array(cols*rows);plain=pattern(seed,rows,{lead:[0,3],rest:[1,2,4],grounds:[0,3]});
      for(let i=0;i<gaps.length;i++)gaps[i]=(i/cols|0)>rows-9+Math.abs(i%cols%12-6)/2?1:ink[i]||0;
      bands=plain.map((f,y)=>x=>{const k=gaps[y*cols+x];return k===1?-1:k?0:f(x)});
    }
    row=col=0;hot.clear();warp();
    weave(animate?cols*rows*.4:1e9);                                   // never blank, even before the first frame
    if(row<rows)go();
  }
  const fit=()=>{
    const w=cv.clientWidth,h=cv.clientHeight;if(!w||w===W&&h===H)return;
    const first=!W;W=w;H=h;const d=+cv.dataset.scale||Math.min(2,devicePixelRatio||1);cv.width=W*d;cv.height=H*d;g.setTransform(d,0,0,d,0,0);
    S=word?Math.max(3,Math.round(W/(name?130:100))):hole?Math.max(5,Math.min(10,Math.round(W/160))):+cv.dataset.cell||(strip?6:innerWidth>900?8:7);cols=Math.ceil(W/S);rows=Math.ceil(H/S);
    edge=hero&&innerWidth>900?Math.floor(cols*.55):0;
    start(first&&(hero||hole)&&!still.matches);
  };
  fit();new ResizeObserver(fit).observe(cv);
  if(word)document.fonts.load('750 100px "Anek Devanagari"',word).then(()=>start(false)); // redraw once the Nepali font is in
  if(hole){
    document.fonts.load('750 100px "Anek Devanagari"',hole).then(()=>start(!still.matches));
    let seen=false,paused=false;
    const b=cv.parentElement.querySelector('button'),play=()=>{roam=seen&&!paused&&!still.matches;if(roam)go()};
    new IntersectionObserver(([e])=>{seen=e.isIntersecting;play()}).observe(cv);
    still.addEventListener('change',play);
    b.addEventListener('click',()=>{paused=!paused;b.textContent=paused?'Play':'Pause';b.ariaLabel=b.textContent+' the weaving';play()});
  }
  if(word){ // the cloth stays put while the word is pulled out and woven back in, thread by thread, forever
    let seen=false,paused=false,on=false,out=true,at=0,hold=2500,last=0,of,fresh=false;
    const step=t=>{
      if(!(on=seen&&!paused&&!still.matches))return;
      const dt=Math.min(50,t-last);last=t;
      if(of!==threads){of=threads;out=!fresh;at=0;hold=fresh?0:2500;fresh=false} // redrawn after a resize, font load or new name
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
    if(name){ // weaves the visitor's first name as they type it. Drawn here only, never stored or sent
      const field=document.getElementById(name),hello=word,first=()=>[...field.value.trim().split(/\s+/)[0]].slice(0,12).join('')||hello;let wait;
      field.addEventListener('input',()=>{clearTimeout(wait);wait=setTimeout(()=>document.fonts.load('750 100px "Anek Devanagari"',first()).then(()=>{
        if(first()===word)return;
        word=first();W=0;fit();
        if(on){fresh=true;for(const i of threads)cell(i%cols,i/cols|0,plain[i/cols|0](i%cols))}
      }),350)});
    }
  }
  if(!hero&&!hole)return;
  const host=cv.parentElement;
  host.addEventListener('pointermove',e=>{
    if(still.matches)return;
    const b=cv.getBoundingClientRect(),px=(e.clientX-b.left)/S,py=(e.clientY-b.top)/S;
    rest=performance.now()+1500;touch(px,py);
  });
  host.querySelector('.shuttle')?.addEventListener('click',e=>{
    seed=Math.random()*2**32|0;start(!still.matches);
    const b=e.currentTarget,far=b.offsetLeft-starts(0)*S-12;
    if(!still.matches&&far>0)b.animate([{translate:0},{translate:`${-far}px`},{translate:0}],{duration:1400,iterations:3,easing:'ease-in-out'}); // thrown back and forth while the cloth weaves
  });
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
