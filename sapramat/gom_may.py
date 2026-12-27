# -*- coding: utf-8 -*-
"""Gom nội dung sự kiện mà máy chủ game đã gửi (ứng dụng trên máy ghi lại) vào du_lieu/may.json. Chỉ đọc tệp có sẵn, không nối tới game.

Chạy: py -X utf8 sapramat/gom_may.py <thư mục ứng dụng>. Tệp gom chỉ nằm trên máy; bản đăng lên mạng là may.kin đã khoá.
Chỉ lấy cấu hình sự kiện và ngày mở, không lấy tên hay dữ liệu của nick nào.
"""
import glob
import json
import os
import re
import sys
import time

from may_goc import them_lich

DL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'du_lieu')
RA = DL + '/may.json'
MANH = 'ApSpringFestival'                                                 # sự kiện gửi rời từng mảnh


def doc(p, m=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return m


def gom(goc):
    kq = doc(RA) or dict(sk={}, lich={})
    sk, lich, manh = kq['sk'], kq['lich'], {}

    def them(ho, x, ma=''):
        ma = str(ma or x.get('no') or x.get('business_id') or '')
        x = {a: b for a, b in x.items() if a != '_t'}
        e = sk.setdefault(ho + ':' + ma, dict(ho=ho, ma=ma, cfg={}))
        if len(json.dumps(x)) > len(json.dumps(e['cfg'])):
            e['cfg'] = x

    def ngay(ho, ma, tu, den):
        e = sk.get('%s:%s' % (ho, ma))
        if e and tu and not e.get('den'):                                 # ngày đã biết đủ thì giữ, khỏi đổi qua lại giữa các nguồn
            e['tu'] = tu
            if den:
                e['den'] = den

    def mo(ma, tu, den):
        them_lich(lich.setdefault(str(ma), []), tu, den)
    cho = []
    for f in sorted(glob.glob(goc + '/user/captures/*.jsonl')):
        for l in open(f, encoding='utf-8', errors='replace'):
            m = re.search(r'"name": ?"((?:Ap|AP|ActPlan|ActivityTotal)\w+)"', l)
            if not m or not re.search('Config(Push|Resp)$|InfoResp$', m[1]):
                continue
            try:
                d = json.loads(l).get('data')
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            c = re.match(r'(\w+?)Config(?:Push|Resp)$', m[1])
            if c and c[1].startswith(MANH):
                manh[c[1][len(MANH):]] = next((v for v in d.values() if isinstance(v, list)), [])
            elif c:
                them(c[1], d)
            elif m[1] == 'ActivityTotalInfoResp':
                for a in next((v for v in d.values() if isinstance(v, list)), []):
                    mo(a['activity_no'], int(a['start_time']) // 1000, int(a['end_time']) // 1000)
            else:
                tu, den = d.get('start_time') or d.get('activity_start_time') or d.get('begin_time'), d.get('end_time') or d.get('activity_end_time')
                if tu:
                    cho.append((m[1][:-8], str(d.get('no') or d.get('activity_no') or ''), int(tu) // 1000, int(den or 0) // 1000))
    for n, x in ((doc(goc + '/data/events.json') or {}).get('seeds') or {}).items():
        them(re.sub('Config(Push|Resp)$', '', n), x)
    for n, x in (doc(goc + '/user/su_kien.json') or {}).items():
        if n != '_t' and n != MANH:
            them(n, x)
    mm = next((m for h, m, _, _ in cho if h == MANH and m), '')
    if manh and mm:                                                       # chưa biết mã đợt thì bỏ, lần sau lấy lại
        them(MANH, manh, mm)
    for h, m, tu, den in cho:
        for k in [k for k in sk if k.split(':')[0] == h and (not m or k.endswith(':' + m))]:
            ngay(h, k.split(':')[1], tu, den)
    for k, v in (doc(goc + '/user/su_kien_qua.json') or {}).items():      # chỉ dùng mốc bắt đầu của đợt
        h, _, m = k.split('|')[-1].partition(':')
        if v.get('start') and (h + ':' + m) in sk and not sk[h + ':' + m].get('den'):
            g = {x['key']: x['param'] for x in sk[h + ':' + m]['cfg'].get('global_config', [])}
            n = int(g.get('days') or 0) or max(len(sk[h + ':' + m]['cfg'].get('sign_config') or ()), 1)
            ngay(h, m, int(v['start']), int(v['start']) + n * 86400 - 1)
    t = lambda s: int(time.mktime(time.strptime(s, '%d/%m/%Y %H:%M')))
    for a in (doc(goc + '/user/su_kien_dang_mo.json') or {}).get('co_dien', []):
        mo(a['ma'], t(a['tu']), t(a['den']))
    with open(RA, 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False)
    return kq


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    k = gom(sys.argv[1])
    for a, e in k['sk'].items():
        print(a, {x: (len(y) if isinstance(y, list) else y) for x, y in e['cfg'].items()}, *[time.strftime('%d/%m/%Y', time.localtime(e[x])) if e.get(x) else '?' for x in ('tu', 'den')])
    print('Lịch:', len(k['lich']))
