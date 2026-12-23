# -*- coding: utf-8 -*-
"""Render Spine 3.8 binary to animated WebP frames using Pillow + numpy."""
import struct, math, io, re
import numpy as np
from PIL import Image


class BinReader:
    def __init__(self, data):
        self.d = data
        self.i = 0
        self.S = []

    def u8(self):
        v = self.d[self.i]; self.i += 1; return v

    def bo(self):
        return self.u8() != 0

    def f(self):
        v = struct.unpack_from('>f', self.d, self.i)[0]; self.i += 4; return v

    def fs(self, n):
        return [self.f() for _ in range(n)]

    def i32(self):
        v = struct.unpack_from('>i', self.d, self.i)[0]; self.i += 4; return v

    def v(self):
        r = s = 0
        while True:
            c = self.u8()
            r |= (c & 127) << s; s += 7
            if c < 128: return r

    def st(self):
        n = self.v()
        if not n: return None
        t = self.d[self.i:self.i + n - 1].decode('utf-8', 'replace')
        self.i += n - 1
        return t

    def ref(self):
        k = self.v()
        return self.S[k - 1] if k else None

    def sh(self):
        n = self.v()
        r = []
        for _ in range(n):
            r.append(struct.unpack_from('>h', self.d, self.i)[0])
            self.i += 2
        return r

    def vt(self, n):
        if not self.bo():
            return self.fs(n * 2)
        r = []
        for _ in range(n):
            c = self.v()
            s = []
            for _ in range(c):
                b = self.v()
                s.append((b, *self.fs(3)))
            r.append(s)
        return r

    def cv(self):
        t = self.u8()
        if t == 2: self.fs(4)
        return t


