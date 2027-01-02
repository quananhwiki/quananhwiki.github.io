# -*- coding: utf-8 -*-
"""Một lần cập nhật: xem game có bản mới không -> dò món chưa ra mắt -> tải hình, giọng -> ghi trang.json và nhật ký thay đổi."""
import argparse
import glob
import gzip
import hashlib
import json
import os
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import kho
import mohinh
import phathien
import tailieu

GOI = ('Config', 'comBundle', 'Spine', 'Music', 'YaoLing', 'JadeSeal', 'Activity', 'ActivityLocal')
TT = kho.DL + '/trangthai.json'
SO = kho.DL + '/so.json'
TRANG = kho.DL + '/trang.json'
MEDIA = kho.DL + '/media'


def bao(viec, dang=True, loi=''):
    d = kho.doc(TT, {}) or {}
    d.update(viec=viec, dang=dang, loi=loi, luc=int(time.time()))
    if not dang and not loi:
        d['xong'] = int(time.time())
    kho.ghi(TT, json.dumps(d, ensure_ascii=False))


def ma_nguon():
    h = hashlib.md5()
    for f in sorted(glob.glob(kho.GOC + '/*.py')) + [kho.GOC + '/tuthe.js', kho.GOC + '/web/spine.js', kho.GOC + '/ten_rieng.json']:
        if os.path.basename(f) not in ('xuat.py', 'dong_goi.py', 'dat_mat_khau.py'):
            h.update(open(f, 'rb').read())
    return h.hexdigest()[:8]


def rieng():
    d = kho.doc(kho.GOC + '/ten_rieng.json', {}) or {}
    return {k: v for k, v in d.items() if isinstance(v, dict)}


