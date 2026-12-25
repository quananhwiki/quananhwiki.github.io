# -*- coding: utf-8 -*-
"""Dò món chưa ra mắt trong dữ liệu game.

Quy tắc chung: kỹ năng đã có trong bảng kỹ năng nhưng chưa có vật phẩm nào ĐANG HIỆN dùng tới nó -> món chưa ra.
Mỗi loại (thần thú, yêu linh, tướng...) có một hàm trả về {khoá: thẻ}; thẻ có cả của món đã mở để biết món nào vừa mở.
Tên lấy từ bảng của game trước; chỉ khi game chưa có tên mới dùng ten_rieng.json.
"""
import difflib
import re

import tailieu
from kho import hang
from chiendau import ChienDau
from tinhnang import TinhNang
from sukien import SuKienMixin

HAN = re.compile('[\u4e00-\u9fff]')
DICH = [('基础攻击', 'Tấn công cơ bản '), ('基础生命', 'HP cơ bản '), ('伤害加成', 'Tăng Sát Thương '), ('普攻', 'Công Thường'),
        ('对敌方单体造成攻击力100%的伤害。', 'Gây Sát Thương bằng 100% Công lên 1 mục tiêu địch')]
LOAI = [('thu', 'Thần Thú'), ('yl', 'Yêu Linh'), ('tuong', 'Võ Tướng'), ('cn', 'Cẩm Nang'), ('bv', 'Báu Vật'), ('nt', 'Ấn Thụ'),
        ('nh', 'Nhân Hoàng'), ('km', 'Kỳ Mưu'), ('tv', 'Thần Võ'), ('cv', 'Tàng Phẩm'), ('cm', 'Chiến Mã'), ('bc', 'Bảo Châu'), ('tb', 'Trang Bị'), ('tn', 'Tính Năng'), ('nc', 'Nhân Vật Chính'), ('quai', 'Quái'), ('khac', 'Khác')]
# menu của wiki xếp y như game: 5 nút dưới màn hình chính, công trình trong Thành Chính, thẻ trong trang Võ Tướng. Tên lấy từ bộ chữ của game.
# Riêng nhóm công trình trong Thành Chính đặt là 'Tính Năng' theo ý chủ trang.
# (mã nút, tên nút, [(mã mục, tên mục, [loại | loại/nhóm | mã trang])])
MENU = [
    ('vt', 'Võ Tướng', [('tuong', 'Võ Tướng', ['tuong']), ('boiduong', 'Bồi Dưỡng', ['tn:captuong', 'tn:thanbinh']), ('thanlien', 'Thần Liên', ['tn:thanlien']),
                        ('trangbi', 'Trang Bị', ['tb/Trang Bị', 'tb/Hổ Phù', 'tb/Tướng Ấn', 'bv']), ('camnang', 'Cẩm Nang', ['tn:khocamnang', 'cn']), ('trangsuc', 'Trang Sức', ['tb/Binh Pháp', 'tb/Bảo Thạch']),
                        ('tangpham', 'Tàng Phẩm', ['cv']), ('xeptran', 'Xếp Trận', ['tn:tranhinh'])]),
    ('tc', 'Tính Năng', [('nhanvat', 'Nhân Vật Chính', ['nc:tinhchau', 'tn:quanchuc', 'nc']), ('sonhai', 'Sơn Hải Linh Quyển', ['tn:sonhaikinh', 'thu']), ('linhtrach', 'Linh Trạch', ['yl', 'tb/Linh Khí']),
                           ('thanvo', 'Thần Võ', ['tn:thanvo', 'tv']), ('tinhdo', 'Tinh Đồ', ['tn:tinhdo']), ('ngocty', 'Ngọc Tỷ', ['tn:ngocty', 'tn:phulinh', 'tn:minhvan', 'tn:dinh', 'tn:dongan', 'nt']),
                           ('tangthucac', 'Tàng Thư Các', ['tn:giasach', 'km']), ('nhanhoang', 'Nhân Hoàng', ['nh', 'tb/Danh Khí']), ('quandoan', 'Quân Đoàn', ['tn:quandoan']), ('aocanh', 'Ảo Cảnh', ['tn:cauca']),
                           ('phonghoadai', 'Phong Hỏa Đài', ['tn:cuuchau'])]),
    ('td', 'Trú Địa', [('dinhphu', 'Dinh Phủ', ['tn:dinhphu']), ('thanthu', 'Thần Thụ', ['tn:thanthu', 'tn:hoachung']), ('haokiet', 'Hào Kiệt Thư', ['tn:haokiet', 'tn:thanbinhthu']), ('tangbaocac', 'Tàng Bảo Các', ['tn:giamdinh'])]),
    ('cc', 'Chinh Chiến', [('chiendau', 'Chiến Đấu', ['tn:satthuong', 'tn:thuoctinh', 'tn:hieuung']), ('sukien', 'Sự Kiện', ['tn:sukien']), ('quai', 'Quái', ['quai'])]),
    ('kh', 'Khác', [('chuamo', 'Chưa mở trong game', ['cm', 'bc']), ('khac', 'Chưa rõ loại', ['khac'])])]
SAO05 = ['%d sao' % i for i in range(6)]
CAP6 = ['Cấp %d' % i for i in range(1, 7)]
SAO_YL = ['%d sao' % i for i in (0, 3, 6, 9, 12, 15)]
SAO_NT = ['%d sao' % i for i in range(1, 6)] + ['Thức tỉnh %d' % i for i in range(1, 6)]
SAO_BV = ['0 sao', '3 sao', '5 sao']
# phẩm chất trong game: tên theo màu như túi đồ của game (Trân Phẩm: mô tả Cẩm Nang; 10 mới chỉ có ở Ngọc Tỷ)
PHAM = {0: 'Trắng', 1: 'Lục', 2: 'Lam', 3: 'Tím', 4: 'Cam', 5: 'Đỏ', 8: 'Vô Song', 9: 'Trân Phẩm', 10: 'Trân Phẩm'}
TUONG = {47: 'Hồn tướng', 46: 'Linh tướng', 45: 'Ma tướng', 44: 'Thần tướng', 40: 'Tướng Vô Song', 14: 'Tướng Truyền Thuyết', 13: 'Tướng Hiếm', 12: 'Tướng Phi Phàm', 11: 'Tướng Trác Việt', 10: 'Tướng Thường'}
PHE = {'41': 'Tướng Ngụy', '42': 'Tướng Thục', '43': 'Tướng Ngô', '44': 'Thần tướng', '45': 'Ma tướng', '46': 'Linh tướng', '47': 'Hồn tướng'}
NHOM_TB = ['Trang Bị', 'Hổ Phù', 'Tướng Ấn', 'Binh Pháp', 'Bảo Thạch', 'Linh Khí', 'Danh Khí']
BO_PHAN = {'1': 'Vũ khí', '2': 'Áo giáp', '3': 'Mũ', '4': 'Giày'}
PHU_KIEN = {'1': 'Khuyên Tai', '2': 'Nhẫn', '3': 'Vòng tay', '4': 'Dây chuyền'}
PHAM_HP = {'1': 'Lục', '2': 'Lam', '3': 'Tím', '4': 'Cam', '5': 'Đỏ', '6': 'Vô Song'}
NGHE = {'1': 'Hổ Vệ', '2': 'Tiên Phong', '3': 'Mưu Sĩ', '4': 'Phương Sĩ'}


def chu(s):
    s = re.sub(r'<[^>]+>', '', s or '').replace('√', ',').replace('\xa0', ' ')
    for a, b in DICH:
        s = s.replace(a, b)
    return re.sub(r'[ \t]+', ' ', s).strip(' &')


