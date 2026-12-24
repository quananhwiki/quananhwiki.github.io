// Chạy hoạt ảnh Spine 3.8 (.bin) bằng WebGL. Chỉ đọc dữ liệu, không chạy mã của game.
(function(){
'use strict';
const PI=Math.PI,RD=PI/180,DR=180/PI,{sin,cos,atan2,sqrt,abs,acos,min,max}=Math;
const cd=d=>cos(d*RD),sd=d=>sin(d*RD),wrap=r=>r>180?r-360:r<-180?r+360:r,wrapr=r=>r>PI?r-2*PI:r<-PI?r+2*PI:r;

// ---- đọc tệp
class Doc{
 constructor(b){this.v=new DataView(b.buffer,b.byteOffset,b.byteLength);this.b=b;this.i=0;this.S=[]}
 u8(){return this.b[this.i++]}
 bo(){return this.u8()!==0}
 f(){const x=this.v.getFloat32(this.i);this.i+=4;return x}
 fs(n){const o=new Float32Array(n);for(let j=0;j<n;j++)o[j]=this.f();return o}
 i32(){const x=this.v.getUint32(this.i);this.i+=4;return x}
 n(){let r=0,s=0,c;do{c=this.u8();r|=(c&127)<<s;s+=7}while(c>127);return r>>>0}
 st(){const n=this.n();if(!n)return null;const t=new TextDecoder().decode(this.b.subarray(this.i,this.i+n-1));this.i+=n-1;return t}
 ref(){const k=this.n();return k?this.S[k-1]:null}
 lap(f){const n=this.n(),o=[];for(let j=0;j<n;j++)o.push(f(j,n));return o}
 short(){const n=this.n(),o=new Uint16Array(n);for(let j=0;j<n;j++){o[j]=this.v.getUint16(this.i);this.i+=2}return o}
 // lưới gắn xương: B = [số xương, xương...] từng đỉnh, V = [x,y,trọng số]...; lưới thường: B=null
 dinh(n){if(!this.bo())return{B:null,V:this.fs(n*2),n};const B=[],V=[];for(let j=0;j<n;j++){const c=this.n();B.push(c);for(let k=0;k<c;k++){B.push(this.n());V.push(this.f(),this.f(),this.f())}}return{B,V:new Float32Array(V),n}}
 cong(){const t=this.u8();return t===2?bezier(this.f(),this.f(),this.f(),this.f()):t}
}
function bezier(x1,y1,x2,y2){const P=[0,0];for(let i=1;i<=10;i++){const t=i/10,u=1-t;P.push(3*u*u*t*x1+3*u*t*t*x2+t*t*t,3*u*u*t*y1+3*u*t*t*y2+t*t*t)}return P}
function tile(c,p){if(!c)return p;if(c===1)return 0;for(let i=2;i<c.length;i+=2)if(p<=c[i]){const x=c[i-2],y=c[i-1];return y+(c[i+1]-y)*(p-x)/(c[i]-x||1)}return 1}

function doc(buf){
 const r=new Doc(buf);r.st();r.st();r.fs(4);const ne=r.bo();if(ne){r.f();r.st();r.st()}
 r.S=r.lap(()=>r.st());
 const bones=r.lap(i=>{const o={ten:r.st(),p:i?r.n():-1};[o.rot,o.x,o.y,o.sx,o.sy,o.hx,o.hy,o.len]=r.fs(8);o.tm=r.n();r.bo();if(ne)r.i32();return o});
 const slots=r.lap(()=>({ten:r.st(),bone:r.n(),mau:r.i32(),toi:r.i32(),att:r.ref(),blend:r.n()}));
 const ds=()=>r.lap(()=>r.n());
 const ik=r.lap(()=>{const o={ten:r.st(),order:r.n(),k:'ik'};r.bo();o.bones=ds();o.dich=r.n();o.mix=r.f();o.mem=r.f();o.gap=r.v.getInt8(r.i++);o.nen=r.bo();o.gian=r.bo();o.deu=r.bo();return o});
 const tf=r.lap(()=>{const o={ten:r.st(),order:r.n(),k:'tf'};r.bo();o.bones=ds();o.dich=r.n();o.local=r.bo();o.rel=r.bo();[o.or,o.ox,o.oy,o.osx,o.osy,o.ohy,o.mr,o.mt,o.ms,o.mh]=r.fs(10);return o});
 const duong=r.lap(()=>{const o={ten:r.st(),order:r.n(),k:'duong'};r.bo();o.bones=ds();o.dich=r.n();o.pm=r.n();o.sm=r.n();o.rm=r.n();[o.or,o.pos,o.cach,o.mr,o.mt]=r.fs(5);return o});
 const skin=new Map(),bo=[];                                              // khoá: slot|tên ; các bộ trang phục gộp lại, bộ đầu được ưu tiên
 const docskin=si=>{bo[si]=new Map();r.lap(()=>{const sl=r.n();r.lap(()=>{
  const key=r.ref(),ten=r.ref()||key,t=r.u8(),a={t,ten,key,sl};
  if(t===0){a.path=r.ref()||ten;[a.rot,a.x,a.y,a.sx,a.sy,a.w,a.h]=r.fs(7);a.mau=r.i32()}
  else if(t===1){r.dinh(r.n());if(ne)r.i32()}
  else if(t===2){a.path=r.ref()||ten;a.mau=r.i32();const n=r.n();a.uv=r.fs(2*n);a.tri=r.short();a.d=r.dinh(n);r.n();if(ne){r.short();r.fs(2)}}
  else if(t===3){a.path=r.ref()||ten;a.mau=r.i32();a.cskin=r.ref();a.cha=r.ref();a.thua=r.bo();if(ne)r.fs(2)}
  else if(t===4){a.kin=r.bo();a.deu=r.bo();const n=r.n();a.d=r.dinh(n);a.dai=r.fs(n/3|0);if(ne)r.i32()}
  else if(t===5){r.fs(3);if(ne)r.i32()}
  else if(t===6){a.het=r.n();a.d=r.dinh(r.n());if(ne)r.i32()}
  else throw Error('att '+t);
  const kk=sl+'|'+key;bo[si].set(kk,a);if(!skin.has(kk))skin.set(kk,a)})})};
 const tenskin=['default'];docskin(0);
 r.lap(i=>{tenskin.push(r.ref());for(let k=0;k<4;k++)ds();docskin(i+1)});
 for(const m of bo)for(const a of m.values())if(a.t===3){let c=a;for(let j=0;j<9&&c&&c.t===3;j++){const q=c.cskin?tenskin.indexOf(c.cskin):0;c=(bo[q]||bo[0]).get(a.sl+'|'+c.cha)||skin.get(a.sl+'|'+c.cha)}if(c&&c.d){a.uv=c.uv;a.tri=c.tri;a.d=c.d;a.goc=a.thua?c:a}}
 const bd=bo[0].size?bo:bo.slice(1);                                        // bộ mặc định rỗng thì không được đánh số
 const ev=r.lap(()=>{r.ref();r.n();r.f();r.st();const a=r.st();if(a!==null)r.fs(2);return a});
 const anims={};
 r.lap(()=>{const ten=r.st(),T=[];let dai=0;
  const khung=(g)=>r.lap((i,n)=>{const f=g();f.t0=f.t0===undefined?0:f.t0;dai=max(dai,f.t0);return[f,i,n]}).map(x=>x[0]);
  const co=(m)=>khungc(m),khungc=m=>{const n=r.n(),o=[];for(let i=0;i<n;i++){const f={t0:r.f(),v:m()};dai=max(dai,f.t0);f.c=i<n-1?r.cong():1;o.push(f)}return o};
  r.lap(()=>{const i=r.n();r.lap(()=>{const t=r.u8();
   if(t===0){const n=r.n(),o=[];for(let j=0;j<n;j++){const f={t0:r.f(),v:r.ref()};dai=max(dai,f.t0);o.push(f)}T.push({k:'att',i,f:o})}
   else T.push({k:t===1?'mau':'mau2',i,f:co(()=>{const c=mau4(r.i32());if(t===2)c.push(...mau4(r.i32()).slice(1));return c})})})});
  r.lap(()=>{const i=r.n();r.lap(()=>{const t=r.u8();T.push({k:['rot','tr','sc','sh'][t],i,f:co(()=>r.fs(t?2:1))})})});
  r.lap(()=>{const i=r.n();T.push({k:'ik',i,f:co(()=>[r.f(),r.f(),r.v.getInt8(r.i++),r.bo(),r.bo()])})});
  r.lap(()=>{const i=r.n();T.push({k:'tf',i,f:co(()=>r.fs(4))})});
  r.lap(()=>{const i=r.n();r.lap(()=>{const t=r.u8();T.push({k:['pos','cach','pmix'][t],i,f:co(()=>r.fs(t===2?2:1))})})});
  r.lap(()=>{const si=r.n();r.lap(()=>{const sl=r.n();r.lap(()=>{const a=bd[si].get(sl+'|'+r.ref()),d=a.d,n=d.B?d.V.length/3*2:d.V.length;
   T.push({k:'deform',i:sl,a,f:co(()=>{let e=r.n();const o=d.B?new Float32Array(n):d.V.slice();if(e){const s=r.n();e+=s;for(let j=s;j<e;j++)o[j]=d.B?r.f():o[j]+r.f()}return o})})})})});
  const N=slots.length,thu=r.lap(()=>{const t0=r.f();dai=max(dai,t0);const n=r.n(),o=new Array(N).fill(-1),le=[];let g=0;for(let j=0;j<n;j++){const s=r.n();while(g<s)le.push(g++);o[g+(r.n()|0)]=g;g++}while(g<N)le.push(g++);
   let q=le.length;for(let j=N-1;j>=0;j--)if(o[j]<0)o[j]=le[--q];return{t0,v:n?o:null}});
  if(thu.length)T.push({k:'thu',f:thu});
  r.lap(()=>{dai=max(dai,r.f());const e=r.n();r.n();r.f();if(r.bo())r.st();if(ev[e]!==null)r.fs(2)});
  anims[ten]={dai,T}});
 if(r.i!==buf.length)throw Error('đọc lệch '+r.i+'/'+buf.length);
 return{bones,slots,ik,tf,duong,skin,anims}}
const mau4=c=>[(c>>>24)/255,(c>>>16&255)/255,(c>>>8&255)/255,(c&255)/255];

function atlas(t){const o=new Map();let c=null,trang=null;for(const l of t.replace(/\r/g,'').split('\n')){if(!l.trim())continue;const i=l.indexOf(':');if(i<0){c={};if(!trang)trang=c;else o.set(l.trim(),c)}else c[l.slice(0,i).trim()]=l.slice(i+1).trim()}
 const[W,H]=trang.size.split(',').map(Number);
 for(const g of o.values()){const[x,y]=g.xy.split(',').map(Number),[w,h]=g.size.split(',').map(Number),[ow,oh]=g.orig.split(',').map(Number),[ox,oy]=g.offset.split(',').map(Number),q=g.rotate==='true'?90:g.rotate==='false'?0:+g.rotate;
  Object.assign(g,{w,h,ow,oh,ox,oy,uv:q===90?(p,v)=>[(x-(oh-oy-h)+v*oh)/W,(y-(ow-ox-w)+(1-p)*ow)/H]:q===180?(p,v)=>[(x-(ow-ox-w)+(1-p)*ow)/W,(y-oy+(1-v)*oh)/H]:q===270?(p,v)=>[(x-oy+(1-v)*oh)/W,(y-ox+p*ow)/H]:(p,v)=>[(x-ox+p*ow)/W,(y-(oh-oy-h)+v*oh)/H]})}
 return o}

// ---- bộ xương
class Xuong{
 constructor(d,p){this.d=d;this.p=p;this.con=[];if(p)p.con.push(this);this.dat()}
 dat(){const d=this.d;this.rot=d.rot;this.x=d.x;this.y=d.y;this.sx=d.sx;this.sy=d.sy;this.hx=d.hx;this.hy=d.hy}
 chep(){this.ax=this.x;this.ay=this.y;this.ar=this.rot;this.asx=this.sx;this.asy=this.sy;this.ahx=this.hx;this.ahy=this.hy;this.ok=true}
 cap(){this.tinh(this.x,this.y,this.rot,this.sx,this.sy,this.hx,this.hy)}
 tinh(x,y,rot,sx,sy,hx,hy){
  this.ax=x;this.ay=y;this.ar=rot;this.asx=sx;this.asy=sy;this.ahx=hx;this.ahy=hy;this.ok=true;
  const p=this.p,ry=rot+90+hy;
  if(!p){this.a=cd(rot+hx)*sx;this.b=cd(ry)*sy;this.c=sd(rot+hx)*sx;this.e=sd(ry)*sy;this.wx=x;this.wy=y;return}
  let pa=p.a,pb=p.b,pc=p.c,pd=p.e;this.wx=pa*x+pb*y+p.wx;this.wy=pc*x+pd*y+p.wy;
  const tm=this.d.tm;
  if(tm===0){const la=cd(rot+hx)*sx,lb=cd(ry)*sy,lc=sd(rot+hx)*sx,ld=sd(ry)*sy;this.a=pa*la+pb*lc;this.b=pa*lb+pb*ld;this.c=pc*la+pd*lc;this.e=pc*lb+pd*ld}
  else if(tm===1){this.a=cd(rot+hx)*sx;this.b=cd(ry)*sy;this.c=sd(rot+hx)*sx;this.e=sd(ry)*sy}
  else if(tm===2){let s=pa*pa+pc*pc,prx;if(s>1e-4){s=abs(pa*pd-pb*pc)/s;pb=pc*s;pd=pa*s;prx=atan2(pc,pa)*DR}else{pa=pc=0;prx=90-atan2(pd,pb)*DR}
   const rx=rot+hx-prx,r2=rot+hy-prx+90,la=cd(rx)*sx,lb=cd(r2)*sy,lc=sd(rx)*sx,ld=sd(r2)*sy;this.a=pa*la-pb*lc;this.b=pa*lb-pb*ld;this.c=pc*la+pd*lc;this.e=pc*lb+pd*ld}
  else{const co=cd(rot),si=sd(rot);let za=pa*co+pb*si,zc=pc*co+pd*si,s=sqrt(za*za+zc*zc);if(s>1e-5)s=1/s;za*=s;zc*=s;s=sqrt(za*za+zc*zc);if(tm===3&&pa*pd-pb*pc<0)s=-s;
   const r=PI/2+atan2(zc,za),zb=cos(r)*s,zd=sin(r)*s,la=cd(hx)*sx,lb=cd(90+hy)*sy,lc=sd(hx)*sx,ld=sd(90+hy)*sy;this.a=za*la+zb*lc;this.b=za*lb+zb*ld;this.c=zc*la+zd*lc;this.e=zc*lb+zd*ld}}
 nguoc(){if(this.ok)return;this.ok=true;const p=this.p,{a,b,c,e}=this;
  if(!p){this.ax=this.wx;this.ay=this.wy;this.ar=atan2(c,a)*DR;this.asx=sqrt(a*a+c*c);this.asy=sqrt(b*b+e*e);this.ahx=0;this.ahy=atan2(a*b+c*e,a*e-b*c)*DR;return}
  const pid=1/(p.a*p.e-p.b*p.c),dx=this.wx-p.wx,dy=this.wy-p.wy;this.ax=(dx*p.e-dy*p.b)*pid;this.ay=(dy*p.a-dx*p.c)*pid;
  const ia=pid*p.e,id=pid*p.a,ib=pid*p.b,ic=pid*p.c,ra=ia*a-ib*c,rb=ia*b-ib*e,rc=id*c-ic*a,rd=id*e-ic*b;this.ahx=0;this.asx=sqrt(ra*ra+rc*rc);
  if(this.asx>1e-4){const det=ra*rd-rb*rc;this.asy=det/this.asx;this.ahy=atan2(ra*rb+rc*rd,det)*DR;this.ar=atan2(rc,ra)*DR}else{this.asx=0;this.asy=sqrt(rb*rb+rd*rd);this.ahy=0;this.ar=90-atan2(rd,rb)*DR}}
 xoay(r){const co=cos(r),si=sin(r),{a,b,c,e}=this;this.a=co*a-si*c;this.b=co*b-si*e;this.c=si*a+co*c;this.e=si*b+co*e}
}
function ik1(b,X,Y,nen,gian,deu,al){b.nguoc();const p=b.p;let pa=p.a,pb=p.b,pc=p.c,pd=p.e,r=-b.ahx-b.ar,tx,ty;const tm=b.d.tm;
 if(tm===1){tx=X-b.wx;ty=Y-b.wy}else{if(tm===2){const s=abs(pa*pd-pb*pc)/(pa*pa+pc*pc);pb=-pc*s;pd=pa*s;r+=atan2(pc,pa)*DR}
  const x=X-p.wx,y=Y-p.wy,d=pa*pd-pb*pc;if(abs(d)<=1e-4)tx=ty=0;else{tx=(x*pd-y*pb)/d-b.ax;ty=(y*pa-x*pc)/d-b.ay}}
 r+=atan2(ty,tx)*DR;if(b.asx<0)r+=180;r=wrap(r);let sx=b.asx,sy=b.asy;
 if(nen||gian){if(tm>2){tx=X-b.wx;ty=Y-b.wy}const l=b.d.len*sx,dd=sqrt(tx*tx+ty*ty);if((nen&&dd<l||gian&&dd>l)&&l>1e-4){const s=(dd/l-1)*al+1;sx*=s;if(deu)sy*=s}}
 b.tinh(b.ax,b.ay,b.ar+r*al,sx,sy,b.ahx,b.ahy)}
function ik2(P,C,X,Y,gap,gian,mem,al){
 if(!al){C.cap();return}P.nguoc();C.nguoc();
 const px=P.ax,py=P.ay,cx=C.ax;let psx=P.asx,sx=psx,psy=P.asy,csx=C.asx,o1=0,s2=1,o2=0;
 if(psx<0){psx=-psx;o1=180;s2=-1}if(psy<0){psy=-psy;s2=-s2}if(csx<0){csx=-csx;o2=180}
 const u=abs(psx-psy)<=1e-4,cy=u?C.ay:0,cwx=P.a*cx+P.b*cy+P.wx,cwy=P.c*cx+P.e*cy+P.wy,pp=P.p;
 let{a,b,c,e:d}=pp;let id=a*d-b*c;id=abs(id)<=1e-4?0:1/id;let x=cwx-pp.wx,y=cwy-pp.wy;const dx=(x*d-y*b)*id-px,dy=(y*a-x*c)*id-py,l1=sqrt(dx*dx+dy*dy);let l2=C.d.len*csx,a1,a2;
 if(l1<1e-4){ik1(P,X,Y,false,gian,false,al);C.tinh(cx,cy,0,C.asx,C.asy,C.ahx,C.ahy);return}
 x=X-pp.wx;y=Y-pp.wy;let tx=(x*d-y*b)*id-px,ty=(y*a-x*c)*id-py,dd=tx*tx+ty*ty;
 if(mem){mem*=psx*(csx+1)/2;const td=sqrt(dd),s=td-l1-l2*psx+mem;if(s>0){let p=min(1,s/(mem*2))-1;p=(s-mem*(1-p*p))/td;tx-=p*tx;ty-=p*ty;dd=tx*tx+ty*ty}}
 if(u){l2*=psx;let co=(dd-l1*l1-l2*l2)/(2*l1*l2);if(co<-1)co=-1;else if(co>1){co=1;if(gian)sx*=(sqrt(dd)/(l1+l2)-1)*al+1}
  a2=acos(co)*gap;a=l1+l2*co;b=l2*sin(a2);a1=atan2(ty*a-tx*b,tx*a+ty*b)}
 else{a=psx*l2;b=psy*l2;const aa=a*a,bb=b*b,ta=atan2(ty,tx);c=bb*l1*l1+aa*dd-aa*bb;const c1=-2*bb*l1,c2=bb-aa;d=c1*c1-4*c2*c;let xong=false;
  if(d>=0){let q=sqrt(d);if(c1<0)q=-q;q=-(c1+q)/2;const r0=q/c2,r1=c/q,r=abs(r0)<abs(r1)?r0:r1;if(r*r<=dd){y=sqrt(dd-r*r)*gap;a1=ta-atan2(y,r);a2=atan2(y/psy,(r-l1)/psx);xong=true}}
  if(!xong){let ga=PI,gx=l1-a,gd=gx*gx,gy=0,la=0,lx=l1+a,ld=lx*lx,ly=0;c=-a*l1/(aa-bb);if(c>=-1&&c<=1){c=acos(c);x=a*cos(c)+l1;y=b*sin(c);d=x*x+y*y;if(d<gd){ga=c;gd=d;gx=x;gy=y}if(d>ld){la=c;ld=d;lx=x;ly=y}}
   if(dd<=(gd+ld)/2){a1=ta-atan2(gy*gap,gx);a2=ga*gap}else{a1=ta-atan2(ly*gap,lx);a2=la*gap}}}
 const os=atan2(cy,cx)*s2;a1=wrap((a1-os)*DR+o1-P.ar);P.tinh(px,py,P.ar+a1*al,sx,P.asy,0,0);
 a2=wrap(((a2+os)*DR-C.ahx)*s2+o2-C.ar);C.tinh(cx,cy,C.ar+a2*al,C.asx,C.asy,C.ahx,C.ahy)}
function bienhinh(o,B){const T=B[o.d.dich],{mr,mt,ms,mh}=o,d=o.d;
 if(d.local){T.nguoc();for(const i of d.bones){const b=B[i];b.nguoc();let{ar,ax,ay,asx,asy,ahy}=b;
  if(d.rel){ar+=(T.ar+d.or)*mr;ax+=(T.ax+d.ox)*mt;ay+=(T.ay+d.oy)*mt;asx*=(T.asx-1+d.osx)*ms+1;asy*=(T.asy-1+d.osy)*ms+1;ahy+=(T.ahy+d.ohy)*mh}
  else{ar+=((T.ar-ar+d.or+540)%360+360)%360*mr-180*mr;ax+=(T.ax-ax+d.ox)*mt;ay+=(T.ay-ay+d.oy)*mt;if(ms){if(asx)asx=(asx+(T.asx-asx+d.osx)*ms)/asx;if(asy)asy=(asy+(T.asy-asy+d.osy)*ms)/asy}ahy+=wrap((T.ahy-ahy+d.ohy)%360)*mh}
  b.tinh(ax,ay,ar,asx,asy,b.ahx,ahy)}return}
 const{a:ta,b:tb,c:tc,e:td}=T,k=ta*td-tb*tc>0?RD:-RD,or=d.or*k,oh=d.ohy*k,gx=ta*d.ox+tb*d.oy+T.wx,gy=tc*d.ox+td*d.oy+T.wy;
 for(const i of d.bones){const b=B[i];
  if(mr){let r=atan2(tc,ta)+or;if(!d.rel)r-=atan2(b.c,b.a);b.xoay(wrapr(r)*mr)}
  if(mt){b.wx+=(d.rel?gx:gx-b.wx)*mt;b.wy+=(d.rel?gy:gy-b.wy)*mt}
  if(ms>0){const s1=sqrt(ta*ta+tc*tc),s2=sqrt(tb*tb+td*td);let s;if(d.rel)s=(s1-1+d.osx)*ms+1;else{s=sqrt(b.a*b.a+b.c*b.c);if(s)s=(s+(s1-s+d.osx)*ms)/s}b.a*=s;b.c*=s;if(d.rel)s=(s2-1+d.osy)*ms+1;else{s=sqrt(b.b*b.b+b.e*b.e);if(s)s=(s+(s2-s+d.osy)*ms)/s}b.b*=s;b.e*=s}
  if(mh>0){const by=atan2(b.e,b.b),s=sqrt(b.b*b.b+b.e*b.e);let r=atan2(td,tb)-atan2(tc,ta);if(d.rel)r=by+(wrapr(r)-PI/2+oh)*mh;else r=by+(wrapr(r-(by-atan2(b.c,b.a)))+oh)*mh;b.b=cos(r)*s;b.e=sin(r)*s}
  b.ok=false}}
const EP=1e-5;
function theoduong(o,sk){const s=sk.slots[o.d.dich],A=s.a;if(!A||A.t!==4)return;const{mr,mt}=o,d=o.d;if(!(mt>0||mr>0))return;
 const pct=d.sm===2,tang=d.rm===0,tile_=d.rm===2,n=d.bones.length,ns=tang?n:n+1,sp=new Float64Array(ns),L=[];
 if(tile_||!pct)for(let i=0;i<ns-1;i++){const b=sk.B[d.bones[i]],l=b.d.len;if(l<EP){L[i]=0;sp[i+1]=0}else{const q=l*sqrt(b.a*b.a+b.c*b.c);L[i]=q;sp[i+1]=pct?o.cach:(d.sm===0?l+o.cach:o.cach)*q/l}}
 else for(let i=1;i<ns;i++)sp[i]=o.cach;
 if(tile_){const b=sk.B[d.bones[n-1]];L[n-1]=b.d.len<EP?0:b.d.len*sqrt(b.a*b.a+b.c*b.c)}
 const out=vitri(o,sk,s,A,ns,sp,tang,d.pm===1,pct);let bx=out[0],by=out[1],or=d.or,tip=false;
 if(!or)tip=d.rm===1;else{const p=sk.B[s.d.bone];or*=p.a*p.e-p.b*p.c>0?RD:-RD}
 for(let i=0,p=3;i<n;i++,p+=3){const b=sk.B[d.bones[i]];b.wx+=(bx-b.wx)*mt;b.wy+=(by-b.wy)*mt;const x=out[p],y=out[p+1],dx=x-bx,dy=y-by;
  if(tile_&&L[i]>=EP){const q=(sqrt(dx*dx+dy*dy)/L[i]-1)*mr+1;b.a*=q;b.c*=q}
  bx=x;by=y;if(mr>0){let r=tang?out[p-1]:sp[i+1]<EP?out[p+2]:atan2(dy,dx);r-=atan2(b.c,b.a);if(tip){const co=cos(r),si=sin(r),l=b.d.len;bx+=(l*(co*b.a-si*b.c)-dx)*mr;by+=(l*(si*b.a+co*b.c)-dy)*mr}else r+=or;b.xoay(wrapr(r)*mr)}b.ok=false}}
function vitri(o,sk,s,A,ns,sp,tang,pp,ps){
 const W=dinhtg(sk,s,A),out=new Float64Array(ns*3+3),kin=A.kin;let pos=o.pos,vl=A.d.n*2,cc=vl/6|0,w,C,PL;
 if(kin){w=new Float64Array(vl+2);w.set(W.subarray(2));w[vl-2]=W[0];w[vl-1]=W[1];w[vl]=w[0];w[vl+1]=w[1];vl+=2}else{cc--;vl-=4;w=W.subarray(2,2+vl)}
 if(!A.deu){C=A.dai;PL=C[cc-1];if(pp)pos*=PL;if(ps)for(let i=1;i<ns;i++)sp[i]*=PL}
 else{C=[];PL=0;for(let i=0;i<cc;i++){PL+=doan(w,i*6,4,null);C.push(PL)}pos*=pp?PL:PL/A.dai[cc-1];if(ps)for(let i=1;i<ns;i++)sp[i]*=PL}
 let truoc=-1,cu=0,sg=0,S=[],cl=0;
 for(let i=0,q=0;i<ns;i++,q+=3){const sc=sp[i];pos+=sc;let p=pos;
  if(kin){p%=PL;if(p<0)p+=PL;cu=0;sg=0}else if(p<0){const r=atan2(w[3]-w[1],w[2]-w[0]);out[q]=w[0]+p*cos(r);out[q+1]=w[1]+p*sin(r);out[q+2]=r;continue}
  else if(p>PL){const x=w[vl-2],y=w[vl-1],r=atan2(y-w[vl-3],x-w[vl-4]);p-=PL;out[q]=x+p*cos(r);out[q+1]=y+p*sin(r);out[q+2]=r;continue}
  while(cu<cc-1&&p>C[cu])cu++;const t0=cu?C[cu-1]:0;p=(p-t0)/(C[cu]-t0);
  if(A.deu){if(cu!==truoc){truoc=cu;S=[];cl=doan(w,cu*6,10,S);sg=0}p*=cl;while(sg<9&&p>S[sg])sg++;const l0=sg?S[sg-1]:0;p=(sg+(p-l0)/(S[sg]-l0))*.1}
  const j=cu*6,x1=w[j],y1=w[j+1],c1x=w[j+2],c1y=w[j+3],c2x=w[j+4],c2y=w[j+5],x2=w[j+6],y2=w[j+7];
  if(!(p>=EP)){out[q]=x1;out[q+1]=y1;out[q+2]=atan2(c1y-y1,c1x-x1);continue}
  const t=p,u=1-t,uu=u*u,tt=t*t,x=x1*uu*u+c1x*3*uu*t+c2x*3*u*tt+x2*tt*t,y=y1*uu*u+c1y*3*uu*t+c2y*3*u*tt+y2*tt*t;out[q]=x;out[q+1]=y;
  if(tang||i>0&&sc<EP)out[q+2]=p<.001?atan2(c1y-y1,c1x-x1):atan2(y-(y1*uu+c1y*u*t*2+c2y*tt),x-(x1*uu+c1x*u*t*2+c2x*tt))}
 return out}
function doan(w,j,n,S){let x=w[j],y=w[j+1],L=0;const X=x,Y=y;for(let i=1;i<=n;i++){const t=i/n,u=1-t,a=u*u*u,b=3*u*u*t,c=3*u*t*t,d=t*t*t,x2=X*a+w[j+2]*b+w[j+4]*c+w[j+6]*d,y2=Y*a+w[j+3]*b+w[j+5]*c+w[j+7]*d;L+=Math.hypot(x2-x,y2-y);if(S)S.push(L);x=x2;y=y2}return L}
function dinhtg(sk,s,A){const d=A.d,n=d.n,o=new Float64Array(n*2),D=s.deform&&(s.deform.a===A||s.deform.a===A.goc)?s.deform.v:null;
 if(!d.B){const b=sk.B[s.d.bone],V=D||d.V;for(let j=0;j<n*2;j+=2){o[j]=b.a*V[j]+b.b*V[j+1]+b.wx;o[j+1]=b.c*V[j]+b.e*V[j+1]+b.wy}return o}
 const{B,V}=d;for(let j=0,i=0,v=0,f=0;j<n*2;j+=2){let x=0,y=0;for(let c=B[i++];c>0;c--,v+=3,f+=2){const b=sk.B[B[i++]],q=V[v+2],X=V[v]+(D?D[f]:0),Y=V[v+1]+(D?D[f+1]:0);x+=(b.a*X+b.b*Y+b.wx)*q;y+=(b.c*X+b.e*Y+b.wy)*q}o[j]=x;o[j+1]=y}return o}

class Hinh{
 constructor(d){this.d=d;this.B=[];for(const b of d.bones)this.B.push(new Xuong(b,b.p<0?null:this.B[b.p]));this.slots=d.slots.map((s,i)=>({d:s,i}));this.ik=d.ik.map(d=>({d}));this.tf=d.tf.map(d=>({d}));this.duong=d.duong.map(d=>({d}));this.xep()}
 xep(){const Q=this.Q=[],R=this.R=[],xong=new Set(),them=b=>{if(xong.has(b))return;if(b.p)them(b.p);xong.add(b);Q.push(b)},lai=L=>{for(const b of L){if(xong.has(b))lai(b.con);xong.delete(b)}};
  for(const o of[...this.ik,...this.tf,...this.duong].sort((a,b)=>a.d.order-b.d.order)){const L=o.d.bones.map(i=>this.B[i]);
   if(o.d.k==='ik'){them(this.B[o.d.dich]);them(L[0]);const c=L[L.length-1];if(L.length>1&&!Q.includes(c))R.push(c);Q.push(o);lai(L[0].con);xong.add(c)}
   else{if(o.d.k==='tf'){them(this.B[o.d.dich]);if(o.d.local)for(const b of L){if(b.p)them(b.p);if(!Q.includes(b))R.push(b)}else L.forEach(them)}
    else{const sl=o.d.dich;them(this.B[this.slots[sl].d.bone]);for(const a of this.d.skin.values())if(a.sl===sl&&a.t===4&&a.d.B)for(let i=0;i<a.d.B.length;){for(let c=a.d.B[i++];c>0;c--)them(this.B[a.d.B[i++]])}L.forEach(them)}
    Q.push(o);L.forEach(b=>lai(b.con));L.forEach(b=>xong.add(b))}}
  this.B.forEach(them)}
 tuthe(ten,t){
  for(const b of this.B)b.dat();
  for(const s of this.slots){s.ten=s.d.att;s.mau=mau4(s.d.mau);s.toi=s.d.toi===0xffffffff?null:mau4(s.d.toi).slice(1);s.deform=null}
  for(const o of this.ik)Object.assign(o,{mix:o.d.mix,mem:o.d.mem,gap:o.d.gap,nen:o.d.nen,gian:o.d.gian});
  for(const o of this.tf)Object.assign(o,{mr:o.d.mr,mt:o.d.mt,ms:o.d.ms,mh:o.d.mh});
  for(const o of this.duong)Object.assign(o,{pos:o.d.pos,cach:o.d.cach,mr:o.d.mr,mt:o.d.mt});
  this.thu=null;const am=this.d.anims[ten];
  if(am)for(const T of am.T){const F=T.f;if(!F.length||t<F[0].t0)continue;let lo=0,hi=F.length-1;while(lo<hi){const m=lo+hi+1>>1;if(F[m].t0<=t)lo=m;else hi=m-1}
   const f=F[lo],g=F[lo+1];
   if(T.k==='att'){this.slots[T.i].ten=f.v;continue}if(T.k==='thu'){this.thu=f.v;continue}
   const p=g?tile(f.c,(t-f.t0)/(g.t0-f.t0)):0,v=j=>p?f.v[j]+(g.v[j]-f.v[j])*p:f.v[j];
   if(T.k==='rot'){let d=p?g.v[0]-f.v[0]:0;d-=360*Math.round(d/360);this.B[T.i].rot+=f.v[0]+d*p}
   else if(T.k==='tr'){const b=this.B[T.i];b.x+=v(0);b.y+=v(1)}
   else if(T.k==='sc'){const b=this.B[T.i];b.sx*=v(0);b.sy*=v(1)}
   else if(T.k==='sh'){const b=this.B[T.i];b.hx+=v(0);b.hy+=v(1)}
   else if(T.k==='mau')this.slots[T.i].mau=[v(0),v(1),v(2),v(3)];
   else if(T.k==='mau2'){this.slots[T.i].mau=[v(0),v(1),v(2),v(3)];this.slots[T.i].toi=[v(4),v(5),v(6)]}
   else if(T.k==='ik'){const o=this.ik[T.i];o.mix=v(0);o.mem=v(1);o.gap=f.v[2];o.nen=f.v[3];o.gian=f.v[4]}
   else if(T.k==='tf'){const o=this.tf[T.i];o.mr=v(0);o.mt=v(1);o.ms=v(2);o.mh=v(3)}
   else if(T.k==='pos')this.duong[T.i].pos=v(0);else if(T.k==='cach')this.duong[T.i].cach=v(0);
   else if(T.k==='pmix'){const o=this.duong[T.i];o.mr=v(0);o.mt=v(1)}
   else if(T.k==='deform'){const s=this.slots[T.i],a=this.d.skin.get(T.i+'|'+s.ten);if(!a||a!==T.a&&a.goc!==T.a)continue;let o=f.v;if(p){o=new Float32Array(o.length);for(let j=0;j<o.length;j++)o[j]=f.v[j]+(g.v[j]-f.v[j])*p}s.deform={a:T.a,v:o}}}
  for(const s of this.slots)s.a=s.ten===null?null:this.d.skin.get(s.i+'|'+s.ten);
  for(const b of this.R)b.chep();
  for(const o of this.Q){if(o instanceof Xuong)o.cap();else if(o.d.k==='ik'){const T=this.B[o.d.dich],L=o.d.bones;if(L.length===1)ik1(this.B[L[0]],T.wx,T.wy,o.nen,o.gian,o.d.deu,o.mix);else ik2(this.B[L[0]],this.B[L[1]],T.wx,T.wy,o.gap,o.gian,o.mem,o.mix)}
   else if(o.d.k==='tf')bienhinh(o,this.B);else theoduong(o,this)}}
 // danh sách mảnh cần vẽ theo thứ tự; mặt nạ là {na} và {na:null}
 manh(at){const O=[];let het=-1;
  for(let q=0;q<this.slots.length;q++){const s=this.slots[this.thu?this.thu[q]:q],a=s.a;
   if(a&&a.t===6&&het<0){het=a.het;O.push({na:dinhtg(this,s,a)})}
   else if(a&&(a.t===0||a.d&&a.uv)){const g=at.get(a.path);if(g){const m=mau4(a.mau).map((c,i)=>c*s.mau[i]);if(m[3]>.002){let P,I;
     if(!a.UV||a.g!==g){const U=[];if(a.t===0){const x0=g.ox/g.ow,x1=(g.ox+g.w)/g.ow,y0=(g.oh-g.oy-g.h)/g.oh,y1=(g.oh-g.oy)/g.oh;for(const[p,v]of[[x0,y1],[x0,y0],[x1,y0],[x1,y1]])U.push(...g.uv(p,v))}else for(let j=0;j<a.uv.length;j+=2)U.push(...g.uv(a.uv[j],a.uv[j+1]));a.UV=U;a.g=g}
     if(a.t===0){const k1=a.w/g.ow*a.sx,k2=a.h/g.oh*a.sy,l=-a.w/2*a.sx+g.ox*k1,t=-a.h/2*a.sy+g.oy*k2,r=l+g.w*k1,u=t+g.h*k2,co=cd(a.rot),si=sd(a.rot),b=this.B[s.d.bone];P=[];for(const[x,y]of[[l,t],[l,u],[r,u],[r,t]]){const X=x*co-y*si+a.x,Y=x*si+y*co+a.y;P.push(b.a*X+b.b*Y+b.wx,b.c*X+b.e*Y+b.wy)}I=[0,1,2,2,3,0]}
     else{P=dinhtg(this,s,a);I=a.tri}
     O.push({P,U:a.UV,I,m,toi:s.toi,blend:s.d.blend})}}}
   if(het>=0&&s.i===het){het=-1;O.push({na:null})}}
  if(het>=0)O.push({na:null});return O}
}

// ---- vẽ
const VS='attribute vec2 p,u;attribute vec4 m;attribute vec3 k;uniform vec4 V;varying vec2 U;varying vec4 M;varying vec3 K;void main(){U=u;M=m;K=k;gl_Position=vec4(p*V.xy+V.zw,0.,1.);}';
const FS='precision mediump float;varying vec2 U;varying vec4 M;varying vec3 K;uniform sampler2D T;void main(){vec4 t=texture2D(T,U);gl_FragColor=vec4(((t.a-t.rgb)*K+t.rgb*M.rgb)*M.a,t.a*M.a);}';
function may(cv,img){
 const tc={alpha:true,premultipliedAlpha:true,antialias:true,stencil:true,preserveDrawingBuffer:true},g2=cv.getContext('webgl2',tc),gl=g2||cv.getContext('webgl',tc);if(!gl)throw Error('Trình duyệt không có WebGL');
 const P=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,VS],[gl.FRAGMENT_SHADER,FS]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);gl.attachShader(P,h)}
 gl.linkProgram(P);gl.useProgram(P);const vb=gl.createBuffer(),ib=gl.createBuffer(),uV=gl.getUniformLocation(P,'V');gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);
 let o=0;for(const[n,c]of[['p',2],['u',2],['m',4],['k',3]]){const l=gl.getAttribLocation(P,n);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,c,gl.FLOAT,false,44,o);o+=c*4}
 gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
 for(const[a,b]of[[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR]])gl.texParameteri(gl.TEXTURE_2D,a,b);
 if(g2){gl.texParameteri(gl.TEXTURE_2D,g2.TEXTURE_MAX_LEVEL,3);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)}
 gl.enable(gl.BLEND);
 const hoa=b=>b===1?gl.blendFuncSeparate(gl.ONE,gl.ONE,gl.ZERO,gl.ONE):b===2?gl.blendFunc(gl.DST_COLOR,gl.ONE_MINUS_SRC_ALPHA):b===3?gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_COLOR):gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
 // k = [x giữa, y giữa, nửa rộng, nửa cao] theo toạ độ mô hình
 return{gl,ve(O,k,w=cv.width,h=cv.height){
  gl.viewport(0,0,w,h);gl.disable(gl.STENCIL_TEST);gl.clearColor(0,0,0,0);gl.stencilMask(255);gl.clear(gl.COLOR_BUFFER_BIT|gl.STENCIL_BUFFER_BIT);gl.uniform4f(uV,1/k[2],1/k[3],-k[0]/k[2],-k[1]/k[3]);
  let V=[],I=[],n=0,bl=-1;
  const xa=()=>{if(I.length){hoa(bl);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(V),gl.STREAM_DRAW);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(I),gl.STREAM_DRAW);gl.drawElements(gl.TRIANGLES,I.length,gl.UNSIGNED_SHORT,0)}V=[];I=[];n=0};
  for(const m of O){
   if(m.na!==undefined){xa();if(!m.na){gl.disable(gl.STENCIL_TEST);continue}
    gl.enable(gl.STENCIL_TEST);gl.clear(gl.STENCIL_BUFFER_BIT);gl.colorMask(false,false,false,false);gl.stencilFunc(gl.ALWAYS,0,1);gl.stencilOp(gl.INVERT,gl.INVERT,gl.INVERT);bl=0;
    for(let j=0;j<m.na.length;j+=2){V.push(m.na[j],m.na[j+1],0,0,1,1,1,1,0,0,0);if(j>2)I.push(0,j/2-1,j/2)}xa();
    gl.colorMask(true,true,true,true);gl.stencilFunc(gl.NOTEQUAL,0,1);gl.stencilOp(gl.KEEP,gl.KEEP,gl.KEEP);bl=-1;continue}
   const c=m.P.length/2;if(m.blend!==bl||n+c>65000){xa();bl=m.blend}
   const[r,g,b,a]=m.m,[x,y,z]=m.toi||[0,0,0];for(let j=0;j<c*2;j+=2)V.push(m.P[j],m.P[j+1],m.U[j],m.U[j+1],r,g,b,a,x,y,z);for(const i of m.I)I.push(n+i);n+=c}
  xa()},
  bo(){const e=gl.getExtension('WEBGL_lose_context');if(e)e.loseContext()}}}

