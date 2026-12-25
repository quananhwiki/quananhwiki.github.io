# -*- coding: utf-8 -*-
"""Mục Tính Năng: các hệ thống nuôi đội hình không phải một món đồ (Tinh Đồ, Minh Văn, Thần Thụ, Quan Chức...).

Quy ước trong bảng của game (đã đối chiếu với mã game): chỉ số ở mỗi dòng cấp là TỔNG tới cấp đó, trừ vài bảng ghi rõ dưới đây.
Chi phí: bảng có chi phí ở cấp 0 và bằng 0 ở cấp cuối là phí để lên cấp KẾ TIẾP (lech=1); còn lại là phí để ĐẠT cấp đó (lech=0).
"""
import re

from kho import hang

NHOM_TN = ['Hồn Tướng', 'Ngọc Tỷ', 'Võ tướng', 'Toàn đội', 'Bộ sưu tầm', 'Quân đoàn và Cửu Châu', 'Sơn Hải Linh Quyển']
PHE_DT = {'1': 'Ngụy', '2': 'Thục', '3': 'Ngô', '4': 'Thần', '5': 'Ma', '6': 'Linh', '7': 'Hồn'}
NGHE_ = {'1': 'Hổ Vệ', '2': 'Tiên Phong', '3': 'Mưu Sĩ', '4': 'Phương Sĩ'}
NGHE_MA = {'2': '1', '3': '2', '4': '3', '5': '4'}
TRANG_MV = {'1': 'Thanh Long', '2': 'Bạch Hổ', '3': 'Chu Tước', '4': 'Huyền Vũ'}
SO = lambda n: format(int(n), ',').replace(',', '.')