class Do(ChienDau, TinhNang, SuKienMixin):
    _chu = staticmethod(chu)

    def __init__(self, T, rieng=None, tep=None, tl=None):
        self.TL = tl or {}
        """T: các bảng; rieng: ten_rieng.json; tep: {tên gói: tập (đường dẫn, loại)} để biết món nào có ảnh, giọng."""
        self.T, self.R, self.tep = T, rieng or {}, tep or {}
        self.sk = {r['ID']: r for r in hang(T, 'Skill_SkillTable')}
        self.the = {}
        self.dung_tep = set()
        self.tt_ = {}
        self.goc_hinh = {}
        self.nhac = {}
        for p, t in self.tep.get('Music', ()):
            if t == 'cc.AudioClip':
                self.nhac.setdefault(p.split('/')[-1], p)
        self.hinhsp = {}
        for p, t in self.tep.get('Spine', ()):
            if t == 'sp.SkeletonData':
                self.hinhsp.setdefault(p.split('/')[-1], p)
        self.anh = {p for p, t in self.tep.get('comBundle', ()) if t == 'cc.Texture2D'}
        for b in ('YaoLing', 'JadeSeal'):                                      # hai gói này giữ tranh lớn riêng
            self.anh |= {b + ':' + p for p, t in self.tep.get(b, ()) if t == 'cc.Texture2D' and p.startswith('Texture/')}
        self.loi = {r['musicName']: chu(r['talk']) for r in self._het('Wordshow_Linepresentation')}
        self.items_name = {r['id']: chu(r['name']) for r in self._het('Item_ItemBase')}

    def _het(self, ten):
        import csv
        import io
        return [r for r in csv.DictReader(io.StringIO(self.T.get(ten, ''))) if r][1:]

    # ---- mảnh ghép của thẻ
    def nhom(self, ma, ktu):
        """{nhóm: [mã kỹ năng theo cấp]} của một loại kỹ năng."""
        out = {}
        for i, r in self.sk.items():
            m = re.fullmatch(ma, i)
            if m and (not ktu or re.search(ktu, r['KeywordDesc'] or '', re.I)):
                out.setdefault(m.group(1), []).append(i)
        return {k: sorted(v) for k, v in out.items()}

    def kn(self, loai, ids, nhan=None, moi_bac=False, tab='kynang', ghichu=''):
        if not ids:
            return None
        L = [chu(self.sk[i]['Desc']) for i in ids]
        nhan = nhan if nhan and len(nhan) == len(L) else ['Bậc %d' % (i + 1) for i in range(len(L))]
        ten = chu(self.sk[ids[-1]]['Name'])
        return dict(ten='' if HAN.search(ten) or ten == '0' else ten, loai=loai, bac=[list(x) for x in zip(nhan, L)], moi=moi_bac, tab=tab, ghichu=ghichu,
                    icon=self.tex('Skill/SkillIcon/' + ids[0], 'Skill/SkillIcon/' + ids[0][:-1] + '0', 'Skill/SkillIcon/' + ids[0][:-2] + '00'))

    def tex(self, *ps):
        for p in ps:
            if p in self.anh:
                self.dung_tep.add(p.split('/')[-1])
                return ['tex', p]
        return None

    def sp(self, n):
        if n and n in self.hinhsp:
            self.dung_tep.add(n)
            return ['sp', n]
        return None

    def giong(self, n, ten=None, loi=''):
        t = self.loi.get(n, '') or loi
        if n not in self.nhac and not t:
            return None
        self.dung_tep.add(n)
        return dict(ten=ten or n, loi=t, f=['nhac', self.nhac[n]] if n in self.nhac else None)

    def them(self, khoa, hien, ten, kynang, hinh=(), giong=(), phu='', nhan='', cancu='', sk='', dd=''):
        r = self.R.get(khoa, {})
        co_bang = bool(ten)
        nhan = 'chac' if co_bang else r.get('nhan') or nhan or 'chua'
        ds = []
        for h, c in list(hinh) + [(self.sp(n), c) for n, c in r.get('mo_hinh', [])]:
            if h and h not in [x['f'] for x in ds]:
                ds.append(dict(f=h, ten=c))
        self.the[khoa] = dict(khoa=khoa, loai=khoa.split(':')[0], hien=hien, ten=ten or r.get('ten') or 'Chưa rõ tên', phu=r.get('phu') or phu,
                              sukien=r.get('su_kien') or sk, nhan=nhan, cancu=r.get('can_cu') or (cancu if co_bang or nhan != 'chua' else 'mới có kỹ năng, chưa thấy tên'),
                              dacdiem=dd, kynang=[k for k in kynang if k and k['bac']], hinh=ds, giong=[g for g in giong if g])

    def cs(self, s):
        """'1:1:150#1:3:1500' -> 'Toàn đội: Công +150, HP +1500'."""
        if not hasattr(self, '_tt'):
            self._tt = {r['id']: (chu(r['name']), r['PercentageType']) for r in hang(self.T, 'Attribute_Attribute')}
        o, doi = [], set()
        for a in (s or '').split('#'):
            p = a.split(':')
            if len(p) == 3 and p[1] in self._tt and p[2] not in ('0', ''):
                n, kieu = self._tt[p[1]]
                doi.add(p[0])
                o.append('%s +%s' % (n, '%g%%' % (int(p[2]) / 100) if kieu != '1' else p[2]))
        return ('Toàn đội: ' if doi == {'1'} else '') + ', '.join(o) if o else ''

    @staticmethod
    def o(loai, bac, ten='', moi=True, icon=None):
        bac = [x for x in bac if x[1]]
        return dict(ten=ten, loai=loai, bac=bac, moi=moi, tab='kynang', ghichu='', icon=icon) if bac else None

    def mon(self, s):
        """'2:110033:50#7:440905:1' -> [('Tinh Hồn Sa', 50), ('thẻ Vương Nguyên Cơ 5 sao', 1)]"""
        if not hasattr(self, '_dst'):
            self._dst = {r['id']: r for r in hang(self.T, 'Hero_HeroBase')}
        o = []
        for p in (s or '').split('#'):
            p = p.split(':')
            if len(p) != 3 or not p[2].isdigit() or not int(p[2]):
                continue
            if p[0] == '7' and p[1] in self._dst:
                t = 'thẻ %s %s sao' % (chu(self._dst[p[1]]['name']), self._dst[p[1]]['star'])
            elif p[0] in ('9', '10', '52', '57', '58', '82'):
                t = 'mảnh'
            elif p[0] == '76':
                t = 'ấn cùng loại 1 sao'
            else:
                t = chu(self.items_name.get(p[1])) or 'vật phẩm ' + p[1]
            o.append((t, int(p[2])))
        return o

    @staticmethod
    def ghi_mon(o):
        return ' + '.join('%d %s' % (n, t) if t[:4] in ('mảnh', 'thẻ ', 'ấn c') or t.endswith('bất kỳ') else '%s ×%s' % (t, format(n, ',').replace(',', '.')) for t, n in o)

    def gon(self, R, buoc=10):
        """[(cấp đạt được, [(món, số)])] -> bảng gọn: các cấp liền nhau cùng loại món, cùng đoạn `buoc` cấp thì gộp một dòng và cộng tổng."""
        g = []
        for c, m in sorted(R):
            if not m:
                continue
            k = ((c - 1) // buoc, tuple(t for t, _ in m))
            if not g or g[-1][0] != k:
                g.append([k, c, c, [0] * len(m), m, True])
            g[-1][2] = c
            g[-1][3] = [a + n for a, (_, n) in zip(g[-1][3], m)]
            g[-1][5] = g[-1][5] and m == g[-1][4]
        o = []
        for (_, ten), a, b, tong, m, deu in g:
            t = self.ghi_mon(zip(ten, tong))
            o.append(['Cấp %d' % a if a == b else 'Cấp %d–%d' % (a, b), t if a == b else 'mỗi cấp %s (cả đoạn: %s)' % (self.ghi_mon(m), t) if deu else 'cả đoạn: ' + t])
        return o

    def xep(self, khoa, hang_=None, tt=0):
        """Ghi bậc và thứ tự ra mắt trong bậc."""
        self.tt_[khoa] = (None if hang_ in (None, '') else int(hang_), tt)

    def duyen(self, bang, cot):
        """{mã món: [[tên duyên + cấp, chỉ số, các mã]]}"""
        o = {}
        for r in hang(self.T, bang):
            ma = [x.split(':')[0] for x in r[cot].split('#') if x]
            for m in ma:
                o.setdefault(m[:-3] + '000' if cot == 'trammel' else m, []).append((chu(r['name']), int(r['level'] or 0), self.cs(r['attr']), [x[:-3] + '000' if cot == 'trammel' else x for x in ma]))
        return o

    def the_duyen(self, D, m, ten):
        L = sorted(D.get(m, []))
        ban = lambda ds: ', '.join(ten[x] for x in ds if x != m and x in ten)
        return self.o('Duyên', [['%s cấp %d' % (n, c) if c else n, a + (' & Cùng với: ' + ban(ds) if ban(ds) and c in (0, 1) else '')] for n, c, a, ds in L])

    # ---- từng loại
    def thu(self):
        dung, bangten = set(), {}
        hien = {r['model_id']: r['isshow'] != '0' for r in hang(self.T, 'DivineBeast_DivineBeast')}
        ten = {r['model_id']: r for r in hang(self.T, 'DivineBeast_DivineBeast')}
        for r in hang(self.T, 'DivineBeast_DivineBeastRes'):
            for i in re.findall(r'\d+', r['passiveskill'] + '#' + r['Actionskills']):
                if len(i) == 6 and hien.get(r['model_id'], True):
                    dung.add(i[:3])
                bangten.setdefault(i[:3], ten.get(r['model_id']))
        for r in ten.values():
            if re.fullmatch(r'1[01]\d{4}', r['skill_id']) and r['skill_id'][:3] < '114':          # đời đầu (100-113): kỹ năng ghi thẳng ở bảng chính
                bangten.setdefault(r['skill_id'][:3], r)
                if r['isshow'] != '0':
                    dung.add(r['skill_id'][:3])
        manh = {r['id']: chu(r['name']) for r in hang(self.T, 'Item_BeastPieces')}
        D, tenm, sao = self.duyen('DivineBeast_BeastTrammel', 'trammel'), {m: chu(r['name']) for m, r in ten.items()}, {}
        for r in hang(self.T, 'DivineBeast_DivineBeast'):
            sao.setdefault(r['model_id'], []).append(['%d sao' % int(r['star_rating'] or 0), self.cs(r['attr'])])
        thu_bb = {r['id']: r for r in hang(self.T, 'DivineBeast_DivineBeast')}
        thu_manh = {}
        for r in hang(self.T, 'DivineBeast_DivineBeast'):
            mid = r['model_id']
            star = int(r['star_rating'] or 0)
            for c, k in (('unlock_cost', 'mo_khoa'), ('cost', star + 1)):
                v = r.get(c, '0')
                if v and v != '0' and ':' in v:
                    thu_manh.setdefault(mid, {})[k] = thu_manh.get(mid, {}).get(k, 0) + int(v.split(':')[-1])
        thu_bac = {}
        # mảnh trừ theo từng bước ở BeastGrade (mỗi sao 10 bước); cột cost của DivineBeast game chỉ dùng để biết đã tối đa chưa
        for r in hang(self.T, 'DivineBeast_BeastGrade'):
            for t, n in self.mon(r['cost']):
                thu_bac.setdefault(r['model_id'], {}).setdefault(int(r['star_rating'] or 0) + 1, []).append(n)
        thu_ref = {}
        for r in hang(self.T, 'DivineBeast_BeastRef'):                                  # Luyện Hóa: dòng cấp N là chi phí để lên cấp N
            if r['Beast_id'] in thu_bb:
                thu_ref.setdefault(thu_bb[r['Beast_id']]['model_id'], []).append((int(r['Ref_level']), self.mon(r['cost'])))
        # Sơn Hải Kinh tách ra trang riêng tn:sonhaikinh
        for g, ids in self.nhom(r'(\d{3})[01]\d\d', '^kỹ năng thần thú$').items():
            if len(ids) < 6 or int(g) < 114 and g not in bangten:
                continue
            m, b = str((int(g) + 517) * 1000) if int(g) >= 114 else '', bangten.get(g) or {}
            # mảnh 631000 trở đi khớp thứ tự nhóm kỹ năng 114 trở đi (đã đối chiếu với 14 thần thú đã ra)
            t = chu(b.get('name')) or manh.get(m, '')
            rieng = self.R.get('thu:' + g, {}).get('mo_hinh', [])
            hd = [(self.sp(b.get('painting')), '')] + [(self.sp(n), c) for n, c in rieng]
            hd += [(self.tex('Totem/Texture/Half/half_' + n[0].replace('shenshou_', ''), 'Totem/Texture/Head/head_' + n[0].replace('shenshou_', '')), 'Thẻ') for n in rieng]
            hd += [(self.tex('Item/ItemIcon/item_icon_' + (b.get('piecesid') or m)), 'Mảnh')]
            mid_ = b.get('model_id')
            kn_thu = [self.kn('Chủ động', [i for i in ids if i[3] == '1' and i[4] == '0'], CAP6),
                      self.kn('Bị động', [i for i in ids if i[3:5] == '11'], SAO05),
                      self.o('Chỉ số theo sao', sao.get(mid_, []), moi=False), self.the_duyen(D, mid_, tenm),
                      ]
            q6 = b.get('quality') == '6'
            if thu_bac.get(mid_):
                tich = (thu_manh.get(mid_) or {}).get('mo_khoa', 0)
                bac = [['Mở khóa', '%d mảnh' % tich]] if tich else []
                for s, v in sorted(thu_bac[mid_].items()):
                    tich += sum(v)
                    bac.append(['%d sao' % s, '%d mảnh, chia %d bước: %s (tổng: %d)' % (sum(v), len(v), ' + '.join(map(str, v)), tich)])
                kn_thu.append(self.o('Mảnh nâng kỹ năng Vô Song' if q6 else 'Mảnh nâng sao', bac, moi=False))
            if thu_ref.get(mid_):
                x = self.o('Chi phí Luyện Hóa', self.gon(thu_ref[mid_]), moi=False)
                if x:
                    x['ghichu'] = 'Mở khi kỹ năng Vô Song đạt cấp tối đa.'
                kn_thu.append(x)
            self.them('thu:' + g, g in dung, t, kn_thu, hd, cancu='bảng thần thú của game')
            q = b.get('quality')
            self.xep('thu:' + g, {'6': 8}.get(q, q), int(b.get('model_id') or 0) or int(m or 0) - 200000)

    def yl(self):
        md = {r['model_id']: r for r in hang(self.T, 'Wraiths_WraithsModel')}
        manh = {r['id']: chu(r['name']) for r in hang(self.T, 'Item_WraithsPieces')}
        dung, cua = set(), {}
        for r in hang(self.T, 'Wraiths_Wraiths'):
            if (md.get(r['model_id']) or {}).get('isshow') == '1':
                dung.add(r['skill'][:4])
                cua.setdefault(r['skill'][:4], r['model_id'])
        thuong = {}
        yl_manh, yl_kem = {}, {}
        for r in hang(self.T, 'Wraiths_Wraiths'):
            thuong.setdefault(r['model_id'], []).append([str(int(r['star'] or 0)) + ' sao', ' & '.join(x for x in (self.cs(r['star_up_attr']), chu(r['star_attr_desc'])) if x)])
            star = int(r['star'] or 0)
            for p in r.get('cost', '').split('#'):
                ps = p.split(':')
                if len(ps) == 3 and ps[0] == '52' and int(ps[2]):
                    yl_kem.setdefault(r['model_id'], {})[star + 1] = self.ghi_mon([x for x in self.mon(r['cost']) if x[0] != 'mảnh'])
                    yl_manh.setdefault(r['model_id'], {})[star + 1] = yl_manh.get(r['model_id'], {}).get(star + 1, 0) + int(ps[2])
        yl_cap = {}
        for r in hang(self.T, 'Wraiths_WraithsUpgrade'):                                 # dòng cấp N là chi phí từ N lên N+1
            yl_cap.setdefault(r['quality'], []).append((int(r['level']) + 1, self.mon(r['consumes'])))
        thuc = {}
        for r in hang(self.T, 'Wraiths_WraithsWake'):
            thuc.setdefault(r['model_id'], []).append(r)
        for g, ids in self.nhom(r'(\d{4})1\d{3}', '^kỹ năng yêu linh$').items():
            mid = cua.get(g) or str((int(g) - 2021) * 10000 + 5240000)       # nhóm 2020 = 5230000, 2021 = 5240000... (khớp bảng mảnh)
            if g not in cua and mid in cua.values():
                mid = ''
            m = md.get(mid) or {}
            t, k = chu(m.get('name')) or manh.get(mid, ''), [self.kn('Kỹ năng', ids, SAO_YL)]
            w = sorted(thuc.get(mid, []), key=lambda r: int(r['level']))
            if w:
                k.append(dict(ten=chu(w[0]['wake_name']), loai='Thức tỉnh', bac=[['Bậc ' + r['level'], chu(r['skill_desc'])] for r in w], moi=True, tab='kynang', ghichu='', icon=None))
            k.append(self.o('Thưởng theo sao', thuong.get(mid, []), moi=False))
            k.append(self.o('Mảnh nâng cấp', self._manh_bac(yl_manh.get(mid), yl_kem.get(mid)), moi=False))
            if w:
                x = self.o('Chi phí thức tỉnh', [['Bậc ' + r['level'], self.ghi_mon(self.mon(r['wake_cost']))] for r in w], moi=False)
                if x:
                    x['ghichu'] = 'Chỉ Yêu Linh phẩm Đỏ, đạt 15 sao mới mở.'
                k.append(x)
            k.append(self.o('Chi phí nâng cấp', self.gon(yl_cap.get(m.get('quality'), [])), moi=False))
            loi = [chu(x) for x in (m.get('voice_txt') or '').split('#')]
            gi = [self.giong(v, 'Câu %d' % (i + 1), loi[i] if i < len(loi) else '') for i, v in enumerate([v for v in (m.get('voice') or '').split('#') if v])]
            self.them('yl:' + g, g in dung, t, k, [(self.sp(m.get('model')), '')] + [(self.tex('YaoLing:Texture/' + n), 'Thẻ') for n in [m.get('model') or ''] + [x[0] for x in self.R.get('yl:' + g, {}).get('mo_hinh', [])]] + [(self.tex('Item/ItemIcon/item_icon_' + mid) if mid else None, 'Mảnh')], gi, dd=chu(m.get('tag')), cancu='bảng Yêu Linh của game')
            self.xep('yl:' + g, m.get('quality'), int(mid or 0) or 5e6 + int(g) * 1e4)

    def _phienam(self):
        """Tên tướng -> cách viết trong tên tệp (Cam Ninh -> ganning), học từ tướng đã có."""
        if not hasattr(self, '_pa'):
            self._pa = {}
            for r in hang(self.T, 'Hero_HeroBase'):
                m = re.search(r'(?:beauty|fight)_(?:wei|shu|wu|shen|mo|ling|hun|qun)_([a-z]+)', (r['painting'] or '') + ' ' + (r['model'] or ''))
                if m and r['model_id'][0] == '4':
                    self._pa.setdefault(self.goc(r['name']), m.group(1))
        return self._pa

    @staticmethod
    def goc(ten):
        return re.sub(r'^(Linh|Hồn|Thần|Ma|Vô Song)[ \-·]+', '', chu(ten)).strip()

    def tuong(self):
        items_name = self.items_name
        co = {}
        for r in hang(self.T, 'Hero_HeroBase'):
            co.setdefault(r['model_id'], r)
        W = {r['hero']: r for r in hang(self.T, 'equip_Weapon')}
        linh, moc, lien = {}, {}, {}
        for r in hang(self.T, 'Hero_LingSkill'):
            linh.setdefault(r['model_id'], []).append(r)
        for r in hang(self.T, 'Hero_SkillUpGrade'):
            for i in re.findall(r'4\d{6}', r['skill']):
                moc.setdefault(i, int(r['unlock_star']))
                if r['model_id'] >= '460900':
                    moc.setdefault(i[4:], int(r['unlock_star']))                    # mốc sao giống nhau ở mọi tướng cùng bậc: dùng cho tướng chưa có bảng
            moc.setdefault('ten:' + r['model_id'], r['name'])
        for r in hang(self.T, 'Hero_HeroGodChainSkill'):
            lien.setdefault(r['model_id'][:2], {})[r['level']] = r['unlock']
        G = {}
        for i in self.sk:
            if re.fullmatch(r'4\d{6}', i):
                G.setdefault(i[:4] + '00', {}).setdefault(i[4], []).append(i)
        han = self.han_chien()
        # Nâng sao: dòng sao N ghi chi phí để lên sao N+1; từ 14 sao trở đi chia thành nhiều bước ở bảng HeroStage
        phe = {'0': 'tướng', '1': 'tướng Ngụy', '2': 'tướng Thục', '3': 'tướng Ngô', '4': 'Thần tướng', '5': 'Ma tướng', '6': 'Linh tướng', '7': 'Hồn tướng'}
        ds_tuong = {r['id']: r for r in hang(self.T, 'Hero_HeroBase')}

        def can(r, cot):
            """[(món, số)] theo thứ tự: thẻ chính tướng đó, tướng khác, nguyên liệu."""
            o = []
            for c in cot:
                p = (r.get(c) or '').split(':')
                if len(p) != 3 or not int(p[2]):
                    continue
                if p[0] == '7' and p[1] in ds_tuong or not c.startswith('consume_hero') and c != 'consume_materials':
                    o += self.mon(r[c])
                else:
                    o.append(('%s %s sao bất kỳ' % (phe.get(p[0], 'tướng'), p[1]), int(p[2])))
            return o
        nang_sao = {}
        for r in ds_tuong.values():
            v = can(r, ('consume_hero_id', 'consume_hero2_id', 'consume_materials', 'consume_grade_pellet'))
            if v and r['next_id'] not in ('', '0'):
                nang_sao.setdefault(r['model_id'], {}).setdefault(int(r['star']) + 1, []).append((0, v))
        for r in hang(self.T, 'Hero_HeroStage'):
            v = can(r, ('consume_hero_id', 'consume_hero2_id', 'consume_grade_pellet', 'consume_special_item'))
            if v and r['hero_id'] in ds_tuong:
                nang_sao.setdefault(ds_tuong[r['hero_id']]['model_id'], {}).setdefault(int(r['star']) + 1, []).append((int(r['stage']), v))

        def bang_sao(m):
            """Mỗi bậc (đổi màu lửa hoặc huy hiệu) một bảng, mỗi sao một dòng, cuối bảng là tổng của cả bậc."""
            o = []
            for a, b in ((1, 5), (6, 8), (9, 11), (12, 14), (15, 19)):
                bac, tong = [], {}
                for s in range(a, b + 1):
                    d = sorted(m.get(s, []), key=lambda x: x[0])
                    if not d:
                        continue
                    for _, v in d:
                        for t, n in v:
                            tong[t] = tong.get(t, 0) + n
                    bac.append(['%d sao' % s, self.ghi_mon(d[0][1]) if len(d) == 1 else ' & '.join('Bước %d: %s' % (n + 1, self.ghi_mon(v)) for n, (_, v) in enumerate(d))])
                if len(bac) > 1:
                    bac.append(['Cả bậc', self.ghi_mon(sorted(tong.items(), key=lambda x: (not x[0].startswith('thẻ '), 'bất kỳ' not in x[0])))])
                if bac:
                    c = [int(x[0].split()[0]) for x in bac if x[0] != 'Cả bậc']
                    o.append(self.o('Chi phí nâng sao: bậc %s sao' % (c[0] if len(c) == 1 else '%d–%d' % (c[0], c[-1])), bac, moi=False))
            return o
        # Thức tỉnh: dòng cấp N là chi phí để lên cấp N; mốc lớn cần thêm thẻ chính tướng đó; Hồn tướng có bảng riêng
        thuc_tinh = {}
        for ten_b in ('Hero_HeroAwakening', 'Hero_HunHeroAwakening'):
            for aw in sorted(hang(self.T, ten_b), key=lambda x: int(x['awakening_level'])):
                thuc_tinh.setdefault((ten_b == 'Hero_HunHeroAwakening', aw['profession']), []).append(aw)
        tu_chat = {r['model_id']: int(r['aptitude_show'] or 0) for r in ds_tuong.values()}
        sao_max = {}
        for r in ds_tuong.values():
            sao_max[r['model_id']] = max(sao_max.get(r['model_id'], 0), int(r['star'] or 0))
        for h, g in G.items():
            r, w = co.get(h, {}), W.get(h, {})
            if '2' not in g or (r.get('isGeneral') != '1' and r.get('show_in_handbook') in ('', '0', None) if r else h < '460000' or not {'3', '4', '5'} <= set(g)):       # bỏ quái
                continue
            ten = self.goc(r.get('name') or w.get('hero_name') or moc.get('ten:' + h) or '')
            bac = PHE.get(h[:2], 'Tướng bậc mới')
            q = int(h[:2]) if h >= '440000' else 40
            if r and r.get('isGeneral') != '1':
                q = 10 + int(r['quality'] or 0)
            k = []
            for c, d in (('Kỹ năng Nộ', '2'), ('Tuyệt chiêu', '3'), ('Thiên phú', '4'), ('Bị động', '5')):
                ids = sorted(g.get(d, []))
                k.append(self.kn(c, ids, ['Ban đầu' if n == 0 else '%d sao' % (moc.get(i) or moc[i[4:]]) if i in moc or i[4:] in moc else 'Bậc ' + str(n + 1) for n, i in enumerate(ids)]))
            if w:
                e = [chu(w[x]) for x in w if x.startswith('EffectDesc') and w[x]]
                lv = re.findall(r'\d+', w.get('EffectLevel') or '')
                k.append(dict(ten=chu(w['name']), loai='Vũ khí riêng', bac=[['Cấp ' + lv[i] if i < len(lv) else 'Hiệu quả %d' % (i + 1), x] for i, x in enumerate(e)], moi=True, tab='kynang', ghichu='',
                              icon=self.tex('ExculsiveWeapon/Texture/Icon/' + w['icon'])))
            lk, tenlk = sorted(linh.get(h, []), key=lambda x: int(x['level'])), 'Hồn kỹ' if h[:2] == '47' else 'Linh kỹ'
            if lk:
                k.append(dict(ten=chu(lk[0]['skill_name']), loai=tenlk, bac=[['Cấp ' + x['level'], chu(x['skill_desc'])] for x in lk], moi=True, tab='linhky', ghichu='',
                              icon=self.tex('Skill/SkillIcon/' + lk[0]['icon'])))
                lk_cost = [['Cấp ' + x['level'], self.ghi_mon(self.mon((x.get('consume') or '') + '#' + (x.get('consume2') or ''))) or 'miễn phí'] for x in lk]
                k.append(self.o('Chi phí nâng ' + tenlk.lower(), lk_cost, moi=False))
            elif han.get(h):
                k.append(dict(ten='', loai=tenlk, bac=han[h], moi=True, tab='linhky', icon=None,
                              ghichu='Game chưa có bảng %s của tướng này. Phần dưới đọc từ hiệu ứng trận đấu nên có thể thiếu cấp và số có thể đổi.' % tenlk))
            if '6' in g and h >= '470000':
                ids = sorted(g['6'])
                ln = lien.get(h[:2], {})
                k.append(self.kn('Kỹ năng Thần Liên', ids, ['Thần Liên cấp ' + ln[str(n + 1)] if str(n + 1) in ln else 'Bậc %d' % (n + 1) for n in range(len(ids))], True, 'linhky'))
            if nang_sao.get(h):
                k += bang_sao(nang_sao[h])
            prof = r.get('profession', '') if r else ''
            tt = thuc_tinh.get((h[:2] == '47', prof), []) if tu_chat.get(h, 0) >= 87 and (h[:2] in ('46', '47') or sao_max.get(h, 0) >= 19) else []
            if tt:
                the_ = 'thẻ %s 5 sao' % chu(r['name'])
                dk = {'46': 'Cần Linh kỹ cấp 10 và đang Phú Linh cho một tướng từ 19 sao, tư chất từ 87.', '47': 'Cần Hồn kỹ cấp 10.'}.get(h[:2], 'Cần tướng đạt 19 sao.')
                truoc, moc_ = '', []
                for a in tt:
                    e, c = a['awakening_enhancement'] or '', int(a['awakening_level'])
                    if e not in ('', '0', truoc):
                        sk = self.sk.get(e.split('#')[-1]) or {}
                        moc_.append(['Cấp %d' % c, '%s: %s' % (chu(sk.get('Name')), chu(sk.get('Desc'))) if sk else ''])
                        truoc = e
                x = self.o('Thức tỉnh: kỹ năng mở ra (%s)' % NGHE.get(prof, prof), moc_, moi=False)
                k.append(x)
                x = self.o('Thức tỉnh: chỉ số (%s)' % NGHE.get(prof, prof), [['Cấp ' + a['awakening_level'], self.cs('#'.join(p for p in a['attribute'].split('#') if p.split(':')[-1] != '0'))] for a in tt if int(a['awakening_level']) % 5 == 0], moi=False)
                k.append(x)
                x = self.o('Chi phí thức tỉnh', self.gon([(int(a['awakening_level']), self.mon(a['consume']) + ([(the_, int(a['self_consume']))] if int(a['self_consume'] or 0) else [])) for a in tt], 5), moi=False)
                x['ghichu'] = dk
                k.append(x)
            pa = self.R.get('tuong:' + h, {}).get('ma') or self._phienam().get(ten, '')
            H, V = [], []
            if r:
                H += [(self.sp(r.get('painting')), ''), (self.sp(r.get('model')), 'Trong trận')]
                V += self.giong_tuong(r.get('voice') or '')
            if pa:
                tt = ('ling_' if h[:2] == '46' else 'hun_') + pa
                H += [(self.sp('beauty_' + tt), '')]
                H += [(self.sp('fight_' + tt), 'Trong trận')]
                if not r:
                    V += self.giong_tuong(tt)
            k.append(self.o('Chỉ số', [[x.split('_')[0] + ' sao', self.cs(x.split('_', 1)[1])] for x in (r.get('handbook_attr') or '').split('|') if '_' in x]))
            H += [(self.tex('ExculsiveWeapon/Texture/Icon/zw_' + h), 'Vũ khí'), (self.tex('Hero/HeroHead/hero_head_' + h), 'Chân dung')]
            self.them('tuong:' + h, bool(r), ten, k, H, V, phu=bac, dd=chu(r.get('type_desc')), cancu='tên ghi trong bảng vũ khí riêng' if w else 'bảng tướng của game')
            self.the['tuong:' + h]['nghe'] = NGHE.get(r.get('profession'), '')
            self.goc_hinh['tuong:' + h] = (r.get('painting') or ('beauty_' + tt if pa else ''), r.get('voice') or (tt if pa else ''))
            self.xep('tuong:' + h, q, int(h))

    _GIONG_RE = re.compile(r'_(show_?\d+|talk(?:_\d+)?|attack(?:_\d+)?|skill\d+(?:_\d+)?)$')
    _GIONG_GR = re.compile(r'^(.*?)_?(show_?\d+|talk(?:_\d+)?|attack(?:_\d+)?|skill\d+(?:_\d+)?)$')

    def giong_tuong(self, v, skin=False):
        """skin=False: giọng của tướng; skin=True: {đuôi tệp: giọng} của các trang phục."""
        o, S = [], {}
        for n in sorted(set(self.nhac) | set(self.loi)) if v else ():
            if n.startswith(v + '_') and self._GIONG_RE.search(n):
                d, duoi = self._GIONG_GR.match(n[len(v) + 1:]).groups()[:2]
                if 'show' in duoi:
                    xep, ten = 0, 'Câu ' + re.sub(r'\D', '', duoi)
                elif 'talk' in duoi:
                    xep, ten = 1, 'Trong trận'
                elif 'attack' in duoi:
                    so = duoi.split('_')[-1] if '_' in duoi else ''
                    xep, ten = 2, 'Công thường' + (' ' + so if so else '')
                else:
                    so = duoi.split('_')[-1] if '_' in duoi else ''
                    xep, ten = 3, 'Kỹ năng' + (' ' + so if so else '')
                (S.setdefault(d, []) if d else o).append((xep, n, ten))
        ra = lambda L: [self.giong(n, t) for _, n, t in sorted(L)]
        return {d: ra(L) for d, L in S.items()} if skin else ra(o)

    def han_chien(self):
        """Linh kỹ của tướng chưa có bảng: hiệu ứng trận đấu đánh số [tướng 4][cấp 1]2xx. Đã đối chiếu: Linh Trương Phi khớp cả 7 cấp có hiệu ứng, Lưu Bị khớp 2."""
        o = {}
        for r in hang(self.T, 'Skill_SkillBuf'):
            v = list(r.values())
            if re.fullmatch(r'4[67]\d{3}2\d\d', v[0]):
                t, d = chu(v[2]), chu(v[5])
                if d and not HAN.search(d) and not t.startswith('Xóa ') and '·Buff' not in t:
                    o.setdefault(v[0][:4] + '00', {}).setdefault(int(v[0][4]) or 10, []).append('' if HAN.search(t) else t.strip() or '')
                    o[v[0][:4] + '00'][int(v[0][4]) or 10][-1] = (o[v[0][:4] + '00'][int(v[0][4]) or 10][-1], d)
        out = {}
        for h, c in o.items():
            L = []
            for n in sorted(c):
                thay, dong = set(), []
                day = [x for x in c[n] if x[0].lower() != x[1].lower()] or c[n]
                for t, d in day:
                    if d not in thay:
                        thay.add(d)
                        dong.append('[%s]: %s' % (t, d) if t and t.lower() != d.lower() else d)
                L.append(['Cấp %d' % n, ' & '.join(dong)])
            out[h] = L
        return out

    def bang_co_hien(self, loai, ma, ktu, bang, cot_kn, cot_hien, nhankn, nhan, hinh, kieu, dai, them=None):
        """Loại đơn giản: một bảng vật phẩm trỏ thẳng tới kỹ năng."""
        cua = {}
        for r in hang(self.T, bang):
            i = r.get(cot_kn) or ''
            if re.fullmatch(r'\d{%d}' % dai, i):
                cua.setdefault(re.fullmatch(ma, i).group(1) if re.fullmatch(ma, i) else i, r)
        for g, ids in self.nhom(ma, ktu).items():
            r = cua.get(g)
            ten = chu(r['name']) if r and r.get('name') else ''
            tkn = chu(self.sk[ids[-1]]['Name'])
            q = (r or {}).get('quality') or (r or {}).get('color')
            mid_so = int(re.sub(r'\D', '', (r or {}).get('model_id') or '') or 0) if r else 0
            self.xep(loai + ':' + g, q, mid_so if mid_so else 10**9 + int(g) * 1000)
            self.them(loai + ':' + g, bool(r) and r.get(cot_hien, '1') != '0', ten, [self.kn(nhankn, ids, nhan)] + (them(r) if r and them else []), hinh(r) if r else [],
                      cancu='bảng %s của game' % kieu)
            t = self.the[loai + ':' + g]
            if not ten and t['ten'] == 'Chưa rõ tên' and loai != 'bv' and tkn and tkn != '0':
                t.update(ten=tkn, nhan='kynang', cancu='tên lấy từ kỹ năng; món cùng loại trước đây thường trùng tên với kỹ năng')

    @staticmethod
    def _manh_bac(m, kem=None):
        if not m:
            return []
        tich, bm = 0, []
        if 'mo_khoa' in m:
            tich = m['mo_khoa']
            bm.append(['Mở khóa', '%d mảnh' % tich])
        for s in sorted(k for k in m if k != 'mo_khoa'):
            tich += m[s]
            bm.append(['%d sao' % s, '%d mảnh (tổng: %d)' % (m[s], tich) + (' + ' + kem[s] if kem and kem.get(s) else '')])
        return bm

    def cac_loai_don(self):
        icon = {r['id']: r['icon'] for r in hang(self.T, 'Item_ItemBase')}

        def hinh_cn(r):
            i = (r['unlock'].split(':') + ['', ''])[1]
            m = re.fullmatch(r'1:(\d+)', icon.get(i, ''))                       # cẩm nang mang tên tướng: game vẽ bằng chân dung tướng đó
            return [(self.tex('Hero/HeroHead/hero_head_' + m[1]), 'Chân dung') if m else (self.tex('Item/ItemIcon/item_icon_' + i), '')]

        def sao(bang, cot):
            o = {}
            for r in hang(self.T, bang):
                o.setdefault(r['model_id'], []).append(['%d sao' % int(r['star_rating'] or 0), self.cs(r[cot])])
            return o
        sbv, dbv, tbv = sao('Treasure_Treasure', 'attr'), self.duyen('Treasure_TreasureTrammel', 'trammel'), {}
        for r in hang(self.T, 'Treasure_Treasure'):
            tbv.setdefault(r['model_id'], chu(r['name']))
        dnh = self.duyen('Emperor_EmperorTrammel', 'emperor')

        # Mảnh nâng cấp: Cẩm Nang (Mountings consume1/consume2 per star)
        cn_manh = {}
        for r in hang(self.T, 'Mountings_Mountings'):
            for c in ('consume1', 'consume2'):
                cost = r.get(c, '0')
                if cost and cost != '0' and ':' in cost:
                    cn_manh.setdefault(r['model_id'], {}).setdefault(int(r['star'] or 0), 0)
                    cn_manh[r['model_id']][int(r['star'] or 0)] += int(cost.split(':')[-1])

        # Mảnh nâng cấp: Kỳ Mưu (StratagemGrade cost per star_rating + unlock)
        km_dev = {}
        for r in hang(self.T, 'Stratagem_StratagemDevil'):
            km_dev.setdefault(r['id'], r)
        km_dev_mid = {r['id']: r['model_id'] for r in km_dev.values()}
        km_manh = {}
        for r in km_dev.values():
            unlock = r.get('unlock_cost', '0')
            if unlock and unlock != '0' and ':' in unlock:
                km_manh.setdefault(r['model_id'], {})['mo_khoa'] = int(unlock.split(':')[-1])
        for r in hang(self.T, 'Stratagem_StratagemGrade'):
            cost = r.get('cost', '')
            if cost and ':' in cost:
                mid = km_dev_mid.get(r['Stratagem_id'], '')
                if mid:
                    n = int(r['star_rating'] or 0) + 1                        # chi phí ở dòng sao N là để lên sao N+1
                    km_manh.setdefault(mid, {}).setdefault(n, 0)
                    km_manh[mid][n] += int(cost.split(':')[-1])

        # Mảnh nâng cấp: Báu Vật (cost = từ star N → N+1; unlock = mở khóa)
        bv_manh = {}
        for r in hang(self.T, 'Treasure_Treasure'):
            mid = r['model_id']
            star = int(r['star_rating'] or 0)
            unlock = r.get('unlock_cost', '0')
            cost = r.get('cost', '0')
            if unlock and unlock != '0' and ':' in unlock:
                bv_manh.setdefault(mid, {})['mo_khoa'] = int(unlock.split(':')[-1])
            if cost and cost != '0' and ':' in cost:
                bv_manh.setdefault(mid, {})[star + 1] = int(cost.split(':')[-1])

        self.bang_co_hien('cn', r'(9\d{4})\d{3}', 'cẩm nang', 'Mountings_Mountings', 'skill', 'isshow', 'Cẩm nang', SAO05,
                          hinh_cn, 'Cẩm Nang', 8,
                          lambda r: [self.o('Mảnh nâng cấp', self._manh_bac(cn_manh.get(r['model_id'])), moi=False)])
        self.bang_co_hien('bv', r'(60\d{3})\d{3}', 'báu vật', 'Treasure_Treasure', 'skill_id', 'isshow', 'Báu vật', SAO_BV,
                          lambda r: [(self.tex('BaoWu/lihui/Texture/' + r['model']), ''), (self.tex('BaoWu/tujian/Texture/' + r['painting']), 'Thẻ'), (self.tex('Item/ItemIcon/item_icon_' + r['model_id']), 'Mảnh')], 'Báu Vật', 8,
                          lambda r: [self.o('Chỉ số theo sao', sbv.get(r['model_id'], []), moi=False), self.the_duyen(dbv, r['model_id'], tbv),
                                     self.o('Mảnh nâng cấp', self._manh_bac(bv_manh.get(r['model_id'])), moi=False)])
        # Mảnh nâng cấp: Nhân Hoàng (cost = từ star N → N+1)
        nh_manh, nh_cap, nh_pham = {}, {}, {r['model_id']: r['quality'] for r in hang(self.T, 'Emperor_Emperor')}
        for r in hang(self.T, 'Emperor_EmperorUpgrade'):                                 # dòng cấp N là chi phí từ N lên N+1
            nh_cap.setdefault(r['quality'], []).append((int(r['level']) + 1, self.mon(r['consumes'])))
        for r in hang(self.T, 'Emperor_Emperor'):
            cost = r.get('cost', '')
            if cost and ':' in cost:
                mid = r['model_id']
                star = int(r.get('star', 0) or 0)
                nh_manh.setdefault(mid, {})[star + 1] = nh_manh.get(mid, {}).get(star + 1, 0) + int(cost.split(':')[-1])
        self.bang_co_hien('nh', r'(12\d{3})\d{4}', 'nhân hoàng', 'Emperor_Emperor', 'skill_id', 'is_show', 'Kỹ năng', SAO05,
                          lambda r: [(self.tex('Emperor/Texture/emperor_' + r['model_id']), ''), (self.tex('Item/ItemIcon/item_icon_' + r['model_id']), 'Mảnh')], 'Nhân Hoàng', 9,
                          lambda r: [self.the_duyen(dnh, r['model_id'], {}),
                                     self.o('Mảnh nâng cấp', self._manh_bac(nh_manh.get(r['model_id'])), moi=False),
                                     self.o('Chi phí nâng cấp', self.gon(nh_cap.get(nh_pham.get(r['model_id']), []), 50), moi=False)])
        self.bang_co_hien('km', r'(100\d{3})\d{3}', 'kỳ mưu', 'Stratagem_StratagemDevil', 'skill_id', 'isshow', 'Kỳ Mưu', SAO05,
                          lambda r: [(self.tex('Stratagem/Texture/' + r['draw']), ''), (self.tex('Item/ItemIcon/item_icon_' + r['model_id']), 'Mảnh')], 'Kỳ Mưu', 9,
                          lambda r: [self.o('Mảnh nâng cấp', self._manh_bac(km_manh.get(r['model_id'])), moi=False)])
        co = {r['model_id'] for r in hang(self.T, 'Stratagem_StratagemDevil')}
        for r in hang(self.T, 'Item_StratagemPieces'):
            if r['id'] not in co:
                self.them('km:' + r['id'], False, chu(r['name']), [], [(self.tex('Item/ItemIcon/item_icon_' + r['icon']), 'Mảnh')], cancu='bảng mảnh Kỳ Mưu; game chưa có kỹ năng')
                self.xep('km:' + r['id'], r['quality'], int(r['id']))
        tv = {}
        for r in hang(self.T, 'JobWeapon_WeaponUnit'):
            tv.setdefault(r['icon'], {}).setdefault(int(r['star'] or 0), self.cs(r['equip_attr']))
        tv_sk = {}
        for r in hang(self.T, 'JobWeapon_WeaponSkill'):
            s = self.sk.get(r['skill'], {})
            desc = chu(s.get('Desc', ''))
            ct, cv = r['active_condition'].split('_')
            if ct in ('1', '2', '3'):
                lbl = 'Trang bị'
            elif cv == '0':
                lbl = 'Đủ bộ'
            else:
                lbl = 'Tổng sao ≥ %s' % cv
            tv_sk.setdefault(r['job'], {}).setdefault(r['class'], []).append([lbl, desc])
        tv_manh = {}
        for r in hang(self.T, 'JobWeapon_WeaponUnit'):
            key = r['icon']
            star = int(r['star'] or 0) + 1                                    # như Kỳ Mưu: chi phí để lên sao kế tiếp
            cost = r.get('upgrade_cost', '')
            ulock = r.get('ulock_cost', '')
            if cost and ':' in cost:
                tv_manh.setdefault(key, {}).setdefault(star, 0)
                tv_manh[key][star] += int(cost.split(':')[-1])
            if ulock and ulock != '0' and ':' in ulock:
                tv_manh.setdefault(key, {})['mo_khoa'] = int(ulock.split(':')[-1])
        for r in hang(self.T, 'Item_JobWeaponPieces'):
            kn = [self.o('Chỉ số theo sao', [['%d sao' % a, b] for a, b in sorted(tv.get(r['id'], {}).items())], moi=False)]
            part_cls = r['part']
            part_bacs = tv_sk.get(r['job'], {}).get(part_cls, [])
            if part_bacs:
                kn.append(self.o('Skill bộ phận', part_bacs, moi=False))
            set_bacs = tv_sk.get(r['job'], {}).get('4', [])
            if set_bacs:
                kn.append(self.o('Skill bộ (đủ 4 món)', set_bacs, moi=False))
            bm = self._manh_bac(tv_manh.get(r['id']))
            if bm:
                kn.append(self.o('Mảnh nâng cấp', bm, moi=False))
            self.them('tv:' + r['id'], r['id'] in tv, chu(r['name']), [x for x in kn if x],
                      [(self.tex('Item/ItemIcon/item_icon_' + r['icon']), '')], phu='Dành cho ' + NGHE.get(r['job'], '?'), cancu='bảng Thần Võ của game')
            self.xep('tv:' + r['id'], r['quality'], int(r['id']))
        # Ngọc Tỷ: kỹ năng nằm ở bảng nâng bậc, tên ở bảng ấn
        an = {r['id']: r for r in hang(self.T, 'EmperorSeal_seal')}
        cua, an_phi = {}, {}
        for r in hang(self.T, 'EmperorSeal_upstage'):                                   # dòng N là chi phí để lên nấc kế tiếp
            o = ['%s ấn %s %s sao bất kỳ' % (p[2], {'4': 'Cam', '5': 'Đỏ'}.get(p[0], 'phẩm ' + p[0]), p[1]) for p in (x.split('_') for x in (r['cost'] or '').split('#')) if len(p) == 3]
            o = [x for x in (self.ghi_mon(self.mon(r['cost2'])), ' + '.join(o)) if x]
            if o and r['get'] not in ('', '0'):
                an_phi.setdefault(r['skillId'][:3], []).append(['%d sao' % (int(r['star']) + 1) if int(r['star']) < 5 else 'Thức tỉnh %d' % (int(r['wakeup'] or 0) + 1), ' + '.join(o)])
            cua.setdefault(r['skillId'][:3], an.get(r['sealId']) or an.get(r['get']))
        for g, ids in self.nhom(r'(2\d\d)\d{3}', 'ngọc tỷ').items():
            r, tkn = cua.get(g), chu(self.sk[ids[-1]]['Name'])
            self.them('nt:' + g, bool(r) and r['isshow'] != '0', chu(r['name']) if r else '', [self.kn('Ngọc tỷ', ids, SAO_NT), self.o('Chi phí nâng sao' + (' và thức tỉnh' if len(an_phi.get(g, [])) > 4 else ''), an_phi.get(g, []), moi=False)],
                      [(self.tex('JadeSeal:Texture/yinshou_' + r['icon']), ''), (self.tex('Item/ItemIcon/item_icon_' + r['icon']), 'Biểu tượng')] if r else [], cancu='bảng Ngọc Tỷ của game')
            self.xep('nt:' + g, r['quality'] if r else None, int(r['id']) if r else int(g) * 1e6)
            if not r and self.the['nt:' + g]['ten'] == 'Chưa rõ tên':
                self.the['nt:' + g].update(ten=tkn, nhan='kynang', cancu='tên lấy từ kỹ năng; hai ấn cùng loại trước đó trùng tên với kỹ năng')

    def trang_phuc(self):
        """Trang phục nằm trong trang của tướng: the['tuong:x']['skin']."""
        S, co = {}, {}
        for r in hang(self.T, 'Dress_Hero_skin'):
            i, v, k = r['speed_painting'], r.get('lihui') or '', 'tuong:' + r['here_id']
            t = self.the.get(k) or self.the.get(next((x for x in self.the if x.startswith('tuong:') and v and v.startswith((self.goc_hinh.get(x) or ('?',))[0] + '_')), ''))
            if not t:
                continue
            kn = [self.o(c, [['Cấp ' + x.split('_')[0], self.cs(x.split('_', 1)[1])] for x in (r.get(d) or '').split('|') if '_' in x], moi=False)
                  for c, d in (('Chỉ số cho tướng mặc', 'up_attribute'), ('Chỉ số toàn đội', 'up_attribute_all'))]
            nen = next((n for n in (r.get('hero_background'), r.get('background')) if n), '')
            x = dict(id=r['id'], ten=chu(r['name']), hien=r['show'] != '0', kynang=[q for q in kn if q], nen=self.tex('Hero/Texture/HeroBagBg/' + nen) if nen else None, giong=[],
                     hinh=[dict(f=f, ten=c) for f, c in ((self.sp(v), ''), (self.tex('Hero/Texture/HeroHalfBody/hero_half_body_' + i, 'Hero/Texture/HeroBigHalfBody/fight_half_body_' + i), 'Thẻ'), (self.sp(r.get('model')), 'Trong trận')) if f])
            S.setdefault(t['khoa'], []).append((int(r['id'][-3:]) + (500 if len(r['id']) > 6 else 0), x))
            co.setdefault(t['khoa'], {})[v] = x
        for k, (goc, voice) in self.goc_hinh.items():
            c = co.setdefault(k, {})
            for n in sorted(self.hinhsp):                                      # mô hình trang phục có trong kho mà bảng chưa ghi
                if goc and n.startswith(goc + '_') and n not in c and re.match(r'(Skin/)?Beauty/', self.hinhsp[n]) and not re.search(r'_(shang|xia|hexie|bg|bj)$', n, re.I):
                    f = n.replace('beauty_', 'fight_')
                    c[n] = x = dict(id=n, ten='Trang phục chưa rõ tên', hien=False, kynang=[], nen=None, giong=[], hinh=[dict(f=y, ten=z) for y, z in ((self.sp(n), ''), (self.sp(f), 'Trong trận')) if y])
                    S.setdefault(k, []).append((9999, x))
            gi = self.giong_tuong(voice, True)
            for d, L in gi.items():
                x = next((y for n, y in c.items() if n.endswith('_' + d)), None)
                if x:
                    x['giong'] = [g for g in L if g] + x['giong']
                    continue
                # tên tệp giọng lệch vài chữ so với một trang phục đã có tên của chính tướng này: là bản thu khác của trang phục đó
                gan = max(((difflib.SequenceMatcher(None, n.split('_')[-1], d).ratio(), n) for n, y in c.items() if n and not y['ten'].startswith('Trang phục chưa')), default=(0, ''))
                if gan[0] >= 0.5:
                    c[gan[1]]['giong'] += [dict(g, ten=g['ten'] + ' (bản khác)') for g in L if g]
                    continue
                cam = [n for n, y in c.items() if n and not y['ten'].startswith('Trang phục chưa') and not any(g['ten'].startswith('Câu') for e in gi if n.endswith('_' + e) for g in gi[e] if g)]
                if len(cam) == 1 and sum(not any(n.endswith('_' + e) for n in c) for e in gi) == 1 and any(n.endswith('_' + e) for e in gi for n in cam):       # trang phục có giọng trong trận mà thiếu câu nói, và chỉ còn một bộ giọng lẻ
                    c[cam[0]]['giong'] += [g for g in L if g]
                    continue
                x = dict(id=voice + '_' + d, ten='Trang phục chưa rõ tên', hien=False, kynang=[], nen=None, hinh=[], giong=[g for g in L if g])
                S.setdefault(k, []).append((9999, x))
        for k, L in S.items():
            self.the[k]['skin'] = L = [x for _, x in sorted(L, key=lambda y: y[0])]
            la = [x for x in L if x['ten'] == 'Trang phục chưa rõ tên']
            for i, x in enumerate(la if len(la) > 1 else ()):
                x['ten'] += ' %d' % (i + 1)

    def co_vat(self):
        """Mỗi món một thẻ để xem riêng; cả bộ ghi vào trang tướng: the['tuong:x']['bo']."""
        moc = re.search(r'antique_suit_skill,(\d+)_(\d+)', self.T.get('General_GlobalVariables', ''))
        moc = moc.groups() if moc else ('3', '6')
        mon, icon = {}, lambda r: (self.tex('Item/Antique/Small/cangpin_s_' + r['icon'], 'Item/Antique/Big/cangpin_b_' + r['icon']), 'Biểu tượng')
        self.mau_cv = {}
        for r in hang(self.T, 'Antique_Antique'):
            mon.setdefault(r['suit_id'], []).append(r)
            self.mau_cv.setdefault(r['id'][:4], r)
        for b in hang(self.T, 'Antique_Suit'):
            L, t = mon.get(b['suit_id'], []), self.the.get('tuong:' + b['hero_id'])
            if not L:
                continue
            q = int(L[0]['quality'])
            pham = PHAM.get(q, 'phẩm %d' % q)
            b['_o'] = dict(hang=q, bac=pham, mon=['cv:' + r['id'] for r in L], hien=any(r['isshow'] != '0' for r in L), ghichu='',
                           thuoc=[['%s món %s' % (x.split('_')[0], pham), self.cs(x.split('_', 1)[1])] for x in b['suit_attr'].split('|') if '_' in x],
                           kn=[['%s món %s' % (moc[i], pham), chu(b.get(x))] for i, x in enumerate(('skill_desc0', 'skill_desc1')) if b.get(x) not in ('', '0', None)])
            if t:
                t.setdefault('bo', []).append(b['_o'])
            mon[b['suit_id']] = [dict(r, _b=b['_o']) for r in L]
        for s, L in mon.items():
            for r in L:
                b, t = r.get('_b'), self.the.get('tuong:' + r['hero_id'])
                k = [self.o('Chỉ số', [['', self.cs(r['attr'])]])]
                if b:
                    k += [self.o('Thuộc tính bộ', [list(x) for x in b['thuoc']]), self.o('Kỹ năng bộ', [list(x) for x in b['kn']])]
                x = 'cv:' + r['id']
                self.xep(x, r['quality'], int(r['suit_id'] or 0) * 1000 + int(r['id'][-3:]))
                self.them(x, r['isshow'] != '0', chu(r['name']), k, [(self.sp(r['model']), ''), icon(r)],
                          phu='%s · %s' % (chu(r['type_name']), 'dành cho ' + t['ten'] if t else 'dùng chung' if not b else 'tướng ' + r['hero_id']), cancu='bảng Tàng Phẩm của game')
                if b:
                    self.the[x].update(cua=t['khoa'] if t else '', cung=[y for y in b['mon'] if y != x])
        for t in self.the.values():
            if t.get('bo'):
                t['bo'].sort(key=lambda b: -b['hang'])

    # ---- trang bị: mọi bảng nhiều cột ở đây dùng `bang` (cột đầu là nhãn dòng)
    def bang(self, loai, cot, hang_, ghichu='', ten=''):
        """Bảng nhiều cột: cot = tiêu đề, hang_ = các dòng cùng số cột."""
        hang_ = [[str(x) for x in r] for r in hang_ if any(r[1:])]
        return dict(ten=ten, loai=loai, bac=hang_, cot=list(cot), moi=False, tab='kynang', ghichu=ghichu, icon=None) if hang_ else None

    def ct(self, s):
        """'0:9:500' -> ('Tăng Công', '5%'); chỉ số phần trăm ghi theo phần vạn trong bảng."""
        self.cs('')
        p = s.split(':')
        n, kieu = self._tt[p[1]]
        return n, format(int(p[2]), ',').replace(',', '.') if kieu == '1' else '%g%%' % (int(p[2]) / 100)

    def ctn(self, s, noi=', '):
        return noi.join('%s +%s' % self.ct(x) for x in (s or '').split('#') if x.count(':') == 2 and x.split(':')[2] not in ('0', ''))

    @staticmethod
    def phan(w, tong):
        return '%g%%' % round(100 * w / tong, 2) if tong else ''

    @staticmethod
    def ph(phan, *ds, nhom=''):
        """Xếp các khối vào một thẻ (và một nhóm con) của trang."""
        o = [q for q in ds if q]
        for q in o:
            q['phan'] = phan
            if nhom:
                q['nhom'] = nhom
        return o

    def chon(self, loai, muc, md=-1, to=True):
        """Khối bấm chọn từng bậc: muc = [dict(nhan, ten, anh, pc, dong=[[nhãn, chữ]], bc=[[tiêu đề, cột, dòng]])]; md = bậc mở sẵn; to = đổi luôn hình lớn của trang."""
        muc = [m for m in muc if m]
        if not muc:
            return None
        return dict(ten='', loai=loai, chon=1, moi=False, tab='kynang', ghichu='', icon=None, to=int(to), md=md % len(muc), bac=[[m['nhan'], '&'.join('%s¦%s' % (a, b) for a, b in m.get('dong', []) if b)] for m in muc],
                    tens=[m.get('ten') or m['nhan'] for m in muc], anh=[m.get('anh') for m in muc], pc=[m.get('pc', -1) for m in muc], sao=[int(m.get('sao') or 0) for m in muc], bc=[[[t, c, [[str(x) for x in r] for r in h]] for t, c, h in m.get('bc', []) if h] for m in muc])

    def hinh_kn(self, i):
        return self.tex('Skill/SkillIcon/' + i, 'Skill/SkillIcon/' + i[:-1] + '0', 'Skill/SkillIcon/' + i[:-2] + '00')

    def vat_tu(self, k):
        """{tên nguyên liệu: hình} cho mọi món được nhắc trong các khối."""
        if not hasattr(self, '_hvt'):
            self._hvt = {}
            for b in ('Item_ItemBase', 'equip_Equip', 'Wraiths_WraithsEquip', 'TigerPendant_TigerPendant', 'TigerPendant_Print'):
                for r in hang(self.T, b):
                    f = 'Item/ItemIcon/item_icon_' + (r.get('icon') or r['id'])
                    if f in self.anh and not chu(r['name']).isdigit():
                        self._hvt.setdefault(chu(r['name']), f)
        c = ' '.join([y for q in k for b in q['bac'] for y in b] + [y for q in k for m in q.get('bc', []) for t in m for r in t[2] for y in r])
        co = set(re.findall(r'([^¦&+:;.\d()×–→]+?) ×', c)) | set(re.findall(r'\d+ ([^¦&+:;.\d()×–→]+?)(?= \+|&|$|→)', c, re.M))
        co = {x.strip().split(', cộng ')[-1] for x in co}
        co |= {y for x in co for y in (re.sub(r'^.*?(?:lại|tốn|cấp|đoạn) ', '', x),)} | {b[1] for q in k for b in q['bac'] if len(b) > 1 and b[1] in self._hvt}
        c2 = {n for n in self._hvt if n in co}
        return {n: self.tex(self._hvt[n]) for n in sorted(c2)}

    def hinh_tt(self, k):
        """{tên thuộc tính: biểu tượng trong game} cho các thuộc tính có mặt trong các khối."""
        c = ' '.join([y for q in k for b in q['bac'] for y in b] + [y for q in k for m in q.get('bc', []) for t in m for r in t[2] for y in r])
        return {chu(r['name']): ['kh', 'Attr/SpriteFrame/Dark/' + r['icon']] for r in hang(self.T, 'Attribute_Attribute') if re.match(r'SX-\d+$', r['icon'] or '') and chu(r['name']) in c}

    def huong_dan(self, nhom, chi=None):
        """Lời hướng dẫn trong game của một tính năng."""
        o = []
        for r in hang(self.T, 'Text_Instruction'):
            v = list(r.values())
            if v[1] == nhom and (chi is None or v[0] in chi):
                nd = re.sub(r'(^|& ?)\s*\d+\s*[,.]\s*', r'\1', chu(re.sub(r'<br ?/?>(?!\s*(&|$))', '&', re.sub(r'</?color[^>]*>', ' ', v[4]))))
                o.append([chu(re.sub(r'^\S+√', '', v[3])) or 'Cách dùng', nd])
        q = self.o('Cách hoạt động', o)
        if q:
            q['phan'] = 'Cách dùng'
        return q

    def tinh_chau(self):
        """Tinh Châu của nhân vật chính: 12 viên theo 12 con giáp, viên lẻ cho Công, viên chẵn cho HP."""
        C = hang(self.T, 'Crown_Crown')
        if not C:
            return
        A, B = [r for r in C if r['part'] == '1'], [r for r in C if r['part'] == '2']
        bac = lambda r: '%s %s sao' % (chu(r['grade_name']), r['star'])
        so = lambda n: format(n, ',').replace(',', '.')
        gt = lambda x: int(x.split(':')[2])
        ten = lambda le: ', '.join(chu(r['name']).replace(' Tinh Châu', '') for r in sorted({x['part']: x for x in C}.values(), key=lambda x: int(x['part'])) if int(r['part']) % 2 == le)
        hd, nn, bn = self.huong_dan('253'), {}, {}
        cs_ = self.bang('Chỉ số gốc mỗi viên', ['Phẩm chất', 'Viên Công', 'Viên HP', 'Cường hóa tối đa', 'Dòng ngẫu nhiên', 'Tinh luyện', 'Tách ra nhận'],
                       [[bac(x), self.ctn(x['basic_attr']), self.ctn(y['basic_attr']), 'cấp ' + x['max_level'], x['random_attr_num'] if x['random_attr_num'] not in ('', '0') else 'không', 'được' if x['can_refine'] == '1' else 'không', self.ghi_mon(self.mon(x['return'])) or 'không tách được'] for x, y in zip(A, B)])
        # dòng ngẫu nhiên: mỗi phẩm có kho riêng
        kho_ = {}
        for r in hang(self.T, 'Crown_RandomAttrLibrary'):
            kho_.setdefault(r['library_id'], []).append(r)
        for ten_, L in (('viên Công', A), ('viên HP', B)):
            cot, ids = [], []
            for x in L:
                if x['random_attr_num'] not in ('', '0') and x['random_attr_id'] not in ids:
                    ids.append(x['random_attr_id'])
                    cot.append(chu(x['grade_name']) if x['grade_name'] != L[-1]['grade_name'] else bac(x))
            dong = {}
            for i, m in enumerate(ids):
                tong = sum(int(r['weight']) for r in kho_[m])
                for r in kho_[m]:
                    n, v = self.ct(r['attr'])
                    dong.setdefault(n, [self.phan(int(r['weight']), tong)] + [''] * len(ids))[i + 1] = '+' + v
            bn[ten_] = (cot, dong)
            nn[ten_] = {x['random_attr_id']: [[self.ct(r['attr'])[0], '+' + self.ct(r['attr'])[1], self.phan(int(r['weight']), sum(int(y['weight']) for y in kho_[x['random_attr_id']]))] for r in kho_[x['random_attr_id']]] for x in L if x['random_attr_num'] not in ('', '0')}
        k = self.ph('Từng bậc', self.chon('Tinh Châu từng bậc', [dict(nhan=bac(x).replace('Phẩm ', ''), ten=bac(x), anh=self.tex('Item/RoleEquip/zhuangbei_fuwenzhu' + x['color']), pc=int(x['color']), sao=x['star'],
                dong=[['Viên Công', self.ctn(x['basic_attr'])], ['Viên HP', self.ctn(y['basic_attr'])], ['Cường hóa tối đa', 'cấp ' + x['max_level']], ['Dòng ngẫu nhiên', x['random_attr_num'] + ' dòng' if x['random_attr_num'] not in ('', '0') else 'không có, từ Phẩm Cam mới có'],
                      ['Tinh luyện', 'được' if x['can_refine'] == '1' else 'chưa được, cần Phẩm Cam trở lên'], ['Tách ra nhận', self.ghi_mon(self.mon(x['return'])) or 'không tách được']],
                bc=[[t, ['Thuộc tính', 'Chỉ số', 'Tỷ lệ ra'], nn[v].get(z['random_attr_id'], [])] for t, v, z in (('Dòng ngẫu nhiên viên Công', 'viên Công', x), ('Dòng ngẫu nhiên viên HP', 'viên HP', y)) if z['random_attr_num'] not in ('', '0')]) for x, y in zip(A, B)]))
        def vien(r):
            le = int(r['part']) % 2
            L, loai_ = (A, 'viên Công') if le else (B, 'viên HP')
            goc, sl = {}, {}
            for x in L:
                goc.setdefault(chu(x['grade_name']), []).append('+' + self.ct(x['basic_attr'])[1])
                sl[chu(x['grade_name'])] = x['random_attr_num'] if x['random_attr_num'] not in ('', '0') else ''
            cot, dong = bn[loai_]
            return dict(nhan=chu(r['name']).replace(' Tinh Châu', ''), ten=chu(r['name']), anh=self.tex('Item/RoleEquip/zhuangbei_fuwen' + r['part']), dong=[
                ['Mặc định cộng', ('Công' if le else 'HP') + ' cho toàn đội'], ['Số dòng ngẫu nhiên', ', '.join('%s: %s dòng' % (a, b) for a, b in sl.items() if b) + '; phẩm thấp hơn không có'], ['Viên cùng chỉ số', ten(le)]],
                bc=[['Chỉ số mặc định (%s)' % ('Công' if le else 'HP'), ['Phẩm chất'] + ['%d sao' % (n + 1) for n in range(5)], [[a] + b for a, b in goc.items()]],
                    ['Dòng ngẫu nhiên có thể ra', ['Thuộc tính', 'Tỷ lệ ra'] + cot, [[a] + b for a, b in dong.items()]]])
        q = self.chon('Chọn viên', [vien(r) for r in sorted({x['part']: x for x in C}.values(), key=lambda x: int(x['part']))], 0, False)
        q['mo'] = 1
        k = self.ph('12 viên', q) + k
        k += self.ph('So sánh các bậc', cs_)
        # cường hóa: mỗi 100 cấp tăng một mức
        U = {(r['upgrade_type'], int(r['level'])): r for r in hang(self.T, 'Crown_Upgrade')}
        moc, tong, dg = {}, {'1': 0, '2': 0}, []
        cap = max(c for _, c in U)
        for c in range(1, cap + 1):
            for t in '12':
                tong[t] += gt(U[t, c]['basic_attr_grow'])
            moc[c] = dict(tong)
        for c in range(100, cap + 1, 100):
            doan = [{gt(U[t, i]['basic_attr_grow']) for i in range(c - 99, c + 1)} for t in '12']
            muc = ['+' + so(min(d)) if len(d) == 1 else '+%s đến +%s' % (so(min(d)), so(max(d))) for d in doan]
            dg.append(['Cấp %d–%d' % (c - 99, c), muc[0], muc[1], '+' + so(moc[c]['1']), '+' + so(moc[c]['2'])])
        k += self.ph('Cường hóa', self.bang('Chỉ số cường hóa', ['Đoạn cấp', 'Công mỗi cấp', 'HP mỗi cấp', 'Tổng Công tới mốc', 'Tổng HP tới mốc'], dg, 'Cấp cường hóa giữ theo ô, thay viên khác không mất.'), nhom='Chỉ số')
        k += self.ph('Cường hóa', self.o('Chi phí cường hóa', self.gon([(int(r['level']), self.mon(r['consume'])) for r in U.values() if r['upgrade_type'] == '1'], 50), moi=False), nhom='Chi phí')
        # tinh luyện: true_level là cấp nhỏ, cứ 10 cấp là một bậc và có thêm thiên phú
        R = {(r['refine_type'], int(r['true_level'])): r for r in hang(self.T, 'Crown_Refine')}
        tong, tp, dg = {'1': 0, '2': 0}, {'1': 0, '2': 0}, []
        for c in range(1, max(c for _, c in R) + 1):
            for t in '12':
                tong[t] += gt(R[t, c]['attr'])
                tp[t] += gt(R[t, c]['talent_attr'])
            if c % 10 == 0:
                tn = ['%s +%g%%' % (self.ct(R[t, c]['talent_attr'])[0], tp[t] / 100) for t in '12']
                dg.append(['Bậc ' + R['1', c]['level'], '+' + so(tong['1']), tn[0], '+' + so(tong['2']), tn[1]])
        k += self.ph('Tinh luyện', self.bang('Chỉ số tinh luyện', ['Tới bậc', 'Viên Công: tổng Công', 'Thiên phú viên Công', 'Viên HP: tổng HP', 'Thiên phú viên HP'], dg, 'Mỗi bậc gồm 10 cấp. Chỉ viên Phẩm Cam trở lên mới tinh luyện được; cấp tinh luyện giữ theo ô.'), nhom='Chỉ số')
        k += self.ph('Tinh luyện', self.o('Chi phí tinh luyện', self.gon([(int(r['true_level']), self.mon(r['consume'])) for r in R.values() if r['refine_type'] == '1']), moi=False), nhom='Chi phí')
        # chuyên tinh: cả 12 viên cùng đạt mốc
        S = {}
        for r in hang(self.T, 'Crown_Suit'):
            S.setdefault(r['type'], []).append(r)
        TC = {i + 1: bac(x) for i, x in enumerate(A)}
        dk = {'1': lambda r: TC.get(int(r['condition']), r['condition']), '2': lambda r: 'Cường hóa +' + r['condition'], '3': lambda r: 'Tinh luyện bậc ' + r['condition']}
        for t, ten_ in (('1', 'phẩm chất'), ('2', 'cường hóa'), ('3', 'tinh luyện')):
            L = S.get(t, [])
            moc_ = [r for i, r in enumerate(L) if t != '2' or int(r['level']) % 20 == 0 or i == 0]
            k += self.ph('Chuyên tinh', self.bang('Chuyên tinh ' + ten_, ['Cả 12 viên đạt', 'Công', 'HP', 'Tăng Công', 'Tăng HP'],
                               [[dk[t](r)] + [(lambda d: d.get(m, ''))({x.split(':')[1]: '+' + self.ct(x)[1] for x in r['attr'].split('#') if x.split(':')[2] != '0'}) for m in ('1', '3', '9', '11')] for r in moc_],
                               'Toàn đội nhận chỉ số của mốc cao nhất đã đạt.' + (' Bảng ghi mỗi 100 cấp; trong game cứ 5 cấp là một mốc.' if t == '2' else '')), nhom='Theo ' + ten_)
            mo = {}
            for r in L:
                i, co = (r['skill'].split(':') + ['0'])[:2]
                if co == '1':
                    mo.setdefault(i, r)
            ids = [i for i in mo if i in self.sk]
            if ids:
                k += self.ph('Chuyên tinh', self.kn('Kỹ năng chuyên tinh ' + ten_, ids, [dk[t](mo[i]) for i in ids]), nhom='Theo ' + ten_)
        k.append(hd)
        pham = {r['color']: chu(r['grade_name']) for r in C}
        H = [(self.tex('Item/RoleEquip/zhuangbei_fuwenzhu' + c), pham[c]) for c in sorted(pham, key=int, reverse=True)]
        H += [(self.tex('Item/RoleEquip/zhuangbei_fuwen' + p), chu(n)) for p, n in sorted({(r['part'], r['name']) for r in C}, key=lambda x: int(x[0]))]
        self.them('nc:tinhchau', True, 'Tinh Châu', k, H, phu='Trang bị của nhân vật chính, 12 viên, chỉ số cộng cho toàn đội', cancu='bảng Tinh Châu của game')
        self.xep('nc:tinhchau', 8, 0)
        self.the['nc:tinhchau'].update(tl_bac='Tinh Châu', vt=self.vat_tu([q for q in k if q]), htt=self.hinh_tt([q for q in k if q]))

    def _tb(self, ma, ten, nhom, stt, k, H, phu, q=8, dd=''):
        self.them('tb:' + ma, True, ten, k, [h for h in H if h[0]], phu=phu, dd=dd, cancu='bảng trang bị của game')
        self.xep('tb:' + ma, q, (NHOM_TB.index(nhom), stt, ''))
        self.the['tb:' + ma].update(tl_bac=nhom, vt=self.vat_tu([q for q in k if q]), htt=self.hinh_tt([q for q in k if q]))

    def trang_bi(self):
        """Mục Trang Bị: trang bị võ tướng, Hổ Phù, Tướng Ấn, Binh Pháp, Bảo Thạch, phụ kiện Yêu Linh, Danh Khí."""
        for b in ('TigerPendant_Print', 'TigerPendant_TigerPendant'):
            for r in hang(self.T, b):
                self.items_name.setdefault(r['id'], chu(r['name']))
        gia = {r['key'] if 'key' in r else list(r.values())[1]: list(r.values())[2] for r in hang(self.T, 'General_GlobalVariables')}
        icon = lambda i: self.tex('Item/ItemIcon/item_icon_' + i)
        for f in (self.tb_do, self.tb_ho_phu, self.tb_an, self.tb_binh_phap, self.tb_ngoc, self.tb_yeu_linh, self.tb_danh_khi):
            f(gia, icon)

    def tb_do(self, gia, icon):
        E, bo = {}, {}
        for r in hang(self.T, 'equip_Equip'):
            E.setdefault(r['part_of_body'], []).append(r)
        for r in hang(self.T, 'equip_Equip_tz'):
            bo.setdefault(r['suit_type'], [chu(r['name']), '', '', ''])[int(r['num']) - 1] = self.ctn(r['attribute'])
        ghep = lambda r: '' if r['nextId'] in ('', '0') else '%s món này + %s' % (r['consume_materials'], self.ghi_mon(self.mon(r['exp_consume'])))
        pham = lambda r: PHAM[int(r['quality'])] + (' %s sao' % r['star'] if r['quality'] != '8' else '')
        for i, p in enumerate(sorted(E)):
            L = sorted(E[p], key=lambda r: int(r['level']))
            sau = {r['nextId']: r for r in L if r['nextId'] not in ('', '0')}
            k = self.ph('Từng cấp', self.chon('Từng cấp', [dict(nhan='Cấp ' + r['level'], ten=chu(r['name']), anh=icon(r['icon']), pc=int(r['quality']), sao=r['star'] if r['quality'] != '8' else 0, dong=[
                    ['Phẩm chất', pham(r)], ['Chỉ số', self.ctn(r['attribute'])],
                    ['Ghép từ', (lambda x: '%s %s + %s' % (x['consume_materials'], chu(x['name']), self.ghi_mon(self.mon(x['exp_consume']))))(sau[r['id']]) if r['id'] in sau else 'món gốc'],
                    ['Ghép lên cấp sau', ghep(r)]] + [['Mặc %d món cùng bộ' % (j + 1), bo[r['suit_type']][j]] for j in (1, 2, 3) if r['suit_type'] in bo and bo[r['suit_type']][j]]) for r in L]))
            k += self.ph('So sánh các cấp', self.bang('Chỉ số từng cấp', ['Tên', 'Phẩm chất', 'Chỉ số', 'Ghép lên cấp sau'], [[chu(r['name']), 'Cấp %s & %s' % (r['level'], pham(r)), self.ctn(r['attribute']), ghep(r)] for r in L]))
            k += self.ph('Hiệu quả bộ', self.bang('Hiệu quả bộ', ['Bộ', 'Mặc 2 món', 'Mặc 3 món', 'Mặc 4 món'], bo.values(), 'Tính theo số món cùng bộ trên một tướng; bộ Cam 1 sao và 2 sao không có chỉ số.'))
            self._tb('do' + p, BO_PHAN[p], NHOM_TB[0], i, k, [(icon(r['icon']), '%s (%s)' % (chu(r['name']), pham(r))) for r in reversed(L)], 'Trang bị của võ tướng, %d cấp' % len(L))

    def tb_ho_phu(self, gia, icon):
        nhom, S = {}, {}
        for r in hang(self.T, 'TigerPendant_Attribute'):
            nhom.setdefault(r['group'], []).append(r)
        for r in hang(self.T, 'TigerPendant_Skill'):
            S.setdefault(r['group'], []).append(r)
        bac_ = {g: re.sub('Kỹ Năng Hổ Phù ', '', chu(L[0]['groupName'])) for g, L in S.items()}
        TP = hang(self.T, 'TigerPendant_TigerPendant')
        ten = {r['id']: chu(r['name']) + (' (tôi luyện %s)' % r['star'] if r['star'] not in ('', '0') else '') for r in TP}
        ghep, toi = hang(self.T, 'TigerPendant_Synthesis'), {r['tigerpendant']: r for r in hang(self.T, 'TigerPendant_hardening')}
        chinh = [r['id'] for r in TP if r['customizetype'] == '1']
        co_kn = lambda g: [dict(nhan=chu(x['skillName']).split(' - ')[0], ten='%s (%s)' % (chu(x['skillName']).split(' - ')[0], bac_[g]), anh=self.tex('Item/tigerSkill/tiger_icon_' + x['skillIcon']), pc={'4': 4, '5': 5}.get(g, int(g)),
                                dong=[['Hiệu quả', chu(self.sk[x['skill_id']]['Desc'])]]) for x in sorted(S[g], key=lambda x: int(x['notes'])) if x['skill_id'] in self.sk]
        # Map quality → attributeGroup/skillGroup từ HP thường (cho HP sự kiện thiếu data)
        _fb_attr = {}
        _fb_skill = {}
        for _r in TP:
            if _r['customizetype'] == '1' and _r['star'] in ('', '0'):
                q = _r['quality']
                if q not in _fb_attr and _r['attributeGroup'] and _r['attributeGroup'] != '0':
                    _fb_attr[q] = _r['attributeGroup']
                if q not in _fb_skill and _r['skillGroup'] and _r['skillGroup'] != '0':
                    _fb_skill[q] = _r['skillGroup']
        for i, r in enumerate(TP):
            k = []
            ag = r['attributeGroup']
            if (not ag or ag == '0') and r['customizetype'] == '2':
                ag = _fb_attr.get(r['quality'], '')
            G = (ag or '').split('_')[0].split(':')
            if G[0] in nhom:
                dong = {}
                for j, g in enumerate(G):
                    tong = sum(int(x['weight']) for x in nhom[g])
                    for x in nhom[g]:
                        n, v = self.ct(x['attribute'])
                        dong.setdefault((n, v), [''] * len(G))[j] = self.phan(int(x['weight']), tong)
                k.append(self.bang('Thuộc tính có thể ra', ['Thuộc tính', 'Chỉ số'] + ['Dòng %d' % (j + 1) for j in range(len(G))], [[n, '+' + v] + x for (n, v), x in dong.items()], 'Mỗi dòng ra đúng một thuộc tính, theo tỷ lệ của cột dòng đó.'))
            else:
                k.append(self.o('Thuộc tính có thể ra', [['', ' & '.join(x for x in re.split(r'<br/?>', re.sub('[、√] ?', ', ', r['attributeDesc'])) if x)]]))
            self.ph('Thuộc tính', *k)
            n0 = len(k)
            sg = r['skillGroup']
            if (not sg or sg == '0') and r['customizetype'] == '2':
                sg = _fb_skill.get(r['quality'], '')
            if sg and sg != '0':
                P = [x.split('_') for x in sg.split('#')]
                tong = sum(int(x[1]) for x in P)
                k.append(self.bang('Kỹ năng có thể ra', ['Kỹ năng', 'Tỷ lệ'], [[' + '.join(bac_[g] for g in a.split(':')), self.phan(int(w), tong)] for a, w in P]))
            elif r['skillDesc']:
                k.append(self.o('Kỹ năng', [['', ' & '.join(x for x in re.split(r'<br/?>', r['skillDesc']) if x)]]))
            self.ph('Kỹ năng', *k[n0:])
            cap = sorted({g for x in (sg or '').split('#') for g in x.split('_')[0].split(':') if g in bac_} or {g for g, n in bac_.items() if n.lower() in r['skillDesc'].lower()})
            for g in cap:
                k += self.ph('Kỹ năng', self.chon('Kỹ năng ' + bac_[g], co_kn(g), 0, False), nhom=bac_[g])
            c = []
            if self.mon(r['cost']):
                c.append(['Rèn lại', self.ghi_mon(self.mon(r['cost']))])
                if self.mon(r['lock_another_cost']):
                    c.append(['Rèn lại có khóa', '%s, cộng %s cho mỗi dòng khóa (khóa tối đa %s dòng)' % (self.ghi_mon(self.mon(r['lock_cost'])), self.ghi_mon(self.mon(r['lock_another_cost'])), r['lock_limit'])])
            if r['guaranteeNumber'] not in ('', '0', None):
                c.append(['Rèn may mắn', 'sau %s lần rèn lại được một lần tự chọn kỹ năng đầu, tới bậc %s' % (r['guaranteeNumber'].split(':')[2], bac_.get(r['guaranteeSkill'], ''))])
            if self.mon(r['decomposes']):
                c.append(['Tách ra nhận', self.ghi_mon(self.mon(r['decomposes']))])
            if r['id'] in toi:
                x = toi[r['id']]
                c.append(['Tôi luyện', '%s → %s: %s' % (self.ghi_mon(self.mon(x['cost'])), ten[x['after_hardening']], chu(re.sub(r'<br/?>', '. ', x['hardening_desc'])))])
            k += self.ph('Chi phí', self.o('Chi phí', c), nhom='Rèn lại, tôi luyện')
            g = [x for x in ghep if x['get'] == r['id']]
            if g:
                q = {x['quality']: ten[x['id']] for x in reversed(TP) if x['customizetype'] == '1'}
                k += self.ph('Chi phí', self.bang('Chi phí hợp thành', ['Nguyên liệu', 'Tỷ lệ thành công', 'Tốn', 'Thất bại nhận lại'], [['%s %s' % (x['number'], q[x['quality']]), self.phan(int(x['success']), 10000), self.ghi_mon(self.mon(x['cost'])), self.ghi_mon(self.mon(x['returnable'])) or 'không thất bại'] for x in g]), nhom='Hợp thành')
            k += [self.huong_dan('54')] + ([self.huong_dan('25')] if g else []) + ([self.huong_dan('146')] if int(r['quality']) > 4 and r['customizetype'] == '1' else [])
            self._tb('hp' + r['id'], ten[r['id']], NHOM_TB[1], i, k, [(icon(r['icon']), '')], 'Hổ Phù phẩm ' + PHAM_HP[r['quality']] if r['customizetype'] == '1' else 'Hổ Phù định chế của sự kiện', {'6': 8}.get(r['quality'], int(r['quality'])))
            if r['id'] in chinh:
                j = chinh.index(r['id'])
                if j + 1 < len(chinh):
                    self.the['tb:hp' + r['id']]['sau'] = ['tb:hp' + chinh[j + 1], ten[chinh[j + 1]], 'tôi luyện' if r['id'] in toi else 'hợp thành']

    def tb_an(self, gia, icon):
        A = {}
        for r in hang(self.T, 'TigerPendant_Print'):
            A.setdefault(r['id'][-3:], []).append(r)
        for i, m in enumerate(sorted(A)):
            L = sorted(A[m], key=lambda r: int(r['level']))
            nb = lambda r: 'Bậc ' + r['level']
            ten = chu(L[0]['skillName']).split(' - ')[0]
            k = self.ph('Từng bậc', self.chon('Từng bậc', [dict(nhan=nb(r), ten=chu(r['name']), anh=icon(r['icon']), pc=int(r['print_quality']), dong=[
                    ['Phẩm chất', PHAM[int(r['print_quality'])]], ['Kỹ năng', chu(self.sk[r['skillId']]['Desc']) if r['skillId'] in self.sk else ''], ['Chỉ số', self.ctn(r['attribute'])],
                    ['Nâng lên bậc này', self.ghi_mon(self.mon(r['uplifted'])) or 'ấn gốc'],
                    ['Tháo ra', 'tốn %s & nhận lại %s' % (self.ghi_mon(self.mon(r['forgetting'])), self.ghi_mon(self.mon(r['forgettingGet']))) if self.mon(r['forgetting']) else '']]) for r in L]))
            k += self.ph('So sánh các bậc', self.bang('Chỉ số và nâng cấp', ['Bậc', 'Tên ấn', 'Phẩm chất', 'Chỉ số', 'Nâng lên bậc này tốn'], [[nb(r), chu(r['name']), PHAM[int(r['print_quality'])], self.ctn(r['attribute']), self.ghi_mon(self.mon(r['uplifted'])) or 'ấn gốc'] for r in L]))
            self._tb('an' + m, 'Tướng Ấn ' + ten, NHOM_TB[2], i, k, [(icon(r['icon']), chu(r['name'])) for r in reversed(L)], 'Tướng Ấn, %d bậc' % len(L))

    def tb_binh_phap(self, gia, icon):
        W, thu = hang(self.T, 'Warpath_Warpath'), {}
        for r in hang(self.T, 'Warpath_WarpathLibrary'):
            thu.setdefault(r['library_id'], []).append(r)
        dinh = {}
        for r in hang(self.T, 'Warpath_TopAttrLibrary'):
            dinh.setdefault(r['library_id'], []).append(r)
        U = hang(self.T, 'Warpath_WarpathUpgrade')
        pt = lambda r: 'Vô Song' if r['color'] == '6' else PHAM[int(r['color'])]
        for i, b in enumerate(hang(self.T, 'Warpath_WarpathSuit')):
            L = sorted((r for r in W if r['suit'] == b['id']), key=lambda r: (int(r['star']), int(r['part'])))
            bac1 = [r for r in L if r['part'] == '1']
            s4, s2 = dict(x.split('_') for x in b['suit_4'].split('|')), dict(x.split('_') for x in b['suit_2new'].split('|'))
            co_tu = {pt(r): '%s Binh Pháp %s cùng bộ + %s' % (gia['Warpath_transfer_num'], pt(a), self.ghi_mon(self.mon(r['compose_consume']))) for a, r in zip(bac1, bac1[1:]) if self.mon(r['compose_consume'])}
            co_tu['Vô Song'] = 'thức tỉnh từ Binh Pháp Đỏ, tốn ' + self.ghi_mon(self.mon(gia['Warpath_awaken_cost']))
            hinh, pc = self.tex('Warpath/Texture/zhanyi_' + b['icon']), lambda r: 8 if r['color'] == '6' else int(r['color'])
            k = self.ph('Cả bộ', self.chon('Hiệu quả bộ', [dict(nhan=pt(r), ten='%s, phẩm %s' % (chu(b['name']), pt(r)), anh=hinh, pc=pc(r), dong=[
                    ['Mặc 2 món', self.ctn(s2[r['star']])], ['Mặc 4 món', chu(self.sk[s4[r['star']]]['Desc']) if s4[r['star']] in self.sk else ''],
                    ['Cường hóa tối đa', 'cấp ' + r['max_level']], ['Thuộc tính phụ', '%s dòng mỗi mảnh' % r['minor_attr_num'].split(':')[0]], ['Có được từ', co_tu.get(pt(r), 'món gốc')]]) for r in bac1]))
            for p in '1234':
                muc = []
                for r in (x for x in L if x['part'] == p):
                    x, w = thu[r['main_attr_id']][0], '_awaken' if r['star'] == '6' else ''
                    goc, len_ = [a.split(':') for a in x['attr' + w].split('#')], [a.split(':') for a in x['attr_upgrade' + w].split('#')]
                    het = '#'.join('%s:%s:%d' % (a[0], a[1], int(a[2]) + int(r['max_level']) * int(u[2])) for a, u in zip(goc, len_))
                    M = thu[r['minor_attr_id']]
                    tong = sum(int(y['weight']) for y in M)
                    bc = [['Thuộc tính phụ có thể ra (%s dòng)' % r['minor_attr_num'].split(':')[0], ['Thuộc tính', 'Lúc ra', 'Mỗi lần cường hóa phụ', 'Tỷ lệ ra'],
                           [[self.ct(y['attr' + w])[0], '+' + self.ct(y['attr' + w])[1], '+' + self.ct(y['attr_upgrade' + w])[1], self.phan(int(y['weight']), tong)] for y in M]]]
                    if r['top_attr_id'] in dinh:
                        Z = [y for y in dinh[r['top_attr_id']] if y['skill_id'] in self.sk]
                        bc.append(['Dòng Vô Song có thể ra (1 dòng)', ['Dòng', 'Hiệu quả', 'Tỷ lệ ra'], [[chu(self.sk[y['skill_id']]['Name']), chu(self.sk[y['skill_id']]['Desc']), self.phan(int(y['weight']), sum(int(z['weight']) for z in Z))] for y in Z]])
                    muc.append(dict(nhan=pt(r), ten='%s, mảnh %s, phẩm %s' % (chu(b['name']), p, pt(r)), anh=['bp', '%s_%s_%d' % (b['id'], p, pc(r))], bc=bc, dong=[
                        ['Thuộc tính chính', self.ctn(x['attr' + w])], ['Mỗi cấp cường hóa', self.ctn(x['attr_upgrade' + w])], ['Cường hóa hết cấp ' + r['max_level'], self.ctn(het)]]))
                k += self.ph('Mảnh ' + p, self.chon('Mảnh %s (%s)' % (p, {'1': 'phía trên', '2': 'bên phải', '3': 'phía dưới', '4': 'bên trái'}[p]), muc))
            k += self.ph('Chi phí', self.o('Chi phí cường hóa', self.gon([(int(r['level']), self.mon(r['progression'])) if self.mon(r['progression']) else (int(r['level']), [(chu(self.items_name['100010']), int(r['exp']))] + self.mon(r['coin'])) for r in U]), moi=False), nhom='Cường hóa')
            k += self.ph('Chi phí', self.o('Cường hóa thuộc tính phụ', [['Lên cấp ' + r['level'], 'cường hóa thuộc tính phụ %s lần' % r['minor_attr']] for r in U if r['minor_attr'] not in ('', '0')]), nhom='Thuộc tính phụ')
            k += self.ph('Chi phí', self.o('Chi phí ghép và thức tỉnh', [['Lên ' + pt(r), '%s Binh Pháp %s cùng bộ + %s' % (gia['Warpath_transfer_num'], pt(a), self.ghi_mon(self.mon(r['compose_consume'])))] for a, r in zip(bac1, bac1[1:]) if self.mon(r['compose_consume'])]
                         + [['Đỏ lên Vô Song', self.ghi_mon(self.mon(gia['Warpath_awaken_cost']))], ['Tẩy luyện (Vô Song)', self.ghi_mon(self.mon(gia['Warpath_recast_cost']))], ['Khóa mỗi dòng khi tẩy', self.ghi_mon(self.mon(gia['Warpath_recast_lock_cost']))]], moi=False), nhom='Ghép, thức tỉnh, tẩy luyện')
            k += [self.huong_dan('76'), self.huong_dan('191'), self.huong_dan('192')]
            self._tb('bp' + b['id'], chu(b['name']), NHOM_TB[3], i, k, [(self.tex('Warpath/Texture/zhanyi_' + b['icon']), '')], 'Binh Pháp, bộ 4 món' + (' · hợp với ' + NGHE[b['recommend_job']] if b['recommend_job'] in NGHE else ''))

    def tb_ngoc(self, gia, icon):
        D = {}
        for r in hang(self.T, 'Diamond_Diamonds'):
            D.setdefault(int(r['attr_type']), []).append(r)
        gh = dict(x.split('_', 1) for x in gia['Diamond_upgrade_comsume'].split('#'))
        for t, L in sorted(D.items()):
            L.sort(key=lambda r: int(r['level']))
            ghep = lambda r: '%s viên cấp %d + %s' % (gia['Diamond_upgrade'], int(r['level']) - 1, self.ghi_mon(self.mon(re.sub(r'^\d+_', '', gh[r['level']])))) if r['level'] in gh else 'không ghép'
            k = self.ph('Từng cấp', self.chon('Từng cấp', [dict(nhan='Cấp ' + r['level'], ten=chu(r['name']), anh=icon(r['icon']), pc={'6': 8, '7': 8, '8': 8}.get(r['color'], int(r['color'])),
                    dong=[['Chỉ số', self.ctn(r['attr'])], ['Ghép từ', ghep(r)], ['Tách ra nhận', self.ghi_mon(self.mon(r['salvage']))]]) for r in L]))
            k += self.ph('So sánh các cấp', self.bang('Chỉ số từng cấp', ['Cấp', 'Chỉ số', 'Ghép ra viên này', 'Tách ra nhận'], [['Cấp ' + r['level'], self.ctn(r['attr']), ghep(r), self.ghi_mon(self.mon(r['salvage']))] for r in L],
                           'Một Tinh Bàn khảm tối đa %s viên cùng thuộc tính.' % gia['Diamond_same_attr']))
            k.append(self.huong_dan('108', ('152', '153')))
            self._tb('ngoc%02d' % t, re.sub(r' Cấp \d+$', '', chu(L[0]['name'])), NHOM_TB[4], t, k, [(icon(r['icon']), 'Cấp ' + r['level']) for r in reversed(L)], 'Bảo Thạch thuộc tính kép' if L[0]['double_attr'] == '1' else 'Bảo Thạch thuộc tính đơn')
        C = hang(self.T, 'Diamond_Container')
        S = {}
        for r in hang(self.T, 'Diamond_Skill_library'):
            S.setdefault((int(r['hole_id']), r['diamond_level']), []).append(r)
        k = self.ph('Chỉ số', self.bang('Chỉ số Tinh Bàn', ['Cấp', 'Chỉ số', 'Số ô khảm', 'Dòng đặc biệt'], [['Cấp ' + r['level'], self.ctn(r['attr']), r['hole'], r['special_attr'] if r['special_attr'] != '0' else 'chưa có'] for r in C if int(r['level']) % 5 == 0], 'Bảng ghi mỗi 5 cấp.'))
        k += self.ph('Nâng cấp', self.o('Chi phí nâng Tinh Bàn', [['Kích hoạt', self.ghi_mon(self.mon(C[0]['consume']))]] + self.gon([(int(r['level']), self.mon(r['consume'])) for r in C[1:]]), moi=False))
        for (o, c), L in sorted(S.items()):
            k += self.ph('Kỹ năng', self.chon('Mở khi tổng cấp khảm đạt %s' % c, [dict(nhan=chu(self.sk[r['skill_id']]['Name']), anh=self.hinh_kn(r['skill_id']), dong=[['Hiệu quả', chu(self.sk[r['skill_id']]['Desc'])], ['Mở khi', 'tổng cấp khảm đạt ' + c]]) for r in L if r['skill_id'] in self.sk], 0, False), nhom='Ô %d (cấp %s)' % (o, c))
        A = {}
        for r in hang(self.T, 'Diamond_Attr_library'):
            A.setdefault(int(r['library_id']), []).append(r)
        mau = sorted({r['color'] for L in A.values() for r in L}, key=int)
        dt = {}
        for L in A.values():
            for r in L:
                dt.setdefault(self.ct(r['attr'])[0], {}).setdefault(r['color'], set()).add(int(r['attr'].split(':')[2]))
        k += self.ph('Tẩy luyện', self.bang('Dòng đặc biệt có thể ra', ['Thuộc tính'] + [PHAM[int(c)] for c in mau], [[n] + ['%g%%–%g%%' % (min(d[c]) / 100, max(d[c]) / 100) if c in d else '' for c in mau] for n, d in dt.items()]), nhom='Dòng có thể ra')
        dg = []
        for r in hang(self.T, 'Diamond_Refine'):
            L = A[int(r['library_id'])]
            tong = sum(int(x['weight']) for x in L)
            dg.append(['Mức %s (tẩy %s lần)' % (r['id'], r['number'] or 0)] + [self.phan(sum(int(x['weight']) for x in L if x['color'] == c), tong) for c in mau])
        k += self.ph('Tẩy luyện', self.bang('Tỷ lệ phẩm chất khi tẩy luyện', ['Mức tẩy luyện'] + [PHAM[int(c)] for c in mau], [[a] + [x if x != '0%' else '' for x in b] for a, *b in dg]), nhom='Tỷ lệ')
        r = hang(self.T, 'Diamond_Refine')[0]
        k += self.ph('Tẩy luyện', self.o('Chi phí tẩy luyện', [[n, self.ghi_mon(self.mon(r[c]))] for n, c in (('Không khóa', 'consume'), ('Khóa 1 dòng', 'consume_lock1'), ('Khóa 2 dòng', 'consume_lock2'))], moi=False), nhom='Chi phí')
        k.append(self.huong_dan('108'))
        self._tb('tinhban', 'Tinh Bàn', NHOM_TB[4], 0, k, [(self.tex('Item/ItemIcon/item_icon_gemstone_piece'), '')], 'Bàn khảm Bảo Thạch của võ tướng, tối đa cấp ' + C[-1]['level'])

    def tb_yeu_linh(self, gia, icon):
        E = {}
        for r in hang(self.T, 'Wraiths_WraithsEquip'):
            E.setdefault(r['position'], []).append(r)
        for i, p in enumerate(sorted(E)):
            L = sorted(E[p], key=lambda r: int(r['id']))
            ten = {r['id']: chu(r['name']) for r in L}
            pham = lambda r: '%s %s sao' % (PHAM[int(r['quality'])], r['star'])
            tu = lambda r: '%s %s' % (r['consume_materials'], ten[r['perId']]) if r['perId'] in ten else 'món gốc'
            len_ = {r['perId']: '%s món này thành %s' % (r['consume_materials'], ten[r['id']]) for r in L}
            k = self.ph('Từng cấp', self.chon('Từng cấp', [dict(nhan='Cấp %d' % (j + 1), ten=ten[r['id']], anh=icon(r['icon']), pc=int(r['quality']), sao=r['star'], dong=[['Phẩm chất', pham(r)], ['Chỉ số', self.cs(r['attr'])], ['Ghép từ', tu(r)], ['Ghép lên cấp sau', len_.get(r['id'], '')]]) for j, r in enumerate(L)]))
            k += self.ph('So sánh các cấp', self.bang('Chỉ số từng cấp', ['Tên', 'Phẩm chất', 'Chỉ số', 'Ghép từ'], [[ten[r['id']], pham(r), self.cs(r['attr']), tu(r)] for r in L]))
            H = {}
            for r in reversed(L):
                H.setdefault(r['icon'], (icon(r['icon']), PHAM[int(r['quality'])]))
            self._tb('yl' + p, PHU_KIEN[p], NHOM_TB[5], i, k, list(H.values()), 'Linh Khí của Yêu Linh, %d cấp' % len(L))

    def tb_danh_khi(self, gia, icon):
        E, Q = {}, {r['id']: chu(r['name']) for r in hang(self.T, 'Emperor_QualityName')}
        for r in hang(self.T, 'Emperor_Equip'):
            E.setdefault(int(r['type']), []).append(r)
        if not E:
            return
        A = {}
        for r in hang(self.T, 'Emperor_AttrLibrary'):
            A.setdefault(r['library_id'], []).append(r)
        kho_ = lambda m: tuple(sorted({int(x['attr_tab']) for x in A.get(m, [])}))
        nhom = {}
        for t in sorted(E):
            nhom.setdefault(kho_(E[t][0]['attr_library']), []).append(t)
        self.cs('')
        pc_ = lambda v: '%g%%' % (v / 100)
        mau = {r['id']: int(r['color']) for r in hang(self.T, 'Emperor_QualityName')}
        ten_mau = {}
        for i, n in Q.items():
            ten_mau.setdefault(mau[i], re.sub(r' \d+$', '', n))
        bang_ = {}                                                                # nhóm thuộc tính -> {màu: các dòng}
        for tabs, ts in nhom.items():
            for r in E[ts[0]]:
                L = A.get(r['attr_library'], [])
                if L:
                    v = [int(x['attr']) for x in L]
                    bang_.setdefault(tabs, {}).setdefault(mau[r['quality']], []).append([Q[r['quality']], r['num'], '–'.join(dict.fromkeys((pc_(min(v)), pc_(max(v))))), pc_(max(int(x['value_max']) for x in L)), self.ghi_mon(self.mon(r['resolve']))])
        cot = ['Phẩm chất', 'Số dòng', 'Mỗi dòng lúc gốc', 'Mỗi dòng cao nhất', 'Tách ra nhận']
        cua = {t: tabs for tabs, ts in nhom.items() for t in ts}
        k = self.ph('16 loại', self.chon('Chọn loại Danh Khí', [dict(nhan=chu(E[t][0]['name']), ten='Danh Khí ' + chu(E[t][0]['name']), anh=['dk', '%d_8' % t],
                bc=[['Thuộc tính có thể ra (%d loại)' % len(cua[t]), ['Thuộc tính', 'Lúc gốc, từ phẩm thấp nhất tới cao nhất', 'Cao nhất ở phẩm cao nhất'], [[self._tt[str(a)][0]] + (lambda V: ['%s → %s' % (pc_(min(v for v, _ in V)), pc_(max(v for v, _ in V))), pc_(max(m for _, m in V))])([(int(x['attr']), int(x['value_max'])) for r in E[t] for x in A.get(r['attr_library'], []) if int(x['attr_tab']) == a]) for a in cua[t]]],
                    ['Chỉ số theo phẩm chất', cot, [x for m in sorted(bang_[cua[t]]) for x in bang_[cua[t]][m]]]]) for t in sorted(E)], 0))
        k[0]['mo1'] = 1
        nhan_ = lambda tabs: 'Diệt, kháng phe' if tabs[0] >= 70 else 'Tăng' if 15 in tabs else 'Giảm'
        k += self.ph('Từng phẩm chất', self.chon('Chọn phẩm chất', [dict(nhan=ten_mau[m], anh=['dk', '1_%d' % m], dong=[['Nhóm ' + nhan_(tabs).lower(), ', '.join(chu(E[t][0]['name']) for t in ts)] for tabs, ts in nhom.items()],
                bc=[['Chỉ số nhóm ' + nhan_(tabs).lower(), cot, bang_[tabs].get(m, [])] for tabs in nhom]) for m in sorted(ten_mau)]))
        L = hang(self.T, 'Emperor_BookLevel')
        k += self.ph('Danh Khí Phổ', self.bang('Cấp Danh Khí Phổ', ['Cấp', 'EXP cần', 'Cấp Danh Khí rút được'], [['Cấp ' + r['id'], format(int(r['exp'] or 0), ',').replace(',', '.'), '%s–%s' % (r['equip_bottom'], r['equip_top'])] for r in L]), nhom='Theo cấp')
        dg = []
        for r in hang(self.T, 'Emperor_BookQuality'):
            w = [int(x) for x in r['weight'].split('#')]
            co = [i for i, x in enumerate(w) if x]
            dg.append(dict(nhan='Bậc ' + r['id'], dong=[['Lên bậc này tốn', self.ghi_mon(self.mon(r['exp'])) or 'có sẵn']], bc=[['Tỷ lệ ra', ['Phẩm chất', 'Tỷ lệ'], [[Q.get(str(i + 1), i + 1), self.phan(w[i], sum(w))] for i in reversed(co)]]]))
        k += self.ph('Danh Khí Phổ', self.chon('Tỷ lệ theo bậc Danh Khí Phổ', dg, 0, False), nhom='Theo bậc')
        k += self.ph('Danh Khí Phổ', self.o('Chi phí rút', [['Mỗi lần', self.ghi_mon(self.mon(gia['emperor_lottery_cost']))]], moi=False), nhom='Theo cấp')
        k.append(self.huong_dan('268'))
        self._tb('danhkhi', 'Danh Khí', NHOM_TB[6], 0, k, [(['dk', '1_8'], '')], 'Trang bị của Nhân Hoàng, %d loại, cộng cho toàn đội ra trận' % len(E))

    def nhan_vat(self):
        """Nhân vật của người chơi (nam, nữ) cùng trang phục, và quái trong các ải."""
        R = hang(self.T, 'Dress_Role_skin')
        for ma, gioi, d, nn in (('nam', 'Nam', 'm', 'background'), ('nu', 'Nữ', 'f', 'background_f')):
            S = []
            for r in R:
                bac = []
                nang = {x.split('_', 1)[0]: x.split('_', 1)[1].split(':') for x in (r.get('up_cost') or '').split('|') if '_' in x}
                kn = {x.split('_')[0]: x.split('_')[1] for x in (r.get('skill') or '').split('|') if '_' in x}
                for x in (r.get('up_attribute') or '').split('|'):
                    if '_' in x:
                        c, a = x.split('_', 1)
                        g = nang.get(c)
                        bac.append(['Cấp ' + c, self.cs(a) + (' · nâng tốn %s %s' % (g[2], self.items_name.get(g[1], 'nguyên liệu')) if g and len(g) == 3 else '')])
                k = [self.o('Chỉ số và nguyên liệu nâng cấp', bac, moi=False)]
                L = [(c, i) for c, i in kn.items() if i in self.sk]
                if L:
                    k.append(self.kn('Kỹ năng trang phục', [i for _, i in L], ['Cấp ' + c for c, _ in L]))
                nen = r.get(nn) or r.get('background')
                S.append(dict(id=r['id'] + d, ten=chu(r['name']), hien=r.get('show') != '0', kynang=[q for q in k if q], nen=self.tex('Hero/Texture/HeroBagBg/' + nen) if nen else None, giong=[],
                              hinh=[dict(f=self.sp(n), ten=c) for n, c in ((r.get('lihui_' + d), ''), (r.get('model_' + d), 'Trong trận')) if self.sp(n)]))
            if S:
                self.them('nc:' + ma, True, 'Nhân Vật Chính (%s)' % gioi, [], [(h['f'], h['ten']) for h in S[0]['hinh']], cancu='bảng trang phục nhân vật của game')
                self.the['nc:' + ma]['skin'] = S[1:]
        co = set()
        for r in hang(self.T, 'Hero_HeroBase'):
            p = r.get('painting') or ''
            if p.startswith('beauty_monster_') and p not in co and self.sp(p):
                co.add(p)
                k = [self.kn('Kỹ năng', [i]) for i in (r.get('skills') or '').split('#') + [x.split(':')[0] for x in (r.get('talent') or '').split('#')] if i in self.sk]
                self.them('quai:' + r['id'], True, chu(r['name']), k, [(self.sp(p), ''), (self.sp(r.get('model')), 'Trong trận')], self.giong_tuong(r.get('voice') or ''), cancu='bảng tướng của game')

    def tuong_an(self):
        """Tướng được nhắc tên ở bảng khác nhưng chưa có trong bảng tướng."""
        for bang, cot in (('Hero_HeroFallback', 'model_id'), ('equip_Weapon', 'hero')):
            for r in hang(self.T, bang):
                h, ten = r.get(cot) or '', chu(r.get('name') if cot == 'model_id' else r.get('hero_name'))
                k = 'tuong:' + h
                if re.fullmatch(r'4\d{3}00', h) and k not in self.the and ten and not HAN.search(ten):
                    c = {'44': 'shen_', '45': 'mo_', '46': 'ling_', '47': 'hun_', '41': 'wei_', '42': 'shu_', '43': 'wu_'}.get(h[:2], '') + self._phienam().get(self.goc(ten), '?')
                    self.them(k, False, self.goc(ten), [], [(self.sp('beauty_' + c), ''), (self.sp('fight_' + c), 'Trong trận')], self.giong_tuong(c), phu=PHE.get(h[:2], 'Tướng bậc mới'), cancu='game có nhắc tên và mã, chưa có kỹ năng')
                    self.xep(k, int(h[:2]) if h >= '440000' else 40, (2, 0, h))

    def cv_an(self):
        """Cổ Vật được nhắc trong quà nhưng bảng Cổ Vật chưa khai báo; gán cho tướng chưa ra cùng nghề theo thứ tự."""
        L = {}
        for m in re.findall(r'(?<!\d)54:(5\d{6})(?!\d)', self.T.get('Item_Gift', '')):
            if 'cv:' + m not in self.the and m[:4] in self.mau_cv:
                L.setdefault((int(m[2]) * 10 + (int(m[3]) + 1) // 2, m[-3:]), set()).add(m)
        cho = [t for t in sorted(self.the.values(), key=lambda t: (t.get('tl_stt', 1e9), t['khoa'])) if t['loai'] == 'tuong' and not t['hien'] and not any(b['mon'] for b in t.get('bo', ()))]
        for (_, so), ma in sorted(L.items()):
            r = self.mau_cv[min(ma)[:4]]
            q = int(r['quality'])
            nghe = NGHE.get(self.mau_cv[min(ma)[:4]].get('job'), '')
            ung = [t for t in cho if t.get('nghe') == nghe and nghe]
            t = ung[0] if ung else None
            for m in sorted(ma):
                r = self.mau_cv[m[:4]]
                goc = next((x for x in hang(self.T, 'Antique_Antique') if x['id'][:4] == m[:4]), r)
                self.xep('cv:' + m, q, int(m))
                self.them('cv:' + m, False, chu(goc['name']), [], [(self.sp(goc['model']), ''), (self.tex('Item/Antique/Small/cangpin_s_' + goc['icon']), 'Biểu tượng')],
                          phu='%s · %s' % (chu(goc['type_name']), 'dành cho ' + t['ten'] if t else nghe), cancu='mã có trong hộp quà của game, bảng Tàng Phẩm chưa ghi; tướng ghép theo nghề và thứ tự ra mắt')
                self.the['cv:' + m].update(cua=t['khoa'] if t else '', cung=['cv:' + y for y in sorted(ma) if y != m], nhan='nhieu' if len(ung) == 1 else 'thutu')
            if t:
                cho.remove(t)
                t.setdefault('bo', []).append(dict(hang=q, bac=PHAM.get(q, ''), mon=['cv:' + m for m in sorted(ma)], hien=False, thuoc=[], kn=[], ghichu='Game mới có mã hai món này; ghép với tướng theo nghề và thứ tự ra mắt.'))

    def bo_tai_lieu(self):
        """Kỹ năng bộ trong tài liệu: bù khi game chưa có, còn không thì xếp vào bản dịch khác."""
        for t in self.the.values():
            for q in [q for q in t['kynang'] if q['loai'] == 'Bộ Cổ Vật riêng']:
                b = next((b for b in t.get('bo', ()) if b['hang'] == 5), None)
                if b and b['kn']:
                    q.update(tab='tailieu', ghichu='')
                    continue
                if not b:
                    b = dict(hang=5, bac='Đỏ', mon=[], hien=False, thuoc=[], kn=[], ghichu='')
                    t.setdefault('bo', []).insert(0, b)
                b['kn'] = q['bac']
                b['ghichu'] = (b['ghichu'] + ' ' if b['ghichu'] else '') + 'Kỹ năng bộ theo %s.' % tailieu.NGUON
                t['kynang'].remove(q)

    def tu_ghep(self):
        """Món mới chưa ai đặt tên, ghép hình trong ten_rieng.json: chương trình tự nối khi chỉ có một cách nối."""
        tu = set(re.findall(r'[A-Za-z0-9_]+', '\n'.join(self.T.values())))
        for loai, mau, tien in (('thu', r'shenshou_[a-z]+', ''), ('yl', r'yaoling_[a-z]+', ''), ('tuong', r'beauty_ling_[a-z]+', '46'), ('tuong', r'beauty_hun_[a-z]+', '47')):
            H = [n for n, p in self.hinhsp.items() if re.fullmatch(mau, n) and re.match(r'(Beauty|YaoLing|ShenShou/Beauty)/', p) and n not in tu and n not in self.dung_tep]
            C = [t for t in self.the.values() if t['loai'] == loai and not t['hien'] and t['khoa'].split(':')[1].startswith(tien) and t['kynang'] and not any(not h['ten'] for h in t['hinh'])]
            if len(H) == 1 and len(C) == 1:
                C[0]['hinh'].insert(0, dict(f=self.sp(H[0]), ten=''))
                C[0]['cancu'] += '; hình do chương trình tự ghép vì chỉ còn đúng một mô hình chưa dùng'
        co = {t['sukien'].lower() for t in self.the.values()}
        for _, _, s in self.ve():
            if s.lower() not in co:
                L = [t for t in self.the.values() if not t['hien'] and not t['sukien'] and t['loai'] != 'cv' and len(t['ten']) > 4 and tailieu.bo(t['ten']) in tailieu.bo(s)]
                if len(L) == 1:
                    L[0]['sukien'] = s
        for bang in self.T:                                                   # bảng mảnh của một loại vật phẩm hoàn toàn mới
            m = re.fullmatch(r'Item_(\w+)Pieces', bang)
            if m and m[1] not in ('Beast', 'Diamond', 'Emperor', 'Hero', 'JobWeapon', 'Stratagem', 'Treasure', 'Warpath', 'Wraiths'):
                for r in hang(self.T, bang):
                    if r.get('name'):
                        k = 'khac:%s-%s' % (m[1], r['id'])
                        self.them(k, False, chu(r['name']), [], [(self.tex('Item/ItemIcon/item_icon_' + (r.get('icon') or r['id'])), 'Mảnh')], phu='Loại vật phẩm mới', dd=chu(r.get('desc')), cancu='bảng mảnh mới của game')
                        self.xep(k, r.get('quality'), int(r['id']))

    def le(self):
        """Kỹ năng không bảng nào nhắc tới: hệ thống mới, hoặc loại chưa có trong danh sách trên."""
        nhac = set()
        for k, v in self.T.items():
            if k not in ('Skill_SkillTable', 'Skill_SkillBuf', 'Skill_soulskill'):
                nhac |= set(re.findall(r'\d{7,}', v))
        G = {}
        for i, r in self.sk.items():
            if len(i) >= 7 and not re.match(r'4\d{6}$|10003|10002[0-4]|60\d{6}$|9\d{7}$|20\d{6}$|12\d{7}$|7\d{6}$|100\d{4}$', i):
                kw = chu(r['KeywordDesc'])
                G.setdefault((i[:-3] if len(i) < 9 else i[:5], kw if not HAN.search(kw) else ''), []).append(i)
        for (g, kw), ids in G.items():
            loai = 'cm' if 'chiến mã' in kw.lower() else 'bc' if 'bảo châu' in kw.lower() else 'khac'
            if any(i in nhac for i in ids):
                continue
            ids = sorted(ids)
            ten = chu(self.sk[ids[-1]]['Name'])
            self.them('%s:%s' % (loai, g), False, '', [self.kn(kw or 'Kỹ năng', ids)], phu='Hệ thống mới, chưa mở' if loai != 'khac' else kw)
            t = self.the['%s:%s' % (loai, g)]
            if t['ten'] == 'Chưa rõ tên':
                if ten and ten != '0':
                    t.update(ten=ten, nhan='kynang', cancu='tên lấy từ kỹ năng; chưa bảng nào trong game dùng tới')
                elif loai == 'bc':
                    t.update(ten='Bảo Châu số %d' % (int(g) - 13000), nhan='chua')

    def tat_ca(self):
        for f in (self.thu, self.yl, self.tuong, self.tuong_an, self.cac_loai_don, self.trang_phuc, self.co_vat, self.tinh_chau, self.trang_bi, self.tinh_nang, self.nhan_vat, self.le):
            f()
        for k, r in self.R.items():                                          # món chỉ có hình, không có kỹ năng
            if k.startswith('hinh:'):
                g = self.the.get(r.get('gop'))
                if g:                                                       # hình này đã biết là của món nào
                    if not any(not x['ten'] for x in g['hinh']):
                        g['hinh'] = [dict(f=self.tex(p), ten=c) for p, c in r['tex'] if self.tex(p)] + g['hinh']
                    continue
                self.the[k] = dict(khoa=k, loai=r['loai'], hien=False, ten=r['ten'], phu=r.get('phu', ''), dacdiem='', sukien='', nhan=r.get('nhan', 'nhieu'), cancu=r.get('can_cu', ''), kynang=[],
                                   hinh=[dict(f=self.tex(p), ten=c) for p, c in r['tex'] if self.tex(p)], giong=[])
        if self.TL.get('muc'):
            tailieu.ghep(self.the, self.TL)
        ra = {t['ten'] for t in self.the.values() if t['loai'] == 'tuong' and t['hien'] and t['khoa'] >= 'tuong:46'}
        for t in self.the.values():                                            # bản Thần, Ma bị bỏ vì game đã ra bản Linh cùng tên
            if t['loai'] == 'tuong' and not t['hien'] and t['khoa'] < 'tuong:46' and t['ten'] in ra:
                t.update(bo_do=True, cancu=t['cancu'] + '; game đã ra bản Linh cùng tên nên bản này có thể đã bị bỏ')
        self.chien_dau()
        self.sk_su_kien()
        self.cv_an()
        self.bo_tai_lieu()
        self.tu_ghep()
        self.chia_bac()
        self.xep_menu()
        return self.the

    def xep_menu(self):
        """Đặt từng trang vào đúng chỗ của nó trong menu game: mc = mã mục, nh = tên nhóm trong mục, _mi = thứ tự."""
        tim, ten = {}, dict(LOAI)
        n = 0
        for _, _, muc in MENU:
            for ma, tm, chon in muc:
                for c in chon:
                    n += 1
                    tim[c] = (ma, tm, n, len(chon) > 1)
        for k, t in self.the.items():
            l, b = t['loai'], t['bac']
            ma, tm, i, nhieu = tim.get(k) or tim.get(l + '/' + b) or tim[l]
            if l in ('tn', 'tb'):
                t['bac'] = tm if l == 'tn' else b
            t['mc'] = ma
            t['nh'] = tm if l == 'tn' or k in tim else b if l == 'tb' or not nhieu else ' · '.join(x for x in (ten[l], b) if x)
            t['mi'] = i

    def chia_bac(self):
        """Gắn bậc (tên + số để xếp) và thứ tự ra mắt; món chưa có bảng lấy bậc của món cùng loại ngay trước nó."""
        ve = {}
        for i, (_, _, s) in enumerate(self.ve()):
            ve.setdefault(s.lower(), i)
        nhom = {}
        for k, t in self.the.items():
            nhom.setdefault(t['loai'], []).append(t)
        for l, L in nhom.items():
            q0 = None
            for t in sorted(L, key=lambda t: t['khoa']):
                q, tt = self.tt_.get(t['khoa'], (None, 0))
                if q is None and l in ('thu', 'yl', 'cn', 'bv', 'nt', 'nh', 'km'):
                    q = q0
                if q is None:
                    q = t.get('tl_hang')
                elif t.get('tl_hang') and not t['hien'] and self.tt_.get(t['khoa'], (None,))[0] is None:
                    q = t['tl_hang']                                        # bậc mới chỉ là đoán theo món trước: tài liệu nói rõ hơn
                q0 = q if q is not None else q0
                t['hang'] = q if q is not None else -1
                t['bac'] = '' if q is None else TUONG.get(q, '') if l == 'tuong' else PHAM.get(q, 'Phẩm chất %d' % q)
                t['bac'] = t.get('tl_bac') or t['bac']
                t['_tt'] = (not t['hien'], ve.get(t['sukien'].lower(), 1e9) if not t['hien'] and t['sukien'] else 1e9, 1e9 if t['hien'] else t.get('tl_stt', 1e9), tt if isinstance(tt, tuple) else (0, tt, ''))
            for i, t in enumerate(sorted(L, key=lambda t: (0 if l in ('tb', 'tn') else -t['hang'], t['_tt'], t['khoa']))):
                t['tt'] = i
            for i, t in enumerate(sorted(L, key=lambda t: (t['_tt'], t['khoa']))):           # dòng thời gian của cả loại: cho nút Ra trước, Ra sau
                t['lich'] = i
            if l in ('tuong', 'thu', 'yl', 'cn', 'bv', 'nt', 'nh'):               # thứ tự ra mắt riêng của từng loại, không kể bậc
                for i, t in enumerate(sorted((t for t in L if not t['hien'] and not t.get('bo_do')), key=lambda t: (t['_tt'], t['khoa']))):
                    t['ra'] = i + 1
        for t in self.the.values():
            for x in ('_tt', 'tl_stt', 'tl_hang', 'tl_bac'):
                t.pop(x, None)

    def ve(self):
        """Vé sự kiện theo thứ tự trong game -> [(mã, tên vé, tên sự kiện)]."""
        o = []
        for r in hang(self.T, 'Item_ItemBase'):
            m = re.search(r'(?:tham gia|dùng (?:cho|ở)) (?:sự kiện|hoạt động) (?:sự kiện )?(.+?)(?=,|;| đổi thưởng| sẽ | thu hồi| kết thúc|\.\s|\.?$)', chu(r['desc']), re.I)
            if re.fullmatch(r'101\d{3}', r['id']) and m:
                o.append((int(r['id']), chu(r['name']), re.sub('uỵ', 'ụy', m.group(1)).strip()))
        return o

    def le_tep(self):
        """Hình, giọng của nhân vật mà không bảng nào nhắc tới và cũng chưa gắn với món nào."""
        tu = set(re.findall(r'[A-Za-z0-9_]+', '\n'.join(self.T.values())))
        o = []
        for n, p in self.hinhsp.items():
            if re.match(r'(Beauty|YaoLing|ShenShou/Beauty|Skin/Beauty)/', p) and n not in tu and n not in self.dung_tep and not re.search(r'BJ|^ylbj', n):
                o.append(['sp', n])
        for p in self.anh:
            n = p.split('/')[-1]
            if re.match(r'BaoWu/lihui/', p) and n not in tu and n not in self.dung_tep:
                o.append(['tex', p])
        for n, p in self.nhac.items():
            if re.search(r'audio_(fight_hero_talk|fight_hero_skill|fight_hero_beauty|beauty_hero)/|^yaoling/', p) and n not in tu and n not in self.dung_tep:
                v = re.sub(r'_(show_?\d+|talk(_\d+)?|\d+)$', '', n)
                if v not in tu and not any(x in tu for x in ('fight_' + v, 'beauty_' + v)):
                    o.append(['nhac', p])
        return sorted(o)
