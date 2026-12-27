# -*- coding: utf-8 -*-
"""Kho sự kiện máy chủ gửi, dùng chung cho GitHub và máy có ứng dụng: may_goc.kin là may.json đã khoá. Khoá nằm trong mục bí mật PHIEN_GAME và ở máy."""
import gzip
import json
import os

KIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'may_goc.kin')


def mo(khoa):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not os.path.exists(KIN):
        return dict(sk={}, lich={})
    with open(KIN, 'rb') as f:
        b = f.read()
    return json.loads(gzip.decompress(AESGCM(khoa).decrypt(b[:12], b[12:], None)))


def ghi(kq, khoa):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    with open(KIN, 'wb') as f:
        f.write(iv + AESGCM(khoa).encrypt(iv, gzip.compress(json.dumps(kq, ensure_ascii=False, separators=(',', ':')).encode('utf-8')), None))


def them_lich(L, tu, den):
    """Thêm một đợt mở; hai nguồn có thể lệch nhau vài giây nên đợt gần trùng thì bỏ qua."""
    if not any(abs(a - tu) < 120 and abs(b - den) < 120 for a, b in L):
        L.append([tu, den])
        L.sort()


def tron(a, b):
    """Ghép b vào a: nội dung nào đủ hơn thì giữ, ngày đã biết thì không đổi."""
    for k, e in b['sk'].items():
        c = a['sk'].setdefault(k, dict(ho=e['ho'], ma=e['ma'], cfg={}))
        if len(json.dumps(e['cfg'])) > len(json.dumps(c['cfg'])):
            c['cfg'] = e['cfg']
        for x in ('tu', 'den'):
            if e.get(x) and not c.get(x):
                c[x] = e[x]
    for k, L in b['lich'].items():
        for tu, den in L:
            them_lich(a['lich'].setdefault(k, []), tu, den)
    return a