class TinhNang:
    # ---- đồ nghề
    def _tn(self, ma, ten, nhom, stt, k, H, phu, dd='', ca=()):
        k = [q for q in k if q]
        if not k:
            return
        self.them('tn:' + ma, True, ten, k, [h for h in H if h[0]], phu=phu, dd=dd, cancu='bảng tính năng của game')
        self.xep('tn:' + ma, 8, (NHOM_TN.index(nhom), stt, ''))
        self.the['tn:' + ma].update(tl_bac=nhom, vt=self.vat_tu(k), htt=self.hinh_tt(k))

    @staticmethod
    def kh(p):
        """Hình cắt trong tấm lớn của game; 'Gói:đường dẫn' cho gói khác comBundle."""
        return ['kh', p]

    def nhom_dong(self, bang, cot):
        o = {}
        for r in hang(self.T, bang):
            o.setdefault(r[cot], []).append(r)
        return o

    def moc(self, R, tinh, buoc, cap='level', chu='Cấp '):
        """Các dòng ở mốc `buoc` cấp (kèm cấp đầu và cấp cuối): [[nhãn, ...tinh(r)]]."""
        R = sorted(R, key=lambda r: int(r[cap]))
        cuoi = R[-1]
        dau = next((r for r in R if int(r[cap]) > 0), None)
        return [[chu + r[cap]] + tinh(r) for r in R if int(r[cap]) and (int(r[cap]) % buoc == 0 or r is cuoi or r is dau)]

    def phi(self, loai, R, cot, lech, buoc, cap='level', ghichu='', chu='Cấp'):
        """Chi phí gộp theo đoạn, dòng cuối là tổng cả chặng."""
        L = [(int(r[cap]) + lech, self.mon(r[cot])) for r in R]
        L = [x for x in L if x[1]]
        if not L:
            return None
        tong, doan = {}, {}
        for c, m in sorted(L):
            d = doan.setdefault((c - 1) // buoc, [c, c, {}, set()])
            d[1] = c
            d[3].add(tuple(m))
            for t, n in m:
                tong[t] = tong.get(t, 0) + n
                d[2][t] = d[2].get(t, 0) + n
        o = [['%s %d' % (chu, a) if a == b else '%s %d–%d' % (chu, a, b), self.ghi_mon(m.items()) if a == b else ('mỗi %s %s, ' % (chu.lower(), self.ghi_mon(list(k)[0])) if len(k) == 1 else '') + 'cả đoạn: ' + self.ghi_mon(m.items())] for a, b, m, k in doan.values()]
        return self.o(loai, o + [['Cả chặng tới %s %d' % (chu.lower(), max(c for c, _ in L)), self.ghi_mon(tong.items())]], moi=False) | dict(ghichu=ghichu)

    def bien(self, i):
        if not hasattr(self, '_bien'):
            self._bien = {list(r.values())[0]: list(r.values())[2] for r in hang(self.T, 'General_GlobalVariables')}
        return self._bien.get(i, '')

    def an_bat_ky(self, s):
        """'4_1_3' -> '3 ấn Cam 1 sao bất kỳ'."""
        return ' + '.join('%s ấn %s %s sao bất kỳ' % (p[2], {'4': 'Cam', '5': 'Đỏ', '8': 'Vô Song'}.get(p[0], 'phẩm ' + p[0]), p[1]) for p in (x.split('_') for x in (s or '').split('#')) if len(p) == 3)

    def cong(self, L):
        """Cộng nhiều chuỗi chỉ số: [(chuỗi, hệ số)] -> một chuỗi."""
        o = {}
        for s, h in L:
            for x in (s or '').split('#'):
                p = x.split(':')
                if len(p) == 3:
                    o[p[0], p[1]] = o.get((p[0], p[1]), 0) + int(p[2]) * h
        return '#'.join('%s:%s:%d' % (a, b, n) for (a, b), n in o.items())

    def tinh_nang(self):
        for r in hang(self.T, 'Star_Star'):
            self.items_name.setdefault(r['id'], self._chu(r['name']))
        for f in (self.tn_tinh_do, self.tn_than_lien, self.tn_minh_van, self.tn_ngoc_ty, self.tn_phu_linh, self.tn_dinh, self.tn_dong_an, self.tn_cap_tuong, self.tn_hao_kiet, self.tn_than_binh,
                  self.tn_than_binh_thu, self.tn_than_vo, self.tn_tran_hinh, self.tn_than_thu, self.tn_hoa_chung, self.tn_quan_chuc, self.tn_dinh_phu, self.tn_gia_sach, self.tn_tang_pham,
                  self.tn_cam_nang, self.tn_cau_ca, self.tn_quan_doan, self.tn_cuu_chau, self.tn_bau_vat, self.tn_son_hai_kinh):
            try:
                f()
            except (KeyError, IndexError, ValueError, StopIteration) as e:        # game đổi một bảng thì chỉ mất trang đó, không hỏng cả wiki
                print('Tính năng', f.__name__, 'không dựng được:', repr(e)[:150], flush=True)

    # ---- Hồn Tướng
    def tn_tinh_do(self):
        C, G, U = hang(self.T, 'Star_Chapter'), self.nhom_dong('Star_Group', 'chapter'), self.nhom_dong('Star_ChapterUpgrade', 'chapter_id')
        ST = {r['id']: r for r in hang(self.T, 'Star_Star')}
        k, muc = [], []
        for i, c in enumerate(C):
            L, V = G[c['id']], U[c['id']]
            ten = self._chu(c['name'])
            sk = []
            for r in V:
                m, co = r['skill'].split(':')
                if co == '1' and m not in [x[0] for x in sk]:
                    sk.append((m, r['level']))
            muc.append(dict(nhan=ten, ten=ten, anh=self.hinh_kn(c['icon']), dong=[
                ['Số mục', '%d mục, mỗi mục nâng được %s bậc' % (len(L), L[0]['max_level'])],
                ['Giá trị Tinh Đồ tối đa', SO(sum(int(r['count']) * int(r['max_level']) for r in L))],
                ['Nâng đầy mọi mục', self.cs(self.cong([(r['attr'], int(r['max_level'])) for r in L]))],
                ['Thiên phú cấp %s' % V[-1]['level'], self.cs(V[-1]['attr'])]],
                bc=[['Kỹ năng thiên phú', ['Mở ở', 'Tác dụng'], [['Cấp ' + lv, self._chu(self.sk[m]['Name']) + ': ' + self._chu(self.sk[m]['Desc'])] for m, lv in sk if m in self.sk]]]))
        q = self.chon('Chương Tinh Đồ', muc, 0)
        q['mo'] = 1
        k += self.ph('4 chương', q)
        # tra theo Hồn Tướng
        o = []
        for h, r in ST.items():
            L = [(g, c) for c in C for g in G[c['id']] if any(x.split(':')[1] == h for x in g['consume_actual'].split('#'))]
            if not L:
                continue
            can = sum(int(x.split(':')[2]) * int(g['max_level']) for g, _ in L for x in g['consume_actual'].split('#') if x.split(':')[1] == h)
            o.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['name']), pc=int(r['color']), anh=self.tex('Hero/HeroHead/hero_head_' + r['icon']), dong=[['Có mặt trong', '%d mục' % len(L)], ['Cần để nâng đầy mọi mục', '%s bản' % SO(can)]],
                          bc=[[self._chu(c['name']), ['Mục', 'Cần cùng', 'Chỉ số mỗi bậc'], [[self._chu(g['name']), ', '.join(self.items_name.get(x.split(':')[1], '?') for x in g['consume_actual'].split('#') if x.split(':')[1] != h) or 'một mình', self.ctn(g['attr'])] for g, c2 in L if c2 is c]] for c in C]))
        o.sort(key=lambda m: -m['pc'])
        k += self.ph('Tra theo Hồn Tướng', self.chon('Chọn Hồn Tướng', o, 0, False))
        # mọi mục, chia theo giá trị Tinh Đồ
        for c in C:
            nh = {}
            for g in G[c['id']]:
                nh.setdefault(int(g['count']), []).append(g)
            k += self.ph('Mọi mục', self.chon('Mục theo giá trị Tinh Đồ', [dict(nhan='%d điểm' % n, ten='Mục cho %d giá trị Tinh Đồ mỗi bậc' % n, bc=[['%d mục' % len(L), ['Mục', 'Hồn Tướng cần mỗi bậc', 'Chỉ số mỗi bậc', 'Đủ %s bậc' % L[0]['max_level']],
                                              [[self._chu(g['name']), self.ghi_mon(self.mon(g['consume_actual'])).replace(' ×1', ''), self.ctn(g['attr']), self.ctn(self.cong([(g['attr'], int(g['max_level']))]))] for g in L]]]) for n, L in sorted(nh.items())], 0, False) | {'mo': 1}, nhom=self._chu(c['name']))
        for c in C:
            k += self.ph('Thiên phú', self.bang('Chỉ số thiên phú', ['Cấp', 'Chỉ số', 'Cần giá trị Tinh Đồ'], self.moc(U[c['id']], lambda r: [self.ctn(r['attr']), SO(r['limit'])], 10), 'Chỉ số là tổng tới cấp đó, cộng cho toàn đội.'), nhom=self._chu(c['name']))
        k += self.ph('Chi phí thiên phú', self.phi('Chi phí nâng thiên phú (4 chương như nhau)', U[C[0]['id']], 'consume', 0, 10))
        k.append(self.huong_dan('194'))
        self._tn('tinhdo', 'Tinh Đồ', 'Hồn Tướng', 0, k, [(self.hinh_kn(c['icon']), self._chu(c['name'])) for c in C], '%s mục trong %d chương, cộng chỉ số cho toàn đội' % (SO(sum(map(len, G.values()))), len(C)), 'Tiêu hao Hồn Tướng để kích hoạt và nâng bậc các mục.')

    def tn_than_lien(self):
        L = [r for r in hang(self.T, 'Hero_HeroGodChain') if r['job'] == '1']
        o = {}
        for r in L:
            o.setdefault(int(r['level']), []).append(r)
        k = self.ph('Từng cấp', self.chon('Thần Liên từng bậc', [dict(nhan='Bậc %d' % b, ten='Bậc %d (cấp %s–%s)' % (b, R[0]['total_level'], R[-1]['total_level']), dong=[
            ['Tổng tới hết bậc', self.ctn(self.cong([(r['attr'], 1) for r in L if int(r['total_level']) <= int(R[-1]['total_level'])]))]],
            bc=[['6 nấc của bậc', ['Cấp Thần Liên', 'Nấc', 'Cộng thêm'], [['Cấp ' + r['total_level'], self._chu(r['name']), self.ctn(r['attr'])] for r in R]]]) for b, R in sorted(o.items())], 0, False) | {'mo': 1})
        cap = [x.split(':') for x in self.bien('200029').split('#') if ':' in x]
        k += self.ph('Nguồn cấp', self.bang('Linh Tướng cho bao nhiêu cấp', ['Cấp Linh Kỹ', 'Cấp Thần Liên nhận được'], [['Linh Kỹ cấp ' + a, 'cấp ' + b] for a, b in cap]))
        S = {}
        for r in hang(self.T, 'Hero_HeroGodChainSkill'):
            S.setdefault(r['model_id'], []).append(r)
        k += self.ph('Kỹ năng', *[self.kn('Kỹ năng Thần Liên của ' + self._ten_tuong(m), [r['skill'] for r in R], ['Thần Liên cấp ' + r['unlock'] for r in R]) for m, R in S.items()])
        k.append(self.huong_dan('271'))
        self._tn('thanlien', 'Thần Liên', 'Hồn Tướng', 1, k, [(self.tex('Skill/SkillIcon/4701600', 'Skill/SkillIcon/4701601'), '')], 'Nối Hồn Tướng với Linh Tướng để tăng chỉ số', 'Bốn nghề dùng chung một bảng chỉ số.')

    def _ten_tuong(self, m):
        return next((self._chu(r['name']) for r in hang(self.T, 'Hero_HeroBase') if r['model_id'] == m), '') or self.the.get('tuong:' + m, {}).get('ten') or 'tướng chưa ra'

    # ---- Ngọc Tỷ
    def tn_minh_van(self):
        P = self.nhom_dong('EmperorSeal_inscription', 'page')
        mo = self.bien('1300128').split('#')
        PH = {'1': 'Lục', '2': 'Lam', '3': 'Tím', '4': 'Cam', '5': 'Đỏ'}
        k, tong = [], []
        for p, R in P.items():
            O, muc = {}, []
            for r in R:
                if r['type'] == '1':
                    O.setdefault(r['point'], []).append(r)
            for o_, L in O.items():
                het = L[-1]
                phi, dong = {}, []
                for r in L:
                    for t, n in self.mon(r['cost1']):
                        phi[t] = phi.get(t, 0) + n
                    for x in (r['cost2'] or '').split('#'):
                        a = x.split('_')
                        if len(a) == 3:
                            t = 'ấn %s %s sao bất kỳ' % ({'4': 'Cam', '5': 'Đỏ'}.get(a[0], a[0]), a[1])
                            phi[t] = phi.get(t, 0) + int(a[2])
                    if int(r['level']) % 5 == 0 or r['level'] == '1':
                        dong.append(['Cấp ' + r['level'], self.ctn(r['attr']), self.ghi_mon(phi.items())])
                mot = ' + '.join(x for x in (self.ghi_mon(self.mon(L[0]['cost1'])), self.an_bat_ky(L[0]['cost2'])) if x)
                qua = {}
                for r in L:
                    if r['quality'] not in ('', '0'):
                        qua.setdefault(r['quality'], []).append(int(r['level']))
                muc.append(dict(nhan='Ô ' + o_, ten='Ô %s trang %s' % (o_, TRANG_MV.get(p, p)), anh=self.tex('Item/talent/fuling_' + het['icon']), pc=5, dong=[
                    ['Chỉ số cấp %s' % het['level'], self.cs(het['attr'])], ['Chỉ số cấp 1', self.cs(L[0]['attr'])], ['Chi phí cấp đầu', mot],
                    ['Màu theo cấp', ', '.join('%s: cấp %d–%d' % (PH.get(a, a), min(b), max(b)) for a, b in qua.items())]],
                    bc=[['Chỉ số và tổng chi phí theo cấp', ['Cấp', 'Chỉ số tới cấp đó', 'Tổng đã tốn'], dong]]))
            cuoi = [L[-1] for L in O.values()]
            q = self.chon('Chọn ô', muc, 0)
            q['mo'] = 1
            k += self.ph('4 trang', q, nhom=TRANG_MV.get(p, p))
            tam = [r for r in R if r['type'] == '2']
            tong.append(dict(nhan=TRANG_MV.get(p, p), ten='Trang ' + TRANG_MV.get(p, p), dong=[['Mở khi', 'Ngọc Tỷ cấp ' + mo[int(p) - 1] if len(mo) >= int(p) else ''], ['Thứ tự mở', 'từ ô 1; ô sau mở khi ô trước đạt cấp tối đa'], ['Nâng đầy 6 ô', self.cs(self.cong([(r['attr'], 1) for r in cuoi]))],
                ['Tổng Toái Ngọc và Bạch Ngọc', self.ghi_mon(self.mon(tam[0]['recost1'])) if tam else ''], ['Tổng ấn phải nộp', self._bo_qua(tam[0]['recost2']) if tam else ''],
                ['Ô khảm cuối', 'mở sau khi 6 ô đạt cấp tối đa; khảm một Ấn Thụ để nhận chỉ số cơ bản và dòng thuộc tính của nó, kỹ năng của ấn không có tác dụng']]))
        k += self.ph('Tổng kết', self.chon('Tổng kết từng trang', tong, 0, False))
        k.append(self.huong_dan('218', ('326',)))
        t = self.bien('1300129').split(':')
        if len(t) == 3:
            k += self.ph('Tổng kết', self.o('Đặt lại', [['Chi phí', '%s ×%s mỗi lần, chờ %d phút giữa hai lần' % (self.items_name.get(t[1], ''), t[2], int(self.bien('1300130') or 0) // 60)]], moi=False))
        H = []
        for p, R in P.items():
            for i in dict.fromkeys(r['icon'] for r in R if r['icon'] != '0'):
                H.append((self.tex('Item/talent/fuling_' + i), 'Biểu tượng Minh Văn'))
        H = list({h[0][1]: h for h in H if h[0]}.values())
        self._tn('minhvan', 'Minh Văn', 'Ngọc Tỷ', 1, k, [(self.kh('JadeSeal:SpriteFrame/yuxi_d6'), 'Ngọc Tỷ')] + H, '4 trang, mỗi trang 6 ô thuộc tính và 1 ô khảm ấn', 'Mở khi Ngọc Tỷ đạt cấp %s, cộng chỉ số cho toàn đội.' % mo[0])

    def _bo_qua(self, s):
        """Dòng tổng của ô giữa có cả ấn khảm (8_1_1): chỉ kể ấn phải nộp."""
        return self.an_bat_ky('#'.join(x for x in s.split('#') if not x.startswith('8_')))

    def tn_ngoc_ty(self):
        R = hang(self.T, 'EmperorSeal_sealup')
        V = {}
        for r in R:
            V.setdefault(r['tachie'], []).append(r)
        k = self.ph('Từng giai đoạn', self.chon('Hình dáng theo cấp', [dict(nhan='Cấp %s–%s' % (L[0]['level'], L[-1]['level']), ten='Ngọc Tỷ cấp %s đến %s' % (L[0]['level'], L[-1]['level']), anh=self.kh('JadeSeal:SpriteFrame/' + t), dong=[
            ['Chỉ số cấp %s' % L[-1]['level'], self.cs(L[-1]['wholeattr'])], ['Đột phá trong đoạn', ', '.join('cấp ' + r['level'] for r in L if r['upgrade'] == '1') or 'không']]) for t, L in V.items()], 0))
        k += self.ph('Chỉ số', self.bang('Chỉ số theo cấp', ['Cấp', 'Chỉ số', 'Bậc'], self.moc(R, lambda r: [self.ctn(r['wholeattr']), r['grade']], 25), 'Chỉ số là tổng tới cấp đó, cộng cho toàn đội.'))
        k += self.ph('Chi phí', self.phi('Chi phí nâng cấp', R, 'cost', 1, 25))
        k.append(self.huong_dan('218', ('323', '327')))
        self._tn('ngocty', 'Ngọc Tỷ', 'Ngọc Tỷ', 0, k, [(self.kh('JadeSeal:SpriteFrame/' + t), 'Cấp %s–%s' % (L[0]['level'], L[-1]['level'])) for t, L in reversed(V.items())], 'Nâng tới cấp %s, mỗi cấp nhận Điểm Phú Linh' % R[-1]['level'])

    def tn_phu_linh(self):
        TA, UP = hang(self.T, 'EmperorSeal_talent'), self.nhom_dong('EmperorSeal_talentup', 'talentId')
        N = {}
        diem = lambda i: sum(n for r in UP[i] for _, n in self.mon(r['cost']))
        for t in TA:
            L = sorted(UP[t['id']], key=lambda r: int(r['level']))
            c = L[-1]
            g = N.setdefault((self._chu(c['name']), c['icon'], t['type']), [])
            g.append((t, L))
        muc = []
        for (ten, ic, ty), G in N.items():
            het = [L[-1] for _, L in G]
            if ty == '1':
                muc.append(dict(nhan=ten, ten=ten, anh=self.tex('Item/talent/fuling_' + ic), dong=[['Số nút', len(G)], ['Tổng điểm cần', '%d điểm' % sum(diem(t['id']) for t, _ in G)]],
                                bc=[['Từng nút', ['Tác dụng', 'Điểm cần', 'Điều kiện'], [[self._chu(L[-1]['des']), diem(t['id']), self._chu(t.get('unlockdes')) or 'không'] for t, L in G]]]))
                continue
            muc.append(dict(nhan=ten, ten=ten, anh=self.tex('Item/talent/fuling_' + ic), dong=[['Số nút trên cây', len(G)], ['Tổng khi đầy mọi nút', self.cs(self.cong([(r['wholeattr'], 1) for r in het]))], ['Tổng điểm cần', '%s điểm' % SO(sum(diem(t['id']) for t, _ in G))]],
                            bc=[['Từng nút theo thứ tự trên cây', ['Nút', 'Cấp %s' % G[0][1][-1]['level'], 'Điểm cần'], [['Nút %d' % (i + 1), self.ctn(L[-1]['wholeattr']), diem(t['id'])] for i, (t, L) in enumerate(G)]]]))
        tong = sum(diem(t['id']) for t in TA)
        nhan = sum(n for r in hang(self.T, 'EmperorSeal_sealup') for _, n in self.mon(r['award']))
        k = self.ph('Từng loại', self.chon('Loại Phú Linh', muc, 0))
        k += self.ph('Tổng kết', self.o('Tổng cả cây', [['Khi đầy cả cây', self.cs(self.cong([(UP[t['id']][-1]['wholeattr'], 1) for t in TA]))], ['Điểm', 'cần %s điểm; nâng Ngọc Tỷ tới cấp tối đa nhận %s điểm' % (SO(tong), SO(nhan))],
                                                    ['Đặt lại', (lambda p: '%s ×%s' % (self.items_name.get(p[1], ''), p[2]) if len(p) == 3 else '')(self.bien('1300105').split(':'))]], moi=False))
        k.append(self.huong_dan('218', ('324',)))
        self._tn('phulinh', 'Phú Linh', 'Ngọc Tỷ', 2, k, [(self.tex('Item/talent/fuling_' + ic), ten) for ten, ic, _ in N], 'Cây thiên phú của Ngọc Tỷ, %d nút' % len(TA))

    def tn_dinh(self):
        W, D = self.nhom_dong('EmperorSeal_showweight', 'level'), {r['level']: r for r in hang(self.T, 'EmperorSeal_Lingtai')}
        L0 = sorted(W['1'], key=lambda r: int(r['type']))
        k = self.ph('Tỷ lệ', self.bang('Tỷ lệ ra theo cấp đỉnh', ['Cấp đỉnh'] + [self._chu(r['name']) for r in L0], [['Cấp ' + c] + ['%g%%' % (int(r['probability']) / 1e4) for r in sorted(R, key=lambda r: int(r['type']))] for c, R in sorted(W.items(), key=lambda x: int(x[0]))]))
        t, b = 0, []
        for c, r in sorted(D.items(), key=lambda x: int(x[0])):
            if r['needCrystalCount'] != '0':
                t += int(r['needCrystalCount'])
                b.append(['Lên cấp %d' % (int(c) + 1), SO(r['needCrystalCount']), SO(t)])
        k += self.ph('Lên cấp', self.bang('Số lần triệu hồi để lên cấp', ['Mốc', 'Lần triệu hồi', 'Cộng dồn'], b, 'Mỗi lần triệu hồi tốn 1 Thanh Thạch Toái Ngọc và cho 1 điểm tiến độ.'))
        # từng ấn: gộp bảng trọng số của cấp cao nhất và cấp 1
        an, ten = {r['id']: r for r in hang(self.T, 'EmperorSeal_seal')}, {}
        G = self.nhom_dong('EmperorSeal_weight', 'groupId')
        cap = [str(c) for c in (1, 10, 20, 30) if str(c) in G]
        for c in cap:
            s = sum(int(r['rate']) for r in G[c])
            for r in G[c]:
                p = r['reward'].split(':')
                if p[0] == '76' and p[1] in an:
                    a = an[p[1]]
                    ten.setdefault((int(a['quality']), self._chu(a['name'])), {})[c] = '%.3g%%' % (100 * int(r['rate']) / s)
        PQ = {0: 'Trắng', 1: 'Lục', 2: 'Lam', 3: 'Tím', 4: 'Cam', 5: 'Đỏ', 8: 'Vô Song', 10: 'Trân Phẩm'}
        nh = {}
        for (q, n), v in sorted(ten.items(), reverse=True):
            nh.setdefault(q, []).append([n] + [v.get(c, 'không ra') for c in cap])
        k += self.ph('Từng ấn', self.chon('Tỷ lệ từng ấn', [dict(nhan='Ấn ' + PQ.get(q, str(q)), ten='Ấn ' + PQ.get(q, str(q)), pc=q, bc=[['Tỷ lệ ra từng ấn', ['Ấn'] + ['Đỉnh cấp ' + c for c in cap], L]]) for q, L in nh.items()], 0, False) | {'mo': 1})
        k.append(self.huong_dan('218', ('322',)))
        self._tn('dinh', 'Hỗn Nguyên Đỉnh', 'Ngọc Tỷ', 3, k, [(self.tex('Item/ItemIcon/item_icon_110240'), 'Thanh Thạch Toái Ngọc')], 'Tỷ lệ triệu hồi Ấn Thụ theo cấp đỉnh')

    def tn_dong_an(self):
        A, RQ, UP = self.nhom_dong('EmperorSeal_attr', 'poolId'), self.nhom_dong('EmperorSeal_random', 'quality'), self.nhom_dong('EmperorSeal_attrupstage', 'quality')
        PQ = {'1': 'Lục', '2': 'Lam', '3': 'Tím', '4': 'Cam', '5': 'Đỏ', '8': 'Vô Song', '10': 'Trân Phẩm'}
        MD = {'1': 'Trắng', '2': 'Lục', '3': 'Lam', '4': 'Tím', '5': 'Cam', '6': 'Đỏ'}
        k = self.ph('Dòng thuộc tính', self.chon('Dòng theo hạng', [dict(nhan='Hạng ' + p, ten='Dòng thuộc tính hạng ' + p, pc=int(p) - 1, bc=[['Dòng có thể ra', ['Thuộc tính', 'Chỉ số', 'Tỷ lệ trong hạng'],
                    [[self.ct(r['attr'])[0], '+' + self.ct(r['attr'])[1], self.phan(int(r['rate']), sum(int(x['rate']) for x in L))] for r in L]]]) for p, L in sorted(A.items())], -1, False) | {'mo': 1})
        k += self.ph('Tỷ lệ hạng', self.bang('Ấn phẩm nào ra dòng hạng nào', ['Phẩm của ấn'] + ['Hạng ' + p for p in sorted(A)], [['Ấn ' + PQ.get(q, q)] + [next((self.phan(int(r['rate']), sum(int(x['rate']) for x in R)) for r in R if r['poolId'] == p), 'không ra') for p in sorted(A)] for q, R in sorted(RQ.items(), key=lambda x: int(x[0]))]))
        L = [r for r in UP['8'] if r['wakeup'] == '0']
        k += self.ph('Theo sao', self.bang('Dòng thuộc tính mạnh thêm theo sao', ['Sao của ấn', 'Dòng thuộc tính tăng thêm'], [[r['star'] + ' sao', '%g%%' % (int(r['value']) / 100) if r['value'] != '0' else 'không'] for r in L], 'Mọi phẩm dùng chung mức này; thức tỉnh không tăng thêm.'))
        x = lambda i: self.ghi_mon(self.mon(self.bien(i)))
        k += self.ph('Tẩy luyện', self.o('Tẩy luyện', [['Mỗi lần tẩy', x('1300115')], ['Mỗi dòng muốn khóa', 'thêm ' + x('1300116')], ['Điều kiện', 'ấn Vô Song, từ 1 sao']], moi=False))
        k.append(self.huong_dan('218', ('325',)))
        self._tn('dongan', 'Tẩy Luyện Ấn Thụ', 'Ngọc Tỷ', 4, k, [(self.tex('JadeSeal:Texture/yinshou_76170300'), 'Ấn Thụ')], 'Dòng ngẫu nhiên, tỷ lệ và tẩy luyện')

    # ---- Võ tướng
    def tn_cap_tuong(self):
        R = hang(self.T, 'Hero_HeroUpgrades')
        R_ = [r for r in R if r is not R[-1]]
        k = self.ph('Chi phí', self.phi('Chi phí nâng cấp một tướng', R_, 'consumes', 1, 20))
        k += self.ph('Đột phá', self.bang('Mốc đột phá', ['Tới cấp', 'Lên được bậc'], [['Cấp ' + r['level'], 'Bậc %d' % (int(r['grade_limit']) + 1)] for r in R if r['upgrade'] == '1'], 'Tới các cấp này phải đột phá mới nâng tiếp được.'))
        self._tn('captuong', 'Bồi Dưỡng Võ Tướng', 'Võ tướng', 0, k, [(self.tex('Item/ItemIcon/item_icon_100004'), 'EXP Tướng')], 'Chi phí nâng tướng từ cấp 1 tới %s' % R[-1]['level'])

    def tn_hao_kiet(self):
        R = hang(self.T, 'HeroicBookLevel_HeroicBook')
        cap = {}
        for r in R:
            cap.setdefault(int(r['level']), []).append(r)
        dau, cuoi = min(cap), max(cap)
        k = self.ph('Chỉ số', self.bang('Chỉ số theo cấp Hào Kiệt Thư', ['Cấp', 'Chỉ số khi đủ 10 nấc'], [['Cấp %d' % c, self.ctn(L[-1]['attr'])] for c, L in sorted(cap.items()) if c % 10 == 0], 'Chỉ số là tổng tới cấp đó, cộng cho toàn đội.'))
        L = {}
        for i, r in enumerate(R[:-1]):                                         # phí ở mỗi nấc là để sang nấc kế tiếp
            for t, n in self.mon(r['cost']):
                L.setdefault((int(R[i + 1]['level'])), {}).setdefault(t, 0)
                L[int(R[i + 1]['level'])][t] += n
        doan = {}
        for c, m in L.items():
            d = doan.setdefault((c - dau) // 10, [c, c, {}])
            d[1] = c
            for t, n in m.items():
                d[2][t] = d[2].get(t, 0) + n
        k += self.ph('Chi phí', self.o('Chi phí nâng cấp', [['Cấp %d–%d' % (a, b) if a != b else 'Cấp %d' % a, 'cả đoạn: ' + self.ghi_mon(m.items())] for a, b, m in doan.values()], moi=False))
        k += self.ph('Ô chia sẻ', self.bang('Mở ô chia sẻ cấp', ['Ô', 'Mở bằng', 'hoặc bằng'], [['Ô ' + r['location'], self.ghi_mon(self.mon(r['cost'])) or 'mở sẵn', self.ghi_mon(self.mon(r['expend']))] for r in hang(self.T, 'BronzeTree_NobilityBook')]))
        s = [r for r in hang(self.T, 'HeroicBookLevel_LevelMax') if r['add_level'] != '0']
        k += self.ph('Trần cấp', self.bang('Sao của tướng nâng trần cấp', ['Tướng đạt', 'Trần cấp thêm'], [[r['star'] + ' sao', '+' + r['add_level']] for r in s]))
        k.append(self.huong_dan('29', ('48',)))
        self._tn('haokiet', 'Hào Kiệt Thư', 'Võ tướng', 1, k, [(self.kh('Station:SpriteFrame/decroate/nobilityBook'), '')], 'Chia sẻ cấp cho tướng, nâng tiếp từ cấp %d tới %d' % (dau, cuoi))

    def tn_than_binh(self):
        W, U = hang(self.T, 'equip_Weapon'), self.nhom_dong('equip_Weapon_Upgrade', 'profession')
        muc = []
        for r in reversed(W):
            tl = r['EffectLevel'].split('_')
            muc.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['name']), anh=self.tex('ExculsiveWeapon/Texture/Icon/' + r['icon']), dong=[['Của tướng', self._chu(r['hero_name'])], ['Nghề', NGHE_.get(r['profession'], '')], ['Kích hoạt', self.ghi_mon(self.mon(r['unlock']))],
                            ['Thiên phú cấp %s' % tl[0], self._chu(r['EffectDesc1'])], ['Thiên phú cấp %s' % tl[-1], self._chu(r['EffectDesc2'])]] +
                            [['Thiên phú cấp ' + x.split('_')[0], self.ctn(x.split('_', 1)[1])] for x in sorted((r['attr'] or '').split('|')) if '_' in x]))
        k = self.ph('Từng Thần Binh', self.chon('Chọn Thần Binh', muc, 0))
        for p, L in sorted(U.items()):
            k += self.ph('Cường hóa', self.bang('Chỉ số cường hóa', ['Cấp', 'Chỉ số', 'Cấp thiên phú'], [['Cấp ' + r['level'], self.ctn(r['attribute']), r['talent_level']] for r in L], 'Chỉ số là tổng tới cấp đó, chỉ cộng cho tướng mang Thần Binh.'), nhom=NGHE_.get(p, p))
        k += self.ph('Chi phí', self.phi('Chi phí cường hóa (mọi nghề như nhau)', U['1'], 'consume', 1, 5))
        k.append(self.huong_dan('8'))
        self._tn('thanbinh', 'Thần Binh', 'Võ tướng', 2, k, [(m['anh'], m['ten']) for m in muc[:12]], '%d món, mỗi món của riêng một tướng' % len(W))

    def tn_than_binh_thu(self):
        R = hang(self.T, 'BronzeTree_WeaponBook')
        k = []
        for a, n in NGHE_MA.items():
            tach = lambda r: '#'.join(x for x in r['attr'].split('#') if x.startswith(a + ':'))
            k += self.ph('Chỉ số', self.bang('Chỉ số theo cấp', ['Cấp', 'Chỉ số'], self.moc(R, lambda r: [self.ctn(tach(r))], 10), 'Chỉ số là tổng tới cấp đó.'), nhom=NGHE_[n])
        k += self.ph('Chi phí', self.phi('Chi phí nâng cấp', R, 'upcost', 0, 10))
        k += self.ph('Ô Thần Binh', self.bang('Mở ô', ['Ô', 'Cần Thần Binh Thư'], [['Ô ' + r['id'], 'cấp ' + r['level']] for r in hang(self.T, 'BronzeTree_Weaponlocation')]))
        k.append(self.huong_dan('29', ('49',)))
        self._tn('thanbinhthu', 'Thần Binh Thư', 'Võ tướng', 3, k, [(self.kh('GodTree:_ResStatic/GodWeaponBook/Texture/shenbing_xuanze_tu'), '')], 'Mở khi 6 Thần Binh đạt cấp 30, nâng tới cấp %s' % R[-1]['level'])

    def tn_than_vo(self):
        G = self.nhom_dong('JobWeapon_Weapon', 'job')
        hinh = {'1': 'hw_01', '2': 'xf_02', '3': 'ms_03', '4': 'fs_04'}
        k = self.ph('4 nghề', self.chon('Thần Võ từng nghề', [dict(nhan=NGHE_[j], ten=self._chu(L[0]['name']), anh=self.kh('JobWeapon:SpriteFrame/' + hinh[j]), dong=[['Dành cho', NGHE_[j]], ['Chỉ số nghề ở cấp %s' % L[-1]['level'], self.ctn(L[-1]['job_attr'])], ['Chỉ số toàn đội ở cấp %s' % L[-1]['level'], self.ctn(L[-1]['general_attr'])]]) for j, L in sorted(G.items())], 0))
        for j, L in sorted(G.items()):
            k += self.ph('Chỉ số', self.bang('Chỉ số theo cấp', ['Cấp', 'Cộng cho tướng nghề này', 'Cộng cho toàn đội'], self.moc(L, lambda r: [self.ctn(r['job_attr']), self.ctn(r['general_attr'])], 15), 'Chỉ số là tổng tới cấp đó.'), nhom=NGHE_[j])
        k += self.ph('Chi phí', self.phi('Chi phí nâng cấp (4 nghề như nhau)', G['1'], 'cost', 1, 15))
        self._tn('thanvo', 'Thần Võ', 'Võ tướng', 4, k, [(self.kh('JobWeapon:SpriteFrame/' + hinh[j]), self._chu(L[0]['name'])) for j, L in sorted(G.items())], 'Mỗi nghề một món, nâng tới cấp %s' % G['1'][-1]['level'], 'Các món lắp vào Thần Võ xem ở mục Thần Võ.')

    def tn_tran_hinh(self):
        F = {}
        for r in hang(self.T, 'Formation_Formation'):
            F.setdefault(r['type'], []).append(r)
        doi = lambda s: self.ctn('#'.join('1:' + x for x in s.split('#')))
        k = self.ph('Cùng phe', self.chon('Chọn phe', [dict(nhan=self._chu(L[0]['name']), ten='Đội hình ' + self._chu(L[0]['name']), anh=self.kh('Zhenying/TextTexture/ZhenYing1/zhenying_0' + t), bc=[['Cộng thêm theo số tướng cùng phe', ['Ra trận', 'Cộng thêm'], [[r['battlenumber'] + ' tướng', doi(r['buff'])] for r in L]]]) for t, L in F.items()], 0, False) | {'mo': 1})
        A = {}
        for r in hang(self.T, 'Formation_Aptitude'):
            A.setdefault(r['showrange'], []).append(r)
        for s, L in A.items():
            s = re.sub(r'\((\d+)-(\d+)\]', r'trên \1 tới \2', s).replace('≥', 'từ ')
            k += self.ph('Theo tư chất', self.bang('Tướng tư chất ' + s, ['Ra trận', 'Cộng thêm'], [[r['battlenumber'] + ' tướng', doi(r['buff'])] for r in L]))
        self._tn('tranhinh', 'Xếp Trận', 'Võ tướng', 5, k, [(self.kh('Zhenying/TextTexture/ZhenYing1/zhenying_0' + t), self._chu(L[0]['name'])) for t, L in F.items()], 'Cộng thêm khi ra trận nhiều tướng cùng phe hoặc tư chất cao')

    # ---- Toàn đội
    def tn_than_thu(self):
        W, C = hang(self.T, 'BronzeTree_Water_tree'), hang(self.T, 'BronzeTree_Cut_tree')
        G = {}
        for r in W:
            G.setdefault(r['image'], []).append(r)
        k = self.ph('Hình dáng', self.chon('Hình dáng Thần Thụ', [dict(nhan=re.sub(r' \d+$', '', self._chu(L[0]['stage_name'])), ten='%s (cấp %s–%s)' % (re.sub(r' \d+$', '', self._chu(L[0]['stage_name'])), L[0]['level'], L[-1]['level']), anh=self.kh('GodTree:Trees/Texture/qingtonghshu_lv' + i),
                    dong=[['Chỉ số cấp %s' % L[-1]['level'], self.cs(L[-1]['attr'])]]) for i, L in G.items()], 0))
        for ten, R, l in (('Ôn dưỡng', W, 25), ('Tụng chúc', C, 25)):
            k += self.ph('Chỉ số', self.bang('Chỉ số ' + ten.lower(), ['Cấp', 'Chỉ số'], self.moc(R, lambda r: [self.ctn(r['attr'])], l), 'Chỉ số là tổng tới cấp đó, cộng cho toàn đội.'), nhom=ten)
            k += self.ph('Chi phí', self.phi('Chi phí ' + ten.lower(), R[:-1], 'consume', 1, 50, ghichu='Cứ mỗi lần bỏ nguyên liệu là lên một cấp.' if ten != 'Ôn dưỡng' else ''), nhom=ten)
        k.append(self.huong_dan('26'))
        self._tn('thanthu', 'Thần Thụ', 'Toàn đội', 0, k, [(self.kh('GodTree:Trees/Texture/qingtonghshu_lv' + i), re.sub(r' \d+$', '', self._chu(L[0]['stage_name']))) for i, L in reversed(G.items())], 'Ôn dưỡng tới cấp %s, tụng chúc tới cấp %s' % (W[-1]['level'], C[-1]['level']))

    def tn_hoa_chung(self):
        F, U, P = hang(self.T, 'BronzeTree_CountryFire'), self.nhom_dong('BronzeTree_FireUpgrade', 'fire_id'), self.nhom_dong('BronzeTree_FireProgression', 'fire_id')
        mot = lambda s: '#'.join(x for x in s.split('#') if x.split(':')[0] == s.split(':')[0])      # các phe của một ngọn lửa nhận chỉ số như nhau
        k = []
        ten = {f['id']: self._chu(f['name']) for f in F}
        phe = {'1': 'Ngụy, Thục, Ngô', '2': 'Thần, Ma'}
        for f in F:
            i = f['id']
            k += self.ph('Cấp', self.bang('Chỉ số theo cấp', ['Cấp', 'Chỉ số cho tướng ' + phe.get(i, '')], self.moc(U[i], lambda r: [self.ctn(mot(r['attr']))], 25), 'Chỉ số là tổng tới cấp đó.'), nhom=ten[i])
            k += self.ph('Chi phí cấp', self.phi('Chi phí nâng cấp', U[i], 'cost', 0, 50), nhom=ten[i])
        L = {}
        for r in P['1']:
            L.setdefault(int(r['star']), []).append(r)
        P2 = {int(r['actual_star']): r for r in P['2']}
        for i in ('1', '2'):
            R = [r for r in P[i] if r['segmentation'] == '4']
            k += self.ph('Ngưng luyện', self.bang('Chỉ số ngưng luyện', ['Bậc', 'Chỉ số khi đủ bậc', 'Cần lửa cấp'], [['Bậc ' + r['star'], self.ctn(mot(r['attr'])), r['level']] for r in R], 'Mỗi bậc gồm 5 nấc.'), nhom=ten.get(i, i))
        k += self.ph('Chi phí ngưng luyện', self.phi('Chi phí ngưng luyện (hai ngọn như nhau, tính theo nấc)', P['1'], 'cost', 0, 5, cap='actual_star', chu='Nấc'))
        k.append(self.huong_dan('38'))
        self._tn('hoachung', 'Hỏa Chủng', 'Toàn đội', 1, k, [(self.kh('GodTree:Stage/Texture/huozhong_%d' % i), '') for i in (5, 4, 3, 2, 1)], 'Hai ngọn lửa, mỗi ngọn tăng chỉ số cho các phe của mình')

    def tn_quan_chuc(self):
        R = hang(self.T, 'Officia_officia')
        N = self.nhom_dong('Task_OfficiaTask', 'position')
        muc = []
        for r in R:
            nv = [[self._chu(x['title']), self._chu(x['text']), self.ghi_mon(self.mon(x['reward']))] for x in N.get(r['id'], [])]
            muc.append(dict(nhan=self._chu(r['name']), ten='%s (bậc %s)' % (self._chu(r['name']), r['level']), anh=self.kh('HonorPosition:SpriteFrame/Icon/' + r['icon']), pc=int(r['quality']), dong=[['Chỉ số', self.cs(r['attr'])], ['Quà khi thăng chức', self.ghi_mon(self.mon(r['reward']))]],
                            bc=[['Nhiệm vụ của chức này', ['Nhiệm vụ', 'Yêu cầu', 'Thưởng'], nv]] if nv else []))
        k = self.ph('Từng chức', self.chon('Chọn chức', muc, 0))
        k += self.ph('So sánh', self.bang('Chỉ số mọi chức', ['Chức', 'Chỉ số'], [['%s. %s' % (r['level'], self._chu(r['name'])), self.ctn(r['attr'])] for r in R], 'Chỉ số là tổng của chức đang giữ, cộng cho toàn đội; không cộng dồn các chức trước.'))
        H = {}
        for r in reversed(R):
            H.setdefault(r['icon'], self._chu(r['name']))
        self._tn('quanchuc', 'Quan Chức', 'Toàn đội', 2, k, [(self.kh('HonorPosition:SpriteFrame/Icon/' + i), n) for i, n in H.items()], '%d chức, làm nhiệm vụ để thăng' % len(R))

    def tn_dinh_phu(self):
        P = [r for r in hang(self.T, 'station_prosperity') if r['attr'] not in ('', '0')]
        B, ten = self.nhom_dong('station_upgradation', 'buildid'), {r['build_id']: r for r in hang(self.T, 'station_station')}
        muc = []
        for b, L in B.items():
            t = ten.get(b, {})
            dong = []
            for r in L:
                san = [x.split(':') for x in self._chu(r['dec']).split('#')]
                giay = int(r['time'] or 0)
                dong.append(['Cấp ' + r['level'], ', '.join('%s %s' % (x[0], x[1]) for x in san if len(x) > 1), self.ghi_mon(self.mon(r['cost'])), '%g giờ' % round(giay / 3600, 1) if giay >= 3600 else '%g phút' % round(giay / 60, 1) if giay >= 60 else '%d giây' % giay])
            muc.append(dict(nhan=self._chu(t.get('content') or L[-1]['name']), ten=self._chu(t.get('content') or L[-1]['name']), anh=self.kh('Station:SpriteFrame/building/' + L[-1]['image_string']), dong=[['Công dụng', self._chu(t.get('information'))], ['Sản xuất', self._chu(t.get('des'))], ['Cấp tối đa', L[-1]['level']]],
                            bc=[['Từng cấp', ['Cấp', 'Hiệu quả', 'Chi phí', 'Thời gian xây'], dong]]))
        k = self.ph('Kiến trúc', self.chon('Chọn kiến trúc', muc, 0))
        k += self.ph('Độ Phồn Vinh', self.bang('Chỉ số theo Độ Phồn Vinh', ['Độ Phồn Vinh', 'Danh hiệu', 'Chỉ số'], [['Từ ' + SO(r['prosperity']), self._chu(r['level']), self.ctn(r['attr'])] for r in P], 'Nhận chỉ số của mốc cao nhất đã đạt, không cộng dồn; cộng cho toàn đội.'))
        k.append(self.huong_dan('71'))
        self._tn('dinhphu', 'Dinh Phủ', 'Toàn đội', 3, k, [(self.kh('Station:SpriteFrame/building/' + L[-1]['image_string']), self._chu(ten.get(b, {}).get('content') or L[-1]['name'])) for b, L in B.items()], 'Kiến trúc và Độ Phồn Vinh')

    def tn_gia_sach(self):
        R, C = hang(self.T, 'Stratagem_BookshelfLevel'), hang(self.T, 'Stratagem_BookshelfClass')
        k = self.ph('Cấp', self.bang('Chỉ số theo cấp giá sách', ['Cấp', 'Chỉ số'], self.moc(R, lambda r: [self.ctn(r['type'])], 20), 'Chỉ số là tổng tới cấp đó, cộng cho toàn đội.'))
        k += self.ph('Chi phí cấp', self.phi('Chi phí nâng cấp', R, 'cost', 0, 50))
        k += self.ph('Bậc', self.bang('Bậc giá sách', ['Bậc', 'Chỉ số', 'Cấp tối đa', 'Lên bậc sau tốn'], [['Bậc ' + r['class'], self.ctn(r['hero_attr']), 'cấp ' + r['limit'], self.ghi_mon(self.mon(r['cost']))] for r in C]))
        ten = {}
        for r in hang(self.T, 'Stratagem_StratagemDevil'):
            ten.setdefault(r['model_id'], self._chu(r['name']))
        k += self.ph('Đồ giám', self.bang('Thưởng đồ giám', ['Kỳ Mưu', 'Chỉ số'], [[ten[r['id']], self.ctn(r['attr'])] for r in hang(self.T, 'Stratagem_StratagemHandbook') if r['id'] in ten]))
        self._tn('giasach', 'Giá Sách', 'Bộ sưu tầm', 0, k, [(self.kh('Stratagem:_ResStatic/Texture/qimou_shujia'), '')], 'Tàng Thư Các: nâng tới cấp %s, %d bậc' % (R[-1]['level'], len(C)))

    def tn_tang_pham(self):
        R = hang(self.T, 'Antique_AppraisalLevel')
        k = self.ph('Chỉ số', self.bang('Chỉ số giám định', ['Cấp', 'Chỉ số'], self.moc(R, lambda r: [self.ctn(r['attr_grow_up'])], 20), 'Chỉ số là tổng tới cấp đó, cộng cho toàn đội.'))
        k += self.ph('Chi phí', self.phi('Chi phí giám định', R, 'consumes', 0, 50))
        k += [self.huong_dan('190')]
        self._tn('giamdinh', 'Giám Bảo', 'Bộ sưu tầm', 1, k, [(self.tex('Item/ItemIcon/item_icon_110236'), 'Tinh Trần'), (self.tex('Item/ItemIcon/item_icon_110237'), 'Tinh Thạch')], 'Nâng tới cấp %s' % R[-1]['level'])

    def tn_cam_nang(self):
        S, L = hang(self.T, 'Mountings_Study'), hang(self.T, 'Mountings_TotalLevel')
        PQ = {'3': 'Tím', '4': 'Cam', '5': 'Đỏ', '8': 'Vô Song'}
        can = lambda s: ', '.join('%s Cẩm Nang %s' % (SO(x.split('_')[1]), PQ.get(x.split('_')[0], x.split('_')[0])) for x in (s or '').split('#') if '_' in x)
        k = self.ph('Kho Cẩm Nang', self.bang('Tăng tiến theo giai đoạn', ['Giai đoạn', 'Chỉ số tới giai đoạn đó', 'Cần cho giai đoạn này', 'Tổng đã cần'], [['Giai đoạn ' + r['stage'], self.ctn(r['attrTotal']), can(S[i - 1]['need']), can(r['needTotal'])] for i, r in enumerate(S) if r['stage'] != '0'], 'Cộng cho toàn đội.'))
        dong, tich = [], []
        for r in L:
            tich.append((r['attr'], 1))
            dong.append(['Tổng cấp ' + SO(r['level']), self.ctn(r['attr']), self.ctn(self.cong(tich))])
        k += self.ph('Tổng cấp', self.bang('Thưởng tổng cấp Cẩm Nang', ['Mốc', 'Mốc này thêm', 'Cộng dồn'], dong, 'Cộng cho toàn đội.'))
        # Ô cẩm nang (HeroicBookLevel): 11 ô, mỗi ô 600 cấp
        HB = hang(self.T, 'HeroicBookLevel_HeroicBook')
        by_rank = {}
        for r in HB:
            by_rank.setdefault(int(r['rank']), []).append(r)
        o_items = []
        for rank in sorted(by_rank):
            rows = sorted(by_rank[rank], key=lambda x: int(x['level']))
            valid = [r for r in rows if r['attr'] and not all(v == '0' for v in r['attr'].replace('#', ':').split(':')[1::2])]
            max_lv = max(int(r['level']) for r in rows)
            cost_sample = rows[1]['cost'] if len(rows) > 1 else rows[0]['cost']
            loai = 'Vô Song' if rows[0].get('type') == '1' else 'Thường'
            o_items.append(dict(nhan='Ô %d' % (rank + 1), ten='Ô %d (%s)' % (rank + 1, loai), dong=[
                ['Cấp tối đa', str(max_lv)],
                ['Loại', loai],
                ['Chỉ số cấp %d' % max_lv, self.cs(valid[-1]['attr']) if valid else ''],
                ['Chi phí mỗi cấp (mẫu)', self.ghi_mon(self.mon(cost_sample))]]))
        k += self.ph('Ô cẩm nang', self.chon('11 ô cẩm nang', o_items, 0, False))
        # Mở thêm cấp theo sao cẩm nang
        LM = hang(self.T, 'HeroicBookLevel_LevelMax')
        lm_dong = [['%s sao' % r['star'], '+%s cấp' % r['add_level']] for r in LM if r['add_level'] not in ('', '0')]
        if lm_dong:
            k += self.ph('Mở cấp theo sao', self.o('Thêm cấp tối đa khi nâng sao cẩm nang', lm_dong, moi=False))
        # Chức năng mở khóa
        try:
            MM = sorted(hang(self.T, 'Manual_Manual'), key=lambda r: int(r['rank']))
            mm_dong = [['Rank %s' % r['rank'], r['name']] for r in MM]
            if mm_dong:
                k += self.ph('Mở khóa', self.bang('Chức năng mở khóa theo rank', ['Rank', 'Chức năng'], mm_dong, 'Rank lên khi tổng sức mạnh đạt mốc nhất định.'))
        except Exception:
            pass
        k.append(self.huong_dan('132'))
        self._tn('khocamnang', 'Cẩm Nang Khố', 'Bộ sưu tầm', 2, k, [(self.kh('Item/quality/HeroTipsQuality/jinnang_wushuang'), '')], '%s giai đoạn, %d mốc tổng cấp, 11 ô' % (S[-1]['stage'], len(L)))

    def tn_cau_ca(self):
        NG = {r['id']: self._chu(r['name']) for r in hang(self.T, 'FishingSecret_FishingGround')}
        HB = self.nhom_dong('FishingSecret_FishHandbookUpgrade', 'group')
        F, R, D = hang(self.T, 'FishingSecret_Fish'), hang(self.T, 'FishingSecret_FishingRodUpgrade'), hang(self.T, 'FishingSecret_FishermanLevel')
        QC = {'2': 'Lam', '3': 'Tím', '4': 'Cam', '5': 'Đỏ'}
        k = []
        for g, ten in NG.items():
            muc = []
            for r in sorted((r for r in F if r['fish_ground_id'] == g), key=lambda r: -int(r['quality'])):
                h = HB[r['attr']]
                muc.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['name']), pc=int(r['quality']), anh=self.kh('Fishing:SpriteFrame/BigFish/Big_' + r['pic']), dong=[['Phẩm chất', QC.get(r['quality'], '')], ['Ngư trường', ten], ['Chiều dài', '%s–%s mm' % (r['length_min'], r['length_max']) if 0 else ''],
                    ['Quà lần đầu vào sổ', self.ghi_mon(self.mon(r['handbook_reward']))], ['Sổ cá cấp %s' % h[-1]['level'], self.cs(h[-1]['attr'])], ['Số con cần để đầy cấp', h[-1]['fish_amount']], ['Giới thiệu', self._chu(r['desc'])]]))
            k += self.ph('Các loài cá', self.chon('Chọn cá', muc, 0, False), nhom=ten)
        W = lambda s: {x.split(':')[0]: int(x.split(':')[1]) for x in s.split('#')}
        k += self.ph('Cần câu', self.bang('Tỷ lệ cá theo cấp cần', ['Cấp cần', 'Cá Lam', 'Cá Tím', 'Cá Cam', 'Cá Đỏ', 'Nâng tới cấp này tốn'], [['Cấp ' + r['level']] + [self.phan(W(r['weight']).get(q, 0), sum(W(r['weight']).values())) for q in '2345'] + [self.ghi_mon(self.mon(r['consume']))] for r in R]))
        k += self.ph('Ngư Phủ', self.bang('Chỉ số theo cấp Ngư Phủ', ['Cấp', 'Chỉ số', 'Giữ tối đa', 'Ngư trường mở'], self.moc(D, lambda r: [self.ctn(r['attr']), r['fb_max_limit'] + ' mồi câu', str(len(re.findall(r'\d{4}', r['fishing_ground'])))], 10), 'Chỉ số là tổng tới cấp đó, cộng cho toàn đội.'))
        k += self.ph('Sao cá Đỏ', self.o('Nâng sao', [[r['star'] + ' sao', 'chỉ số sổ cá +%g%%, tốn %s' % (int(r['attr_up']) / 100, self.ghi_mon(self.mon(r['consume'])))] for r in hang(self.T, 'FishingSecret_FishingRiseStar') if r['star'] != '0'], moi=False))
        k.append(self.huong_dan('111'))
        self._tn('cauca', 'Phù Ba Điếu Ảnh', 'Bộ sưu tầm', 3, k, [(self.kh('Fishing:SpriteFrame/BigRod/Big_%d' % i), 'Cần câu') for i in (1005, 1004, 1003, 1002, 1001)], '%d loài cá, %d ngư trường' % (len(F), len(NG)))

    # ---- Quân đoàn và Cửu Châu
    def tn_quan_doan(self):
        G = self.nhom_dong('Legion_Legion_Skill', 'type')
        k = []
        for t, L in sorted(G.items()):
            cap = {}
            for r in L:
                cap.setdefault(int(r['level']), []).append(r)
            sk = {}
            for r in L:
                for x in r['special_skill_show'].split('#'):
                    i, co = x.split(':')
                    if co == '1':
                        sk.setdefault(i, r['level_sum'])
            dau = L[0]['attr'].split(':')[0]
            n = NGHE_.get(NGHE_MA.get(dau, ''), t)
            k += self.ph('Chỉ số', self.bang('Chỉ số Điển Tịch', ['Cấp', 'Khi cả 6 ô đạt cấp đó', 'Tổng cấp'], [['Cấp %d' % c, self.ctn(R[-1]['attr']), R[-1]['level_sum']] for c, R in sorted(cap.items())], 'Chỉ cộng cho tướng nghề ' + n + '.'), nhom=n)
            ids = [i for i in sk if i in self.sk]
            if ids:
                k += self.ph('Kỹ năng', self.kn('Kỹ năng Điển Tịch', ids, ['Tổng cấp ' + sk[i] for i in ids]) | dict(icon=self.kh('Legion/SpriteFrame/Skill/' + ids[-1])), nhom=n)
        k += self.ph('Chi phí', self.phi('Chi phí một Điển Tịch (4 nghề như nhau, tính theo tổng cấp)', G['1'], 'consume', 0, 24, cap='level_sum', chu='Tổng cấp'))
        k += self.ph('Cấp Quân Đoàn', self.bang('Cấp Quân Đoàn', ['Cấp', 'Số thành viên', 'EXP lên cấp sau', 'Thưởng'], [['Cấp ' + r['level'], r['count'], SO(r['exp']) if r['exp'] != '0' else 'tối đa', self.ghi_mon(self.mon(r['award']))] for r in hang(self.T, 'Legion_Level')]))
        k.append(self.huong_dan('13'))
        self._tn('quandoan', 'Kỹ Năng Quân Đoàn', 'Quân đoàn và Cửu Châu', 0, k, [(self.tex('Item/ItemIcon/item_icon_100017'), 'Điểm Quân Đoàn')], 'Bốn Điển Tịch theo nghề, mỗi loại 240 cấp')

    def tn_cuu_chau(self):
        R, V = hang(self.T, 'Worldwar_talent'), hang(self.T, 'Worldwar_level')
        cuoi = {}
        for r in R:
            if r['level'] != '0':
                cuoi[int(r['level'])] = r
        k = self.ph('Thiên phú', self.bang('Chỉ số thiên phú', ['Cấp', 'Chỉ số khi đủ cấp', 'Số nấc'], [['Cấp %d' % c, self.ctn(r['attr']), r['stage']] for c, r in cuoi.items()], 'Mỗi nấc tốn 1 Điểm Thiên Phú Cửu Châu, đầy cả bảng cần %d điểm.' % (len(R) - 1)))
        for cot, ten in (('skill', 'Thiên phú tấn công'), ('defenseskill', 'Thiên phú phòng thủ')):
            ids = [x.split(':')[0] for x in R[0][cot].split('#')]
            k += self.ph('Kỹ năng', self.o(ten, [[self._chu(self.sk[i]['Name']) or 'Kỹ năng', self._chu(self.sk[i]['Desc'])] for i in ids if i in self.sk], moi=False))
        k += self.ph('Quân hàm', self.bang('Quân hàm', ['Quân hàm', 'Chiến công cần', 'Số tướng', 'Thưởng'], [['%s. %s' % (r['level'], self._chu(r['name'])), SO(r['exp']), r['hero_num'], self.ghi_mon(self.mon(r['reward']))] for r in V]))
        k += self.ph('Quan viên', self.bang('Quan viên', ['Chức', 'Số người', 'Cộng thêm'], [[self._chu(r['position']), r['num'], self.ctn(r['attr'])] for r in hang(self.T, 'Worldwar_officials')]))
        self._tn('cuuchau', 'Phong Chiếu Cửu Châu', 'Quân đoàn và Cửu Châu', 1, k, [(self.tex('Item/ItemIcon/item_icon_364912'), 'Điểm Thiên Phú Cửu Châu')], 'Thiên phú, quân hàm và quan viên')

    # ---- bù vào trang đã có
    def tn_bau_vat(self):
        """Cấp cường hóa của từng Báu Vật: thêm vào trang của chính món đó."""
        ma = {r['model_id']: r['skill_id'][:5] for r in hang(self.T, 'Treasure_Treasure')}      # trang đặt theo mã kỹ năng, bảng cường hóa theo mã món
        for m, L in self.nhom_dong('Treasure_TreasureUp', 'model_id').items():
            t = self.the.get('bv:' + ma.get(m, ''))
            if t:
                L = sorted(L, key=lambda r: int(r['quality']))
                t['kynang'] += [q for q in (self.bang('Chỉ số cường hóa', ['Cấp', 'Chỉ số'], self.moc(L, lambda r: [self.ctn(r['qualifications'])], 10, cap='quality'), 'Chỉ số là tổng tới cấp đó.'), self.phi('Chi phí cường hóa', L, 'upcost', 0, 10, cap='quality')) if q]

    def tn_son_hai_kinh(self):
        SC = sorted(hang(self.T, 'DivineBeast_ScrollClass'), key=lambda x: int(x['class']))
        SL = sorted(hang(self.T, 'DivineBeast_ScrollLevel'), key=lambda x: int(x['level']))
        TR = sorted(hang(self.T, 'DivineBeast_BeastTrammel'), key=lambda x: (int(x['type']), int(x['level'])))
        k = []
        # Tab 1: Thăng bậc
        bac_rows = []
        for r in SC:
            b = int(r['class']) + 1
            if not self.mon(r['cost']):
                continue
            bac_rows.append(dict(nhan='Bậc %d' % b, ten='Bậc %d' % b, dong=[
                ['Chi phí', self.ghi_mon(self.mon(r['cost']))],
                ['Yêu cầu SHK cấp', r['limit']],
                ['Thuộc tính', self.cs(r['attr'])],
                ['Số thần thú mang', r.get('number', '')]]))
        k += self.ph('Thăng bậc', self.chon('Thăng bậc Sơn Hải Kinh', bac_rows, 0, False))
        # Tab 2: Chi phí nâng cấp
        k += self.ph('Nâng cấp', self.o('Chi phí nâng cấp Sơn Hải Kinh', self.gon([(int(r['level']) + 1, self.mon(r['cost'])) for r in SL if int(r['level']) < 500], 50), moi=False))
        # Tab 3: Thuộc tính theo cấp
        cap_rows = [[r['level'], self.cs(r['type'])] for r in SL if r['type'] and r['type'] != '0']
        if cap_rows:
            k += self.ph('Chỉ số', self.bang('Chỉ số theo cấp', ['Cấp', 'Thuộc tính'], [[c, v] for c, v in cap_rows[::20]] + [cap_rows[-1]], 'Hiện mỗi 20 cấp. Chỉ số là tổng tích lũy.'))
        # Tab 4: Hiệu quả ràng buộc
        nhom_rb = {}
        for r in TR:
            nhom_rb.setdefault(r['name'], []).append(r)
        rb_items = []
        for name, rows in nhom_rb.items():
            rb_items.append(dict(nhan=name, ten=name, dong=[['Cấp %s' % r['level'], self.cs(r['attr'])] for r in rows]))
        if rb_items:
            k += self.ph('Ràng buộc', self.chon('Hiệu quả ràng buộc', rb_items, 0, False))
        self._tn('sonhaikinh', 'Sơn Hải Kinh', 'Sơn Hải Linh Quyển', 0, k,
                 [(self.tex('Totem/Texture/scrollbg'), '')], 'Hệ thống chung của thần thú',
                 dd='Chi phí thăng bậc, nâng cấp, thuộc tính và ràng buộc của Sơn Hải Kinh.')