def load(data):
    r = BinReader(data)
    r.st(); ver = r.st(); r.fs(4)
    ne = r.bo()
    if ne:
        r.f(); r.st(); r.st()
    for _ in range(r.v()):
        r.S.append(r.st())
    bones = []
    for j in range(r.v()):
        nm = r.st()
        p = r.v() if j else None
        rot, x, y, sx, sy, hx, hy, ln = r.fs(8)
        tm = r.v(); r.bo()
        if ne: r.i32()
        bones.append(dict(nm=nm, p=p, rot=rot, x=x, y=y, sx=sx, sy=sy, hx=hx, hy=hy, tm=tm))
    slots = []
    for _ in range(r.v()):
        name = r.st(); bone = r.v(); color = r.i32(); dark = r.i32()
        att = r.ref(); blend = r.v()
        slots.append(dict(name=name, bone=bone, color=color, dark=dark, att=att, blend=blend))
    for _ in range(r.v()):
        r.st(); r.v(); r.bo()
        for _ in range(r.v()): r.v()
        r.v(); r.fs(2); r.u8(); r.bo(); r.bo(); r.bo()
    for _ in range(r.v()):
        r.st(); r.v(); r.bo()
        for _ in range(r.v()): r.v()
        r.v(); r.bo(); r.bo(); r.fs(10)
    for _ in range(r.v()):
        r.st(); r.v(); r.bo()
        for _ in range(r.v()): r.v()
        r.v(); r.v(); r.v(); r.v(); r.fs(5)
    skin = {}

    def rs():
        for _ in range(r.v()):
            sl = r.v()
            for _ in range(r.v()):
                key = r.ref(); name = r.ref() or key
                t = r.u8()
                a = dict(type=t, name=name)
                if t == 0:
                    a['path'] = r.ref() or name
                    a['x'], a['y'], a['scaleX'], a['scaleY'], a['rotation'] = r.fs(5)
                    a['width'], a['height'] = r.fs(2)
                    a['color'] = r.i32()
                elif t == 1:
                    r.vt(r.v())
                    if ne: r.i32()
                elif t == 2:
                    a['path'] = r.ref() or name
                    a['color'] = r.i32()
                    n = r.v()
                    a['uv'] = r.fs(2 * n)
                    a['tri'] = r.sh()
                    a['v'] = r.vt(n)
                    r.v()
                    if ne: r.sh(); r.fs(2)
                elif t == 3:
                    a['path'] = r.ref() or name
                    a['color'] = r.i32()
                    r.ref()
                    a['parent'] = r.ref()
                    r.bo()
                    if ne: r.fs(2)
                elif t == 4:
                    r.bo(); r.bo()
                    n = r.v(); r.vt(n); r.fs(n // 3)
                    if ne: r.i32()
                elif t == 5:
                    r.fs(3)
                    if ne: r.i32()
                elif t == 6:
                    r.v(); r.vt(r.v())
                    if ne: r.i32()
                k2 = f'{sl}|{key}'
                if k2 not in skin:
                    skin[k2] = a
    rs()
    for _ in range(r.v()):
        r.ref()
        for _ in range(4):
            for _ in range(r.v()): r.v()
        rs()
    for _ in range(r.v()):
        r.st(); r.v(); r.f(); r.st()
        if ne: r.st(); r.st()
    anims = {}
    for _ in range(r.v()):
        an = r.st()
        am = dict(slots=[], bones=[])
        for _ in range(r.v()):
            sl = r.v()
            for _ in range(r.v()):
                tp = r.u8(); nf = r.v(); fr = []
                if tp == 0:
                    for _ in range(nf):
                        fr.append(dict(t=r.f(), att=r.ref()))
                    am['slots'].append(dict(sl=sl, typ='att', frames=fr))
                elif tp == 1:
                    for fi in range(nf):
                        fr.append(dict(t=r.f(), c=r.i32()))
                        if fi < nf - 1: r.cv()
                    am['slots'].append(dict(sl=sl, typ='color', frames=fr))
                elif tp == 2:
                    for fi in range(nf):
                        fr.append(dict(t=r.f(), c=r.i32(), d=r.i32()))
                        if fi < nf - 1: r.cv()
                    am['slots'].append(dict(sl=sl, typ='twocolor', frames=fr))
        for _ in range(r.v()):
            bone = r.v()
            for _ in range(r.v()):
                tp = r.u8(); nf = r.v(); fr = []
                if tp == 0:
                    for fi in range(nf):
                        fr.append(dict(t=r.f(), v=r.f()))
                        if fi < nf - 1: r.cv()
                    am['bones'].append(dict(bone=bone, typ='rot', frames=fr))
                elif 1 <= tp <= 3:
                    tn = ['', 'tr', 'sc', 'sh'][tp]
                    for fi in range(nf):
                        fr.append(dict(t=r.f(), x=r.f(), y=r.f()))
                        if fi < nf - 1: r.cv()
                    am['bones'].append(dict(bone=bone, typ=tn, frames=fr))
        for _ in range(r.v()):
            r.v(); nf = r.v()
            for fi in range(nf):
                r.f(); r.f(); r.f(); r.u8(); r.bo(); r.bo()
                if fi < nf - 1: r.cv()
        for _ in range(r.v()):
            r.v(); nf = r.v()
            for fi in range(nf):
                r.f(); r.fs(4)
                if fi < nf - 1: r.cv()
        for _ in range(r.v()):
            r.v()
            for _ in range(r.v()):
                tp = r.u8(); nf = r.v()
                if tp == 0 or tp == 1:
                    for fi in range(nf):
                        r.f(); r.f()
                        if fi < nf - 1: r.cv()
                elif tp == 2:
                    for fi in range(nf):
                        r.f(); r.f(); r.f()
                        if fi < nf - 1: r.cv()
        for _ in range(r.v()):
            r.v()
            for _ in range(r.v()):
                r.v()
                for _ in range(r.v()):
                    r.ref(); nf = r.v()
                    for fi in range(nf):
                        r.f()
                        end = r.v()
                        if end > 0:
                            r.v(); r.fs(end)
                        if fi < nf - 1: r.cv()
        for _ in range(r.v()):
            r.f()
            for _ in range(r.v()):
                r.v(); r.v()
        for _ in range(r.v()):
            r.f(); r.v(); r.v(); r.f()
            if r.bo(): r.st()
            r.f(); r.f()
        anims[an] = am
    return dict(ver=ver, bones=bones, slots=slots, skin=skin, anims=anims)


def parse_atlas(text):
    o = {}
    lines = text.replace('\r', '').split('\n')
    cur = None
    for l in lines:
        if not l.strip():
            cur = None
            continue
        if not l.startswith(' ') and not l.startswith('\t') and ':' not in l:
            cur = l.strip()
            o[cur] = {}
        elif cur:
            ci = l.index(':') if ':' in l else -1
            if ci > 0:
                k = l[:ci].strip()
                v = l[ci + 1:].strip()
                o[cur][k] = v
    return o


def world(bones):
    W = []
    for b in bones:
        rot, x, y, sx, sy, hx, hy, p, tm = b['rot'], b['x'], b['y'], b['sx'], b['sy'], b['hx'], b['hy'], b['p'], b['tm']
        ry2 = rot + 90 + hy
        a = math.cos(math.radians(rot + hx)) * sx
        bb = math.cos(math.radians(ry2)) * sy
        c = math.sin(math.radians(rot + hx)) * sx
        d = math.sin(math.radians(ry2)) * sy
        if p is None:
            W.append((a, bb, c, d, x, y)); continue
        pa, pb, pc, pd, px_, py_ = W[p]
        wx = pa * x + pb * y + px_
        wy = pc * x + pd * y + py_
        if tm == 0:
            W.append((pa * a + pb * c, pa * bb + pb * d, pc * a + pd * c, pc * bb + pd * d, wx, wy))
        elif tm == 1:
            W.append((a, bb, c, d, wx, wy))
        elif tm == 2:
            q = pa * pa + pc * pc
            if q > 1e-4:
                k = abs(pa * pd - pb * pc) / q
                pb2 = pc * k; pd2 = pa * k
                prx = math.atan2(pc, pa) * 180 / math.pi
            else:
                pb2 = pb; pd2 = pd
                prx = 90 - math.atan2(pd, pb) * 180 / math.pi
            rx2 = rot + hx - prx; r2 = rot + hy - prx + 90
            la = math.cos(math.radians(rx2)) * sx; lb = math.cos(math.radians(r2)) * sy
            lc = math.sin(math.radians(rx2)) * sx; ld = math.sin(math.radians(r2)) * sy
            W.append((pa * la - pb2 * lc, pa * lb - pb2 * ld, pc * la + pd2 * lc, pc * lb + pd2 * ld, wx, wy))
        else:
            co2 = math.cos(math.radians(rot)); si2 = math.sin(math.radians(rot))
            za = pa * co2 + pb * si2; zc = pc * co2 + pd * si2
            q = math.hypot(za, zc)
            q = 1 / q if q > 1e-5 else q
            za *= q; zc *= q; q = math.hypot(za, zc)
            r_ = math.pi / 2 + math.atan2(zc, za)
            zb = math.cos(r_) * q; zd = math.sin(r_) * q
            la = math.cos(math.radians(hx)) * sx; lb = math.cos(math.radians(90 + hy)) * sy
            lc = math.sin(math.radians(hx)) * sx; ld = math.sin(math.radians(90 + hy)) * sy
            W.append((za * la + zb * lc, za * lb + zb * ld, zc * la + zd * lc, zc * lb + zd * ld, wx, wy))
    return W


def apply_anim(sk, name, time):
    am = sk['anims'].get(name)
    if not am:
        return dict(bones=[dict(b) for b in sk['bones']], slots=[dict(s) for s in sk['slots']])
    bones = [dict(b) for b in sk['bones']]
    slots = [dict(s) for s in sk['slots']]

    def ff(fr, t):
        for i in range(len(fr) - 1, -1, -1):
            if t >= fr[i]['t']:
                return i
        return 0

    def lr(a, b, t):
        return a + (b - a) * t

    for tl in am['bones']:
        b = bones[tl['bone']]
        fi = ff(tl['frames'], time)
        f = tl['frames'][fi]
        n = tl['frames'][fi + 1] if fi + 1 < len(tl['frames']) else None
        a = max(0.0, min(1.0, (time - f['t']) / (n['t'] - f['t']))) if n else 0.0
        if tl['typ'] == 'rot':
            if n:
                diff = n['v'] - f['v']
                diff = ((diff + 180) % 360 + 360) % 360 - 180
                b['rot'] += f['v'] + diff * a
            else:
                b['rot'] += f['v']
        elif tl['typ'] == 'tr':
            b['x'] += lr(f['x'], n['x'], a) if n else f['x']
            b['y'] += lr(f['y'], n['y'], a) if n else f['y']
        elif tl['typ'] == 'sc':
            b['sx'] *= (lr(f['x'], n['x'], a) if n else f['x']) + 1
            b['sy'] *= (lr(f['y'], n['y'], a) if n else f['y']) + 1
        elif tl['typ'] == 'sh':
            b['hx'] += lr(f['x'], n['x'], a) if n else f['x']
            b['hy'] += lr(f['y'], n['y'], a) if n else f['y']

    for tl in am['slots']:
        if tl['typ'] == 'att':
            slots[tl['sl']]['att'] = tl['frames'][ff(tl['frames'], time)]['att']
        elif tl['typ'] == 'color':
            fi = ff(tl['frames'], time)
            f = tl['frames'][fi]
            slots[tl['sl']]['color'] = f['c']
    return dict(bones=bones, slots=slots)


def build_mesh(bones, slots, skin, at, tW, tH, iW, iH):
    W = world(bones)
    sxT, syT = iW / tW, iH / tH
    meshes = []
    for i, s in enumerate(slots):
        if not s['att']:
            continue
        key = f"{i}|{s['att']}"
        a = skin.get(key)
        if not a or a['type'] not in (0, 2, 3):
            continue
        g = at.get(a.get('path', ''))
        if not g or 'xy' not in g:
            continue
        rx, ry = [int(x) for x in g['xy'].split(',')]
        w, h = [int(x) for x in g['size'].split(',')]
        ow, oh = [int(x) for x in g['orig'].split(',')]
        ox, oy = [int(x) for x in g['offset'].split(',')]
        rot_s = g.get('rotate', 'false')
        rot = 90 if rot_s == 'true' else (0 if rot_s == 'false' else int(rot_s or 0))
        P = None; U = None; tri = None
        if a['type'] == 0:
            rsx = a['width'] / ow * a['scaleX']
            rsy = a['height'] / oh * a['scaleY']
            lx = -a['width'] / 2 * a['scaleX'] + ox * rsx
            ly = -a['height'] / 2 * a['scaleY'] + oy * rsy
            lx2 = lx + w * rsx
            ly2 = ly + h * rsy
            co = math.cos(math.radians(a['rotation']))
            si = math.sin(math.radians(a['rotation']))
            ax, ay = a['x'], a['y']
            B = W[s['bone']]
            corners = [(lx, ly), (lx, ly2), (lx2, ly2), (lx2, ly)]
            P = []
            for px, py in corners:
                X = px * co - py * si + ax
                Y = px * si + py * co + ay
                P.append((B[0] * X + B[1] * Y + B[4], B[2] * X + B[3] * Y + B[5]))
            if rot == 90:
                U = [(rx * sxT, (ry + w) * syT), (rx * sxT, ry * syT),
                     ((rx + h) * sxT, ry * syT), ((rx + h) * sxT, (ry + w) * syT)]
            elif rot == 270:
                U = [((rx + h) * sxT, ry * syT), ((rx + h) * sxT, (ry + w) * syT),
                     (rx * sxT, (ry + w) * syT), (rx * sxT, ry * syT)]
            else:
                U = [(rx * sxT, (ry + h) * syT), (rx * sxT, ry * syT),
                     ((rx + w) * sxT, ry * syT), ((rx + w) * sxT, (ry + h) * syT)]
            tri = [0, 1, 2, 2, 3, 0]
        else:
            m = a
            for _ in range(9):
                if m['type'] != 3:
                    break
                parent_name = m.get('parent')
                m = None
                for k2, v2 in skin.items():
                    if k2.endswith('|' + parent_name):
                        m = v2; break
            if not m or 'uv' not in m:
                continue
            raw_uv = [(m['uv'][j], m['uv'][j + 1]) for j in range(0, len(m['uv']), 2)]
            tri = list(m['tri'])
            V = m['v']
            if isinstance(V, list) and V and isinstance(V[0], (int, float)):
                B = W[s['bone']]
                P = [(B[0] * V[j] + B[1] * V[j + 1] + B[4], B[2] * V[j] + B[3] * V[j + 1] + B[5])
                     for j in range(0, len(V), 2)]
            else:
                P = []
                for z in V:
                    px = py = 0.0
                    for bi, bx, by, bw in z:
                        B = W[bi]
                        px += (B[0] * bx + B[1] * by + B[4]) * bw
                        py += (B[2] * bx + B[3] * by + B[5]) * bw
                    P.append((px, py))
            if rot == 90:
                U = [(int((rx + q * h) * sxT), int((ry + (1 - p) * w) * syT)) for p, q in raw_uv]
            elif rot == 270:
                U = [(int((rx + (1 - q) * h) * sxT), int((ry + p * w) * syT)) for p, q in raw_uv]
            else:
                U = [((rx + p * w) * sxT, (ry + q * h) * syT) for p, q in raw_uv]
        c1 = s['color'] & 0xFFFFFFFF
        c2 = (a.get('color', 0) or 0xFFFFFFFF) & 0xFFFFFFFF
        alpha = ((c1 & 255) / 255) * ((c2 & 255) / 255)
        if alpha < 0.01:
            continue
        meshes.append(dict(P=P, U=U, tri=tri, alpha=alpha))
    return meshes


def render_frame(meshes, tex_arr, tex_w, tex_h, out_w, out_h, scale=None, ox=None, oy=None):
    x0 = y0 = 1e9; x1 = y1 = -1e9
    for m in meshes:
        for px, py in m['P']:
            x0 = min(x0, px); y0 = min(y0, py)
            x1 = max(x1, px); y1 = max(y1, py)
    if x1 <= x0 or y1 <= y0:
        return Image.new('RGBA', (out_w, out_h), (0, 0, 0, 0)), None, None, None
    if scale is None:
        scale = min(out_w / (x1 - x0), out_h / (y1 - y0)) * 0.9
        ox = (out_w - (x1 - x0) * scale) / 2 - x0 * scale
        oy = (out_h - (y1 - y0) * scale) / 2 + y1 * scale
    out = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    for m in meshes:
        alpha = m['alpha']
        for t in range(0, len(m['tri']), 3):
            i0, i1, i2 = m['tri'][t], m['tri'][t + 1], m['tri'][t + 2]
            if i0 >= len(m['P']) or i1 >= len(m['P']) or i2 >= len(m['P']):
                continue
            p0, p1, p2 = m['P'][i0], m['P'][i1], m['P'][i2]
            u0, u1, u2 = m['U'][i0], m['U'][i1], m['U'][i2]
            sx0 = p0[0] * scale + ox; sy0 = -p0[1] * scale + oy
            sx1 = p1[0] * scale + ox; sy1 = -p1[1] * scale + oy
            sx2 = p2[0] * scale + ox; sy2 = -p2[1] * scale + oy
            min_x = max(0, int(min(sx0, sx1, sx2)))
            max_x = min(out_w - 1, int(max(sx0, sx1, sx2)) + 1)
            min_y = max(0, int(min(sy0, sy1, sy2)))
            max_y = min(out_h - 1, int(max(sy0, sy1, sy2)) + 1)
            if min_x >= max_x or min_y >= max_y:
                continue
            xs = np.arange(min_x, max_x + 1, dtype=np.float64)
            ys = np.arange(min_y, max_y + 1, dtype=np.float64)
            px_grid, py_grid = np.meshgrid(xs, ys)
            v0x = sx1 - sx0; v0y = sy1 - sy0
            v1x = sx2 - sx0; v1y = sy2 - sy0
            det = v0x * v1y - v1x * v0y
            if abs(det) < 1e-6:
                continue
            inv_det = 1.0 / det
            dx = px_grid - sx0; dy = py_grid - sy0
            u_bc = (dx * v1y - v1x * dy) * inv_det
            v_bc = (v0x * dy - dx * v0y) * inv_det
            inside = (u_bc >= 0) & (v_bc >= 0) & (u_bc + v_bc <= 1)
            if not np.any(inside):
                continue
            tex_x = (u0[0] * (1 - u_bc - v_bc) + u1[0] * u_bc + u2[0] * v_bc)
            tex_y = (u0[1] * (1 - u_bc - v_bc) + u1[1] * u_bc + u2[1] * v_bc)
            tx = np.clip(tex_x.astype(np.int32), 0, tex_w - 1)
            ty = np.clip(tex_y.astype(np.int32), 0, tex_h - 1)
            iy, ix = np.where(inside)
            src_colors = tex_arr[ty[iy, ix], tx[iy, ix]]
            dst_y = iy + min_y
            dst_x = ix + min_x
            src_a = (src_colors[:, 3].astype(np.float32) / 255.0 * alpha)
            inv_a = 1.0 - src_a
            for ch in range(3):
                out[dst_y, dst_x, ch] = np.clip(
                    src_colors[:, ch].astype(np.float32) * src_a + out[dst_y, dst_x, ch].astype(np.float32) * inv_a,
                    0, 255).astype(np.uint8)
            out[dst_y, dst_x, 3] = np.clip(
                src_a * 255 + out[dst_y, dst_x, 3].astype(np.float32) * inv_a,
                0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA'), scale, ox, oy


def anim_duration(am):
    mx = 0
    for tl in am.get('bones', []):
        for f in tl['frames']:
            mx = max(mx, f['t'])
    for tl in am.get('slots', []):
        for f in tl['frames']:
            mx = max(mx, f['t'])
    return mx or 1.0


def render_animation(skel_data, atlas_text, tex_image, anim_name=None, size=512, fps=15):
    sk = load(skel_data)
    at = parse_atlas(atlas_text)
    pg = next((v for v in at.values() if 'format' in v), None)
    tW, tH = [int(x) for x in pg['size'].split(',')] if pg else (tex_image.width, tex_image.height)
    iW, iH = tex_image.width, tex_image.height
    tex_rgba = tex_image.convert('RGBA')
    tex_arr = np.array(tex_rgba)
    if not anim_name:
        anim_name = next(iter(sk['anims'])) if sk['anims'] else None
    if not anim_name:
        return []
    am = sk['anims'][anim_name]
    dur = anim_duration(am)
    n_frames = max(1, int(dur * fps))
    frames = []
    scale = ox = oy = None
    for fi in range(n_frames):
        t = fi / fps
        state = apply_anim(sk, anim_name, t)
        meshes = build_mesh(state['bones'], state['slots'], sk['skin'], at, tW, tH, iW, iH)
        img, scale, ox, oy = render_frame(meshes, tex_arr, iW, iH, size, size, scale, ox, oy)
        frames.append(img)
    return frames


def save_animated_webp(frames, path, fps=15, quality=75):
    if not frames:
        return
    duration = int(1000 / fps)
    frames[0].save(path, 'WEBP', save_all=True, append_images=frames[1:],
                   duration=duration, loop=0, quality=quality)
