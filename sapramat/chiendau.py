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

    LOAI_TEN = {
        'tuong': 'Tướng', 'cv': 'Chiến Vụ', 'cn': 'Cẩm Nang', 'tb': 'Trang Bị',
        'thu': 'Thần Thú', 'nt': 'Ngọc Tỷ', 'yl': 'Yêu Linh', 'km': 'Khắc Mệnh',
        'tn': 'Tính Năng', 'bv': 'Binh Vương', 'tv': 'Tinh Vũ', 'nh': 'Nhân Hoàng',
        'bc': 'Binh Chủ', 'cm': 'Cẩm Mệnh', 'nc': 'Nhân Chủ', 'quai': 'Quái',
    }

    def _item_khoa(self):
        """name → khoa cho tất cả item đã có trang (tướng, thần thú, ngọc tỷ,...)."""
        if hasattr(self, '_ik_cache'):
            return self._ik_cache
        m = {}
        for khoa, t in self.the.items():
            ten = t.get('ten', '')
            if ten:
                m[ten] = khoa
        self._ik_cache = m
        return m

    def _hero_khoa(self):
        """name → khoa cho tướng đã có trang (backward compat)."""
        if hasattr(self, '_hk_cache'):
            return self._hk_cache
        m = {}
        for khoa, t in self.the.items():
            if t.get('loai') == 'tuong' and t.get('ten'):
                m[t['ten']] = khoa
        self._hk_cache = m
        return m

    def _effect_sources(self):
        """Xây {effect_name: set((item_name, item_khoa, skill_name, bac_label, loai))}
        từ mô tả kỹ năng của TẤT CẢ items (tướng, thần thú, ngọc tỷ, cẩm nang,...)."""
        if hasattr(self, '_es_cache'):
            return self._es_cache
        src = defaultdict(set)
        equip_src = defaultdict(set)
        pat = re.compile(r'[【\[]([^】\]]+)[】\]]')
        for khoa, t in self.the.items():
            ten = t.get('ten', '')
            loai = t.get('loai', '')
            if not ten:
                continue
            for sk in t.get('kynang', []):
                if not isinstance(sk, dict):
                    continue
                sk_ten = sk.get('ten', '')
                for bac in sk.get('bac', []):
                    if not isinstance(bac, list) or len(bac) < 2:
                        continue
                    bac_label = str(bac[0])
                    desc = str(bac[1])
                    for m in pat.finditer(desc):
                        eff = m.group(1).strip()
                        if eff and 2 <= len(eff) <= 20:
                            src[eff].add((ten, khoa, sk_ten, bac_label, loai))
            for skin in t.get('skin', []):
                if not isinstance(skin, dict):
                    continue
                for sk in skin.get('kynang', []):
                    if not isinstance(sk, dict):
                        continue
                    sk_ten = sk.get('ten', '')
                    for bac in sk.get('bac', []):
                        if not isinstance(bac, list) or len(bac) < 2:
                            continue
                        bac_label = str(bac[0])
                        desc = str(bac[1])
                        for m in pat.finditer(desc):
                            eff = m.group(1).strip()
                            if eff and 2 <= len(eff) <= 20:
                                src[eff].add((ten, khoa, sk_ten, bac_label, loai))
            for bo in t.get('bo', []):
                if not isinstance(bo, dict):
                    continue
                bo_ten = bo.get('ten', '')
                for kn in bo.get('kn', []):
                    if not isinstance(kn, list) or len(kn) < 2:
                        continue
                    kn_label = str(kn[0])
                    desc = str(kn[1])
                    for m in pat.finditer(desc):
                        eff = m.group(1).strip()
                        if eff and 2 <= len(eff) <= 20:
                            equip_src[eff].add((ten, bo_ten, kn_label, loai))
        self._es_cache = src
        self._equip_src_cache = equip_src
        return src

    def _counter_map(self):
        """Xây {effect → [thuộc tính đặc biệt]} từ MÔ TẢ CHÍNH CỦA BUFF (Skill_SkillBuf.Desc)."""
        if hasattr(self, '_cm_cache'):
            return self._cm_cache
        SB, by_name = self._buff_data()
        result = defaultdict(list)
        for r in SB:
            n = self._chu(r['Name'])
            if not n:
                continue
            desc = self._chu(r.get('Desc', ''))
            if not desc:
                continue
            dl = desc.lower()
            if 'không thể giải trừ' in dl or 'không thể hóa giải' in dl:
                result[n].append(('', '', 'Không thể giải trừ', ''))
            if 'không thể triệt tiêu' in dl:
                result[n].append(('', '', 'Không thể triệt tiêu', ''))
            if 'không thể khắc chế' in dl or 'không thể kháng' in dl:
                result[n].append(('', '', 'Không thể khắc chế', ''))
        self._cm_cache = result
        return result

    def _counter_sources(self):
        """Xây {effect_name: set((item_name, khoa, skill_name, bac, loai, counter_type))}
        từ skill descriptions: giải trừ, triệt tiêu, miễn dịch, phá khiên."""
        if hasattr(self, '_cs_cache'):
            return self._cs_cache
        pat = re.compile(r'[【\[]([^】\]]+)[】\]]')
        result = defaultdict(set)
        general = defaultdict(set)
        for khoa, t in self.the.items():
            ten = t.get('ten', '')
            loai = t.get('loai', '')
            if not ten:
                continue
            for sk in t.get('kynang', []):
                if not isinstance(sk, dict):
                    continue
                sk_ten = sk.get('ten', '')
                for bac in sk.get('bac', []):
                    if not isinstance(bac, list) or len(bac) < 2:
                        continue
                    desc = str(bac[1])
                    dl = desc.lower()
                    entry = (ten, khoa, sk_ten, str(bac[0]), loai)
                    effects_in = [m.group(1).strip() for m in pat.finditer(desc)]
                    if 'giải trừ' in dl:
                        if 'bất lợi' in dl or 'hiệu ứng xấu' in dl:
                            general['giải trừ bất lợi'].add(entry)
                        elif 'khống chế' in dl:
                            general['giải trừ khống chế'].add(entry)
                        for eff in effects_in:
                            if 2 <= len(eff) <= 20:
                                result[eff].add(entry + ('giải trừ',))
                    if 'triệt tiêu' in dl:
                        if 'tăng ích' in dl:
                            general['triệt tiêu tăng ích'].add(entry)
                        for eff in effects_in:
                            if 2 <= len(eff) <= 20:
                                result[eff].add(entry + ('triệt tiêu',))
                    if 'miễn dịch' in dl or 'miễn nhiễm' in dl:
                        if 'khống chế' in dl:
                            general['miễn dịch khống chế'].add(entry)
                        if 'bất lợi' in dl:
                            general['miễn dịch bất lợi'].add(entry)
                        for eff in effects_in:
                            if 2 <= len(eff) <= 20:
                                result[eff].add(entry + ('miễn dịch',))
                    if 'phá khiên' in dl:
                        general['phá khiên'].add(entry)
                        for eff in effects_in:
                            if 2 <= len(eff) <= 20:
                                result[eff].add(entry + ('phá khiên',))
        self._cs_cache = result
        self._cs_general = general
        return result

    def _nguon_text(self, ten, src, equip_src=None):
        """Nguồn từ tất cả item types, nhóm theo loại, gom bậc cùng skill.
        Tên item có link {khoa|tên} để web renderer tạo <a>."""
        entries = src.get(ten, set())
        eq_entries = equip_src.get(ten, set()) if equip_src else set()
        if not entries and not eq_entries:
            return ''

        ik = self._item_khoa()
        LOAI_ORDER = ['tuong', 'thu', 'yl', 'nt', 'cv', 'bv', 'nh', 'tb', 'cn', 'km', 'cm', 'tv', 'bc', 'tn', 'nc', 'quai', 'khac', '']

        by_loai = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        item_khoa_map = {}
        for e in entries:
            item_name = e[0]
            item_khoa = e[1] if len(e) > 1 else ''
            sk_ten = e[2] if len(e) > 2 else ''
            bac_label = e[3] if len(e) > 3 else ''
            loai = e[4] if len(e) > 4 else ''
            item_khoa_map[item_name] = item_khoa
            if sk_ten:
                by_loai[loai][item_name][sk_ten].append(bac_label)
            else:
                by_loai[loai][item_name][''].append('')

        def _bac_key(b):
            m2 = re.search(r'\d+', b)
            return int(m2.group()) if m2 else 0

        def _format_items(items_dict):
            parts = []
            for h in sorted(items_dict):
                sk_parts = []
                for sk_name in sorted(items_dict[h]):
                    if not sk_name:
                        continue
                    bacs = sorted(set(b for b in items_dict[h][sk_name] if b), key=_bac_key)
                    if len(bacs) > 2:
                        sk_parts.append('%s %s~%s' % (sk_name, bacs[0], bacs[-1]))
                    elif bacs:
                        sk_parts.append('%s %s' % (sk_name, '/'.join(bacs)))
                    else:
                        sk_parts.append(sk_name)
                khoa = item_khoa_map.get(h, '')
                h_text = '{%s|%s}' % (khoa, h) if khoa else h
                if sk_parts:
                    parts.append('%s (%s)' % (h_text, ', '.join(sk_parts)))
                else:
                    parts.append(h_text)
            return parts

        result_parts = []
        for loai in LOAI_ORDER:
            if loai not in by_loai:
                continue
            items = _format_items(by_loai[loai])
            if items:
                label = self.LOAI_TEN.get(loai, loai)
                if loai == 'tuong':
                    result_parts.append(', '.join(items))
                else:
                    result_parts.append('%s: %s' % (label, ', '.join(items)))
        for loai in sorted(by_loai):
            if loai not in LOAI_ORDER:
                items = _format_items(by_loai[loai])
                if items:
                    result_parts.append(', '.join(items))

        if eq_entries:
            eq_parts = []
            for e in sorted(eq_entries):
                if isinstance(e, tuple):
                    item_name = e[0]
                    bo_ten = e[1] if len(e) > 1 else ''
                    kn_label = e[2] if len(e) > 2 else ''
                    khoa = item_khoa_map.get(item_name, ik.get(item_name, ''))
                    h_text = '{%s|%s}' % (khoa, item_name) if khoa else item_name
                    if kn_label:
                        eq_parts.append('%s %s %s' % (h_text, bo_ten, kn_label))
                    else:
                        eq_parts.append('%s %s' % (h_text, bo_ten))
                else:
                    eq_parts.append(str(e))
            result_parts.append('Bộ: %s' % '; '.join(eq_parts))

        return ' · '.join(result_parts) if result_parts else ''

    def _counter_text(self, ten, cm):
        """Không dùng nữa — counter từ keyword matching không đáng tin."""
        return ''

    def _khac_che_text(self, ten, nat):
        """Nguồn khắc chế hiệu ứng: giải trừ / triệt tiêu / miễn dịch / phá khiên."""
        cs = self._counter_sources()
        general = getattr(self, '_cs_general', {})
        entries = cs.get(ten, set())
        gen_key = ''
        if nat == '2':
            gen_key = 'giải trừ bất lợi'
        elif nat == '3':
            gen_key = 'giải trừ khống chế'
        elif nat == '1':
            gen_key = 'triệt tiêu tăng ích'
        elif nat == '4':
            gen_key = 'phá khiên'

        parts = []
        if entries:
            seen = set()
            for e in sorted(entries, key=lambda x: x[0]):
                item_name, khoa, sk_ten, bac, loai = e[:5]
                key = (item_name, sk_ten)
                if key in seen:
                    continue
                seen.add(key)
                h = '{%s|%s}' % (khoa, item_name) if khoa else item_name
                if sk_ten:
                    parts.append('%s (%s)' % (h, sk_ten))
                else:
                    parts.append(h)
        if gen_key and general.get(gen_key):
            gen_items = set()
            for e in general[gen_key]:
                item_name, khoa, sk_ten = e[0], e[1], e[2]
                key = (item_name, sk_ten)
                if key not in gen_items and not any(item_name == p.split('|')[-1].rstrip('}') for p in parts):
                    gen_items.add(key)
                    h = '{%s|%s}' % (khoa, item_name) if khoa else item_name
                    if sk_ten:
                        parts.append('%s (%s)' % (h, sk_ten))
                    else:
                        parts.append(h)
        return ', '.join(parts[:15]) if parts else ''

    def _undispellable(self, ten, cm):
        """Hiệu ứng có phải không thể giải trừ không."""
        entries = cm.get(ten, [])
        for entry in entries:
            label = entry[2] if len(entry) > 2 else ''
            if label in ('Không thể giải trừ', 'Không thể khắc chế'):
                return True
        return False

    # ------------------------------------------------------------------
    # Gom hiệu ứng cùng bản chất (tên khác nhau, mô tả giống nhau)
    # ------------------------------------------------------------------

    def _buff_aliases(self):
        """Trả {name: frozenset(all_names_in_group)} cho buff cùng bản chất."""
        if hasattr(self, '_ba_cache'):
            return self._ba_cache
        SB, by_name = self._buff_data()
        def _norm(d):
            d = self._chu(d) if d else ''
            if not d:
                return ''
            d = re.sub(r'\d+(\.\d+)?', 'N', d)
            return re.sub(r'\s+', ' ', d).strip()
        by_desc = defaultdict(set)
        for r in SB:
            n = self._chu(r['Name'])
            desc = _norm(r.get('Desc', ''))
            if n and desc:
                by_desc[desc].add(n)
        result = {}
        for desc, names in by_desc.items():
            if len(names) >= 2:
                group = frozenset(names)
                for n in names:
                    result[n] = group
        self._ba_cache = result
        return result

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
        tri_lieu = self.bien('22')
        note_tl = ''
        if tri_lieu:
            p = tri_lieu.split(':')
            if len(p) >= 2:
                note_tl = 'Hiệu quả: bản thân %g%%, đồng đội %g%%.' % (int(p[0]) / 100, int(p[1]) / 100)
        loai_items = []
        loai_data = [
            ('Thường (VL/Phép)', 'Sát thương dựa trên hệ số kỹ năng × Công. Chia Vật Lý và Pháp Thuật tùy kỹ năng.', 'Thủ, Giảm ST (%), Khiên', '', ''),
            ('Bạo kích', 'Khi bạo kích, ST thường × (1 + Bạo Thương). Bạo kích = Bạo Kích − Kháng Bạo.', '', 'Tăng Sát Thương', ''),
            ('Cố định (Chuẩn)', 'Tính theo % HP max hoặc % Công. Không bị ảnh hưởng bởi Thủ hay Xuyên Giáp.', 'Giảm ST Cố Định (trần riêng)', '', ''),
            ('Duy trì', 'Sát thương theo hiệu ứng mỗi lượt: Thiêu Đốt, Trúng Độc, Chảy Máu, Xuất Huyết.', 'Giảm ST Duy Trì', 'Thiêu Đốt', ''),
            ('Gián tiếp', 'Kích Nổ (gom và nổ), Lan Truyền (sang mục tiêu khác), Dời ST (chuyển ST).', 'Giảm ST Gián Tiếp', '', ''),
            ('Trị liệu', 'Hồi máu dựa trên Công hoặc HP. Bị giảm bởi Giảm Trị Liệu.', 'Giảm Trị Liệu', 'Hồi Máu', note_tl),
        ]
        for ten_l, mo_ta, giam, nguon_key, extra in loai_data:
            dong = [['Mô tả', mo_ta]]
            if giam:
                dong.append(['Giảm bởi', giam])
            ng = self._nguon_text(nguon_key, src, equip) if nguon_key else ''
            if ng:
                dong.append(['Nguồn gây', ng])
            if extra:
                dong.append(['Ghi chú', extra])
            loai_items.append(dict(nhan=ten_l, ten=ten_l, dong=dong))
        k += self.ph('Loại sát thương', self.chon('Các loại sát thương', loai_items, 0, False) | {'mo': 1})

        # --- Tab 3: Phòng thủ ---
        pt_items = []
        pt_data = [
            ('Thủ', 'Giảm sát thương thường dựa trên chỉ số Thủ. Bị Xuyên Giáp (% hoặc tuyệt đối) vô hiệu hóa.', 'Tăng Phòng Thủ', 'Phá Giáp'),
            ('Giảm ST', 'Giảm phần trăm sát thương chịu. Trần 60% mỗi nghề. Chia nhánh: Vật Lý, Phép Thuật, Nộ, Cuối, Cố Định, Duy Trì, Gián Tiếp.', '', ''),
            ('Khiên', 'Tạo lá chắn hấp thụ sát thương thay máu. Hết lượng khiên thì vỡ.', 'Khiên', 'Phá Khiên'),
            ('Khiên Vô Địch', 'Miễn toàn bộ sát thương trong thời hạn. Không bị xuyên qua bởi ST cố định.', 'Khiên Vô Địch', 'Phá Khiên'),
            ('Ngự Giáp', 'Giảm thêm sát thương theo phần trăm HP tối đa. Tính sau khiên.', 'Ngự Giáp', ''),
            ('Miễn Dịch', 'Miễn 1 lần sát thương hoặc hiệu ứng (tùy loại). Hết lượt thì mất.', 'Miễn Dịch', ''),
            ('Phản Đòn', 'Trả lại một phần sát thương khi bị đánh thường/kỹ năng.', 'Phản Đòn', ''),
            ('Chia Sẻ ST', 'Chuyển phần sát thương chịu sang đồng đội được chỉ định.', 'Chia Sẻ Sát Thương', ''),
            ('Đỡ Công', 'Nhận sát thương thay đồng đội.', 'Đỡ Công', ''),
        ]
        for ten_pt, mo_ta, nguon_key, khac_key in pt_data:
            dong = [['Mô tả', mo_ta]]
            ng = self._nguon_text(nguon_key, src, equip) if nguon_key else ''
            if ng:
                dong.append(['Nguồn gây', ng])
            kh = self._nguon_text(khac_key, src, equip) if khac_key else ''
            if kh:
                dong.append(['Khắc chế bởi', kh])
            pt_items.append(dict(nhan=ten_pt, ten=ten_pt, dong=dong))
        k += self.ph('Phòng thủ', self.chon('Cơ chế phòng thủ', pt_items, 0, False) | {'mo': 1})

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
        aliases = self._buff_aliases()
        kc_items = []
        kc_set = set()
        kc_all = []
        for r in SB:
            if r['BuffNature'] != '3':
                continue
            n = self._chu(r['Name'])
            if n and n not in kc_set:
                kc_set.add(n)
                kc_all.append(n)

        done_groups = set()
        for n in kc_all:
            group = aliases.get(n)
            if group:
                group_key = group
                if group_key in done_groups:
                    continue
                done_groups.add(group_key)
                group_names = sorted(group & kc_set)
            else:
                group_names = [n]

            r = by_name.get(n)
            desc = self._chu(r.get('Desc', '')) if r else ''
            pt_val = r.get('PersistType', '0') if r else '0'

            all_nguon = set()
            all_equip = set()
            for gn in group_names:
                all_nguon.update(src.get(gn, set()))
                all_equip.update(equip.get(gn, set()))
            merged_src = {group_names[0]: all_nguon} if all_nguon else {}
            merged_eq = {group_names[0]: all_equip} if all_equip else {}
            nguon = self._nguon_text(group_names[0], merged_src, merged_eq)
            undispel = any(self._undispellable(gn, cm) for gn in group_names)

            khac_che_parts = []
            for gn in group_names:
                kc_text = self._khac_che_text(gn, '3')
                if kc_text:
                    khac_che_parts.append(kc_text)
            khac_che = khac_che_parts[0] if khac_che_parts else ''

            ic = r.get('AssetName', '') if r else ''
            anh = self.tex('Item/buffIcon/' + ic) if ic and ic != '0' else None

            dong = []
            if len(group_names) > 1:
                dong.append(['Tên khác', ' / '.join(group_names)])
            if desc:
                dong.append(['Mô tả', desc])
            dong.append(['Thời hạn', PT.get(pt_val, '—')])
            dong.append(['Nguồn gây', nguon if nguon else 'Nhiều tướng (nội tại)'])
            if khac_che:
                dong.append(['Khắc chế bởi', khac_che])
            if undispel:
                dong.append(['Đặc biệt', 'Không thể giải trừ'])

            nhan = ' / '.join(group_names) if len(group_names) > 1 else n
            item = dict(nhan=nhan, ten=nhan, dong=dong)
            if anh:
                item['anh'] = anh
            kc_items.append(item)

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
        """Tạo tab hiệu ứng: gom cùng bản chất, tách khắc chế riêng."""
        quan_trong = HU_QUAN_TRONG.get(nat, [])
        aliases = self._buff_aliases()
        items = []

        all_names = []
        seen = set()
        for r in SB:
            if r['BuffNature'] != nat:
                continue
            n = self._chu(r['Name'])
            if n and n not in seen:
                seen.add(n)
                all_names.append(n)

        hien = set()
        for n in all_names:
            if quan_trong and n not in quan_trong and n not in src:
                continue
            if not quan_trong and n not in src:
                nguon = self._nguon_text(n, src, equip)
                if not nguon:
                    continue
            hien.add(n)
        if not hien:
            hien = set(all_names)

        done_groups = set()
        for n in all_names:
            if n not in hien:
                continue
            group = aliases.get(n)
            if group:
                group_key = group
                if group_key in done_groups:
                    continue
                done_groups.add(group_key)
                group_names = sorted(group & set(all_names))
                hien.update(group_names)
            else:
                group_names = [n]

            r = by_name.get(n)
            desc = self._chu(r.get('Desc', '')) if r else ''
            pt_val = r.get('PersistType', '0') if r else '0'

            all_nguon = set()
            all_equip = set()
            for gn in group_names:
                all_nguon.update(src.get(gn, set()))
                eq = getattr(self, '_equip_src_cache', {})
                all_equip.update(eq.get(gn, set()))
            merged_src = {group_names[0]: all_nguon} if all_nguon else {}
            merged_eq = {group_names[0]: all_equip} if all_equip else {}
            nguon = self._nguon_text(group_names[0], merged_src, merged_eq)

            undispel = any(self._undispellable(gn, cm) for gn in group_names)

            khac_che_parts = []
            for gn in group_names:
                kc = self._khac_che_text(gn, nat)
                if kc:
                    khac_che_parts.append(kc)
            khac_che = khac_che_parts[0] if khac_che_parts else ''

            ic = r.get('AssetName', '') if r else ''
            anh = self.tex('Item/buffIcon/' + ic) if ic and ic != '0' else None

            dong = []
            if len(group_names) > 1:
                label = ' / '.join(group_names)
                dong.append(['Tên khác', label])
            if desc:
                dong.append(['Mô tả', desc])
            dong.append(['Thời hạn', PT.get(pt_val, '—')])
            if nguon:
                dong.append(['Nguồn gây', nguon])
            if khac_che:
                dong.append(['Khắc chế bởi', khac_che])
            if undispel:
                dong.append(['Đặc biệt', 'Không thể giải trừ'])

            nhan = ' / '.join(group_names) if len(group_names) > 1 else n
            item = dict(nhan=nhan, ten=nhan, dong=dong)
            if anh:
                item['anh'] = anh
            items.append(item)

        bo_qua = len(all_names) - len(hien)
        note = ' (hiện %d/%d, còn %d hiệu ứng nội bộ)' % (len(hien), len(all_names), bo_qua) if bo_qua > 0 else ''
        if items:
            k += self.ph(ten_tab, self.chon('%s%s' % (ten_tab, note), items, 0, False) | {'mo': 1})
