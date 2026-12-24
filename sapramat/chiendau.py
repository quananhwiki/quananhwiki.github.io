# -*- coding: utf-8 -*-
"""Mục Chiến Đấu: cách tính sát thương, thuộc tính chiến đấu, hiệu ứng.

Dữ liệu lấy từ bảng client; công thức chính xác giữ trên máy chủ,
những gì chưa xác nhận được ghi rõ.
"""
import re
from collections import Counter, defaultdict

from kho import hang

PHE_KC = {'1': 'Ngụy', '2': 'Thục', '3': 'Ngô', '4': 'Thần', '5': 'Ma'}
NGHE_GH = {'1': 'Tiên Phong', '2': 'Hổ Vệ', '3': 'Mưu Sĩ', '4': 'Phương Sĩ', '5': 'Khác'}
BN = {'1': 'Tăng ích', '2': 'Bất lợi', '3': 'Khống chế', '4': 'Khiên / Bảo hộ', '5': 'Hiệu ứng khác', '0': 'Đánh dấu'}
PT = {'0': 'cả trận', '2': '−1 sau lượt bản thân', '3': '−1 cuối hiệp', '5': '−1 cuối hiệp (hiệp áp không tính)'}


class ChienDau:
    def chien_dau(self):
        for f in (self.cd_sat_thuong, self.cd_thuoc_tinh, self.cd_hieu_ung):
            try:
                f()
            except (KeyError, IndexError, ValueError, StopIteration) as e:
                print('Chiến đấu', f.__name__, 'không dựng được:', repr(e)[:150], flush=True)

    def _buff_hero_map(self):
        """Xây mapping buff name → set(hero names) từ SkillTable + HeroBase."""
        if hasattr(self, '_bhm_cache'):
            return self._bhm_cache
        HB = list(hang(self.T, 'Hero_HeroBase'))
        ST = list(hang(self.T, 'Skill_SkillTable'))
        SB = list(hang(self.T, 'Skill_SkillBuf'))
        buf_names = set(r['Name'].strip() for r in SB if r.get('Name', '').strip())
        buf_id_name = {r['ID']: r['Name'] for r in SB}
        hero_by_prefix = {}
        seen = set()
        for h in HB:
            mid = h.get('model_id', '')
            if mid in seen:
                continue
            seen.add(mid)
            sk = h.get('skills', '').strip()
            if sk and len(sk) >= 7:
                hero_by_prefix[sk[:4]] = h['name']
        skill_hero = {}
        for r in ST:
            sid = r['SkillID']
            if len(sid) >= 4 and sid[:4] in hero_by_prefix:
                skill_hero[sid] = hero_by_prefix[sid[:4]]
        result = defaultdict(set)
        for r in ST:
            hero = skill_hero.get(r['SkillID'], '')
            if not hero:
                continue
            bwd = r.get('BuffwordDesc', '').strip()
            if bwd and bwd in buf_id_name:
                result[buf_id_name[bwd]].add(hero)
            for m in re.finditer(r'\[([^\]]+)\]', r.get('FightDesc', '')):
                name = m.group(1).strip()
                if name in buf_names:
                    result[name].add(hero)
        self._bhm_cache = result
        return result

    def _nguon(self, ten, bhm, max_show=4):
        """Trả chuỗi nguồn gọn: 'Chu Du, Hoàng Cái +3'."""
        heroes = sorted(bhm.get(ten, set()))
        if not heroes:
            return ''
        if len(heroes) <= max_show:
            return ', '.join(heroes)
        return ', '.join(heroes[:max_show]) + ' +%d' % (len(heroes) - max_show)

    # ================================================================
    # Trang 1: Cách tính sát thương
    # ================================================================
    def cd_sat_thuong(self):
        bhm = self._buff_hero_map()
        k = []

        # --- Tab 1: Các bước tính sát thương ---
        buoc_dong = [
            ['1. ST thô', 'Hệ số kỹ năng × Công. Bạo kích nhân thêm Bạo Thương.'],
            ['2. Tăng/Giảm ST', '× (1 + Tăng ST − Giảm ST). Vùng A (chung) và B (nhánh) nhân riêng.'],
            ['3. Xuyên giáp', 'Xuyên VL/Phép giảm Thủ %. Bỏ Qua Thủ giảm tuyệt đối.'],
            ['4. Giảm ST chịu', 'Trần 60%/nghề. Thần Thánh không bị giới hạn.'],
            ['5. Khiên / Ngự Giáp', 'Khiên hấp thụ trước HP. Ngự Giáp giảm thêm theo % HP max.'],
            ['6. Chia sẻ ST', 'Chuyển phần ST sang đồng đội. Tính trước Khiên.'],
        ]
        k += self.ph('Các bước', self.bang('Thứ tự tính sát thương', ['Bước', 'Mô tả'], buoc_dong,
                     'Công thức giữ trên máy chủ; thứ tự suy từ mô tả kỹ năng và thuộc tính.'))

        # --- Tab 2: Loại sát thương ---
        loai_dong = [
            ['Thường', 'Kỹ năng × Công', 'Thủ, Giảm ST, Khiên', 'Có'],
            ['Cố định (Chuẩn)', '% HP max hoặc % Công', 'Giảm ST Cố Định', 'Không'],
            ['Duy trì', 'Theo hiệu ứng', 'Giảm ST Duy Trì', 'Không'],
            ['Gián tiếp', 'Kích Nổ, Lan, Dời', 'Giảm ST Gián Tiếp', 'Không'],
            ['Trị liệu', 'Kỹ năng × Công/HP', '—', 'Không'],
        ]
        tri_lieu = self.bien('22')
        note_tl = ''
        if tri_lieu:
            p = tri_lieu.split(':')
            if len(p) >= 2:
                note_tl = ' Trị liệu: bản thân %g%%, đồng đội %g%%.' % (int(p[0]) / 100, int(p[1]) / 100)
        k += self.ph('Loại sát thương', self.bang('So sánh loại sát thương',
                     ['Loại', 'Phụ thuộc', 'Giảm bởi', 'Bạo kích'], loai_dong,
                     'ST cố định = Sát Thương Chuẩn (game dùng cả hai tên).' + note_tl))

        # --- Tab 3: Chặn và kháng ---
        chan_dong = [
            ['Thủ', 'Giảm ST thường nhận. Bị Xuyên Giáp vô hiệu một phần.'],
            ['Giảm ST (%)', 'Trần 60%/nghề. Nhánh riêng: VL, Phép, Cuối, Cố Định, Duy Trì, Gián Tiếp.'],
            ['Khiên', 'Hấp thụ ST thay HP. Phá Khiên giảm hiệu quả.'],
            ['Ngự Giáp', 'Giảm thêm theo % HP max. ST cố định có thể bỏ qua.'],
            ['Miễn dịch', 'Miễn 1 lần ST (trực tiếp / nộ / tất cả) — mỗi loại riêng.'],
            ['Chia Sẻ ST', 'Chuyển phần ST sang đồng đội. Tính trước Khiên.'],
            ['Kháng Bạo / Giảm Bạo Thương', 'Giảm tỷ lệ và mức bạo kích đối phương.'],
        ]
        k += self.ph('Chặn và kháng', self.bang('Cơ chế phòng thủ', ['Cơ chế', 'Tác dụng'], chan_dong))

        # --- Tab 4: Khắc chế ---
        kc = self.bien('600001')
        if kc:
            p = kc.split('|')
            he_so = p[2].split(';') if len(p) >= 3 else []
            st_them = int(he_so[0]) / 100 if he_so else 25
            bk_them = int(he_so[1]) / 100 if len(he_so) > 1 else 10
            kc_dong = [
                ['Ngụy → Thục → Ngô → Ngụy', 'Vòng tam giác'],
                ['Thần ↔ Ma', 'Khắc chế lẫn nhau'],
                ['Hiệu quả', 'ST +%g%%, Bạo kích +%g%%' % (st_them, bk_them)],
            ]
        else:
            kc_dong = [['Ngụy → Thục → Ngô → Ngụy', 'Vòng tam giác'], ['Thần ↔ Ma', 'Khắc chế lẫn nhau']]
        k += self.ph('Khắc chế', self.bang('Khắc chế phe', ['Quan hệ', 'Loại'], kc_dong,
                     'Áp dụng ở bước 2 (Tăng/Giảm ST). Thuộc tính riêng: id 70–79.'))

        # --- Tab 5: Nộ khí ---
        no = self.bien('2')
        no_dong = []
        if no:
            p = no.split(':')
            if len(p) >= 2:
                v = p[1].split('#')
                if len(v) >= 5:
                    no_dong = [
                        ['Đánh thường', '+%s nộ' % v[0]],
                        ['Bị đánh', '+%s nộ' % v[1]],
                        ['Giới hạn', '%s nộ' % v[3]],
                        ['Phóng kỹ năng', 'Cần %s nộ' % v[4]],
                        ['Bắt đầu trận', '%s nộ' % v[5] if len(v) > 5 else '100 nộ'],
                    ]
        no_chuyen = self.bien('21')
        if no_chuyen:
            p = no_chuyen.split(':')
            if len(p) == 3:
                no_dong.append(['Nộ dư → buff', '+%g%% ST mỗi %s nộ dư, max +%g%%' % (int(p[1]) / 100, p[0], int(p[2]) / 100)])
        if no_dong:
            k += self.ph('Nộ khí', self.bang('Cơ chế nộ khí', ['Hành động', 'Giá trị'], no_dong,
                         'Nộ tích lũy qua hành động, phóng kỹ năng nộ cần đủ nộ.'))

        # --- Tab 6: Giới hạn ---
        gh_dong = []
        ml_raw = self.bien('1')
        if ml_raw:
            vals = ml_raw.split('#')
            if len(vals) >= 2:
                try:
                    cap = float(vals[1]) * 100
                    gh_dong.append(['Giảm ST chịu', '%g%%/nghề' % cap])
                except (ValueError, IndexError):
                    pass
        fma = self.bien('24')
        if fma:
            vals = fma.split('#')
            if len(vals) >= 5:
                gh_dong += [
                    ['Tăng/Giảm ST chung (vùng A)', '%g%%' % (int(vals[0]) / 100)],
                    ['Tăng/Giảm ST nhánh (vùng B)', '%g%%' % (int(vals[1]) / 100)],
                    ['Giảm ST Cố Định', '%g%%' % (int(vals[2]) / 100)],
                    ['Giảm ST Duy Trì', '%g%%' % (int(vals[3]) / 100)],
                    ['Giảm ST Gián Tiếp', '%g%%' % (int(vals[4]) / 100)],
                ]
        if gh_dong:
            gh_dong.append(['Thần Thánh', 'Không bị giới hạn, Tố Nhân không giảm'])
            k += self.ph('Giới hạn', self.bang('Trần thuộc tính chiến đấu', ['Thuộc tính', 'Trần'], gh_dong,
                         'Vùng A = ST chung; Vùng B = nhánh (VL, Phép, Thường, Nộ, Cuối,...). Hai vùng nhân riêng.'))

        # --- Tab 7: Quyết Chiến ---
        CD = {r['id']: r for r in hang(self.T, 'CombatData_data')}
        qc_che = []
        for r in CD.values():
            ff = int(r.get('final_fight') or 0)
            if ff > 0:
                fds = r.get('final_fight_damage_show', '')
                p = fds.split('_') if fds else []
                bat_dau = int(p[1]) / 100 if len(p) > 1 else 0
                moi_hiep = int(p[2]) / 100 if len(p) > 2 else 0
                qc_che.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['name']),
                    dong=[['Quyết Chiến bắt đầu', 'Từ hiệp %d' % ff],
                          ['Tăng ST', '+%g%% ở hiệp %d, +%g%% mỗi hiệp sau' % (bat_dau, ff, moi_hiep)],
                          ['Tối đa hiệp', r['max_round']]]))
        qc_pve = []
        for r in CD.values():
            ff = int(r.get('final_fight') or 0)
            if ff == 0:
                qc_pve.append([self._chu(r['name']), r['max_round'] + ' hiệp'])
        if qc_che:
            k += self.ph('Quyết Chiến', self.chon('Chế độ có Quyết Chiến', qc_che, 0, False) | {'mo': 1})
        if qc_pve:
            k += self.ph('Quyết Chiến', self.bang('Chế độ không có Quyết Chiến (PvE)', ['Chế độ', 'Tối đa'], qc_pve[:20]))

        self._tn('satthuong', 'Cách Tính Sát Thương', 'Toàn đội', 10, k,
                 [(self.tex('Attr/SpriteFrame/Dark/SX-17'), 'Sát Thương'), (self.tex('Attr/SpriteFrame/Dark/SX-18'), 'Giảm Sát Thương')],
                 'Các bước, loại sát thương, chặn, khắc chế, nộ khí, giới hạn',
                 'Tổng hợp cơ chế chiến đấu từ dữ liệu client; công thức chính xác giữ trên máy chủ.')

    # ================================================================
    # Trang 2: Thuộc tính chiến đấu
    # ================================================================
    def cd_thuoc_tinh(self):
        AT = list(hang(self.T, 'Attribute_Attribute'))
        at_map = {int(r['id']): r for r in AT}
        k = []

        # --- Tab 1: Thuộc tính tấn công / phòng thủ (bảng cặp) ---
        cap = [
            ('Chính Xác / Né', [13, 14], 'Tỷ lệ đánh trúng và né tránh'),
            ('Bạo Kích / Kháng Bạo', [15, 16], 'Tỷ lệ gây và kháng bạo kích'),
            ('Bạo Thương / Giảm Bạo Thương', [17, 18], 'Mức sát thương bạo kích'),
            ('Tăng ST / Giảm ST', [19, 20], 'Tổng tăng/giảm sát thương'),
            ('PVP Tăng / PVP Giảm', [21, 22], 'Chỉ áp dụng PvP'),
            ('Công Thường Tăng / Giảm', [26, 27], 'Sát thương đánh thường'),
            ('Nộ Tăng / Giảm', [28, 29], 'Sát thương kỹ năng nộ'),
            ('Vật Lý Tăng / Giảm', [30, 31], 'Sát thương vật lý'),
            ('Pháp Thuật Tăng / Giảm', [32, 33], 'Sát thương pháp thuật'),
            ('ST Cuối Tăng / Giảm', [36, 37], 'Nhân cuối cùng'),
            ('ST Duy Trì Tăng / Giảm', [38, 39], 'Thiêu đốt, trúng độc,...'),
            ('Gây/Kháng Bất Lợi', [40, 41], 'Hiệu ứng bất lợi'),
            ('Gây/Kháng Khống Chế', [42, 43], 'Choáng, đóng băng,...'),
            ('Trị Liệu Tăng / Giảm', [45, 46], 'Hiệu quả hồi máu'),
            ('ST Cố Định Tăng / Giảm', [56, 55], 'Sát thương chuẩn'),
            ('ST Gián Tiếp Tăng / Giảm', [63, 64], 'Kích nổ, lan, dời'),
        ]
        cap_dong = []
        for ten, ids, mo_ta in cap:
            names = []
            for i in ids:
                r = at_map.get(i)
                if r:
                    names.append(self._chu(r['name']))
            if names:
                cap_dong.append([ten, mo_ta, ' / '.join(names)])
        k += self.ph('Cặp Tăng/Giảm', self.bang('Các cặp thuộc tính tấn công – phòng thủ',
                     ['Nhóm', 'Tác dụng', 'Tên trong game'], cap_dong,
                     'Mỗi cặp gồm thuộc tính tăng (tấn công) và giảm (phòng thủ). Hai bên triệt tiêu nhau.'))

        # --- Tab 2: Thuộc tính cơ bản (chooser gọn) ---
        co_ban = []
        for r in AT:
            i = int(r['id'])
            if i > 100 or r.get('show') != '1':
                continue
            ic = r.get('icon', '')
            pct = ' (%)' if r.get('PercentageType') == '2' else ''
            f_val = r.get('fight', '0')
            lc = '%s mỗi đơn vị' % f_val if f_val not in ('', '0') else '—'
            co_ban.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['nameLong']) + pct,
                anh=self.hinh_tt_icon(ic),
                dong=[['Mô tả', self._chu(r['nameLong'])],
                      ['Dạng', 'Phần trăm' if r.get('PercentageType') == '2' else 'Tuyệt đối'],
                      ['Lực chiến', lc]]))
        k += self.ph('Chi tiết', self.chon('Thuộc tính chiến đấu', co_ban, 0, False) | {'mo': 1})

        # --- Tab 3: Xuyên giáp ---
        xuyen_dong = [
            ['Xuyên Vật Lý', 'Giảm Thủ đối phương theo % khi tính ST vật lý', 'ID 24'],
            ['Xuyên Phép', 'Giảm Thủ đối phương theo % khi tính ST phép', 'ID 25'],
            ['Bỏ Qua Thủ', 'Giảm Thủ tuyệt đối, hiệu quả hơn khi Thủ thấp', 'ID 23'],
        ]
        k += self.ph('Xuyên giáp', self.bang('Xuyên giáp', ['Thuộc tính', 'Tác dụng', 'Ghi chú'], xuyen_dong,
                     'Xuyên giáp tính ở bước 3 trong công thức sát thương.'))

        # --- Tab 4: Thần Thánh ---
        tt_dong = [
            ['Công / Hộ Giáp Thần Thánh', 'Tăng / giảm ST không bị giới hạn bởi trần'],
            ['Tăng / Giảm ST Thần Thánh', 'Nhân riêng, không nằm trong tổng Tăng/Giảm ST'],
            ['Bạo / Kháng Bạo Thần Thánh', 'Tỷ lệ bạo kích ngoài giới hạn thông thường'],
            ['Né Tránh ST Thần Thánh', 'Giảm ST không bị Tố Nhân khử'],
            ['Thủ Thần Thánh', 'Hệ số chuyển đổi %g%%' % (int(self.bien('35') or 1000) / 100)],
        ]
        k += self.ph('Thần Thánh', self.bang('Hệ thống Thần Thánh', ['Thuộc tính', 'Mô tả'], tt_dong,
                     'Thần Thánh là hệ thuộc tính riêng, không bị trần và không bị Tố Nhân khử.'))

        # --- Tab 5: Thuộc tính ẩn ---
        an_dong = []
        for r in AT:
            i = int(r['id'])
            if i >= 10000:
                an_dong.append([self._chu(r['name']), str(r['id']), self._chu(r.get('nameLong', ''))])
        if an_dong:
            k += self.ph('Thuộc tính ẩn', self.bang('Thuộc tính ẩn (không hiện giao diện)',
                         ['Tên', 'ID', 'Tên đầy đủ'], an_dong[:30],
                         'Tồn tại trong dữ liệu game nhưng không hiện trong thông tin tướng.'))

        # --- Tab 6: Thuộc tính phe ---
        phe_dong = []
        for i in range(70, 80):
            r = at_map.get(i)
            if r:
                phe_dong.append([self._chu(r['name']), str(i), self._chu(r.get('nameLong', ''))])
        if phe_dong:
            k += self.ph('Thuộc tính phe', self.bang('Thuộc tính theo phe',
                         ['Tên', 'ID', 'Mô tả'], phe_dong,
                         'Mỗi phe có thuộc tính tăng/giảm ST riêng khi đánh phe đối thủ.'))

        # --- Tab 7: Lực chiến ---
        lc = []
        for r in AT:
            f = r.get('fight', '')
            if f and f != '0':
                try:
                    float(f)
                    lc.append([self._chu(r['name']), f])
                except ValueError:
                    pass
        if lc:
            k += self.ph('Lực chiến', self.bang('Trọng số lực chiến',
                         ['Thuộc tính', 'Hệ số'], lc,
                         'Lực chiến = tổng (thuộc tính × hệ số). Bạo Thương trừ 150% cơ bản trước khi nhân.'))

        H = []
        for r in AT:
            ic = r.get('icon', '')
            if ic and ic != '0' and r.get('show') == '1':
                h = self.hinh_tt_icon(ic)
                if h:
                    H.append((h, self._chu(r['name'])))
        H = list({h[0][1]: h for h in H if h[0]}.values())[:12]
        self._tn('thuoctinh', 'Thuộc Tính Chiến Đấu', 'Toàn đội', 11, k, H,
                 '%d thuộc tính hiển thị, %d thuộc tính ẩn' % (len(co_ban), len(an_dong)),
                 'Mô tả thuộc tính tấn công, phòng thủ, Thần Thánh và trọng số lực chiến.')

    def hinh_tt_icon(self, ic):
        if not ic or ic == '0':
            return None
        return self.tex('Attr/SpriteFrame/Dark/' + ic) or self.tex('Attr/SpriteFrame/Light/' + ic)

    # ================================================================
    # Trang 3: Hiệu ứng
    # ================================================================
    def cd_hieu_ung(self):
        SB = list(hang(self.T, 'Skill_SkillBuf'))
        bhm = self._buff_hero_map()
        k = []

        # Nhóm theo BuffNature, dùng bảng thay vì chooser
        for nat, ten_nat in sorted(BN.items()):
            L = [r for r in SB if r['BuffNature'] == nat]
            if not L:
                continue
            nhom = {}
            for r in L:
                n = self._chu(r['Name'])
                if not n:
                    continue
                nhom.setdefault(n, []).append(r)
            dong = []
            for ten, R in sorted(nhom.items()):
                r0 = R[0]
                pt_val = r0.get('PersistType', '0')
                pt_text = PT.get(pt_val, '—')
                desc = self._chu(r0.get('Desc', ''))
                if len(desc) > 60:
                    desc = desc[:57] + '...'
                nguon = self._nguon(ten, bhm)
                dong.append([ten, desc, pt_text, nguon if nguon else '—'])
            if not dong:
                continue
            k += self.ph(ten_nat, self.bang('%s (%d hiệu ứng)' % (ten_nat, len(dong)),
                         ['Tên', 'Mô tả', 'Thời hạn', 'Nguồn (tướng)'], dong,
                         'Nguồn: tướng có kỹ năng gây hiệu ứng này (theo dữ liệu client, có thể chưa đầy đủ).'))

        # --- Khống chế chi tiết ---
        kc_data = [(self._chu(r['Name']), self._chu(r.get('Desc', ''))) for r in SB if r['BuffNature'] == '3' and r['Name']]
        kc_nhom = {}
        for ten, desc in kc_data:
            if ten and ten not in kc_nhom:
                kc_nhom[ten] = desc
        if kc_nhom:
            kc_dong = []
            for ten in sorted(kc_nhom):
                desc = kc_nhom[ten]
                if len(desc) > 60:
                    desc = desc[:57] + '...'
                nguon = self._nguon(ten, bhm)
                kc_dong.append([ten, desc, nguon if nguon else '—'])
            k += self.ph('Khống chế chi tiết', self.bang('Chi tiết hiệu ứng khống chế (%d loại)' % len(kc_dong),
                         ['Tên', 'Mô tả', 'Nguồn (tướng)'], kc_dong))

        # --- Chữ bay ---
        SS = list(hang(self.T, 'Skill_SkillSpecial'))
        chu_bay = sorted(set(
            self._chu(r.get('BuffResultWord', ''))
            for r in SS
            if self._chu(r.get('BuffResultWord', '')) and '{' not in r.get('BuffResultWord', '') and r.get('BuffResultWord', '') != '0'
        ))
        if chu_bay:
            cb_dong = [[w, ''] for w in chu_bay]
            k += self.ph('Chữ bay', self.bang('Chữ bay khi chiến đấu',
                         ['Nội dung', 'Ghi chú'], cb_dong,
                         'Chữ hiện trên đầu tướng khi hiệu ứng kích hoạt.'))

        H = []
        icons_seen = set()
        for r in SB:
            ic = r.get('AssetName', '')
            if ic and ic not in ('', '0', 'buff01@2x') and ic not in icons_seen:
                h = self.tex('Item/FightBuff/' + ic)
                if h:
                    H.append((h, self._chu(r['Name'])))
                    icons_seen.add(ic)
                    if len(H) >= 12:
                        break
        kc_count = len(set(self._chu(r['Name']) for r in SB if r['BuffNature'] == '3' and r['Name']))
        self._tn('hieuung', 'Hiệu Ứng', 'Toàn đội', 12, k, H,
                 '%d hiệu ứng, %d loại khống chế' % (len(set(self._chu(r['Name']) for r in SB if r['Name'])), kc_count),
                 'Tăng ích, bất lợi, khống chế, khiên, nguồn gây ra và chữ bay trong trận.')
