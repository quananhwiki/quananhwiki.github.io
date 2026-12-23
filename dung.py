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

DANG, HONG, SITE = kho.DL + '/dang.json', kho.DL + '/hong/hong.json', os.path.join(GOC, '_site')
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
        for x in [t] + t.get('skin', []):
            o |= {h['f'] for h in x['hinh'] + x['giong']} | {q['icon'] for q in x['kynang']} | {x.get('nen')}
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
    capnhat.cap_nhat(bat_buoc=not d or dau(d) != dang.get('trang') or bool(thieu(d)))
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


def spine_site(d):
    """Render Spine animations thành animated WebP vào _site/spine/."""
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    from sapramat.spine_render import load, parse_atlas, apply_anim, build_mesh, render_frame, anim_duration, save_animated_webp
    import numpy as np
    k = kho.Kho()
    k.tim()
    sp_goi = k.goi('Spine')
    beauty = {}
    for (duong, loai), (u, v) in sp_goi.items():
        if not duong.startswith('Beauty/'):
            continue
        ten = duong.split('/')[1]
        beauty.setdefault(ten, {})[loai] = duong
    spine_map = {}
    for t in d['the']:
        for h in t['hinh']:
            f = h.get('f', '')
            if f.startswith('sp_beauty_'):
                name = f.split('.')[0][3:]
                if name in beauty:
                    spine_map[t['khoa']] = name
                break
    if not spine_map:
        return
    os.makedirs(SITE + '/spine', exist_ok=True)
    manifest = {}
    FPS = 10
    MAX_DUR = 3.0
    SIZE = 256
    QUALITY = 60

    def render_mot(item):
        khoa, ten = item
        info = beauty[ten]
        try:
            skel_f = k.tai('Spine', info['sp.SkeletonData'], 'sp.SkeletonData')
            atlas_f = k.tai('Spine', info['cc.Asset'], 'cc.Asset')
            tex_f = k.tai('Spine', info['cc.Texture2D'], 'cc.Texture2D')
            if not skel_f or not atlas_f or not tex_f:
                return khoa, ten, False
            with open(skel_f, 'rb') as fi:
                skel_data = fi.read()
            with open(atlas_f, 'r', encoding='utf-8') as fi:
                atlas_text = fi.read()
            tex = Image.open(tex_f)
            sk = load(skel_data)
            at = parse_atlas(atlas_text)
            pg = next((v for v in at.values() if 'format' in v), None)
            tW, tH = [int(x) for x in pg['size'].split(',')] if pg else (tex.width, tex.height)
            iW, iH = tex.width, tex.height
            tex_arr = np.array(tex.convert('RGBA'))
            anim_name = 'idle' if 'idle' in sk['anims'] else next(iter(sk['anims']), None)
            if not anim_name:
                return khoa, ten, False
            am = sk['anims'][anim_name]
            dur = min(anim_duration(am), MAX_DUR)
            n_frames = max(1, int(dur * FPS))
            frames = []
            scale = ox = oy = None
            for fi in range(n_frames):
                t = fi / FPS
                state = apply_anim(sk, anim_name, t)
                meshes = build_mesh(state['bones'], state['slots'], sk['skin'], at, tW, tH, iW, iH)
                img, scale, ox, oy = render_frame(meshes, tex_arr, iW, iH, SIZE, SIZE, scale, ox, oy)
                frames.append(img)
            out_path = SITE + '/spine/' + ten + '.webp'
            save_animated_webp(frames, out_path, fps=FPS, quality=QUALITY)
            return khoa, ten, True
        except Exception as e:
            print('Spine %s: %s' % (ten, repr(e)[:120]))
            return khoa, ten, False

    with ThreadPoolExecutor(4) as ex:
        for khoa, ten, ok in ex.map(render_mot, spine_map.items()):
            if ok:
                manifest[khoa] = ten
    kho.ghi(SITE + '/spine/manifest.json', json.dumps(manifest))
    print('Spine: %d/%d tướng' % (len(manifest), len(spine_map)))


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
    spine_site(d)
    kho.ghi(SITE + '/index.html', html)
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
    html = html.replace('/*DU_LIEU*/', 'window.ONLINE=%s;' % json.dumps({k: v for k, v in khoa.items() if k != 'chung'}), 1)
    moi = dict(trang=dau(d), web=hashlib.md5(html.encode('utf-8')).hexdigest())
    doi = any(dang.get(k) != v for k, v in moi.items()) or '--luon-dung' in sys.argv
    if doi:
        dung_site(d, html, khoa)
    # "nhip" đổi mỗi tháng để kho luôn có hoạt động: GitHub tắt lịch hẹn của kho im lặng quá 60 ngày
    kho.ghi(DANG, json.dumps(dict(moi, nhip=time.strftime('%Y-%m')), indent=1) + '\n')
    ra('doi', 'true' if doi else 'false')
    return 0


if __name__ == '__main__':
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