# ---- hình
def cat(im, dau=0.0):
    """Cắt phần trong suốt quanh hình. Mảng rời đủ lớn (vũ khí, xích, hiệu ứng) được giữ, chỉ bỏ chấm lẻ ở rìa."""
    import numpy as np
    if dau:
        im = im.crop((0, int(im.size[1] * dau), *im.size))
    a = np.asarray(im)[..., 3] > 24
    o = max(1, max(a.shape) // 180)
    h, w = -(-a.shape[0] // o), -(-a.shape[1] // o)
    n = np.pad(a, ((0, h * o - a.shape[0]), (0, w * o - a.shape[1]))).reshape(h, o, w, o).sum((1, 3))
    con, giu = n > 0, []
    for y0, x0 in np.argwhere(con):
        if not con[y0, x0]:
            continue
        con[y0, x0] = False
        cho, nhom = [(y0, x0)], []
        while cho:
            y, x = cho.pop()
            nhom.append((y, x))
            for i in range(max(0, y - 1), min(h, y + 2)):
                for j in range(max(0, x - 1), min(w, x + 2)):
                    if con[i, j]:
                        con[i, j] = False
                        cho.append((i, j))
        giu.append((sum(int(n[p]) for p in nhom), nhom))
    tong = sum(x[0] for x in giu)
    if not tong:
        return im
    chinh = np.array(max(giu, key=lambda x: x[0])[1])
    lo, hi, xa = chinh.min(0), chinh.max(0), max(h, w) * .06

    def gan(nhom):
        q = np.array(nhom)
        return max((lo - q.max(0)).max(), (q.min(0) - hi).max()) <= xa
    o_ = np.array([p for dt, nhom in giu if dt >= tong * .03 or dt >= tong * .002 and gan(nhom) for p in nhom])
    (y0, x0), (y1, x1) = o_.min(0) * o, (o_.max(0) + 1) * o
    im = im.crop((int(x0), int(y0), min(int(x1), im.size[0]), min(int(y1), im.size[1])))
    return im.crop(im.getchannel('A').getbbox())


def ve(viec):
    """Chạy ở tiến trình riêng: vẽ một mô hình ra ảnh webp."""
    tep, ra, dau = viec
    try:
        im = cat(mohinh.render(tep, 1300), dau)
        if max(im.size) < 1000:                                           # mẩu lẻ ở xa làm hình chính bị nhỏ: vẽ lại to hơn
            im = cat(mohinh.render(tep, min(3000, 1300 * 1060 // max(im.size))), dau)
        im.thumbnail((1024, 1024))
        im.save(ra + '.tmp', 'WEBP', quality=90)
        os.replace(ra + '.tmp', ra)
        return None
    except Exception as e:
        return repr(e)[:160]


NEN = 'Activity:TotemNew/_ResStatic/Texture/bifangzhaohuan_bg'                # ảnh nền đầu trang
# khung và nền theo phẩm chất, đúng như mã của game chọn (ItemUtils.getItemQualityImgUrl, HeroUtils.getCampBg); phẩm chất lạ thì game dùng khung 06
KHUNG = {q: ['kh', 'Item/quality/TY_djkuang_0%d' % n] for q, n in ((0, 7), (1, 1), (2, 2), (3, 3), (4, 8), (5, 5), (8, 6), (9, 6), (10, 9))}
NENBAC = {q: ['tex', 'Item/itemDetailIcon/TexTure/daojutips_%s' % n] for q, n in ((0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (8, 'cai'), (9, 'cai'), (10, 7))}
NENBV = {q: ['kh', 'Item/quality/Treasure/tjbaowu_%s-di' % n] for q, n in ((4, 'huang'), (5, 'hong'), (8, 'wushuang'))}
NENPHE = {q: ['tex', 'Hero/Texture/HeroBagBg/%s_bg' % n] for q, n in ((41, 'wei'), (42, 'shu'), (43, 'wu'), (44, 'shen'), (45, 'mo'), (46, 'ling'), (47, 'ling'))}
HUY = {q: ['kh', 'Zhenying/TextTexture/ZhenYing2/' + n] for q, n in ((41, 'zhenying-wei1'), (42, 'zhenying-shu1'), (43, 'zhenying-wu1'), (44, 'zhenying-shen1'), (45, 'zhenying-mo1'), (46, 'zhenying-ling1'), (47, 'zhenying_hun1'))}
# hình cấp sao, đúng như HeroUtils của game: vật phẩm 1-5 sao vàng, 6-10 đỏ, 11-15 xanh ngọc; tướng 1-5 lửa vàng, 6-8 lửa đỏ, từ 9 sao là huy hiệu
SAO = {q: ['kh', n] for q, n in (('1', 'Item/equip/star/TY_dxingxing_01'), ('2', 'Item/equip/star/TY_dxingxing_02'), ('3', 'Item/equip/star/TY_dxingxing_03'), ('0', 'Item/equip/star/TY_xxingxing_hui'),
                                 ('l1', 'Hero/SpriteFrame/GouYu/dgouyu_1'), ('l2', 'Hero/SpriteFrame/GouYu/dgouyu_2'), ('h1', 'Hero/SpriteFrame/GouYu/dgouyu_3'), ('h2', 'Hero/SpriteFrame/GouYu/dgouyu_4'), ('h3', 'Hero/SpriteFrame/GouYu/dgouyu_6'))}
VO = dict(sao=SAO, khung=KHUNG, nenbac=NENBAC, nenbv=NENBV, nenphe=NENPHE, huy=HUY)
CAT = {'beauty_hun_daqiao_bscs': 0.305}                                  # tranh trang phục này có dải trang trí thừa phía trên


def doi_gl(g, f):
    """Cho mọi hình của màn hình giả lập sự kiện đi qua f; trả về g."""
    for v in g['vp']:
        v[1] = f(v[1])
    for v in g.get('may', ()):
        v[1] = f(v[1])
    for _, L in g['nhom']:
        for e in L:
            for x in [e] + e['dot'] + [q for d in e['dot'] for t in d['tab'] for q in t['khoi']]:
                for n in ('ic', 'nen', 'bn', 'hinh'):
                    if x.get(n):
                        x[n] = f(x[n])
    return g


def lay_tep(k, can):
    """can: các [kiểu, tên] cần có -> {'kiểu:tên': tên tệp trong media}. Hình đã có thì dùng lại."""
    from PIL import Image
    os.makedirs(MEDIA, exist_ok=True)
    sp = {p.split('/')[-1]: p for p, t in k.goi('Spine') if t == 'sp.SkeletonData'}
    ra, vet, loi = {}, [], []

    def mot(x, lan=0):
        kieu, n = x
        khoa = kieu + ':' + n
        try:
            if kieu == 'nhac':
                p = k.tai('Music', n, 'cc.AudioClip')
                ten = os.path.basename(p)
                if not os.path.exists(MEDIA + '/' + ten):
                    shutil.copyfile(p, MEDIA + '/' + ten)
                return khoa, ten, None
            if kieu == 'tex':
                b, duong = n.split(':', 1) if ':' in n else ('comBundle', n)
                u, v = k.goi(b)[(duong, 'cc.Texture2D')]
                ten = '%s.%s.webp' % (u, v)
                if not os.path.exists(MEDIA + '/' + ten) or max(Image.open(MEDIA + '/' + ten).size) == 640:   # 640 là trần cũ, vẽ lại cho nét
                    im = Image.open(k.tai(b, duong, 'cc.Texture2D')).convert('RGBA')
                    im = im.crop(im.getchannel('A').getbbox() or (0, 0, *im.size))
                    im.thumbnail((1600, 1600) if n == NEN else (900, 900))
                    im.save(MEDIA + '/' + ten + '.tmp', 'WEBP', quality=88)
                    os.replace(MEDIA + '/' + ten + '.tmp', MEDIA + '/' + ten)
                return khoa, ten, None
            if kieu == 'dk':                                              # Danh Khí "loại_màu": khung nền + đá theo phẩm + ký hiệu của loại, như getEquipIcon của game
                ten = 'dk_%s.%s.webp' % (n, k.vers['Emperor'])
                if not os.path.exists(MEDIA + '/' + ten):
                    t, q = n.split('_')
                    nen_, da = [('bai', 'bai'), ('lv', 'lv'), ('lan', 'lan'), ('zi', 'zi'), ('cheng', 'cheng'), ('hong', 'hong'), ('jin', 'jin'), ('fen', 'fen'), ('cai', 'huan')][int(q)]
                    o = k.khung('comBundle', 'Item/quality/Emperor/mingqi_daojupinzhik_' + nen_)
                    for x, ty in ((k.khung('Emperor', 'SpriteFrame/equip/renhuang_mingqi_baoshi_' + da), 1.4), (k.khung('Emperor', 'SpriteFrame/equip/renhuang_mingqi_tuan_%02d' % int(t)), 1.45)):
                        x = x.resize((round(x.width * ty), round(x.height * ty)), Image.Resampling.LANCZOS)
                        o.alpha_composite(x, ((o.width - x.width) // 2, (o.height - x.height) // 2))
                    o = o.crop((14, 14, o.width - 14, o.height - 14))                     # bỏ viền mờ quanh khung cho hình to hơn
                    o.save(MEDIA + '/' + ten + '.tmp', 'WEBP', quality=90)
                    os.replace(MEDIA + '/' + ten + '.tmp', MEDIA + '/' + ten)
                return khoa, ten, None
            if kieu == 'bp':                                              # mảnh Binh Pháp "bộ_mảnh_phẩm": hình mảnh + khung phẩm xoay theo mảnh, như PB_WarpathItem của game
                ten = 'bp_%s.%s.webp' % (n, k.vers['comBundle'])
                if not os.path.exists(MEDIA + '/' + ten):
                    b, m, q = n.split('_')
                    im = k.khung('comBundle', 'Item/warpathIcon/zhanyi_%s_%s' % (b, m))
                    kh = k.khung('comBundle', 'Item/quality/' + {'1': 'TY_zykuang_lv', '2': 'TY_zykuang_lan', '3': 'TY_zykuang_zi', '4': 'TY_zykuang_cheng', '5': 'TY_zhanyi_hong', '8': 'TY_zykuang_wushuang'}[q])
                    kh = kh.rotate({'1': -90, '2': 180, '3': 90, '4': 0}[m], expand=True)
                    o = Image.new('RGBA', (max(im.width, kh.width), max(im.height, kh.height)))
                    for x in (im, kh):
                        o.alpha_composite(x, ((o.width - x.width) // 2, (o.height - x.height) // 2))
                    o.save(MEDIA + '/' + ten + '.tmp', 'WEBP', quality=90)
                    os.replace(MEDIA + '/' + ten + '.tmp', MEDIA + '/' + ten)
                return khoa, ten, None
            if kieu == 'kh':
                b, duong = n.split(':', 1) if ':' in n else ('comBundle', n)
                ten = 'kh_%s%s.%s.webp' % (b + '-' if ':' in n else '', duong.split('/')[-1], k.vers[b])
                if not os.path.exists(MEDIA + '/' + ten):
                    im = k.khung(b, duong)
                    im.save(MEDIA + '/' + ten + '.tmp', 'WEBP', quality=90)
                    os.replace(MEDIA + '/' + ten + '.tmp', MEDIA + '/' + ten)
                return khoa, ten, None
            if kieu == 'tl':
                ten = 'tl_%s.webp' % n
                if not os.path.exists(MEDIA + '/' + ten):
                    im = Image.open(tailieu.KHO + '/anh/' + n).convert('RGB')
                    im.thumbnail((900, 900))
                    im.save(MEDIA + '/' + ten + '.tmp', 'WEBP', quality=84)
                    os.replace(MEDIA + '/' + ten + '.tmp', MEDIA + '/' + ten)
                return khoa, ten, None
            p = sp[n]
            if kieu == 'hc':                                              # hoạt cảnh: xương + bản đồ mảnh gói vào .bin, hình mảnh vào .webp
                ten = 'hc_%s.%s.%s' % (n, k.goi('Spine')[(p, 'sp.SkeletonData')][1], k.goi('Spine')[(p, 'cc.Texture2D')][1])
                f = MEDIA + '/' + ten
                if not os.path.exists(f + '.bin') or not os.path.exists(f + '.webp'):
                    x, a, h = (k.tai('Spine', p, t) for t in ('sp.SkeletonData', 'cc.Asset', 'cc.Texture2D'))
                    Image.open(h).convert('RGBA').save(f + '.tmp', 'WEBP', quality=88)
                    os.replace(f + '.tmp', f + '.webp')
                    a = open(a, 'rb').read()
                    kho.ghi(f + '.bin', gzip.compress(len(a).to_bytes(4, 'big') + a + open(x, 'rb').read(), 9, mtime=0))
                return khoa, ten, None
            u, v = k.goi('Spine')[(p, 'sp.SkeletonData')]
            u2, v2 = k.goi('Spine').get((p, 'cc.Texture2D'), ('', ''))
            ten = 'sp4_%s.%s.%s.webp' % (n, v, v2)
            if os.path.exists(MEDIA + '/' + ten):
                return khoa, ten, None
            return khoa, ten, ((k.tai('Spine', p, 'sp.SkeletonData'), k.tai('Spine', p, 'cc.Asset'), k.tai('Spine', p, 'cc.Texture2D')), MEDIA + '/' + ten, CAT.get(n, 0))
        except Exception as e:
            if lan < 3 and not isinstance(e, KeyError):                       # tải hụt giữa chừng: nghỉ một chút rồi tải lại (KeyError là game không có tệp đó)
                time.sleep(2 + 4 * lan)
                return mot(x, lan + 1)
            loi.append('%s: %s' % (khoa, repr(e)[:120]))
            return khoa, None, None
    with ThreadPoolExecutor(10) as ex:
        for khoa, ten, v in ex.map(mot, can):
            if v:
                vet.append((khoa, ten, v))
            elif ten:
                ra[khoa] = ten
    if vet:
        bao('Đang vẽ %d mô hình' % len(vet))
        with ProcessPoolExecutor(min(4, max(1, (os.cpu_count() or 2) // 2))) as ex:
            for (khoa, ten, _), e in zip(vet, ex.map(ve, [v for _, _, v in vet])):
                if e:
                    loi.append(khoa + ': ' + e)
                else:
                    ra[khoa] = ten
    return ra, loi


def anh_hong(ten):
    """Lý do một tệp hình không dùng được, None là hình lành."""
    from PIL import Image
    try:
        with Image.open(MEDIA + '/' + ten) as im:
            im.load()
            a = im.convert('RGBA').getchannel('A')
    except Exception as e:
        return 'không mở được (%s)' % type(e).__name__
    return 'hình trống' if min(a.size) < 8 or a.getextrema()[1] < 40 else None


def soat_tep(ra):
    """Mở thử mọi hình sắp đăng: tệp hỏng hoặc trống thì xoá và bỏ khỏi danh sách; trả về các khoá bị bỏ."""
    def mot(x):
        khoa, ten = x
        for t in (ten + '.webp',) if khoa.startswith('hc:') else (ten,) if ten.endswith('.webp') else ():
            ly = anh_hong(t)
            if ly:
                return khoa, t, ly
    with ThreadPoolExecutor(6) as ex:
        hong = [x for x in ex.map(mot, list(ra.items())) if x]
    for khoa, t, _ in hong:
        ra.pop(khoa)
        if os.path.exists(MEDIA + '/' + t):
            os.remove(MEDIA + '/' + t)
    return hong


def lay_chuan(k, can):
    """lay_tep rồi soát từng hình; hình hỏng được lấy lại một lần, vẫn hỏng thì coi như thiếu để không đăng hình sai."""
    ra, loi = lay_tep(k, can)
    hong = soat_tep(ra)
    if hong:
        lai = {x[0] for x in hong}
        for p in {kho.DL + '/goc'}:                                       # tệp gốc tải về có thể chính là tệp hỏng
            shutil.rmtree(p, ignore_errors=True)
        r2, l2 = lay_tep(k, [x for x in can if ':'.join(x) in lai])
        hong = soat_tep(r2)
        ra.update(r2)
        loi += l2 + ['%s: %s' % (x[0], x[2]) for x in hong]
    return ra, loi


# ---- so sánh
def vet_the(t):
    return dict(ten=t['ten'], nhan=t['nhan'], kn=hashlib.md5(json.dumps([[q['loai'], q['ten'], [b[1] for b in q['bac']]] for q in t['kynang'] if not q.get('tl')], ensure_ascii=False).encode()).hexdigest()[:10],
                nk=sorted(q['loai'] for q in t['kynang'] if not q.get('tl')), h=[x['f'][1] for x in t['hinh']], g=[x['ten'] for x in t['giong'] if x['f']],
                sk={x['id']: x['hien'] for x in t.get('skin', ())})


def so_sanh(cu, moi):
    """Hai bộ {khoá: thẻ/vết} -> danh sách thay đổi [khoá, tên, loại, việc]."""
    o = []
    for k, t in moi.items():
        c = cu.get(k)
        if c is None:
            if not t['hien']:
                o.append([k, t['ten'], t['loai'], 'Món mới'])
            else:
                o.append([k, t['ten'], t['loai'], 'Đã mở'])
            continue
        cu_sk = c['vet'].get('sk')
        for x in t.get('skin', ()) if cu_sk is not None and c['hien'] else ():
            if x['id'] not in cu_sk or x['hien'] and not cu_sk[x['id']]:
                o.append([k, '%s (%s)' % (x['ten'], t['ten']), t['loai'], 'Trang phục ra mắt' if x['hien'] else 'Trang phục mới'])
        if t['hien']:
            if not c['hien']:
                o.append([k, t['ten'], t['loai'], 'Đã mở'])
            continue
        v, w = vet_the(t), c['vet']
        if v['ten'] != w['ten'] and not phathien.HAN.search(w['ten']):
            o.append([k, t['ten'], t['loai'], 'Đổi tên (trước là %s)' % w['ten']])
        if set(v['h']) - set(w['h']) and c.get('co_tep', True):
            o.append([k, t['ten'], t['loai'], 'Có thêm hình'])
        if set(v['g']) - set(w['g']) and c.get('co_tep', True):
            o.append([k, t['ten'], t['loai'], 'Có thêm giọng nói'])
        if v['kn'] != w['kn']:
            them = [x for x in v['nk'] if x not in w['nk']]
            o.append([k, t['ten'], t['loai'], 'Có thêm ' + ', '.join(them) if them else 'Đổi nội dung kỹ năng'])
    return o


def ten_vat_pham(T):
    return {r['id']: phathien.chu(r['name']) for r in kho.hang(T, 'Item_ItemBase')}


def cap_nhat(k=None, goc=None, ngay=None, ngay_goc=None, bat_buoc=False):
    k = k or kho.Kho()
    bao('Đang hỏi máy chủ game')
    k.tim()
    so = kho.doc(SO, {}) or {}
    tl = tailieu.lay()
    ban = {b: k.vers.get(b) for b in GOI}
    ban['tailieu'], ban['dt'] = tl.get('vet'), k.dt
    ngay = ngay or time.strftime('%Y-%m-%d')
    code = ma_nguon()
    if so and not bat_buoc and so.get('ban') == ban and so.get('code') == code and os.path.exists(TRANG):
        bao('Không có gì mới', False)
        return []
    bao('Đang đọc dữ liệu mới')
    h, T = k.cau_hinh_gop()
    R = rieng()
    tep = {b: sorted(k.goi(b)) for b in GOI[1:]}
    d = phathien.Do(T, R, tep, tl)
    the = d.tat_ca()
    vp = ten_vat_pham(T)
    if not the or not any(not t['hien'] for t in the.values()):
        raise RuntimeError('Dữ liệu game đổi cấu trúc, chưa đọc được. Trang giữ bản cũ.')
    ls, vua = so.get('lich_su', []), so.get('vua_mo', {})
    cu, vpcu, lecu = so.get('the'), set(so.get('vp', [])), so.get('le')
    if cu is None and goc:                                                # lần đầu: lấy bản cấu hình cũ làm mốc so sánh
        T0 = kho.bang(open(goc, 'rb').read())
        cu = {x: dict(hien=t['hien'], vet=vet_the(t), co_tep=False) for x, t in phathien.Do(T0, R, None, tl).tat_ca().items()}
        vpcu = set(ten_vat_pham(T0))
        for x in cu:
            so.setdefault('dau', {})[x] = ngay_goc
    le = d.le_tep()
    doi = []
    chi_ma = bool(so.get('code')) and so['code'] != code and so.get('ban') == ban         # chỉ sửa chương trình, game không đổi: không ghi nhật ký
    if cu is not None and not chi_ma:
        doi = so_sanh(cu, the)
        vpm = sorted({vp[i] for i in vp if i not in vpcu and vp[i]}) if vpcu else []
        lem = [x for x in le if lecu is not None and x not in lecu]
        if doi or vpm or lem:
            ls.insert(0, dict(ngay=ngay, ban=h, doi=doi, vatpham=vpm[:200], le=len(lem)))
        for x, _, _, v in doi:
            if v == 'Đã mở':
                vua[x] = ngay
    dau = so.setdefault('dau', {})
    for x in the:
        dau.setdefault(x, ngay)
    thu_tu = {x: i for i, (x, _) in enumerate(phathien.LOAI)}
    ds = sorted(the.values(), key=lambda t: (t['mi'], thu_tu.get(t['loai'], 99), t['tt']))
    sk = {t['sukien'].lower(): t['khoa'] for t in ds if t['sukien']}
    ve_, thay = [], set()
    for _, tenve, s in d.ve():
        if s.lower() not in thay:
            thay.add(s.lower())
            ve_.append([s, tenve, sk.get(s.lower())])
    dau_ve = next((i for i, x in enumerate(ve_) if x[2] and not the[x[2]]['hien']), len(ve_))
    ngay_ban = so.get('ngay_ban', ngay) if so.get('cauhinh') == h else ngay

    def can_co(L):
        o = []
        for t in L:
            if t.get('gl'):
                doi_gl(t['gl'], lambda x: (o.append(x) if x else None, x)[1])
            for t in [t] + t.get('skin', []):
                o += [x['f'] for x in t['hinh']] + [['hc', x['f'][1]] for x in t['hinh'] if x['f'][0] == 'sp'] + [g['f'] for g in t['giong'] if g['f']] + [q['icon'] for q in t['kynang'] if q['icon']] + [a for q in t['kynang'] for a in q.get('anh', []) if a] + list(t.get('vt', {}).values()) + list(t.get('htt', {}).values()) + ([t['nen']] if t.get('nen') else [])
        return o

    def ghi_trang(m, loi):
        F = lambda f: m.get(':'.join(f)) if f else None
        L = []
        for t in ds:
            t = json.loads(json.dumps(t))
            sk_ = t.get('skin', [])
            ma_ = lambda x: {F(g['f']).split('.')[1] for g in x['giong'] if F(g['f'])}
            for x_ in [x for x in sk_ if x['ten'].startswith('Trang phục chưa') and not x['hinh']]:    # bộ giọng lẻ dùng chung tệp với một trang phục đã có tên: chính là nó
                c = next((y for y in sk_ if not y['ten'].startswith('Trang phục chưa') and ma_(y) & ma_(x_)), None)
                if c:
                    c['giong'] += [dict(g, ten=g['ten'] + ' (bản khác)') for g in x_['giong']]
                    sk_.remove(x_)
            for x_ in [t] + t.get('skin', []):
                x_['hinh'] = [dict(f=F(x['f']), ten=x['ten'], **({'hc': F(['hc', x['f'][1]])} if x['f'][0] == 'sp' and F(['hc', x['f'][1]]) else {})) for x in x_['hinh'] if F(x['f'])]
                x_['giong'] = [dict(f=F(x['f']), ten=x['ten'], loi=x['loi']) for x in x_['giong'] if F(x['f']) or x['loi']]
                bv, co_ = {}, set()                                          # hai tên tệp cùng một nội dung (mã bản giống nhau): giữ một, lấy lời nếu có
                for g in x_['giong']:
                    if g['f'] and g['f'].split('.')[1] in bv:
                        c = bv[g['f'].split('.')[1]]
                        c['loi'] = c['loi'] or g['loi']
                        co_.add(id(g))
                    elif g['f']:
                        bv[g['f'].split('.')[1]] = g
                x_['giong'] = [g for g in x_['giong'] if id(g) not in co_]
                nguyen = {g['ten'] for g in x_['giong']}
                for g in x_['giong']:
                    if g['ten'].endswith(' (bản khác)') and g['ten'][:-11] not in nguyen:
                        g['ten'] = g['ten'][:-11]
                for q in x_['kynang']:
                    q['icon'] = F(q['icon'])
                    if 'anh' in q:
                        q['anh'] = [F(a) for a in q['anh']]
                for v_ in ('vt', 'htt'):
                    if x_.get(v_):
                        x_[v_] = {n: F(f) for n, f in x_[v_].items() if F(f)}
                if x_.get('nen'):
                    x_['nen'] = F(x_['nen'])
            if t.get('gl'):
                doi_gl(t['gl'], F)
            t.update(dau=dau[t['khoa']], mo=vua.get(t['khoa']) if t['hien'] else None)
            L.append(t)
        kho.ghi(TRANG, json.dumps(dict(ngay=ngay_ban, ban=h, tao=int(time.time()), nen=F(['tex', NEN]), vo={a: {q: F(f) for q, f in b.items() if F(f)} for a, b in VO.items()}, loai=[list(x) for x in phathien.LOAI], menu=[[g, n, [[m, x] for m, x, _ in L]] for g, n, L in phathien.MENU], the=L, ve=ve_[dau_ve:], lich_su=ls[:60],
                                       le=[dict(kieu=x[0], ten=x[1].split('/')[-1], f=F(x)) for x in le if F(x)], thieu=len(loi)), ensure_ascii=False))
    # đợt 1: món chưa ra hoặc vừa ra, hiện trang ngay; đợt 2: phần còn lại
    uu = [t for t in ds if not t['hien'] or t['khoa'] in vua]
    m, loi = {}, []
    for L in ([f for b in VO.values() for f in b.values()] + can_co(uu) + le + [['tex', NEN]], can_co([t for t in ds if t not in uu])):
        L = [list(x) for x in dict.fromkeys(tuple(x) for x in L) if ':'.join(x) not in m]
        bao('Đang tải %d hình và giọng nói' % len(L))
        m2, l2 = lay_chuan(k, L)
        m.update(m2)
        loi += l2
        ghi_trang(m, loi)
    so.update(ban=ban, code=code, cauhinh=h, ngay_ban=ngay_ban, lich_su=ls, vua_mo=vua, le=le, vp=sorted(vp), the={x: dict(hien=t['hien'], vet=vet_the(t)) for x, t in the.items()})
    if loi:                                                               # còn hình chưa tải được: lần sau làm lại, không coi là xong
        so['ban'] = {}
    kho.ghi(SO, json.dumps(so, ensure_ascii=False))
    kho.ghi(kho.DL + '/loi_tai.txt', '\n'.join(loi))
    don(k, h)
    if not loi:
        for p in glob.glob(kho.DL + '/goc/*'):                            # tệp gốc đã đổi thành hình của trang, không cần giữ
            os.remove(p)
    bao('Có %d thay đổi' % len(doi) if doi else 'Không có gì mới', False)
    return doi


def don(k, h):
    """Giữ 3 tệp cấu hình gần nhất và danh mục gói của bản đang dùng."""
    f = sorted(glob.glob(kho.DL + '/cauhinh/*.bin'), key=os.path.getmtime)
    for p in f[:-3]:
        if h not in p:
            os.remove(p)
    for p in glob.glob(kho.DL + '/goi/*.json'):
        b, v = os.path.basename(p)[:-5].split('.', 1)
        if k.vers.get(b) != v and not (b == 'dt' and v.split('.')[-1] == str(k.dt)):
            os.remove(p)


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('--goc')
    a.add_argument('--ngay-goc')
    a.add_argument('--ngay')
    a.add_argument('--bat-buoc', action='store_true')
    a = a.parse_args()
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(kho.DL, exist_ok=True)
    khoa = open(kho.DL + '/khoa', 'a+b')
    try:                                                                  # mỗi lúc chỉ một lần cập nhật
        import msvcrt
        khoa.seek(0)
        msvcrt.locking(khoa.fileno(), msvcrt.LK_NBLCK, 1)
    except ImportError:
        pass
    except OSError:
        print('Đang có lần cập nhật khác chạy.')
        sys.exit(0)
    try:
        r = cap_nhat(goc=a.goc, ngay=a.ngay, ngay_goc=a.ngay_goc, bat_buoc=a.bat_buoc)
        print(len(r), 'thay đổi')
    except Exception as e:
        bao('', False, 'Chưa cập nhật được: %s' % (str(e) or repr(e))[:200])
        raise
