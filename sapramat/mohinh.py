# -*- coding: utf-8 -*-
"""Vẽ mô hình Spine 3.8 ở tư thế đứng chờ ra PNG. Tư thế do web/spine.js tính (chạy bằng node) để ảnh tĩnh khớp hoạt ảnh trên trang."""
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw


def manh(tep):
    p = subprocess.run(['node', os.path.dirname(os.path.abspath(__file__)) + '/tuthe.js', tep[0], tep[1]], capture_output=True, timeout=120)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', 'replace').strip()[-200:])
    return json.loads(p.stdout)


def render(tep, H=900):
    """tep: (skel, atlas, hình) -> ảnh RGBA, cạnh dài nhất H."""
    T = np.asarray(Image.open(tep[2]).convert('RGBA')).astype(np.float32) / 255
    T = np.concatenate([T[..., :3] * T[..., 3:], T[..., 3:]], 2)
    ms = manh(tep)
    for m in ms:
        if 'P' in m:
            m['P'] = np.array(m['P']).reshape(-1, 2)
    al = np.vstack([m['P'][m['I']] for m in ms if 'P' in m and m['b'] == 0])
    lo, hi = al.min(0), al.max(0)
    k = H / max(hi - lo)
    wpx, hpx = [int(v) + 2 for v in (hi - lo) * k]
    C, na = np.zeros((hpx, wpx, 4), np.float32), None
    for m in ms:
        if 'P' not in m:
            na = None
            if m['na']:
                q = Image.new('1', (wpx, hpx))
                ImageDraw.Draw(q).polygon([((x - lo[0]) * k, (hi[1] - y) * k) for x, y in zip(m['na'][::2], m['na'][1::2])], fill=1)
                na = np.asarray(q)
            continue
        Q = np.stack([(m['P'][:, 0] - lo[0]) * k, (hi[1] - m['P'][:, 1]) * k], 1)
        U = np.array(m['U']).reshape(-1, 2) * (T.shape[1], T.shape[0])
        r, g, b_, al_ = m['m']
        toi = np.array(m['k'] or (0, 0, 0), np.float32)
        for t in range(0, len(m['I']), 3):
            i = m['I'][t:t + 3]
            q, uu = Q[i], U[i]
            x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0)
            x1, y1 = min(int(q[:, 0].max()) + 2, wpx), min(int(q[:, 1].max()) + 2, hpx)
            d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
            if x1 <= x0 or y1 <= y0 or abs(d) < 1e-6:
                continue
            Y, X = np.mgrid[y0:y1, x0:x1] + .5
            a = ((q[1, 1] - q[2, 1]) * (X - q[2, 0]) + (q[2, 0] - q[1, 0]) * (Y - q[2, 1])) / d
            b = ((q[2, 1] - q[0, 1]) * (X - q[2, 0]) + (q[0, 0] - q[2, 0]) * (Y - q[2, 1])) / d
            c = 1 - a - b
            M = (a >= -1e-4) & (b >= -1e-4) & (c >= -1e-4)
            if na is not None:
                M &= na[y0:y1, x0:x1]
            if not M.any():
                continue
            a, b, c = a[M], b[M], c[M]
            tx = np.clip(a * uu[0, 0] + b * uu[1, 0] + c * uu[2, 0] - .5, 0, T.shape[1] - 1.001)
            ty = np.clip(a * uu[0, 1] + b * uu[1, 1] + c * uu[2, 1] - .5, 0, T.shape[0] - 1.001)
            xi, yi = tx.astype(int), ty.astype(int)
            fx, fy = (tx - xi)[:, None], (ty - yi)[:, None]
            px = (T[yi, xi] * (1 - fx) + T[yi, xi + 1] * fx) * (1 - fy) + (T[yi + 1, xi] * (1 - fx) + T[yi + 1, xi + 1] * fx) * fy
            px = np.concatenate([((px[:, 3:] - px[:, :3]) * toi + px[:, :3] * (r, g, b_)) * al_, px[:, 3:] * al_], 1)
            v = C[y0:y1, x0:x1]
            o = v[M]
            if m['b'] == 1:
                n = o.copy()
                n[:, :3] += px[:, :3]
            elif m['b'] == 2:
                n = px * o + o * (1 - px[:, 3:])
            elif m['b'] == 3:
                n = o + px * (1 - o)
            else:
                n = px + o * (1 - px[:, 3:])
            v[M] = np.clip(n, 0, 1)
    A = C[..., 3:]
    return Image.fromarray((np.concatenate([np.clip(C[..., :3] / np.maximum(A, 1e-4), 0, 1), A], 2) * 255).astype(np.uint8))