// khung nhìn: vùng thật sự có hình tại từng thời điểm của hoạt ảnh, bỏ mẩu lẻ ở rìa
function vung1(M,O){let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const m of O)if(m.P)for(const i of m.I){const x=m.P[i*2],y=m.P[i*2+1];x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y)}
 if(x1<=x0)return null;const N=128,cx=(x0+x1)/2,cy=(y0+y1)/2,r=max(x1-x0,y1-y0)/2,R=new Float64Array(N),C=new Float64Array(N),px=new Uint8Array(N*N*4);let S=0;
 M.ve(O,[cx,cy,r,r],N,N);M.gl.readPixels(0,0,N,N,M.gl.RGBA,M.gl.UNSIGNED_BYTE,px);for(let y=0;y<N;y++)for(let x=0;x<N;x++){const a=px[(y*N+x)*4+3];if(a>20){R[y]+=a;C[x]+=a;S+=a}}
 if(!S)return null;const mep=A=>{let a=0,b=N-1,q=0;while(q+A[a]<S*.0015)q+=A[a++];q=0;while(q+A[b]<S*.0015)q+=A[b--];return[a,b+1]};
 const[a,b]=mep(C),[c,d]=mep(R),k=2*r/N;return[cx-r+a*k,cy-r+c*k,cx-r+b*k,cy-r+d*k]}
