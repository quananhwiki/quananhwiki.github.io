# -*- coding: utf-8 -*-
"""Mục Chiến Đấu: cách tính sát thương, thuộc tính chiến đấu, hiệu ứng.

Dữ liệu lấy từ bảng client; công thức chính xác giữ trên máy chủ,
những gì chưa xác nhận được ghi rõ.
"""
import re
from collections import Counter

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

    # ================================================================
    # Trang 1: Cách tính sát thương
    # ================================================================
    def cd_sat_thuong(self):
        k = []
        # --- Các bước tính sát thương ---
        buoc = [
            ['1. Sát thương thô', 'Hệ số kỹ năng × Công (hoặc HP, Thủ tùy kỹ năng). Bạo kích nhân thêm Tăng Bạo Thương (trừ đi Giảm Bạo Thương đối phương).'],
            ['2. Tăng / Giảm Sát Thương', 'Nhân (1 + Tăng Sát Thương − Giảm Sát Thương đối phương). Có thêm nhánh Vật Lý / Pháp Thuật, Công Thường / Nộ, Cuối, PVP, Cố Định, Duy Trì, Gián Tiếp, Lan, Kích Nổ, nhóm, Ngọc Tỷ, Phe (Ngụy/Thục/Ngô/Thần/Ma) — mỗi nhánh nhân riêng.'],
            ['3. Xuyên giáp', 'Xuyên Vật Lý hoặc Xuyên Phép bỏ qua một phần Thủ của đối phương; Bỏ Qua Thủ bỏ qua tuyệt đối.'],
            ['4. Giảm Sát Thương Phải Chịu', 'Giới hạn 60% cho mỗi nghề (theo bảng game). Thần Thánh không nằm trong giới hạn này.'],
            ['5. Khiên và Ngự Giáp', 'Khiên hấp thụ sát thương trước HP. Ngự Giáp giảm thêm một lớp theo tỷ lệ HP tối đa. Sát thương cố định thường bỏ qua Khiên và Ngự Giáp khi kỹ năng ghi rõ.'],
            ['6. Chia sẻ sát thương', 'Nếu có hiệu ứng Chia Sẻ Sát Thương, một phần chuyển sang đồng đội. Tính trước Khiên.'],
        ]
        k += self.ph('Các bước', self.o('Các bước tính sát thương (tổng quát)', buoc, moi=False))
        k[-1]['ghichu'] = 'Công thức chính xác giữ trên máy chủ; thứ tự trên là suy từ mô tả kỹ năng và thuộc tính trong game.'

        # --- Loại sát thương ---
        loai_st = [
            dict(nhan='Sát thương thường', ten='Sát thương thường (kỹ năng, công thường)',
                 dong=[['Phụ thuộc', 'Hệ số kỹ năng × Công (hoặc HP, Thủ)'], ['Giảm bởi', 'Thủ, các thuộc tính Giảm Sát Thương, Khiên, Ngự Giáp'], ['Bạo kích', 'có thể xảy ra']]),
            dict(nhan='Sát thương cố định', ten='Sát thương cố định (Sát Thương Chuẩn)',
                 dong=[['Còn gọi', 'Sát Thương Chuẩn — game dùng cả hai tên cho cùng loại'], ['Phụ thuộc', 'Thường bằng % HP tối đa hoặc % Công'], ['Giảm bởi', 'Thuộc tính Giảm Sát Thương Cố Định; bỏ qua Khiên và Ngự Giáp khi kỹ năng ghi rõ "(Sát thương này bỏ qua Khiên và Ngự Giáp)"'], ['Ghi chú', 'Ngọc Tỷ còn bỏ qua Thủ']]),
            dict(nhan='Sát thương duy trì', ten='Sát thương duy trì (Thiêu Đốt, Xuất Huyết, Huyền Hỏa, Ma Huyết)',
                 dong=[['Kích hoạt', 'Cuối hiệp hoặc đầu lượt, tùy hiệu ứng'], ['Giảm bởi', 'Thuộc tính Giảm Sát Thương Duy Trì'], ['Ghi chú', 'Không bạo kích, không kích hoạt phản đòn']]),
            dict(nhan='Sát thương gián tiếp', ten='Sát thương gián tiếp',
                 dong=[['Ví dụ', 'Kích Nổ, Lan, Chuyển Dời sát thương'], ['Giảm bởi', 'Thuộc tính Giảm Sát Thương Gián Tiếp, Lan, Kích Nổ tương ứng']]),
            dict(nhan='Trị liệu', ten='Trị liệu (Hồi phục)',
                 dong=[['Phụ thuộc', 'Hệ số kỹ năng × Công (hoặc HP)'], ['Tỷ lệ', 'Trị liệu bản thân 100%, đồng đội 50% (theo bảng game)'], ['Thừa', 'Lượng hồi vượt HP tối đa thường chuyển thành Ngự Giáp (tùy kỹ năng)']]),
        ]
        k += self.ph('Loại sát thương', self.chon('Loại sát thương', loai_st, 0, False) | {'mo': 1})

        # --- Chặn và kháng ---
        chan = [
            ['Khiên (Khiên HP, Huyền Thuẫn, Khiên Đào Yểu...)', 'Hấp thụ sát thương thay HP. Có thể bị Phá Khiên giảm hiệu quả. Khiên Đào Yểu chuyển phần chưa dùng thành Ngự Giáp.'],
            ['Ngự Giáp', 'Giảm sát thương nhận bằng tỷ lệ HP tối đa. Sát thương cố định thường bỏ qua khi ghi rõ.'],
            ['Miễn dịch', 'Miễn 1 lần sát thương hoặc miễn 1 lần sát thương trực tiếp từ tướng địch, hoặc miễn 1 lần sát thương nộ.'],
            ['Chia Sẻ Sát Thương', 'Chuyển một phần sát thương sang đồng đội chỉ định. Tính trước Khiên.'],
        ]
        k += self.ph('Chặn và kháng', self.o('Cơ chế chặn sát thương', chan, moi=False))

        # --- Khắc chế ---
        kc = self.bien('600001')
        if kc:
            p = kc.split('|')
            vong = p[0].split(';') if len(p) > 0 else []
            he_so = p[2].split(';') if len(p) >= 3 else []
            st_them = int(he_so[0]) / 100 if he_so else 25
            bk_them = int(he_so[1]) / 100 if len(he_so) > 1 else 10
            kc_bang = [
                ['Vòng khắc chế', 'Ngụy → Thục → Ngô → Ngụy'],
                ['Hỗ tương', 'Thần ↔ Ma (khắc chế lẫn nhau)'],
                ['Hiệu quả', 'Sát thương +%g%%, Tỷ lệ bạo kích +%g%%' % (st_them, bk_them)],
            ]
        else:
            kc_bang = [['Vòng khắc chế', 'Ngụy → Thục → Ngô → Ngụy'], ['Hỗ tương', 'Thần ↔ Ma']]
        k += self.ph('Khắc chế', self.o('Khắc chế thuộc tính (phe)', kc_bang, moi=False))

        # --- Nộ khí ---
        no = self.bien('1')
        no_bang = []
        if no:
            p = no.split(':')
            if len(p) >= 2:
                v = p[1].split('#')
                if len(v) >= 6:
                    no_bang = [
                        ['Đánh thường trúng', '+%s nộ' % v[0]],
                        ['Bị đánh', '+%s nộ' % v[1]],
                        ['Bị Thần Thú đánh', '+%s nộ' % v[2]],
                        ['Giới hạn nộ', '%s nộ' % v[3]],
                        ['Nộ cần để phóng kỹ năng', '100 nộ (Fight_Hero_Max_Angry)'],
                    ]
        no_chuyen = self.bien('21')
        if no_chuyen:
            p = no_chuyen.split(':')
            if len(p) == 3:
                no_bang.append(['Chuyển hóa nộ dư', 'Mỗi %s nộ dư = %g%% buff, tối đa %g%%' % (p[0], int(p[1]) / 100, int(p[2]) / 100)])
        if no_bang:
            k += self.ph('Nộ khí', self.o('Cơ chế nộ khí', no_bang, moi=False))

        # --- Giới hạn ---
        gh = self.bien('1')
        gh_bang = []
        ml = self.bien('1')  # maximum_limit is key '1' in GlobalVariables
        # Actually key '1' is maximum_limit
        ml_raw = self.bien('1')
        if ml_raw:
            p = ml_raw.split(':')
            if len(p) >= 2:
                vals = p[1].split('#')
                if len(vals) >= 6:
                    gh_bang = [['Giảm Sát Thương tối đa', '%g%% cho mỗi nghề (Tiên Phong, Hổ Vệ, Mưu Sĩ, Phương Sĩ, Khác)' % (int(vals[1]) / 100)]]
        # fight_Max_Attribute id 24
        fma = self.bien('24')
        if fma:
            vals = fma.split('#')
            if len(vals) >= 8:
                gh_bang += [
                    ['Bảo hiểm vùng A', 'tối đa %g%%' % (int(vals[0]) / 100)],
                    ['Bảo hiểm vùng B', 'tối đa %g%%' % (int(vals[1]) / 100)],
                    ['Giảm ST cố định / duy trì / gián tiếp', 'mỗi loại tối đa %g%%' % (int(vals[2]) / 100)],
                    ['Part1', '%g%%' % (int(vals[5]) / 100)],
                    ['Giới hạn vùng A/B', '%g%%' % (int(vals[6]) / 100)],
                ]
        if gh_bang:
            gh_bang.append(['Thần Thánh', 'Các thuộc tính Thần Thánh (Công/Hộ Giáp/Tăng/Giảm Sát Thương/Bạo/Kháng Bạo/Né Tránh) không nằm trong giới hạn trên; Tố Nhân cũng không giảm chúng.'])
            k += self.ph('Giới hạn', self.o('Giới hạn thuộc tính chiến đấu', gh_bang, moi=False))
            k[-1]['ghichu'] = 'Vùng A, B và Part1 là tên nội bộ của game; chưa rõ gồm thuộc tính nào.'

        # --- Quyết Chiến ---
        CD = {r['id']: r for r in hang(self.T, 'CombatData_data')}
        qc_che = []
        for r in CD.values():
            ff = int(r.get('final_fight') or 0)
            if ff > 0:
                fds = r.get('final_fight_damage_show', '')
                p = fds.split('_') if fds else []
                hieu = int(p[0]) if p else 0
                bat_dau = int(p[1]) / 100 if len(p) > 1 else 0
                moi_hiep = int(p[2]) / 100 if len(p) > 2 else 0
                qc_che.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['name']),
                    dong=[['Chế độ Quyết Chiến bắt đầu', 'Từ hiệp %d' % ff],
                          ['Tăng Sát Thương', '+%g%% ở hiệp %d, +%g%% mỗi hiệp sau' % (bat_dau, ff, moi_hiep)],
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
        k = []

        # --- Thuộc tính cơ bản ---
        co_ban = []
        for r in AT:
            i = int(r['id'])
            if i > 100 or r.get('show') != '1':
                continue
            ic = r.get('icon', '')
            pct = '(%)' if r.get('PercentageType') == '2' else ''
            co_ban.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['nameLong']) + pct,
                anh=self.hinh_tt_icon(ic),
                dong=[['ID', r['id']], ['Tên đầy đủ', self._chu(r['nameLong'])],
                      ['Dạng', 'phần trăm' if r.get('PercentageType') == '2' else 'con số tuyệt đối'],
                      ['Lực chiến', r.get('fight', '0') + ' mỗi đơn vị' if r.get('fight') not in ('', '0') else 'không tính']]))
        # Nhóm thành cặp tấn công/phòng thủ
        cap = [
            ('Chính Xác – Né', [13, 14]), ('Bạo – Kháng Bạo', [15, 16]), ('Bạo Thương', [17, 18]),
            ('Sát Thương', [19, 20]), ('PVP', [21, 22]), ('Công Thường', [26, 27]), ('Nộ', [28, 29]),
            ('Vật Lý', [30, 31]), ('Pháp Thuật', [32, 33]), ('Cuối', [36, 37]), ('Duy Trì', [38, 39]),
            ('Gây Bất Lợi', [40, 41]), ('Khống Chế', [42, 43]), ('Trị Liệu', [45, 46]),
            ('Cố Định', [56, 55]), ('Gián Tiếp', [63, 64]), ('Phe', [70, 71, 72, 73, 74, 75, 76, 77, 78, 79]),
        ]
        cap_dong = []
        at_map = {int(r['id']): r for r in AT}
        for ten, ids in cap:
            L = [at_map[i] for i in ids if i in at_map]
            if len(L) == 2:
                cap_dong.append([ten, 'Tăng: %s / Giảm: %s' % (self._chu(L[0]['name']), self._chu(L[1]['name']))])
            elif L:
                cap_dong.append([ten, ', '.join(self._chu(r['name']) for r in L)])
        k += self.ph('Thuộc tính hiển thị', self.chon('Thuộc tính chiến đấu', co_ban, 0, False) | {'mo': 1})
        k += self.ph('Thuộc tính hiển thị', self.o('Các cặp Tăng / Giảm', cap_dong, moi=False))

        # --- Xuyên giáp ---
        k += self.ph('Xuyên giáp', self.o('Xuyên giáp và Bỏ Qua Thủ', [
            ['Xuyên Vật Lý (id 24)', 'Giảm Thủ đối phương khi tính sát thương vật lý'],
            ['Xuyên Phép (id 25)', 'Giảm Thủ đối phương khi tính sát thương phép'],
            ['Bỏ Qua Thủ (id 23)', 'Giảm Thủ tuyệt đối, hiệu quả hơn khi Thủ đối phương thấp'],
        ], moi=False))

        # --- Thuộc tính ẩn ---
        an = []
        for r in AT:
            i = int(r['id'])
            if i >= 10000:
                an.append(dict(nhan=self._chu(r['name']), ten=self._chu(r['nameLong']),
                    dong=[['ID', r['id']], ['Tên đầy đủ', self._chu(r['nameLong'])]]))
        if an:
            k += self.ph('Thuộc tính ẩn', self.chon('Thuộc tính ẩn (không hiện trong giao diện)', an, -1, False))
            k[-1]['ghichu'] = 'Các thuộc tính này tồn tại trong dữ liệu game nhưng không hiện trong giao diện thông tin tướng.'

        # --- Thần Thánh ---
        k += self.ph('Thần Thánh', self.o('Hệ thống Thần Thánh', [
            ['Công Thần Thánh / Hộ Giáp Thần Thánh', 'Tăng / giảm sát thương không bị giới hạn bởi trần thông thường'],
            ['Tăng / Giảm Sát Thương Thần Thánh', 'Nhân riêng, không nằm trong tổng Tăng/Giảm Sát Thương'],
            ['Bạo / Kháng Bạo Thần Thánh', 'Tỷ lệ bạo kích và kháng bạo kích ngoài giới hạn'],
            ['Né Tránh Sát Thương Thần Thánh', 'Giảm sát thương không bị Tố Nhân khử'],
            ['Thủ Thần Thánh', 'Hệ số chuyển đổi %g%%' % (int(self.bien('35') or 1000) / 100)],
        ], moi=False))

        # --- Lực chiến ---
        lc = []
        for r in AT:
            f = r.get('fight', '')
            if f and f != '0' and f != '':
                try:
                    float(f)
                    lc.append([self._chu(r['name']), '%s mỗi đơn vị' % f])
                except ValueError:
                    pass
        if lc:
            k += self.ph('Lực chiến', self.bang('Trọng số lực chiến theo thuộc tính', ['Thuộc tính', 'Lực chiến'], lc,
                         'Lực chiến = tổng (thuộc tính × trọng số). Bạo Thương trừ 150% cơ bản trước khi nhân (theo mã game).'))

        H = []
        for r in AT:
            ic = r.get('icon', '')
            if ic and ic != '0' and r.get('show') == '1':
                h = self.hinh_tt_icon(ic)
                if h:
                    H.append((h, self._chu(r['name'])))
        H = list({h[0][1]: h for h in H if h[0]}.values())[:12]
        self._tn('thuoctinh', 'Thuộc Tính Chiến Đấu', 'Toàn đội', 11, k, H,
                 '%d thuộc tính hiển thị, %d thuộc tính ẩn' % (len(co_ban), len(an)),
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
        k = []

        # Nhóm theo BuffNature
        for nat, ten_nat in sorted(BN.items()):
            L = [r for r in SB if r['BuffNature'] == nat]
            if not L:
                continue
            # Gộp theo tên
            nhom = {}
            for r in L:
                n = self._chu(r['Name'])
                if not n:
                    continue
                nhom.setdefault(n, []).append(r)
            muc = []
            for ten, R in sorted(nhom.items()):
                r0 = R[0]
                pt_val = r0.get('PersistType', '0')
                pt_text = PT.get(pt_val, 'không rõ')
                ic = r0.get('AssetName', '')
                anh = self.tex('Item/FightBuff/' + ic) if ic and ic not in ('', '0', 'buff01@2x') else None
                desc = self._chu(r0.get('Desc', ''))
                gain = 'có' if r0.get('IsGain') == '1' else 'không'
                show = {'1': 'hiện', '0': 'ẩn', '2': 'chỉ hiện khi kích hoạt', '3': 'chỉ hiện số'}.get(r0.get('ShowType', ''), '')
                dong = [['Phân loại', ten_nat], ['Thời hạn', pt_text]]
                if desc:
                    dong.insert(0, ['Mô tả', desc])
                dong.append(['Có lợi (IsGain)', gain])
                dong.append(['Hiển thị', show])
                dong.append(['Số biến thể', str(len(R))])
                muc.append(dict(nhan=ten, ten=ten, anh=anh, dong=dong))
            if not muc:
                continue
            muc.sort(key=lambda m: m['nhan'])
            k += self.ph(ten_nat, self.chon('%s (%d hiệu ứng)' % (ten_nat, len(muc)), muc, -1, False))

        # --- Khống chế ---
        kc_names = sorted(set(self._chu(r['Name']) for r in SB if r['BuffNature'] == '3' and r['Name']))
        if kc_names:
            k += self.ph('Khống chế', self.o('Các hiệu ứng khống chế (%d loại)' % len(kc_names),
                [[n, self._chu(next((r['Desc'] for r in SB if r['BuffNature'] == '3' and self._chu(r['Name']) == n and r['Desc']), ''))]
                 for n in kc_names], moi=False))

        # --- Chữ bay (floating words) ---
        SS = list(hang(self.T, 'Skill_SkillSpecial'))
        chu_bay = []
        for r in SS:
            w = self._chu(r.get('BuffResultWord', ''))
            if w and '{' not in w and w != '0':
                chu_bay.append(w)
        chu_bay = sorted(set(chu_bay))
        if chu_bay:
            k += self.ph('Chữ bay', self.o('Chữ bay trên đầu tướng khi chiến đấu', [[w, ''] for w in chu_bay], moi=False))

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
        self._tn('hieuung', 'Hiệu Ứng', 'Toàn đội', 12, k, H,
                 '%d hiệu ứng, %d loại khống chế' % (len(set(self._chu(r['Name']) for r in SB if r['Name'])), len(kc_names)),
                 'Tăng ích, bất lợi, khống chế, khiên, và chữ bay trong trận.')
