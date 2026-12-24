# -*- coding: utf-8 -*-
"""Mục Chiến Đấu: sát thương, thuộc tính, hiệu ứng.

Dữ liệu lấy từ bảng client + mô tả kỹ năng tướng;
công thức chính xác giữ trên máy chủ.
"""
import re
from collections import defaultdict

from kho import hang

PHE_KC = {'1': 'Ngụy', '2': 'Thục', '3': 'Ngô', '4': 'Thần', '5': 'Ma'}
NGHE_GH = {'1': 'Tiên Phong', '2': 'Hổ Vệ', '3': 'Mưu Sĩ', '4': 'Phương Sĩ', '5': 'Khác'}
BN = {'1': 'Tăng ích', '2': 'Bất lợi', '3': 'Khống chế', '4': 'Khiên / Bảo hộ', '5': 'Hiệu ứng khác', '0': 'Đánh dấu'}
PT = {'0': 'cả trận', '2': '−1 sau lượt', '3': '−1 cuối hiệp', '5': '−1 cuối hiệp (hiệp áp trừ)'}

HU_QUAN_TRONG = {
    '3': [  # Khống chế — hiện hết
    ],
    '2': [  # Bất lợi — chỉ hiện quan trọng
        'Thiêu Đốt', 'Đóng Băng', 'Trúng Độc', 'Chảy Máu', 'Xuất Huyết', 'Câm Lặng',
        'Hóa Thạch', 'Mê Hoặc', 'Hỗn Loạn', 'Ma Cổ', 'Trấn An', 'Cổ Độc',
        'Giảm Trị Liệu', 'Giảm Tấn Công', 'Giảm Phòng Ngự', 'Giảm Tốc Độ',
        'Giảm Nộ', 'Cấm Trị Liệu', 'Cấm Hồi Sinh', 'Cấm Nộ',
        'Phá Giáp', 'Phá Khiên',
    ],
    '1': [  # Tăng ích — chỉ hiện quan trọng
        'Khiên', 'Khiên Vô Địch', 'Ngự Giáp', 'Miễn Dịch', 'Hồi Máu',
        'Tăng Tấn Công', 'Tăng Phòng Thủ', 'Tăng Tốc Độ', 'Tăng Sát Thương',
        'Phản Đòn', 'Phục Sinh', 'Hút Máu', 'Liên Kích',
        'Hỗ Trợ', 'Chia Sẻ Sát Thương', 'Đỡ Công',
        'Bất Khả Xâm Phạm', 'Thường Thắng', 'Dương Mưu',
    ],
    '4': [  # Khiên/Bảo hộ — hiện hết
    ],
}

COUNTER_KW = [
    ('giải trừ', 'Giải trừ'),
    ('triệt tiêu', 'Triệt tiêu'),
    ('xóa hiệu ứng', 'Xóa hiệu ứng'),
    ('xóa hiệu quả', 'Xóa hiệu ứng'),
    ('phá khiên', 'Phá Khiên'),
    ('miễn dịch', 'Miễn dịch'),
    ('không thể giải trừ', 'Không thể giải trừ'),
    ('không thể khắc chế', 'Không thể khắc chế'),
    ('không thể triệt tiêu', 'Không thể triệt tiêu'),
]


