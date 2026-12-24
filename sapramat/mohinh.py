# -*- coding: utf-8 -*-
"""Đọc tư thế dựng sẵn của bộ xương Spine 3.8 (.bin) rồi vẽ ra PNG. Chỉ đọc dữ liệu, không chạy mã của game."""
import sys,struct,math
import numpy as np
from PIL import Image
class R:
    def __init__(s,b): s.b,s.i=b,0
    def u8(s): s.i+=1; return s.b[s.i-1]
    def bo(s): return s.u8()!=0
    def f(s): v=struct.unpack_from('>f',s.b,s.i)[0]; s.i+=4; return v
    def fs(s,n): v=struct.unpack_from('>%df'%n,s.b,s.i); s.i+=4*n; return v
    def i32(s): v=struct.unpack_from('>I',s.b,s.i)[0]; s.i+=4; return v
    def v(s):
        r=sh=0
        while True:
            c=s.u8(); r|=(c&127)<<sh; sh+=7
            if c<128: return r
    def st(s):
        n=s.v()
        if n==0: return None
        t=s.b[s.i:s.i+n-1].decode('utf-8'); s.i+=n-1; return t
    def ref(s): k=s.v(); return None if k==0 else s.S[k-1]
    def shorts(s): n=s.v(); v=struct.unpack_from('>%dH'%n,s.b,s.i); s.i+=2*n; return v
    def verts(s,n):
        if not s.bo(): return s.fs(n*2)
        return [[(s.v(),)+s.fs(3) for _ in range(s.v())] for _ in range(n)]