const gop=(a,b)=>!a?b:!b?a:[min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])];
function vung(M,sk,at,ten){const dai=sk.d.anims[ten]?sk.d.anims[ten].dai:0,n=dai?min(24,max(5,Math.ceil(dai*7))):1,L=[];let tat=null;for(let i=0;i<n;i++){sk.tuthe(ten,dai*i/n);const b=vung1(M,sk.manh(at));L.push(b||L[i-1]||null);tat=gop(tat,b)}return{L,tat,dai}}

async function tai(goc){const[b,i]=await Promise.all([fetch(goc+'.bin').then(r=>{if(!r.ok)throw Error('Không tải được');return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()}),new Promise((ok,loi)=>{const m=new Image();m.onload=()=>ok(m);m.onerror=()=>loi(Error('Không tải được'));m.src=goc+'.webp'})]);
 const u=new Uint8Array(b),n=new DataView(b).getUint32(0);return{d:doc(u.subarray(4+n)),at:atlas(new TextDecoder().decode(u.subarray(4,4+n))),img:i}}

// gắn vào một canvas; trả về bộ điều khiển
function chay(cv,{d,at,img},cbHet){const M=may(cv,img),sk=new Hinh(d),V={},ds=Object.keys(d.anims),nghi=ds.includes('idle')?'idle':ds[0];let ten=nghi,t=0,cu=0,id=0,song=true,thay=true,k=null;
 const kh=n=>V[n]===undefined?V[n]=vung(M,sk,at,n):V[n];
 // cả hoạt ảnh gọn quanh chỗ đứng thì giữ yên khung; nhân vật lao đi xa thì khung bám theo
 const nham=()=>{const a=kh(nghi).tat||kh(ten).tat;if(!a)return[-1,-1,1,1];const v=kh(ten),w=a[2]-a[0],h=a[3]-a[1],g=gop(a,v.tat);if((g[2]-g[0])<=w*1.6&&(g[3]-g[1])<=h*1.6)return g;
  const n=v.L.length,p=v.dai?min(n-1,t/v.dai*n):0,i=p|0,b=v.L[i]||a,c=v.L[min(n-1,i+1)]||b,z=b.map((x,j)=>x+(c[j]-x)*(p-i)),W=min(w*2.2,max(w,z[2]-z[0]))/2,H=min(h*2.2,max(h,z[3]-z[1]))/2,x=(z[0]+z[2])/2,y=(z[1]+z[3])/2;return[x-W,y-H,x+W,y+H]};
 function ve(dt=0){const q=min(devicePixelRatio||1,2),w=Math.round(cv.clientWidth*q)||1,h=Math.round(cv.clientHeight*q)||1;if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h}
  const v=nham(),s=max((v[2]-v[0])/w,(v[3]-v[1])/h)*1.04/2,m=[(v[0]+v[2])/2,(v[1]+v[3])/2,s*w,s*h];if(!k)k=m;else for(let i=0;i<4;i++)k[i]+=(m[i]-k[i])*(i>1&&abs(k[2]/k[3]-m[2]/m[3])>.01?1:1-Math.exp(-dt*7));
  sk.tuthe(ten,t);M.ve(sk.manh(at),k)}
 function nhip(l){if(!song)return;id=requestAnimationFrame(nhip);const dt=min(.1,(l-cu)/1000||0);cu=l;if(!thay)return;if(!cv.isConnected){dung();return}t+=dt;const D=d.anims[ten]?d.anims[ten].dai:0;if(t>=D){if(ten!==nghi){ten=nghi;t=0;if(cbHet)cbHet(ten)}else t=D?t%D:0}ve(dt)}
 const io=new IntersectionObserver(e=>{thay=e[e.length-1].isIntersecting});io.observe(cv);
 function dung(){if(!song)return;song=false;cancelAnimationFrame(id);io.disconnect();M.bo()}
 id=requestAnimationFrame(nhip);
 return{ds,nghi,dung,choi(n){ten=n;t=0},ghim(n,s){thay=false;ten=n;t=s;k=null;ve()}}}
window.Spine={tai,chay,doc,atlas,Hinh};
})();
