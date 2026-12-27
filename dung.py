# -*- coding: utf-8 -*-
"""Xem game có gì mới không; có thì dựng trang tĩnh vào _site/. GitHub chạy tệp này theo giờ hẹn (.github/workflows/cap-nhat.yml)."""
import base64
import gzip
import hashlib
import json
import os
import shutil
import sys
import time

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(GOC, 'sapramat'))
import capnhat  # noqa: E402
import kho  # noqa: E402
import tailieu  # noqa: E402

MOI = kho.DL + '/may_moi.txt'                                             # vừa gom được sự kiện máy chủ mới: phải dựng lại
DANG, HONG, SITE = kho.DL + '/dang.json', kho.DL + '/hong/hong.json', os.path.join(GOC, '_site')
SPJS = GOC + '/sapramat/web/spine.js'
THIEU_TOI_DA = 20                                                         # thiếu nhiều tệp hơn mức này thì giữ trang cũ


def ra(ten, gia_tri):
    """Báo kết quả cho các bước sau của GitHub."""
    print('%s=%s' % (ten, gia_tri))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write('%s=%s\n' % (ten, gia_tri))


def tep_dung(d):
    o = {d.get('nen')} | {f for v in d['vo'].values() for f in v.values()} | {x['f'] for x in d['le']}
    for t in d['the']:
        if t.get('gl'):
            capnhat.doi_gl(t['gl'], lambda x: (o.add(x), x)[1])
        for x in [t] + t.get('skin', []):
            o |= {h['f'] for h in x['hinh'] + x['giong']} | {h['hc'] + d_ for h in x['hinh'] if h.get('hc') for d_ in ('.bin', '.webp')} | {q['icon'] for q in x['kynang']} | {a for q in x['kynang'] for a in q.get('anh', [])} | set(x.get('vt', {}).values()) | set(x.get('htt', {}).values()) | {x.get('nen')}
    return o - {None}


def thieu(d):
    return [f for f in tep_dung(d) if not os.path.exists(capnhat.MEDIA + '/' + f)]


def dau(d):
    """Dấu của nội dung, không kể giờ dựng."""
    return hashlib.md5(json.dumps({k: v for k, v in d.items() if k != 'tao'}, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def cap_nhat(dang):
    if not tailieu.lay().get('muc'):
        raise RuntimeError('Không đọc được tài liệu nguồn phụ.')
    d = kho.doc(capnhat.TRANG)
    capnhat.cap_nhat(bat_buoc=not d or os.path.exists(MOI) or dau(d) != dang.get('trang') or bool(thieu(d)))
    d = kho.doc(capnhat.TRANG)
    n = max(len(thieu(d)), d['thieu'])
    if n > THIEU_TOI_DA:
        raise RuntimeError('Còn %d tệp hình, giọng chưa tải được.' % n)
    return d


def ma_hoa(d, khoa):
    """Khoá dữ liệu bằng khoá công khai trong khoa.json; chỉ người có mật khẩu mới mở được."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    chung = serialization.load_der_public_key(base64.b64decode(khoa['chung']))
    k, iv = AESGCM.generate_key(256), os.urandom(12)
    h = hashes.SHA256()
    return chung.encrypt(k, padding.OAEP(padding.MGF1(h), h, None)) + iv + AESGCM(k).encrypt(iv, gzip.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode('utf-8')), None)


MAYK = GOC + '/sapramat/may.kin'


def khoa_may(khoa):
    """Sự kiện máy chủ gửi: máy có bản chưa khoá thì khoá lại khi nội dung đổi; trả về dấu của tệp đã khoá."""
    nguon, vet = kho.DL + '/may_dung.json', kho.DL + '/may_vet.txt'
    if os.path.exists(nguon):
        with open(nguon, 'rb') as f:
            b = f.read()
        h = hashlib.md5(b).hexdigest()
        cu = open(vet, encoding='utf-8').read() if os.path.exists(vet) else ''
        if cu != h or not os.path.exists(MAYK):
            with open(MAYK, 'wb') as f:
                f.write(ma_hoa(json.loads(b), khoa))
            kho.ghi(vet, h)
    if not os.path.exists(MAYK):
        return ''
    with open(MAYK, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def dung_site(d, html, khoa):
    shutil.rmtree(SITE, ignore_errors=True)
    os.makedirs(SITE + '/media')
    dung = tep_dung(d)
    for f in dung:
        if os.path.exists(capnhat.MEDIA + '/' + f):
            shutil.copyfile(capnhat.MEDIA + '/' + f, SITE + '/media/' + f)
    for f in os.listdir(capnhat.MEDIA):                                    # tệp của bản cũ: bỏ để bộ nhớ tạm không phình
        if f not in dung:
            os.remove(capnhat.MEDIA + '/' + f)
    shutil.copyfile(SPJS, SITE + '/spine.js')
    kho.ghi(SITE + '/index.html', html)
    if os.path.exists(MAYK):
        shutil.copyfile(MAYK, SITE + '/may.kin')
    with open(SITE + '/trang.kin', 'wb') as f:
        f.write(ma_hoa(d, khoa))
    kho.ghi(SITE + '/phien.json', json.dumps({'tao': d['tao']}))
    kho.ghi(SITE + '/.nojekyll', '')


def main():
    dang, hong = kho.doc(DANG, {}) or {}, kho.doc(HONG, {}) or {}
    try:
        d = cap_nhat(dang)
    except Exception as e:                                                # mạng chập chờn: giữ trang cũ, giờ sau thử lại; quá một ngày mới báo hỏng
        ra('doi', 'false')
        tu = hong.get('tu')
        if not tu:
            kho.ghi(HONG, json.dumps({'tu': int(time.time())}))
        ra('luu_hong', 'false' if tu else 'true')
        print('::warning::Chưa cập nhật được: %s' % (str(e) or repr(e))[:300].replace('\n', ' '))
        return 1 if tu and time.time() - tu > 86400 else 0
    ra('luu_hong', 'true' if hong.get('tu') else 'false')
    if hong.get('tu'):
        kho.ghi(HONG, '{}')
    with open(GOC + '/sapramat/web/index.html', encoding='utf-8') as f:
        html = f.read()
    khoa = kho.doc(GOC + '/khoa.json')
    if not khoa:
        raise SystemExit('Thiếu khoa.json: không đăng trang khi chưa có mật khẩu.')
    assert '/*DU_LIEU*/' in html
    html = html.replace('/*DU_LIEU*/', 'window.ONLINE=%s;window.SPV="%s";window.MAYV="%s";' % (json.dumps({k: v for k, v in khoa.items() if k != 'chung'}), hashlib.md5(open(SPJS, 'rb').read()).hexdigest()[:8], khoa_may(khoa)), 1)
    moi = dict(trang=dau(d), web=hashlib.md5(html.encode('utf-8')).hexdigest())
    doi = any(dang.get(k) != v for k, v in moi.items()) or '--luon-dung' in sys.argv
    if doi:
        dung_site(d, html, khoa)
    # "nhip" đổi mỗi tháng để kho luôn có hoạt động: GitHub tắt lịch hẹn của kho im lặng quá 60 ngày
    kho.ghi(DANG, json.dumps(dict(moi, nhip=time.strftime('%Y-%m')), indent=1) + '\n')
    if os.path.exists(MOI):
        os.remove(MOI)
    ra('doi', 'true' if doi else 'false')
    return 0


if __name__ == '__main__':
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