def load(b):
    r=R(b); r.st(); ver=r.st(); r.fs(4); ne=r.bo()
    if ne: r.f(); r.st(); r.st()
    r.S=[r.st() for _ in range(r.v())]
    bones=[]
    for i in range(r.v()):
        nm=r.st(); p=None if i==0 else r.v(); f=r.fs(8); tm=r.v(); r.bo()
        if ne: r.i32()
        bones.append((nm,p,f,tm))
    slots=[]
    for i in range(r.v()): slots.append(dict(name=r.st(),bone=r.v(),color=r.i32(),dark=r.i32(),att=r.ref(),blend=r.v()))
    for i in range(r.v()): r.st(); r.v(); r.bo(); [r.v() for _ in range(r.v())]; r.v(); r.fs(2); r.u8(); r.bo(); r.bo(); r.bo()
    for i in range(r.v()): r.st(); r.v(); r.bo(); [r.v() for _ in range(r.v())]; r.v(); r.bo(); r.bo(); r.fs(10)
    for i in range(r.v()): r.st(); r.v(); r.bo(); [r.v() for _ in range(r.v())]; r.v(); r.v(); r.v(); r.v(); r.fs(5)
    skin={}
    def sk():
        for _ in range(r.v()):
            sl=r.v()
            for _ in range(r.v()):
                key=r.ref(); name=r.ref() or key; t=r.u8(); a=dict(type=t,name=name)
                if t==0: a.update(path=r.ref() or name,f=r.fs(7),color=r.i32())
                elif t==1: r.verts(r.v()); ne and r.i32()
                elif t==2:
                    a.update(path=r.ref() or name,color=r.i32()); n=r.v(); a['uv']=r.fs(2*n); a['tri']=r.shorts(); a['v']=r.verts(n); r.v()
                    if ne: r.shorts(); r.fs(2)
                elif t==3:
                    a.update(path=r.ref() or name,color=r.i32()); r.ref(); a['parent']=r.ref(); r.bo()
                    if ne: r.fs(2)
                elif t==4: r.bo(); r.bo(); n=r.v(); r.verts(n); r.fs(n//3); ne and r.i32()
                elif t==5: r.fs(3); ne and r.i32()
                elif t==6: a['end']=r.v(); a['v']=r.verts(r.v()); ne and r.i32()
                else: raise ValueError('att %d'%t)
                skin.setdefault((sl,key),a)
    sk()
    for _ in range(r.v()):
        r.ref()
        for _k in range(4): [r.v() for _ in range(r.v())]
        sk()
    return ver,bones,slots,skin
def atlas(p):
    out,cur={},None
    for l in open(p,encoding='utf-8').read().replace('\r','').split('\n'):
        if not l.strip(): continue
        if ':' not in l: cur=l.strip(); out[cur]={}
        else:
            k,v=l.split(':',1); out[cur][k.strip()]=v.strip()
    return out
def world(bones):
    W=[]
    for nm,p,(rot,x,y,sx,sy,hx,hy,_l),tm in bones:
        ry=rot+90+hy; c=lambda d:math.cos(math.radians(d)); s=lambda d:math.sin(math.radians(d))
        a,b_,c_,d=c(rot+hx)*sx,c(ry)*sy,s(rot+hx)*sx,s(ry)*sy
        if p is None: W.append((a,b_,c_,d,x,y)); continue
        pa,pb,pc,pd,px,py=W[p]; wx,wy=pa*x+pb*y+px,pc*x+pd*y+py
        if tm==0: W.append((pa*a+pb*c_,pa*b_+pb*d,pc*a+pd*c_,pc*b_+pd*d,wx,wy))
        elif tm==1: W.append((a,b_,c_,d,wx,wy))
        elif tm==2:
            q=pa*pa+pc*pc
            if q>1e-4: k=abs(pa*pd-pb*pc)/q; pb2,pd2=pc*k,pa*k; prx=math.degrees(math.atan2(pc,pa))
            else: pa=pc=0; prx=90-math.degrees(math.atan2(pd,pb)); pb2,pd2=pb,pd
            rx=rot+hx-prx; r2=rot+hy-prx+90; la,lb,lc,ld=c(rx)*sx,c(r2)*sy,s(rx)*sx,s(r2)*sy
            W.append((pa*la-pb2*lc,pa*lb-pb2*ld,pc*la+pd2*lc,pc*lb+pd2*ld,wx,wy))
        else:
            co,si=c(rot),s(rot); za,zc=pa*co+pb*si,pc*co+pd*si; q=math.hypot(za,zc); q=1/q if q>1e-5 else q; za*=q; zc*=q; q=math.hypot(za,zc)
            r_=math.pi/2+math.atan2(zc,za); zb,zd=math.cos(r_)*q,math.sin(r_)*q; la,lb,lc,ld=c(hx)*sx,c(90+hy)*sy,s(hx)*sx,s(90+hy)*sy
            W.append((za*la+zb*lc,za*lb+zb*ld,zc*la+zd*lc,zc*lb+zd*ld,wx,wy))
    return W
def render(tep,out,H=900):
    ms=[]; one(tep,ms); draw(ms,out,H)
def one(tep,ms,skip=()):
    ver,bones,slots,skin=load(open(tep[0],'rb').read()); at=atlas(tep[1]); W=world(bones)
    im=Image.open(tep[2]).convert('RGBA'); T=np.asarray(im).astype(np.float32)/255
    page=next(v for v in at.values() if 'size' in v); tw,th=[int(x) for x in page['size'].split(',')]
    sxT,syT=im.size[0]/tw,im.size[1]/th
    for i,s in enumerate(slots):
        a=skin.get((i,s['att'])) if s['att'] else None
        if not a or a['type'] not in(0,2,3) or any(k in s['name'] for k in skip): continue
        g=at.get(a['path']); 
        if not g: continue
        rx,ry=[int(v) for v in g['xy'].split(',')]; w,h=[int(v) for v in g['size'].split(',')]; ow,oh=[int(v) for v in g['orig'].split(',')]; ox,oy=[int(v) for v in g['offset'].split(',')]
        rt={'true':90,'false':0}.get(g['rotate']) if g['rotate'] in('true','false') else int(g['rotate'])
        if a['type']==0:
            rot,x,y,sx,sy,aw,ah=a['f']; k1,k2=aw/ow*sx,ah/oh*sy; l,b_=-aw/2*sx+ox*k1,-ah/2*sy+oy*k2; rr,tt=l+w*k1,b_+h*k2
            co,si=math.cos(math.radians(rot)),math.sin(math.radians(rot)); B=W[s['bone']]
            P=[(B[0]*X+B[1]*Y+B[4],B[2]*X+B[3]*Y+B[5]) for X,Y in((px*co-py*si+x,px*si+py*co+y) for px,py in((l,b_),(l,tt),(rr,tt),(rr,b_)))]
            u0,u1,v0,v1=ox/ow,(ox+w)/ow,(oh-oy-h)/oh,(oh-oy)/oh; uv=[u0,v1,u0,v0,u1,v0,u1,v1]; tri=(0,1,2,2,3,0)
        else:
            m=a
            for _ in range(9):                                            # lưới dùng chung có thể nối qua nhiều tầng
                if m['type']!=3: break
                m=skin.get((i,m['parent'])) or next(v for (q,n),v in skin.items() if n==m['parent'])
            if 'uv' not in m: continue
            uv,tri=m['uv'],m['tri']; V=m['v']
            if isinstance(V,tuple): B=W[s['bone']]; P=[(B[0]*V[j]+B[1]*V[j+1]+B[4],B[2]*V[j]+B[3]*V[j+1]+B[5]) for j in range(0,len(V),2)]
            else: P=[(sum(((W[b][0]*x+W[b][1]*y+W[b][4])*q for b,x,y,q in z)),sum(((W[b][2]*x+W[b][3]*y+W[b][5])*q for b,x,y,q in z))) for z in V]
        U=[]
        is_mesh = a['type'] != 0
        for j in range(0,len(uv),2):
            p_,q_=uv[j],uv[j+1]
            if is_mesh:
                if rt==90: U.append((rx+q_*h, ry+(1-p_)*w))
                elif rt==270: U.append((rx+(1-q_)*h, ry+p_*w))
                else: U.append((rx+p_*w, ry+q_*h))
            else:
                if rt==90: U.append((rx-(oh-oy-h)+q_*oh, ry-(ow-ox-w)+(1-p_)*ow))
                elif rt==180: U.append((rx-(ow-ox-w)+(1-p_)*ow, ry-oy+(1-q_)*oh))
                elif rt==270: U.append((rx-oy+(1-q_)*oh, ry-ox+p_*ow))
                else: U.append((rx-ox+p_*ow, ry-(oh-oy-h)+q_*oh))
        c1,c2=s['color'],a['color']; col=[((c1>>q&255)/255)*((c2>>q&255)/255) for q in(24,16,8,0)]
        if col[3]>0.01: ms.append((s['name'],np.array(P),np.array(U)*[sxT,syT],tri,col,s['blend'],T))
def draw(ms,out,H):
    al=np.vstack([m[1] for m in ms if m[5]==0]); lo,hi=al.min(0),al.max(0); k=H/max(hi-lo); wpx,hpx=[int(v)+2 for v in (hi-lo)*k]
    C=np.zeros((hpx,wpx,4),np.float32)
    for nm,P,U,tri,col,bl,T in ms:
        Q=np.stack([(P[:,0]-lo[0])*k,(hi[1]-P[:,1])*k],1)
        for t in range(0,len(tri),3):
            q=Q[list(tri[t:t+3])]; uu=U[list(tri[t:t+3])]; x0,y0=np.maximum(np.floor(q.min(0)).astype(int),0); x1=min(int(q[:,0].max())+2,wpx); y1=min(int(q[:,1].max())+2,hpx)
            if x1<=x0 or y1<=y0: continue
            d=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
            if abs(d)<1e-6: continue
            Y,X=np.mgrid[y0:y1,x0:x1]; X=X+.5; Y=Y+.5
            a=((q[1,1]-q[2,1])*(X-q[2,0])+(q[2,0]-q[1,0])*(Y-q[2,1]))/d; b=((q[2,1]-q[0,1])*(X-q[2,0])+(q[0,0]-q[2,0])*(Y-q[2,1]))/d; c=1-a-b
            # canh chung chi ve 1 lan: canh tren/trai kin, con lai ho
            M=(a>=-1e-4)&(b>=-1e-4)&(c>=-1e-4)
            if not M.any(): continue
            a,b,c=a[M],b[M],c[M]; tx=np.clip(a*uu[0,0]+b*uu[1,0]+c*uu[2,0]-.5,0,T.shape[1]-1.001); ty=np.clip(a*uu[0,1]+b*uu[1,1]+c*uu[2,1]-.5,0,T.shape[0]-1.001)
            xi,yi=tx.astype(int),ty.astype(int); fx,fy=(tx-xi)[:,None],(ty-yi)[:,None]
            pre=lambda z:np.concatenate([z[:,:3]*z[:,3:],z[:,3:]],1) if not PMA else z
            px=(pre(T[yi,xi])*(1-fx)+pre(T[yi,xi+1])*fx)*(1-fy)+(pre(T[yi+1,xi])*(1-fx)+pre(T[yi+1,xi+1])*fx)*fy
            px=px*np.array([col[0]*col[3],col[1]*col[3],col[2]*col[3],col[3]],np.float32)
            v=C[y0:y1,x0:x1]; o=v[M]
            if bl==1: n=o.copy(); n[:,:3]+=px[:,:3]
            elif bl==3: n=o+px*(1-o)
            else: n=px+o*(1-px[:,3:])
            v[M]=np.clip(n,0,1)
    A=C[...,3:]; Image.fromarray((np.concatenate([np.clip(C[...,:3]/np.maximum(A,1e-4),0,1),A],2)*255).astype(np.uint8)).save(out)
PMA=False
