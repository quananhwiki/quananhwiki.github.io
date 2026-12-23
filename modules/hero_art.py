# -*- coding: utf-8 -*-
"""Địa chỉ kho dữ liệu công khai của game và cách tải."""
import urllib.request

ROOT_URL = 'https://h5-t023.playserver.vn/card2-h5-vi/'

VER_HINT = 39

UA = {'User-Agent': 'Mozilla/5.0'}

_B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'

def decode_uuid(u):
    """uuid nén 22 ký tự của Cocos -> uuid đầy đủ có gạch."""
    u = u.split('@')[0]
    if len(u) != 22:
        return u
    hx = '0123456789abcdef'
    out = u[:2]
    for i in range(2, 22, 2):
        a, b = _B64.index(u[i]), _B64.index(u[i + 1])
        out += hx[a >> 2] + hx[((a & 3) << 2) | (b >> 4)] + hx[b & 15]
    return '%s-%s-%s-%s-%s' % (out[:8], out[8:12], out[12:16], out[16:20], out[20:])

def _get(url, timeout=15):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()

def _text(b):
    return b.decode('utf-8', 'replace') if isinstance(b, bytes) else str(b)