class ChienDau:

    def chien_dau(self):
        for f in (self.cd_sat_thuong, self.cd_thuoc_tinh, self.cd_hieu_ung):
            try:
                f()
            except (KeyError, IndexError, ValueError, StopIteration) as e:
                print('Chiến đấu', f.__name__, 'không dựng được:', repr(e)[:150], flush=True)

    # ------------------------------------------------------------------
    # Dữ liệu dùng chung
    # ------------------------------------------------------------------

    def _hero_khoa(self):
        """name → khoa cho tướng đã có trang."""
        if hasattr(self, '_hk_cache'):
            return self._hk_cache
        m = {}
        for khoa, t in self.the.items():
            if t.get('loai') == 'tuong' and t.get('ten'):
                m[t['ten']] = khoa
        self._hk_cache = m
        return m

    def _effect_sources(self):
        """Xây {effect_name: set((hero_name, hero_khoa, skill_name, bac_label))} từ mô tả kỹ năng."""
        if hasattr(self, '_es_cache'):
            return self._es_cache
        hk = self._hero_khoa()
        src = defaultdict(set)
        equip_src = defaultdict(set)
        for khoa, t in self.the.items():
            if t.get('loai') != 'tuong':
                continue
            ten = t['ten']
            for sk in t.get('kynang', []):
                sk_ten = sk.get('ten', '')
                for bac in sk.get('bac', []):
                    bac_label = str(bac[0]) if bac else ''
                    desc = bac[1] if len(bac) > 1 else ''
                    for m in re.finditer(r'[【\[]([^】\]]+)[】\]]', desc):
                        eff = m.group(1).strip()
                        if eff and 2 <= len(eff) <= 20:
                            src[eff].add((ten, khoa, sk_ten, bac_label))
            for skin in t.get('skin', []):
                for sk in skin.get('kynang', []):
                    sk_ten = sk.get('ten', '')
                    for bac in sk.get('bac', []):
                        bac_label = str(bac[0]) if bac else ''
                        desc = bac[1] if len(bac) > 1 else ''
                        for m in re.finditer(r'[【\[]([^】\]]+)[】\]]', desc):
                            eff = m.group(1).strip()
                            if eff and 2 <= len(eff) <= 20:
                                src[eff].add((ten, khoa, sk_ten, bac_label))
            for bo in t.get('bo', []):
                bo_ten = bo.get('ten', '')
                bac_str = bo.get('bac', '')
                for kn in bo.get('kn', []):
                    kn_label = str(kn[0]) if kn else ''
                    desc = kn[1] if len(kn) > 1 else ''
                    for m in re.finditer(r'[【\[]([^】\]]+)[】\]]', desc):
                        eff = m.group(1).strip()
                        if eff and 2 <= len(eff) <= 20:
                            equip_src[eff].add((ten, bo_ten or ('Bộ %s' % bac_str), kn_label))
        self._es_cache = src
        self._equip_src_cache = equip_src
        return src

    def _counter_map(self):
        """Xây {effect → [(hero, skill, counter_type)]} từ mô tả kỹ năng."""
        if hasattr(self, '_cm_cache'):
            return self._cm_cache
        result = defaultdict(list)
        for khoa, t in self.the.items():
            if t.get('loai') != 'tuong':
                continue
            ten = t['ten']
            for sk in t.get('kynang', []):
                sk_ten = sk.get('ten', '')
                for bac in sk.get('bac', []):
                    desc = bac[1] if len(bac) > 1 else ''
                    dl = desc.lower()
                    for kw, label in COUNTER_KW:
                        if kw in dl:
                            for m in re.finditer(r'[【\[]([^】\]]+)[】\]]', desc):
                                eff = m.group(1).strip()
                                if eff and 2 <= len(eff) <= 20:
                                    result[eff].append((ten, sk_ten, label))
        self._cm_cache = result
        return result

    def _nguon_text(self, ten, src, equip_src=None):
        """Nguồn tướng (skill) + trang bị, liệt kê đầy đủ, gom bậc cùng skill.
        Tên tướng có link {khoa|tên} để web renderer tạo <a>."""
        parts = []
        entries = src.get(ten, set())
        by_hero = defaultdict(lambda: defaultdict(list))
        hero_khoa_map = {}
        for e in entries:
            hero_name = e[0]
            hero_khoa = e[1] if len(e) > 1 else ''
            sk_ten = e[2] if len(e) > 2 else ''
            bac_label = e[3] if len(e) > 3 else ''
            hero_khoa_map[hero_name] = hero_khoa
            if sk_ten:
                by_hero[hero_name][sk_ten].append(bac_label)
            else:
                by_hero[hero_name][''].append('')
        if by_hero:
            hero_parts = []
            for h in sorted(by_hero):
                sk_parts = []
                for sk_name in sorted(by_hero[h]):
                    if not sk_name:
                        continue
                    bacs = set(b for b in by_hero[h][sk_name] if b)
                    def _bac_key(b):
                        import re as _re
                        m = _re.search(r'\d+', b)
                        return int(m.group()) if m else 0
                    bacs = sorted(bacs, key=_bac_key)
                    if len(bacs) > 2:
                        sk_parts.append('%s %s~%s' % (sk_name, bacs[0], bacs[-1]))
                    elif bacs:
                        sk_parts.append('%s %s' % (sk_name, '/'.join(bacs)))
                    else:
                        sk_parts.append(sk_name)
                khoa = hero_khoa_map.get(h, '')
                h_text = '{%s|%s}' % (khoa, h) if khoa else h
                if sk_parts:
                    hero_parts.append('%s (%s)' % (h_text, ', '.join(sk_parts)))
                else:
                    hero_parts.append(h_text)
            parts.append(', '.join(hero_parts))
        if equip_src:
            eq_entries = equip_src.get(ten, set())
            if eq_entries:
                eq_parts = []
                for e in sorted(eq_entries):
                    if isinstance(e, tuple):
                        hero, bo_ten = e[0], e[1]
                        kn_label = e[2] if len(e) > 2 else ''
                        h_khoa = hero_khoa_map.get(hero, '')
                        h_text = '{%s|%s}' % (h_khoa, hero) if h_khoa else hero
                        if kn_label:
                            eq_parts.append('%s %s %s' % (h_text, bo_ten, kn_label))
                        else:
                            eq_parts.append('%s %s' % (h_text, bo_ten))
                    else:
                        eq_parts.append(str(e))
                parts.append('; '.join(eq_parts))
        return ' · '.join(parts) if parts else ''

    def _counter_text(self, ten, cm):
        """Khắc chế: ai/gì giải trừ hoặc counter hiệu ứng này, ghi rõ skill, có link tướng."""
        entries = cm.get(ten, [])
        if not entries:
            return ''
        hk = self._hero_khoa()
        counters = set()
        for hero, sk, label in entries:
            if label in ('Không thể giải trừ', 'Không thể khắc chế', 'Không thể triệt tiêu'):
                continue
            khoa = hk.get(hero, '')
            h_text = '{%s|%s}' % (khoa, hero) if khoa else hero
            if sk:
                counters.add('%s - %s (%s)' % (h_text, sk, label))
            else:
                counters.add('%s (%s)' % (h_text, label))
        if not counters:
            return ''
        return ', '.join(sorted(counters))

    def _undispellable(self, ten, cm):
        """Hiệu ứng có phải không thể giải trừ không."""
        entries = cm.get(ten, [])
        for hero, sk, label in entries:
            if label in ('Không thể giải trừ', 'Không thể khắc chế'):
                return True
        return False

    # ------------------------------------------------------------------
    # Buff từ bảng config (vẫn dùng cho thời hạn, icon, nhóm)
    # ------------------------------------------------------------------

    def _buff_data(self):
        if hasattr(self, '_bd_cache'):
            return self._bd_cache
        SB = list(hang(self.T, 'Skill_SkillBuf'))
        by_name = {}
        for r in SB:
            n = self._chu(r['Name'])
            if n and n not in by_name:
                by_name[n] = r
        self._bd_cache = (SB, by_name)
        return SB, by_name

    # ==================================================================
    # Trang 1: Sát Thương
    # ==================================================================
    def cd_sat_thuong(self):
        src = self._effect_sources()
        equip = getattr(self, '_equip_src_cache', {})
        k = []

        # --- Tab 1: Các bước ---
        buoc = [
            ['1. ST thô', 'Hệ số kỹ năng × Công. Bạo kích nhân thêm Bạo Thương.', ''],
            ['2. Tăng/Giảm ST', '× (1 + Tăng ST − Giảm ST). Vùng A (chung) và B (nhánh) nhân riêng.', ''],
            ['3. Xuyên giáp', 'Xuyên VL/Phép giảm Thủ %. Bỏ Qua Thủ giảm tuyệt đối.', self._nguon_text('Phá Giáp', src)],
            ['4. Giảm ST chịu', 'Trần 60%/nghề. Thần Thánh không bị giới hạn.', ''],
            ['5. Khiên / Ngự Giáp', 'Khiên hấp thụ trước HP. Ngự Giáp giảm thêm theo % HP max.', self._nguon_text('Khiên', src)],
            ['6. Chia sẻ ST', 'Chuyển phần ST sang đồng đội.', self._nguon_text('Chia Sẻ Sát Thương', src)],
        ]
        k += self.ph('Các bước', self.bang('Thứ tự tính sát thương', ['Bước', 'Mô tả', 'Nguồn tướng'], buoc,
                     'Công thức chính xác giữ trên máy chủ; suy từ mô tả kỹ năng.'))

        # --- Tab 2: Loại sát thương ---
        loai = [
            ['Thường (VL/Phép)', 'Kỹ năng × Công', 'Thủ, Giảm ST, Khiên', 'Tất cả tướng'],
            ['Cố định (Chuẩn)', '% HP max / % Công', 'Giảm ST Cố Định', self._nguon_text('Tăng Sát Thương', src) or 'Nhiều tướng'],
            ['Duy trì', 'Theo hiệu ứng (đốt, độc)', 'Giảm ST Duy Trì', self._nguon_text('Thiêu Đốt', src)],
            ['Gián tiếp', 'Kích Nổ, Lan, Dời ST', 'Giảm ST Gián Tiếp', ''],
            ['Trị liệu', 'Kỹ năng × Công/HP', '—', self._nguon_text('Hồi Máu', src)],
        ]
        tri_lieu = self.bien('22')
        note_tl = ''
        if tri_lieu:
            p = tri_lieu.split(':')
            if len(p) >= 2:
                note_tl = ' Trị liệu: bản thân %g%%, đồng đội %g%%.' % (int(p[0]) / 100, int(p[1]) / 100)
        k += self.ph('Loại sát thương', self.bang('So sánh loại sát thương',
                     ['Loại', 'Phụ thuộc', 'Giảm bởi', 'Nguồn'], loai,
                     'ST cố định = Sát Thương Chuẩn.' + note_tl))

        # --- Tab 3: Phòng thủ ---
        chan = [
            ['Thủ', 'Giảm ST thường. Bị Xuyên Giáp vô hiệu.', self._nguon_text('Tăng Phòng Thủ', src)],
            ['Giảm ST (%)', 'Trần 60%/nghề. Nhánh: VL, Phép, Cuối, Cố Định,...', ''],
            ['Khiên', 'Hấp thụ ST thay HP.', self._nguon_text('Khiên', src)],
            ['Khiên Vô Địch', 'Miễn toàn bộ ST.', self._nguon_text('Khiên Vô Địch', src)],
            ['Ngự Giáp', 'Giảm thêm theo % HP max.', self._nguon_text('Ngự Giáp', src)],
            ['Miễn dịch', 'Miễn 1 lần ST (loại riêng).', self._nguon_text('Miễn Dịch', src)],
            ['Phản Đòn', 'Trả ST khi bị đánh.', self._nguon_text('Phản Đòn', src)],
        ]
        k += self.ph('Phòng thủ', self.bang('Cơ chế phòng thủ', ['Cơ chế', 'Tác dụng', 'Nguồn'], chan))

        # --- Tab 4: Khắc chế phe ---
        kc = self.bien('600001')
        if kc:
            p = kc.split('|')
            he_so = p[2].split(';') if len(p) >= 3 else []
            st_them = int(he_so[0]) / 100 if he_so else 25
            bk_them = int(he_so[1]) / 100 if len(he_so) > 1 else 10
            kc_dong = [
                ['Ngụy → Thục → Ngô → Ngụy', '+%g%% ST, +%g%% Bạo kích' % (st_them, bk_them)],
                ['Thần ↔ Ma', '+%g%% ST, +%g%% Bạo kích' % (st_them, bk_them)],
            ]
        else:
            kc_dong = [['Ngụy → Thục → Ngô → Ngụy', 'Khắc chế vòng'], ['Thần ↔ Ma', 'Khắc chế lẫn nhau']]
        k += self.ph('Khắc chế phe', self.bang('Khắc chế phe', ['Quan hệ', 'Hiệu quả'], kc_dong,
                     'Áp dụng ở bước 2 (Tăng/Giảm ST).'))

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
                        ['Bắt đầu trận', '%s nộ' % (v[5] if len(v) > 5 else '100')],
                    ]
        no_chuyen = self.bien('21')
        if no_chuyen:
            p = no_chuyen.split(':')
            if len(p) == 3:
                no_dong.append(['Nộ dư → buff', '+%g%% ST mỗi %s nộ dư, max +%g%%' % (int(p[1]) / 100, p[0], int(p[2]) / 100)])
        if no_dong:
            k += self.ph('Nộ khí', self.bang('Cơ chế nộ khí', ['Hành động', 'Giá trị'], no_dong,
                         'Nộ tích lũy qua hành động, cần đủ nộ để phóng kỹ năng.'))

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
                    ['Tăng/Giảm ST chung (A)', '%g%%' % (int(vals[0]) / 100)],
                    ['Tăng/Giảm ST nhánh (B)', '%g%%' % (int(vals[1]) / 100)],
                    ['Giảm ST Cố Định', '%g%%' % (int(vals[2]) / 100)],
                    ['Giảm ST Duy Trì', '%g%%' % (int(vals[3]) / 100)],
                    ['Giảm ST Gián Tiếp', '%g%%' % (int(vals[4]) / 100)],
                ]
        if gh_dong:
            gh_dong.append(['Thần Thánh', 'Không bị giới hạn'])
            k += self.ph('Giới hạn', self.bang('Trần thuộc tính', ['Thuộc tính', 'Trần'], gh_dong,
                         'Vùng A = ST chung; Vùng B = nhánh VL/Phép/Nộ/Cuối,... Hai vùng nhân riêng.'))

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
                          ['Tăng ST', '+%g%% ở hiệp %d, +%g%%/hiệp sau' % (bat_dau, ff, moi_hiep)],
                          ['Tối đa hiệp', r['max_round']]]))
        qc_pve = []
        for r in CD.values():
            ff = int(r.get('final_fight') or 0)
            if ff == 0:
                qc_pve.append([self._chu(r['name']), r['max_round'] + ' hiệp'])
        if qc_che:
            k += self.ph('Quyết Chiến', self.chon('Chế độ có Quyết Chiến', qc_che, 0, False) | {'mo': 1})
        if qc_pve:
            k += self.ph('Quyết Chiến', self.bang('Chế độ PvE', ['Chế độ', 'Tối đa'], qc_pve[:20]))

        H = [(self.tex('Skill/SkillIcon/40011010') or self.tex('Skill/SkillIcon/40011020'), 'Sát Thương'),
             (self.tex('Item/buffIcon/buff_icon_8001') or self.tex('Item/buffIcon/buff_icon_8002'), 'Hiệu ứng')]
        H = [(h, c) for h, c in H if h]
        self._tn('satthuong', 'Sát Thương', 'Toàn đội', 10, k, H,
                 'Công thức, loại ST, phòng thủ, khắc chế, nộ khí, giới hạn',
                 'Tổng hợp cơ chế sát thương; công thức chính xác giữ trên máy chủ.')

    # ==================================================================
    # Trang 2: Thuộc Tính
    # ==================================================================
    def cd_thuoc_tinh(self):
        AT = list(hang(self.T, 'Attribute_Attribute'))
        at_map = {int(r['id']): r for r in AT}
        src = self._effect_sources()
        k = []

        # --- Tab 1: Cặp Tăng/Giảm ---
        cap = [
            ('Chính Xác / Né', [13, 14], 'Đánh trúng và né'),
            ('Bạo Kích / Kháng Bạo', [15, 16], 'Tỷ lệ bạo kích'),
            ('Bạo Thương / Giảm Bạo Thương', [17, 18], 'Mức bạo kích'),
            ('Tăng ST / Giảm ST', [19, 20], 'Tổng sát thương'),
            ('PVP Tăng / Giảm', [21, 22], 'Chỉ PvP'),
            ('Công Thường Tăng / Giảm', [26, 27], 'Đánh thường'),
            ('Nộ Tăng / Giảm', [28, 29], 'Kỹ năng nộ'),
            ('Vật Lý Tăng / Giảm', [30, 31], 'ST vật lý'),
            ('Pháp Thuật Tăng / Giảm', [32, 33], 'ST pháp thuật'),
            ('ST Cuối Tăng / Giảm', [36, 37], 'Nhân cuối cùng'),
            ('ST Duy Trì Tăng / Giảm', [38, 39], 'Đốt, độc,...'),
            ('Gây/Kháng Bất Lợi', [40, 41], 'Hiệu ứng bất lợi'),
            ('Gây/Kháng Khống Chế', [42, 43], 'Choáng, băng,...'),
            ('Trị Liệu Tăng / Giảm', [45, 46], 'Hồi máu'),
            ('ST Cố Định Tăng / Giảm', [56, 55], 'ST chuẩn'),
            ('ST Gián Tiếp Tăng / Giảm', [63, 64], 'Nổ, lan, dời'),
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
        k += self.ph('Cặp Tăng/Giảm', self.bang('Thuộc tính tấn công – phòng thủ',
                     ['Nhóm', 'Tác dụng', 'Tên trong game'], cap_dong,
                     'Mỗi cặp gồm thuộc tính tăng (tấn) và giảm (thủ), triệt tiêu nhau.'))

        # --- Tab 2: Chi tiết từng thuộc tính ---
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
        xuyen = [
            ['Xuyên Vật Lý', 'Giảm Thủ % khi tính ST vật lý', self._nguon_text('Phá Giáp', src)],
            ['Xuyên Phép', 'Giảm Thủ % khi tính ST phép', ''],
            ['Bỏ Qua Thủ', 'Giảm Thủ tuyệt đối', ''],
        ]
        k += self.ph('Xuyên giáp', self.bang('Xuyên giáp', ['Thuộc tính', 'Tác dụng', 'Nguồn'], xuyen,
                     'Tính ở bước 3 trong công thức sát thương.'))

        # --- Tab 4: Thần Thánh ---
        tt = [
            ['Công / Hộ Giáp Thần Thánh', 'Tăng/giảm ST không bị trần'],
            ['Tăng / Giảm ST Thần Thánh', 'Nhân riêng, không nằm trong tổng'],
            ['Bạo / Kháng Bạo Thần Thánh', 'Bạo kích ngoài giới hạn'],
            ['Né Tránh ST Thần Thánh', 'Giảm ST không bị Tố Nhân khử'],
            ['Thủ Thần Thánh', 'Chuyển đổi %g%%' % (int(self.bien('35') or 1000) / 100)],
        ]
        k += self.ph('Thần Thánh', self.bang('Hệ thống Thần Thánh', ['Thuộc tính', 'Mô tả'], tt,
                     'Thần Thánh không bị trần, không bị Tố Nhân khử.'))

        # --- Tab 5: Thuộc tính ẩn ---
        an = []
        for r in AT:
            i = int(r['id'])
            if i >= 10000:
                an.append([self._chu(r['name']), str(r['id']), self._chu(r.get('nameLong', ''))])
        if an:
            k += self.ph('Thuộc tính ẩn', self.bang('Thuộc tính ẩn',
                         ['Tên', 'ID', 'Tên đầy đủ'], an[:30],
                         'Không hiện giao diện nhưng có trong dữ liệu.'))

        # --- Tab 6: Thuộc tính phe ---
        phe = []
        for i in range(70, 80):
            r = at_map.get(i)
            if r:
                phe.append([self._chu(r['name']), str(i), self._chu(r.get('nameLong', ''))])
        if phe:
            k += self.ph('Thuộc tính phe', self.bang('Thuộc tính theo phe',
                         ['Tên', 'ID', 'Mô tả'], phe))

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
                         'Lực chiến = tổng (thuộc tính × hệ số).'))

        H = []
        for r in AT:
            ic = r.get('icon', '')
            if ic and ic != '0' and r.get('show') == '1':
                h = self.hinh_tt_icon(ic)
                if h:
                    H.append((h, self._chu(r['name'])))
        H = list({h[0][1]: h for h in H if h[0]}.values())[:12]
        self._tn('thuoctinh', 'Thuộc Tính Chiến Đấu', 'Toàn đội', 11, k, H,
                 '%d thuộc tính hiển thị, %d ẩn' % (len(co_ban), len(an)),
                 'Thuộc tính tấn công, phòng thủ, Thần Thánh, lực chiến.')

    def hinh_tt_icon(self, ic):
        if not ic or ic == '0':
            return None
        return self.tex('Attr/SpriteFrame/Dark/' + ic) or self.tex('Attr/SpriteFrame/Light/' + ic)

    # ==================================================================
    # Trang 3: Hiệu Ứng
    # ==================================================================
    def cd_hieu_ung(self):
        SB, by_name = self._buff_data()
        src = self._effect_sources()
        equip = getattr(self, '_equip_src_cache', {})
        cm = self._counter_map()
        k = []

        # --- Tab 1: Khống chế (quan trọng nhất, hiện hết) ---
        kc_items = []
        kc_set = set()
        for r in SB:
            if r['BuffNature'] != '3':
                continue
            n = self._chu(r['Name'])
            if not n or n in kc_set:
                continue
            kc_set.add(n)
            desc = self._chu(r.get('Desc', ''))
            nguon = self._nguon_text(n, src, equip)
            counter = self._counter_text(n, cm)
            undispel = self._undispellable(n, cm)
            dong = [['Mô tả', desc]] if desc else []
            dong.append(['Nguồn', nguon if nguon else 'Nhiều tướng (nội tại)'])
            if counter:
                dong.append(['Khắc chế bởi', counter])
            if undispel:
                dong.append(['Đặc biệt', 'Không thể giải trừ'])
            kc_items.append(dict(nhan=n, ten=n, dong=dong))

        if kc_items:
            k += self.ph('Khống chế', self.chon('Hiệu ứng khống chế (%d loại)' % len(kc_items), kc_items, 0, False) | {'mo': 1})

        # --- Tab 2: Tăng ích quan trọng ---
        self._hu_tab(k, SB, '1', 'Tăng ích', src, equip, cm, by_name)

        # --- Tab 3: Bất lợi quan trọng ---
        self._hu_tab(k, SB, '2', 'Bất lợi', src, equip, cm, by_name)

        # --- Tab 4: Khiên / Bảo hộ ---
        self._hu_tab(k, SB, '4', 'Khiên / Bảo hộ', src, equip, cm, by_name)

        # --- Tab 5: Tổng hợp (bảng tóm tắt) ---
        tong = []
        for nat in ('3', '2', '1', '4'):
            names = set()
            for r in SB:
                if r['BuffNature'] == nat:
                    n = self._chu(r['Name'])
                    if n:
                        names.add(n)
            tong.append([BN[nat], str(len(names))])
        k += self.ph('Tổng hợp', self.bang('Thống kê hiệu ứng', ['Loại', 'Số lượng'], tong,
                     'Chỉ hiện hiệu ứng có tên; số từ dữ liệu client.'))

        # --- Tab 6: Chữ bay ---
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
        for bid in ('8001', '8002', '8003', '8004', '8005', '8006', '8007', '8008'):
            h = self.tex('Item/buffIcon/buff_icon_' + bid)
            if h:
                H.append((h, 'Hiệu ứng'))
                if len(H) >= 6:
                    break
        kc_count = len(kc_set)
        tong_count = len(set(self._chu(r['Name']) for r in SB if r['Name']))
        self._tn('hieuung', 'Hiệu Ứng', 'Toàn đội', 12, k, H,
                 '%d hiệu ứng, %d khống chế' % (tong_count, kc_count),
                 'Khống chế, tăng ích, bất lợi, khiên — nguồn gây ra và cách khắc chế.')

    def _hu_tab(self, k, SB, nat, ten_tab, src, equip, cm, by_name):
        """Tạo tab hiệu ứng: chỉ hiện quan trọng dưới dạng chooser."""
        quan_trong = HU_QUAN_TRONG.get(nat, [])
        hien = set()
        items = []

        # Lấy danh sách tên duy nhất theo thứ tự
        all_names = []
        seen = set()
        for r in SB:
            if r['BuffNature'] != nat:
                continue
            n = self._chu(r['Name'])
            if n and n not in seen:
                seen.add(n)
                all_names.append(n)

        # Ưu tiên: hiệu ứng quan trọng + hiệu ứng có nguồn
        for n in all_names:
            if quan_trong and n not in quan_trong and n not in src:
                continue
            if not quan_trong and n not in src:
                nguon = self._nguon_text(n, src, equip)
                if not nguon:
                    continue
            hien.add(n)

        # Nếu rỗng (do filter quá), hiện hết
        if not hien:
            hien = set(all_names)

        for n in all_names:
            if n not in hien:
                continue
            r = by_name.get(n)
            desc = self._chu(r.get('Desc', '')) if r else ''
            pt_val = r.get('PersistType', '0') if r else '0'
            nguon = self._nguon_text(n, src, equip)
            counter = self._counter_text(n, cm)
            undispel = self._undispellable(n, cm)
            dong = []
            if desc:
                dong.append(['Mô tả', desc])
            dong.append(['Thời hạn', PT.get(pt_val, '—')])
            if nguon:
                dong.append(['Nguồn', nguon])
            if counter:
                dong.append(['Khắc chế bởi', counter])
            if undispel:
                dong.append(['Đặc biệt', 'Không thể giải trừ'])
            items.append(dict(nhan=n, ten=n, dong=dong))

        bo_qua = len(all_names) - len(hien)
        note = ' (hiện %d/%d, còn %d hiệu ứng nội bộ)' % (len(hien), len(all_names), bo_qua) if bo_qua > 0 else ''
        if items:
            k += self.ph(ten_tab, self.chon('%s%s' % (ten_tab, note), items, 0, False) | {'mo': 1})
