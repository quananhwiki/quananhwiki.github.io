// Spine 3.8 binary renderer — Quần Anh Wiki
(function(){
class R{
constructor(b){this.b=new DataView(b);this.a=new Uint8Array(b);this.i=0;this.S=[]}
u8(){return this.a[this.i++]}
bo(){return this.u8()!==0}
f(){const v=this.b.getFloat32(this.i);this.i+=4;return v}
fs(n){const r=[];for(let j=0;j<n;j++)r.push(this.f());return r}
i32(){const v=this.b.getUint32(this.i);this.i+=4;return v}
v(){let r=0,s=0;while(true){const c=this.u8();r|=(c&127)<<s;s+=7;if(c<128)return r}}
st(){const n=this.v();if(!n)return null;const t=this.a.slice(this.i,this.i+n-1);this.i+=n-1;return new TextDecoder().decode(t)}
ref(){const k=this.v();return k?this.S[k-1]:null}
sh(){const n=this.v(),r=[];for(let j=0;j<n;j++){r.push(this.b.getUint16(this.i));this.i+=2}return r}
vt(n){if(!this.bo())return this.fs(n*2);const r=[];for(let j=0;j<n;j++){const c=this.v(),s=[];for(let k=0;k<c;k++){const b=this.v();s.push([b,...this.fs(3)])}r.push(s)}return r}
cv(){const t=this.u8();if(t===2)this.fs(4)}
}
function load(buf){
const r=new R(buf);r.st();const ver=r.st();r.fs(4);const ne=r.bo();
if(ne){r.f();r.st();r.st()}
for(let j=r.v();j>0;j--)r.S.push(r.st());
const bones=[];for(let j=0,n=r.v();j<n;j++){const nm=r.st(),p=j?r.v():null,f=r.fs(8),tm=r.v();r.bo();if(ne)r.i32();bones.push({nm,p,f,tm})}
const slots=[];for(let j=0,n=r.v();j<n;j++)slots.push({name:r.st(),bone:r.v(),color:r.i32(),dark:r.i32(),att:r.ref(),blend:r.v()});
for(let j=r.v();j>0;j--){r.st();r.v();r.bo();for(let k=r.v();k>0;k--)r.v();r.v();r.fs(2);r.u8();r.bo();r.bo();r.bo()}
for(let j=r.v();j>0;j--){r.st();r.v();r.bo();for(let k=r.v();k>0;k--)r.v();r.v();r.bo();r.bo();r.fs(10)}
for(let j=r.v();j>0;j--){r.st();r.v();r.bo();for(let k=r.v();k>0;k--)r.v();r.v();r.v();r.v();r.v();r.fs(5)}
const skin=new Map();
function rs(){for(let si=r.v();si>0;si--){const sl=r.v();for(let ai=r.v();ai>0;ai--){const key=r.ref(),name=r.ref()||key,t=r.u8(),a={type:t,name};
if(t===0){a.path=r.ref()||name;a.f=r.fs(7);a.color=r.i32()}
else if(t===1){r.vt(r.v());if(ne)r.i32()}
else if(t===2){a.path=r.ref()||name;a.color=r.i32();const n=r.v();a.uv=r.fs(2*n);a.tri=r.sh();a.v=r.vt(n);r.v();if(ne){r.sh();r.fs(2)}}
else if(t===3){a.path=r.ref()||name;a.color=r.i32();r.ref();a.parent=r.ref();r.bo();if(ne)r.fs(2)}
else if(t===4){r.bo();r.bo();const n=r.v();r.vt(n);r.fs(n/3|0);if(ne)r.i32()}
else if(t===5){r.fs(3);if(ne)r.i32()}
else if(t===6){r.v();r.vt(r.v());if(ne)r.i32()}
if(!skin.has(sl+'|'+key))skin.set(sl+'|'+key,a)}}}
rs();for(let si=r.v();si>0;si--){r.ref();for(let k=0;k<4;k++)for(let j=r.v();j>0;j--)r.v();rs()}
for(let j=r.v();j>0;j--){r.st();r.v();r.f();r.st();if(ne){r.st();r.st()}}
const anims={};
for(let ai=0,na=r.v();ai<na;ai++){
const an=r.st(),am={slots:[],bones:[],deform:[]};
for(let si=0,ns=r.v();si<ns;si++){const sl=r.v();for(let ti=0,nt=r.v();ti<nt;ti++){const tp=r.u8(),nf=r.v(),fr=[];
if(tp===0){for(let fi=0;fi<nf;fi++)fr.push({t:r.f(),att:r.ref()});am.slots.push({sl,typ:'att',frames:fr})}
else if(tp===1){for(let fi=0;fi<nf;fi++){fr.push({t:r.f(),c:r.i32()});if(fi<nf-1)r.cv()}am.slots.push({sl,typ:'color',frames:fr})}
else if(tp===2){for(let fi=0;fi<nf;fi++){fr.push({t:r.f(),c:r.i32(),d:r.i32()});if(fi<nf-1)r.cv()}am.slots.push({sl,typ:'twocolor',frames:fr})}}}
for(let bi=0,nb=r.v();bi<nb;bi++){const bone=r.v();for(let ti=0,nt=r.v();ti<nt;ti++){const tp=r.u8(),nf=r.v(),fr=[];
if(tp===0){for(let fi=0;fi<nf;fi++){fr.push({t:r.f(),v:r.f()});if(fi<nf-1)r.cv()}am.bones.push({bone,typ:'rot',frames:fr})}
else if(tp>=1&&tp<=3){const tn=['','tr','sc','sh'][tp];for(let fi=0;fi<nf;fi++){fr.push({t:r.f(),x:r.f(),y:r.f()});if(fi<nf-1)r.cv()}am.bones.push({bone,typ:tn,frames:fr})}}}
for(let ii=0,ni=r.v();ii<ni;ii++){r.v();const nf=r.v();for(let fi=0;fi<nf;fi++){r.f();r.f();r.f();r.u8();r.bo();r.bo();if(fi<nf-1)r.cv()}}
for(let ii=0,ni=r.v();ii<ni;ii++){r.v();const nf=r.v();for(let fi=0;fi<nf;fi++){r.f();r.fs(4);if(fi<nf-1)r.cv()}}
r.v();
for(let di=0,nd=r.v();di<nd;di++){r.v();for(let si=0,ns=r.v();si<ns;si++){r.v();for(let ai2=0,na2=r.v();ai2<na2;ai2++){r.ref();const nf=r.v();for(let fi=0;fi<nf;fi++){r.f();const end=r.v();if(end>0){r.v();r.fs(end)}if(fi<nf-1)r.cv()}}}}
for(let di=0,nd=r.v();di<nd;di++){r.f();for(let ci=0,nc=r.v();ci<nc;ci++){r.v();r.v()}}
for(let ei=0,ne2=r.v();ei<ne2;ei++){r.f();r.v();r.v();r.f();if(r.bo())r.st();r.f();r.f()}
anims[an]=am}
return{ver,bones,slots,skin,anims}
}
function atlas(text){const o={},ls=text.replace(/\r/g,'').split('\n');let c=null;
for(const l of ls){if(!l.trim())continue;if(!l.includes(':')){c=l.trim();o[c]={}}else if(c){const[k,...v]=l.split(':');o[c][k.trim()]=v.join(':').trim()}}return o}
const rd=d=>d*Math.PI/180,CO=Math.cos,SI=Math.sin;
function world(bones){const W=[];
for(const{p,f,tm}of bones){const[rot,x,y,sx,sy,hx,hy]=f,ry=rot+90+hy;
let a=CO(rd(rot+hx))*sx,b=CO(rd(ry))*sy,c=SI(rd(rot+hx))*sx,d=SI(rd(ry))*sy;
if(p===null){W.push([a,b,c,d,x,y]);continue}
const[pa,pb,pc,pd,px,py]=W[p],wx=pa*x+pb*y+px,wy=pc*x+pd*y+py;
if(tm===0)W.push([pa*a+pb*c,pa*b+pb*d,pc*a+pd*c,pc*b+pd*d,wx,wy]);
else if(tm===1)W.push([a,b,c,d,wx,wy]);
else if(tm===2){let q=pa*pa+pc*pc,pb2,pd2,prx;if(q>1e-4){const k=Math.abs(pa*pd-pb*pc)/q;pb2=pc*k;pd2=pa*k;prx=Math.atan2(pc,pa)*180/Math.PI}else{pb2=pb;pd2=pd;prx=90-Math.atan2(pd,pb)*180/Math.PI}
const rx=rot+hx-prx,r2=rot+hy-prx+90,la=CO(rd(rx))*sx,lb=CO(rd(r2))*sy,lc=SI(rd(rx))*sx,ld=SI(rd(r2))*sy;W.push([pa*la-pb2*lc,pa*lb-pb2*ld,pc*la+pd2*lc,pc*lb+pd2*ld,wx,wy])}
else{const co=CO(rd(rot)),si=SI(rd(rot));let za=pa*co+pb*si,zc=pc*co+pd*si,q=Math.hypot(za,zc);q=q>1e-5?1/q:q;za*=q;zc*=q;q=Math.hypot(za,zc);const r_=Math.PI/2+Math.atan2(zc,za),zb=CO(r_)*q,zd=SI(r_)*q,la=CO(rd(hx))*sx,lb=CO(rd(90+hy))*sy,lc=SI(rd(hx))*sx,ld=SI(rd(90+hy))*sy;W.push([za*la+zb*lc,za*lb+zb*ld,zc*la+zd*lc,zc*lb+zd*ld,wx,wy])}}return W}
function anim(sk,name,time){const am=sk.anims[name];if(!am)return{bones:sk.bones,slots:sk.slots};
const bones=sk.bones.map(b=>({...b,f:[...b.f]})),slots=sk.slots.map(s=>({...s}));
function lr(a,b,t){return a+(b-a)*t}function ff(fr,t){for(let i=fr.length-1;i>=0;i--)if(t>=fr[i].t)return i;return 0}
for(const tl of am.bones){const b=bones[tl.bone],fi=ff(tl.frames,time),f=tl.frames[fi],n=tl.frames[fi+1],a=n?Math.max(0,Math.min(1,(time-f.t)/(n.t-f.t))):0;
if(tl.typ==='rot')b.f[0]+=n?lr(f.v,n.v,a):f.v;
else if(tl.typ==='tr'){b.f[1]+=n?lr(f.x,n.x,a):f.x;b.f[2]+=n?lr(f.y,n.y,a):f.y}
else if(tl.typ==='sc'){b.f[3]*=(n?lr(f.x,n.x,a):f.x)+1;b.f[4]*=(n?lr(f.y,n.y,a):f.y)+1}
else if(tl.typ==='sh'){b.f[5]+=n?lr(f.x,n.x,a):f.x;b.f[6]+=n?lr(f.y,n.y,a):f.y}}
for(const tl of am.slots){if(tl.typ==='att'){slots[tl.sl].att=tl.frames[ff(tl.frames,time)].att}
else if(tl.typ==='color'){const fi=ff(tl.frames,time),f=tl.frames[fi],n=tl.frames[fi+1];
if(n){const a=Math.max(0,Math.min(1,(time-f.t)/(n.t-f.t)));slots[tl.sl].color=([24,16,8,0].reduce((r,q)=>r|((lr((f.c>>>q)&255,(n.c>>>q)&255,a)&255)<<q),0))>>>0}else slots[tl.sl].color=f.c}}
return{bones,slots}}
function mesh(bones,slots,skin,at,tW,tH,iW,iH){
const W=world(bones),sxT=iW/tW,syT=iH/tH,ms=[];
for(let i=0;i<slots.length;i++){const s=slots[i];if(!s.att)continue;const a=skin.get(i+'|'+s.att);
if(!a||(a.type!==0&&a.type!==2&&a.type!==3))continue;const g=at[a.path];if(!g)continue;
const[rx,ry]=g.xy.split(',').map(Number),[w,h]=g.size.split(',').map(Number),[ow,oh]=g.orig.split(',').map(Number),[ox,oy]=g.offset.split(',').map(Number);
const rt=g.rotate==='true'?90:g.rotate==='false'?0:parseInt(g.rotate);
let P,uv,tri;
if(a.type===0){const[rot,x,y,sx,sy,aw,ah]=a.f,k1=aw/ow*sx,k2=ah/oh*sy,l=-aw/2*sx+ox*k1,b_=-ah/2*sy+oy*k2,rr=l+w*k1,tt=b_+h*k2,co=CO(rot*Math.PI/180),si=SI(rot*Math.PI/180),B=W[s.bone];
P=[[l,b_],[l,tt],[rr,tt],[rr,b_]].map(([px,py])=>{const X=px*co-py*si+x,Y=px*si+py*co+y;return[B[0]*X+B[1]*Y+B[4],B[2]*X+B[3]*Y+B[5]]});
const u0=ox/ow,u1=(ox+w)/ow,v0=(oh-oy-h)/oh,v1=(oh-oy)/oh;uv=[[u0,v1],[u0,v0],[u1,v0],[u1,v1]];tri=[0,1,2,2,3,0]}
else{let m=a;for(let j=0;j<9;j++){if(m.type!==3)break;m=skin.get(i+'|'+m.parent);if(!m)for(const[k,v]of skin)if(k.endsWith('|'+a.parent)){m=v;break}}
if(!m||!m.uv)continue;uv=[];for(let j=0;j<m.uv.length;j+=2)uv.push([m.uv[j],m.uv[j+1]]);tri=[...m.tri];const V=m.v;
if(Array.isArray(V)&&typeof V[0]==='number'){const B=W[s.bone];P=[];for(let j=0;j<V.length;j+=2)P.push([B[0]*V[j]+B[1]*V[j+1]+B[4],B[2]*V[j]+B[3]*V[j+1]+B[5]])}
else P=V.map(z=>{let px=0,py=0;for(const[bi,bx,by,bw]of z){const B=W[bi];px+=(B[0]*bx+B[1]*by+B[4])*bw;py+=(B[2]*bx+B[3]*by+B[5])*bw}return[px,py]})}
const U=uv.map(([p,q])=>{if(rt===90)return[(rx-(oh-oy-h)+q*oh)*sxT,(ry-(ow-ox-w)+(1-p)*ow)*syT];if(rt===180)return[(rx-(ow-ox-w)+(1-p)*ow)*sxT,(ry-oy+(1-q)*oh)*syT];if(rt===270)return[(rx-oy+(1-q)*oh)*sxT,(ry-ox+p*ow)*syT];return[(rx-ox+p*ow)*sxT,(ry-(oh-oy-h)+q*oh)*syT]});
const c1=s.color,c2=a.color,col=[24,16,8,0].map(q=>((c1>>>q)&255)/255*((c2>>>q)&255)/255);
if(col[3]>0.01)ms.push({P,U,tri,col,blend:s.blend})}return ms}
function draw(ctx,ms,tex,cw,ch,vs){
let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const m of ms)if(m.blend===0)for(const[x,y]of m.P){x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y)}
if(!vs.s){vs.s=Math.min(cw/(x1-x0),ch/(y1-y0))*.95;vs.ox=(cw-(x1-x0)*vs.s)/2-x0*vs.s;vs.oy=(ch-(y1-y0)*vs.s)/2+y1*vs.s}
const{s,ox,oy}=vs;ctx.clearRect(0,0,cw,ch);
for(const m of ms)for(let t=0;t<m.tri.length;t+=3){
const i0=m.tri[t],i1=m.tri[t+1],i2=m.tri[t+2],p0=m.P[i0],p1=m.P[i1],p2=m.P[i2],u0=m.U[i0],u1=m.U[i1],u2=m.U[i2];
const sx0=p0[0]*s+ox,sy0=-p0[1]*s+oy,sx1=p1[0]*s+ox,sy1=-p1[1]*s+oy,sx2=p2[0]*s+ox,sy2=-p2[1]*s+oy;
ctx.save();ctx.beginPath();ctx.moveTo(sx0,sy0);ctx.lineTo(sx1,sy1);ctx.lineTo(sx2,sy2);ctx.closePath();ctx.clip();
const dx1=u1[0]-u0[0],dy1=u1[1]-u0[1],dx2=u2[0]-u0[0],dy2=u2[1]-u0[1],det=dx1*dy2-dx2*dy1;
if(Math.abs(det)<1e-6){ctx.restore();continue}
const dsx1=sx1-sx0,dsy1=sy1-sy0,dsx2=sx2-sx0,dsy2=sy2-sy0;
ctx.setTransform((dy2*dsx1-dy1*dsx2)/det,(dy2*dsy1-dy1*dsy2)/det,(dx1*dsx2-dx2*dsx1)/det,(dx1*dsy2-dx2*dsy1)/det,sx0-((dy2*dsx1-dy1*dsx2)/det)*u0[0]-((dx1*dsx2-dx2*dsx1)/det)*u0[1],sy0-((dy2*dsy1-dy1*dsy2)/det)*u0[0]-((dx1*dsy2-dx2*dsy1)/det)*u0[1]);
ctx.globalAlpha=m.col[3];ctx.drawImage(tex,0,0);ctx.restore()}}
function dur(am){let mx=0;for(const tl of am.bones)for(const f of tl.frames)mx=Math.max(mx,f.t);for(const tl of am.slots)for(const f of tl.frames)mx=Math.max(mx,f.t);return mx||1}
window.SpineViewer={load,atlas,anim,mesh,draw,dur}
})();
