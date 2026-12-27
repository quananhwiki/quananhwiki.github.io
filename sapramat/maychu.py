# -*- coding: utf-8 -*-
"""Dựng màn hình cho sự kiện máy chủ đã gửi thật (du_lieu/may.json do gom_may.py gom trên máy).

Kết quả ghi ra hai nơi: du_lieu/may_dung.json (nội dung, dung.py khoá lại thành may.kin rồi mới đăng) và may_anh.json (chỉ gồm đường dẫn hình của game,
để máy chủ GitHub biết phải tải hình nào). Máy không có may.json thì dùng nguyên hai tệp đã đăng.
"""
import json
import os
import re
from collections import defaultdict

GOC = os.path.dirname(os.path.abspath(__file__))
MAY, DUNG, ANH = GOC + '/du_lieu/may.json', GOC + '/du_lieu/may_dung.json', GOC + '/may_anh.json'
A = 'Activity:'
CJK = re.compile(r'[\u4e00-\u9fff]')
# họ sự kiện -> (nhóm trên thanh sự kiện, tên của đợt, nút, nền)
HO = {
    'ActPlanJadeSeal': ('Bí Bảo Ngọc Tỷ', '', '24', A + 'ActivityJadeSeal/_ResStatic/Texture/yuxiliyu_bg'),
    'ActPlanStratagem': ('Sách Khởi Kỳ Mưu', '', '1019_1', A + 'QiMou/_ResStatic/Texture/ceqiqimou_liyu_mohubg'),
    'ApTipTreasure': ('Bí Bảo Cẩm Nang', 'Bí Bảo Cẩm Nang Trân Phẩm', '1002_3', A + 'LTH_JNMB/_ResStatic/Texture/jnmb_bg'),
    'ApTreasure': ('Bát Trận Huyền Đồ', '', '1151', A + 'BaZhenTu/_ResStatic/Texture/bazhenxt_bg'),
    'ApWarpath': ('Binh Gia Chí Bảo', '', '1151', A + 'BJZB/_ResStatic/Texture/bjzb_bg'),
    'ActPlanNewHero': ('Võ Tướng Mới', '', '1013_1', A + 'EidolonHero/_ResStatic/Texture/cc_beijing'),
    'ActPlanHumanRoyal': ('Nhân Hoàng Giáng Thế', '', '200034_1', A + 'ActivityEmperor/_ResStatic/Texture/yxxl_bg'),
    'ActPlanHoliday': ('Vấn Đỉnh Hành Trình Mới', '', '1040_1', A + 'Anniversary/_ResStatic/Texture/znqd_BJ1'),
    'ActPlanAngleCommon': ('Triệu Hồi Yêu Linh', '', '1005_1', A + 'ActivityYaoLing/_ResStatic/Texture/shenshoujianglin_bj'),
    'ApSpringFestival': ('Mừng Giáng Sinh', '', '1006_5', A + 'ActivityNewYear_Christmas/ActivityNewYearOne/Texture/xinchun_BJ2_Christmas'),
    'ActPlanSkinGifts': ('Sự Kiện Trang Phục', '', '18', 'ActivityLocal:QunYingXianLi/_ResStatic/Texture/qunyingjiyu_bg'),
    'ActPlanNewBeast': ('Triệu Hồi Thần Thú', '', '1000_1', A + 'TotemNew/_ResStatic/Texture/bifangzhaohuan_bg'),
    'ActPlanKongMing': ('Khổng Minh Cầu Nguyện', '', '1004', A + 'KongMingPray/_ResStatic/Texture/kmqy_qiyuan_bg'),
    'ApCollection': ('Tàng Phẩm Bí Cảnh', '', '1011_1', A + 'AntiqueMJ/_ResStatic/TexTure/cangpinmj_bg'),
    'ActPlanMarketCommon': ('Giang Hồ Bách Thị', '', '1030_1', A + 'JiangHu/_ResStatic/Texture/jhbs_bj'),
}
MANH = {'Common': 'global_config', 'Task': 'task_config', 'Gift': 'shop_gifts_config', 'Sign': 'sign_config', 'BattleToken': 'token_config', 'Rank': 'rank_config', 'RedPackage': 'red_package_config',
        'ThousandDraw': 'main_config', 'ThousandDrawGroup': 'group_config'}
THE = [('quay', 'Rút Thưởng'), ('goi', 'Gói Quà'), ('troluc', 'Trợ Lực'), ('nap', 'Tích Tiêu'), ('nv', 'Nhiệm Vụ'), ('dd', 'Điểm Danh'), ('tuan', 'Thẻ Tuần'), ('lenh', 'Chiến Lệnh'), ('ruong', 'Mở Rương'), ('le', 'Hiến Lễ'),
       ('doi', 'Đổi Thưởng'), ('sao', 'Kế Hoạch Tăng Sao'), ('thi', 'Thí Luyện'), ('thu', 'Dùng Thử'), ('ngan', 'Ngàn Lượt Quay'), ('hufu', 'Hổ Phù'), ('ma', 'Thiên Mã Kỳ Duyên'), ('tuyet', 'Đánh Người Tuyết'),
       ('skin', 'Hoa Thường Uyển'), ('lixi', 'Lì Xì'), ('loi', 'Lời Nhắn'), ('xh', 'Xếp Hạng')]
# khoá luật của máy chủ thuộc thẻ nào
LUAT = [('qianchou_txt', 'ngan'), ('qugannianshou_txt', 'doi'), ('danianshou_txt', 'tuyet'), ('jinli_txt', 'ma'), ('hufu_txt', 'hufu'), ('huashang', 'skin'), ('jiyu_txt', 'loi'), ('choujiang_txt|zhaohuan_txt|language1$|qifu_txt', 'quay'),
        ('mibao_txt|shangcheng_txt|baiyibutie_txt', 'goi'), ('zhuli_txt|language2$', 'troluc'), ('qiandao_txt|language6$', 'dd'), ('renwu_txt|language3$', 'nv'), ('zhouka_txt|language4$', 'tuan'), ('language5$', 'ruong'),
        ('lianchong_txt|leichong_txt', 'nap'), ('zengli_txt', 'dd nv nap'), ('shangdian_txt', 'doi'), ('shengxing_txt', 'sao'), ('zhanling_txt', 'lenh'), ('shilian_txt', 'thi'), ('shiyong_txt', 'thu'), ('xianli_txt', 'le')]
TENMOI = {'101274': 'Đỉnh Qua Qua', '101275': 'Ngân Qua Qua', '101277': 'Kim Qua Qua'}      # luật máy chủ gọi tên này, bảng vật phẩm còn tên cũ


def i_(v, m=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return m


def ng(n):
    return format(n, ',').replace(',', '.')


class MayChuMixin:
    """Dùng chung _sk_vp, _sk_hinh, _sk_nut, _sk_nap của SuKienMixin."""

    def _mt_aw(self, L):
        o = {}
        for x in L or ():
            if x.get('no') is not None and i_(x.get('num'), 1) > 0:
                k = self._sk_vp(str(x['type']), str(x['no']))
                o[k] = o.get(k, 0) + i_(str(x.get('num') or 1).split('_')[0], 1)
        return [[a, b] for a, b in o.items()]

    def _mt_ten(self, L):
        return ', '.join('%s ×%s' % (self._vpl[a][0], ng(b)) for a, b in self._mt_aw(L))

    def _mt_gia(self, p):
        if i_(p.get('money')):
            return ng(i_(p['money'])) + ' NP'
        for k in ('off_price', 'price', 'cost'):
            if isinstance(p.get(k), list) and p[k]:
                q = self._mt_aw([x for x in p[k] if x.get('num')])
                return '%s %s' % (ng(q[0][1]), self._vpl[q[0][0]][0]) if q else 'Miễn phí'
        if i_(p.get('gem_pay')):
            return '%s %s' % (ng(i_(p['gem_pay'])), self._vpl[self._sk_vp('1', '100002')][0])
        r = self._sk_nap.get(str(p.get('pay_id')))
        return '' if not r else 'Miễn phí' if not i_(r['rmb']) else ng(i_(r['rmb'])) + ' NP'

    @staticmethod
    def _mt_dong(s):
        s = re.sub(r'<br\s*/?>', '\n', str(s or '')).replace('\xa0', ' ')
        s = re.sub(r'(?<=\w)(?:<[^>]+>)+(?=\w)', ' ', s)
        s = [re.sub(r'\s+([,;:.])', r'\1', re.sub(r'[ \t]+', ' ', re.sub(r'<[^>]+>', '', x))).strip() for x in s.split('\n')]
        return [x for x in s if x and not CJK.search(x)]

    def _mt_nhiemvu(self, t):
        """Tên nhiệm vụ; chỗ máy chủ gửi chữ Trung thì lấy câu tiếng Việt của nhiệm vụ cùng loại."""
        n = ' '.join(self._mt_dong(t.get('name')))
        if not n:
            n = self._mt_mau.get(str(t.get('type')), 'Nhiệm vụ loại %s' % t.get('type')).replace('{n}', ng(i_(t.get('cost'))))
        return n

    def _mt_quay(self, c, g, ho):
        """Bảng quay: mỗi giải [vật phẩm, số lượng, trọng số, 1 giải chính / 2 giải lớn phụ, tên thay, mốc bảo hiểm riêng, số lượt đầu không ra, nhóm bảo hiểm]."""
        lib = c.get('recruit_lib_config') or c.get('recruit_config')
        if not lib:
            return None
        lay = lambda rx, m='': next((v for k, v in g.items() if re.search(rx, k) and v), m)
        nhan = {i_(a): (i_(b), i_(d)) for a, b, d in re.findall(r'(\d+):(\d+)_(\d+)', g.get('baodi', ''))}      # Binh Gia: bảo hiểm theo nhãn
        q, bo, nh = dict(k='quay', ten='', kieu='bt', giai=[]), {}, 0
        goc = [i for i, x in enumerate(lib) if x.get('times') or x.get('guarantee')]
        for i, x in enumerate(lib):
            aw = self._mt_aw(x.get('good_sid') or x.get('awards'))
            n = (aw[0][1] if aw else 1) * max(1, i_(x.get('multiple'), 1))
            r = [aw[0][0] if aw else -1, n, i_(x.get('recommend') or x.get('weight')), 0, '', 0, 0, '']
            if i in goc[:1]:
                pt = i_(x.get('times'))
                q['bh'] = pt if pt > 1 else i_(lay('Guaranteed$'), 100)
                r[3], r[6] = 1, i_(x.get('times2')) or i_(g.get('lingjiang_reward'))
            elif x.get('show') in nhan:
                b = nhan[x['show']]
                r[3:] = [1 if x['show'] == 1 else 2, '', b[0], b[1], 'n%d' % x['show']]
            elif i_(x.get('times2')):
                r[3], r[6] = 2, i_(x['times2'])
            if not aw and i not in goc:
                L = [y for y in c.get('wish_config') or () if y.get('wish') == x.get('id')]
                if L:
                    nh += 1
                    r[4] = 'Quà tự chọn nhóm %d' % nh
                    bo[str(i)] = [z for y in L for z in self._mt_aw(y.get('wish_item'))]
                else:
                    r[4] = 'Điểm thưởng'
            while r and r[-1] in (0, ''):
                r.pop()
            q['giai'].append(r + [0] * (4 - len(r)) + ([''] if len(r) < 5 else []))
        if bo:
            q['bo'] = bo
        ve = self._sk_qua(lay('^(item_per|choujiang_item|item_price|lingjiang_item_price|taqing_item_price|Armaury_item_per)$'))
        ngoc = self._sk_qua(lay('^(gem_per|yubi_per|lingjiang_yubi_consume|Armaury_gem_per)$'))
        q.update(ve=ve[0] if ve else None, free=i_(lay('free_limit$|lingjiang_free$')), ngoc=ngoc[0] if ngoc else None, ngocn=i_(lay('^(gem_limit|yubi_limit|lingjiang_yubi_cnt|Armaury_gem_limit)$')))
        pt = re.fullmatch(r'\d+(_\d+)+', g.get('wish_guaranteed', ''))
        pt, chon = [i_(x) for x in pt[0].split('_')] if pt else [], []
        for i, m in enumerate(x for x in g.get('wish_menu', '').split('#') if x.count(':') == 2):
            a, b, n = m.split(':')
            chon.append([self._sk_vp(a, b), i_(n.split('_')[0], 1), pt[i] if i < len(pt) else i_(n.split('_')[1]) if '_' in n else 0])
        if chon:
            q['chon'] = chon
        m = re.fullmatch(r'(\d+:\d+:\d+)_(\d+)', g.get('Armaury_Guaranteed_Sub', ''))
        if m:
            q['them'] = self._sk_qua(m[1])[0] + [i_(m[2])]
        return q

    def _mt_ngan(self, c, g):
        """Ngàn Lượt Quay: mỗi lượt là một lần chiêu mộ ×10, lượt thứ mười chắc chắn ra nhóm cuối."""
        nh = defaultdict(list)
        for x in c['group_config']:
            nh[x['group_id']].append(x)
        m = re.fullmatch(r'(\d+)_(\d+)', g.get('qianchou_baodi', ''))
        giai = []
        for x in sorted(c['main_config'], key=lambda x: x['weight']):
            t = sum(y['weight'] for y in nh[x['group']])
            for y in nh[x['group']]:
                a = self._mt_aw([y['hero']])[0]
                r = [a[0], 1, x['weight'] * y['weight'] / t, 0]
                if m and x['group'] == i_(m[2]):
                    r = r[:3] + [2, '', i_(m[1]) + 1, 0, 'nhom']
                giai.append(r)
        ve = self._sk_vp('99', g['qianchou_item'])
        return dict(k='quay', ten='', kieu='bt', giai=giai, muoi=[ve, 1])

    def _mt_dot(self, e):
        ho, c = e['ho'], e['cfg']
        if ho == 'ApSpringFestival':
            c = {MANH.get(a, a): b for a, b in c.items()}
        nhom, ten, nut, nen = HO.get(ho, ('Sự kiện khác', ho, '2', ''))
        ten = ten or nhom
        g = {x['key']: str(x.get('param') or '') for x in c.get('global_config') or ()}
        T, luat = defaultdict(list), defaultdict(list)

        def ds(the, tieu, nut_, nh):
            nh = [[a, L] for a, L in nh if L]
            if nh:
                T[the].append(dict(k='ds', ten=tieu, nut=nut_, nhom=nh))

        chu = lambda the, s: T[the].append(dict(k='chu', chu=s))
        tenthe = dict(THE)
        for x in c.get('global_config') or ():
            for rx, the in LUAT:
                if re.search(rx, x['key']):
                    if ho == 'ActPlanHoliday' and x['key'] == 'leichong_txt':
                        the = 'xh'
                    if ho == 'ApTipTreasure' and x['key'] == 'Armaury_language2':
                        the = 'goi troluc'
                    d, t = self._mt_dong(x.get('param')), x.get('key_explain') or ''
                    for y in the.split():
                        if d:
                            luat[y].append([tenthe[y] if CJK.search(t) or not t or t == 'Chi Tiết Quy Tắc' else t, d])
                    break
        # ── rút thưởng ──
        q = self._mt_quay(c, g, ho)
        if q:
            T['quay'].append(q)
            ds('quay', 'Mốc thưởng', 'Nhận', [['', [['Rút đủ %s lần' % ng(x['compliance']), self._mt_aw(x['award_id']), '', x['compliance']] for x in c.get('recruit_cnt_config') or ()]]])
            for k, L in (q.get('bo') or {}).items():
                ds('quay', q['giai'][i_(k)][4], '', [['', [['Người chơi tự chọn trong các món này', L, '']]]])
        P = defaultdict(list)
        for x in c.get('progress_config') or ():
            P[x['type']].append(x)
        P = [L for _, L in sorted(P.items())]
        pr = lambda L, s: [[s % ng(x['progress']), self._mt_aw(x['awards']), ''] + ([x['progress']] if 'Rút' in s else []) for x in L]
        if ho in ('ApWarpath', 'ApTreasure') and P:
            ds('quay', 'Mốc thưởng', 'Nhận', [['', pr(P[0], 'Rút đủ %s lần')]])
        elif ho == 'ActPlanAngleCommon':
            for L in P:
                if L[0]['type'] == 1:
                    ds('troluc', 'Quà mua đủ số gói', 'Nhận', [['', pr(L, 'Mua đủ %s gói')]])
                else:
                    val = [(a, b) for a, b in re.findall(r'(\d+)_(\d+)', g.get('yaoling_consume', ''))]
                    if val:
                        chu('le', 'Dâng vật phẩm để tăng Độ Thiện Cảm: ' + '; '.join('1 %s = %s điểm' % (self._vpl[self._sk_vp('99', a)][0], b) for a, b in val) + '.')
                    ds('le', 'Mốc Độ Thiện Cảm', 'Nhận', [['', pr(L, 'Đạt %s điểm')]])
        elif ho == 'ActPlanHoliday' and P:
            ds('lenh', 'Trợ lực của cả khu', 'Nhận', [['', pr(P[0], '%s người đã kích hoạt Binh Phù Bá Nghiệp')]])
        elif P:
            ds('goi', 'Quà mua đủ số gói lần lượt', 'Nhận', [['', [r for L in P for r in pr(L, 'Mua đủ %s gói')]]])
        # ── gói ──
        goi, tenid, the_ = c.get('shop_gifts_config') or [], {}, None
        for p in goi:
            tenid[p.get('id') or p.get('no')] = ' '.join(self._mt_dong(p.get('name')))
        G = defaultdict(lambda: defaultdict(list))
        gop = {}
        for p in goi:
            aw, n, loai = self._mt_aw(p.get('award')), tenid[p.get('id') or p.get('no')], p.get('type')
            han = i_(p.get('times2') or p.get('limit_time') or p.get('times') or p.get('limit'))
            ngay = i_(p.get('day'))
            if ho == 'ActPlanHoliday':
                if loai == 3:
                    the_ = p
                    continue
                the, nh = {1: ('goi', 'Gói Ngọc Bích'), 2: ('goi', 'Gói Thông Bảo'), 4: ('skin', ''), 5: ('doi', ''), 6: ('quay', 'Gói Cầu Nguyện')}[loai]
                moi = p.get('limit') == 1
            elif ho == 'ApSpringFestival':
                the, nh = {1: ('goi', 'Gói Ngọc Bích · ngày %d' % ngay), 2: ('goi', 'Gói Ưu Đãi · ngày %d' % ngay), 3: ('skin', ''), 4: ('doi', 'Gói Giáng Sinh'), 5: ('doi', 'Cửa Hàng Đổi')}[loai]
                moi = False
            else:
                site = i_(p.get('site'), 1)
                moi = i_(loai) == 1
                if 'thẻ tuần' in n.lower() or site == 3:
                    the_ = p
                    continue
                if site == 2 and ho in ('ApTipTreasure', 'ActPlanAngleCommon'):
                    the, nh = 'troluc', 'Ngày %d' % (ngay or i_(p.get('pre_no'), 1))
                else:
                    the, nh = 'goi', '' if site == 1 else 'Gói mua lần lượt'
            gia, ghi = self._mt_gia(p), []
            if the == 'skin':
                k = next((x for x in p.get('award') or () if x['type'] == 28), None)
                n = self._vpl[self._sk_vp('28', str(k['no']))][0] if k and (not n or CJK.search(n)) else n
                s = next((x for x in c.get('skin_gift_config') or c.get('Skin') or () if x['no'] == (p.get('id') or p.get('no'))), {})
                ghi += [x for x in self._mt_dong(s.get('slogan')) if x]
            if moi:
                ghi.append('Mỗi ngày mua lại được')
            if the == 'goi' and nh == 'Gói mua lần lượt' and p.get('pre_no'):
                ghi.append('Phải mua “%s” trước' % tenid.get(p['pre_no'], ''))
            if p.get('discount') and ho == 'ActPlanHoliday' and loai in (1, 2):      # cùng một gói, máy chủ gửi ba bản với ba mức giảm giá
                k = (nh, n, repr(aw), han)
                if k in gop:
                    gop[k][-1].append((i_(p['discount']), gia))
                    continue
                gop[k] = [None, [(i_(p['discount']), gia)]]
            r = [n or self._mt_ten(p.get('award')), aw, gia, 0, han if 0 < han < 900 else 0, '. '.join(ghi)]
            if p.get('discount') and ho == 'ActPlanHoliday' and loai in (1, 2):
                gop[k][0] = r
            G[the][nh].append(r)
        for r, L in gop.values():
            L.sort()
            if len(L) > 1:
                r[5] = 'Tuỳ lần làm mới: ' + ', '.join(('giảm còn %d0%%: ' % a if a < 10 else 'nguyên giá: ') + b for a, b in L)
        for the, x in G.items():
            ds(the, {'quay': 'Gói Cầu Nguyện'}.get(the, ''), 'Đổi' if the == 'doi' else 'Mua', x.items())
        ds('troluc', 'Quà mua đủ số gói', 'Nhận', [['', [['Mua đủ %s gói' % x['compliance'], self._mt_aw(x['award_id']), ''] for x in c.get('gift_cnt_config') or ()]]])
        # ── thẻ tuần ──
        wk = c.get('week_card_config') or []
        if wk:
            ngay_ = self._mt_aw(the_['award']) if the_ else self._sk_qua(next((v for k, v in g.items() if re.search(r'zhouka(_item|_goumai)$', k)), ''))
            gia = self._mt_gia(the_ or dict(pay_id=next((v for k, v in g.items() if re.search(r'zhouka(_id)?$', k)), '')))
            ds('tuan', 'Thẻ Tuần' + (' · ' + gia if gia else ''), 'Nhận', [['', [['Nhận ngay khi mua', ngay_, '']] + [['Ngày %s' % x['day'], self._mt_aw(x['awards']), ''] for x in wk]]])
        # ── chiến lệnh ──
        tk = c.get('token_config') or []
        if tk:
            gia = self._mt_gia(the_ or dict(pay_id=g.get('zhanling_id') or g.get('zhanling_id1')))
            ngay_ = self._mt_aw(the_['award']) if the_ else self._sk_qua(g.get('zhanling_goumai') or g.get('zhanling_goumai1'))
            nhan = lambda x: 'Đăng nhập ngày %s' % x.get('level')
            ds('lenh', 'Chiến Lệnh', 'Nhận', [['Miễn phí', [[nhan(x), self._mt_aw(x.get('free') or x.get('free_awards')), ''] for x in tk]],
                                              ['Mua chiến lệnh' + (' · ' + gia if gia else ''), [['Nhận ngay khi mua', ngay_, '']] + [[nhan(x), self._mt_aw(x.get('paid') or x.get('pay_awards')), ''] for x in tk]]])
        # ── nhiệm vụ ──
        N = defaultdict(lambda: defaultdict(list))
        ngan = g.get('qianchou_item')
        for t in c.get('task_config') or ():
            t = t.get('task_config') or t
            ma = {str(x['no']) for x in t.get('award') or ()}
            the = 'ngan' if ngan in ma else 'hufu' if g.get('zhanling_hufu_jindu') in ma else 'doi' if g.get('qugannianshou_item1') in ma else 'thi' if ho == 'ActPlanNewHero' else 'nap' if t['type'] == 8301 and ho == 'ApSpringFestival' else 'nv'
            nh = 'Mỗi ngày' if t.get('refresh') == 1 else 'Ngày %s' % t['value'] if t.get('value') else 'Cả sự kiện'
            N[the][nh].append([self._mt_nhiemvu(t), self._mt_aw(t.get('award')), ''])
        for the, x in N.items():
            ds(the, {'nap': 'Tích tiêu Ngân Phiếu', 'doi': 'Nhiệm vụ nhận vật phẩm sự kiện'}.get(the, 'Nhiệm vụ'), 'Nhận', x.items())
        rc = c.get('continue_recharge_config') or []
        if rc:
            cuoi = self._sk_qua(next((v for k, v in g.items() if k.endswith('charge_awards_best')), ''))
            ds('nap', 'Tích tiêu mỗi ngày', 'Nhận', [['', [['Ngày %d: tiêu đủ %s NP' % (i + 1, x['compliance']), self._mt_aw(x['award_id']), ''] for i, x in enumerate(rc)] + ([['Đủ cả %d ngày' % len(rc), cuoi, '']] if cuoi else [])]])
        if c.get('sign_config'):
            if ho == 'ActPlanAngleCommon':
                chu('dd', 'Mỗi ngày chọn 1 trong các món dưới đây.')
            ds('dd', 'Điểm danh', 'Nhận', [['', [['Ngày %s' % x['day'], self._mt_aw(x.get('awards') or x.get('award')), ''] for x in c['sign_config']]]])
        # ── rương ──
        ruong = dict(re.findall(r'(\d+)_(\d+:\d+:\d+)', g.get('Armaury_baoxiang_item', '')))
        for t in sorted({x['type'] for x in c.get('box_config') or ()}):
            ve = self._sk_qua(ruong.get(str(t), ''))
            T['ruong'].append(dict(k='quay', ten=self._vpl[ve[0][0]][0] if ve else 'Rương %s' % t, kieu='bt', ve=ve[0] if ve else None, giai=[self._mt_aw(x['awards'])[0] + [x['recommend'], 0] for x in c['box_config'] if x['type'] == t]))
        # ── đổi, tăng sao, thí luyện ──
        ds('doi', 'Đổi thưởng', 'Đổi', [['', [[self._mt_ten(x['award']).rsplit(' ×', 1)[0], self._mt_aw(x['award']), self._mt_gia(dict(cost=x['cost'])), 0, x['times'] if x['times'] < 900 else 0] for x in c.get('exchange_config') or ()]]])
        ds('sao', 'Mốc nâng Linh Kỹ', 'Nhận', [['Miễn phí', [[x['name'].strip(), self._mt_aw(x['free_award']), ''] for x in c.get('up_star_config') or ()]],
                                                ['Mua gói', [[x['name'].strip(), self._mt_aw(x['pay_award']), self._mt_gia(dict(pay_id=x['pay_id']))] for x in c.get('up_star_config') or ()]]])
        ds('thi', 'Mốc sát thương một lần khiêu chiến', 'Nhận', [['', [['Mức %s: từ %s' % (x['level'], ng(i_(x['hurt_min_value']))), self._mt_aw(x['awards']), ''] for x in c.get('hurt_level_config') or ()]]])
        if luat.get('thu'):
            chu('thu', 'Dùng thử tướng của sự kiện mà không cần sở hữu. Điều kiện xem ở phần luật.')
        # ── phần riêng của lễ hội ──
        if c.get('group_config') and c.get('main_config'):
            T['ngan'].insert(0, self._mt_ngan(c, g))
            if g.get('qianchou_Awards'):
                ds('ngan', 'Quà lần đầu vào', 'Nhận', [['', [['Lì Xì mở đầu', self._sk_qua(g['qianchou_Awards']), '']]]])
        ds('hufu', 'Thưởng tiến độ', 'Nhận', [['', [['Đạt %s điểm' % x['score'], self._mt_aw(x['reward']), ''] for x in c.get('RuneProcess') or ()]]])
        gia2 = self._mt_gia(dict(pay_id=g.get('zhanling_id2')))
        ds('hufu', 'Hổ Phù Chiến Lệnh' + (' · ' + gia2 if gia2 else ''), 'Nhận', [['', [['Nhận ngay khi mua', self._sk_qua(g.get('zhanling_goumai2')), '']] + [['Tiến độ đạt %s' % x['score'], self._mt_aw(x['awards']), ''] for x in c['RuneBattleToken']]]] if c.get('RuneBattleToken') else [])
        L = c.get('LuckyFish') or []
        if L:
            ds('ma', 'Quà mỗi ngày', '', [['', [[{1: 'Người Phúc Duyên', 2: 'Giải Nhất: 4–5 số trùng vị trí', 3: 'Giải Hai: 2–3 số trùng vị trí', 4: 'Giải Ba: 1 số trùng vị trí'}[x['type']], self._mt_aw(x['award']), ''] for x in L if x['cycle'] == L[0]['cycle']]]])
        if c.get('Monster'):
            m = (c.get('MonsterPass') or [{}])[0]
            chu('tuyet', 'Mỗi lượt %s giây, có %s máu.%s' % (m.get('times'), m.get('life'), ' Mỗi ngày %s lượt miễn phí, thêm lượt tốn %s.' % (g['danianshou_freetime'], self._mt_gia(dict(cost=[dict(zip(('type', 'no', 'num'), g['danianshou_cost'].split(':')))]))) if g.get('danianshou_cost') else ''))
            ds('tuyet', 'Vật xuất hiện trong hang', '', [['', [['Người tuyết' if x.get('score_up') else 'Thêm thời gian' if x.get('time_up') else 'Hồi máu' if x.get('life_up', 0) > 0 else 'Ngựa (đừng đánh trúng)', [], '+%s điểm' % x['score_up'] if x.get('score_up') else '+%s giây' % x['time_up'] if x.get('time_up') else '%+d máu' % x.get('life_up', 0)] for x in c['Monster']]]])
        if c.get('Sentence'):
            ds('loi', 'Lời nhắn của nhà phát triển', 'Nhận', [['', [[self._mt_dong(x['desc'])[0] + ': “' + ' '.join(self._mt_dong(x['word'])) + '”', self._mt_aw(x['award']), ''] for x in c['Sentence'] if self._mt_dong(x['desc'])]]])
            ds('loi', 'Lời nhắn của tôi', 'Nhận', [['', [['Gửi một lời nhắn', self._sk_qua(g.get('jiyu_myword')), '']]]])
        ds('lixi', 'Quà trong Lì Xì rơi', '', [['', [['Mỗi bao một trong các món', [z for x in c.get('red_package_config') or () for z in self._mt_aw(x['awards'])], '']]]] if c.get('red_package_config') else [])
        # ── trang phục ──
        for x in c.get('skin_gifts_config') or ():
            n = self._mt_dong(x['name'])[0]
            ds('skin', '', 'Mua', [['', [[n, self._mt_aw(x['font_awards']), ng(i_(x['money'])) + ' NP', 0, 0, ('Quà kèm: ' + self._mt_ten(x['after_awards'])) if x.get('after_awards') else '']]]])
            ten = re.sub(r' I+$', '', n)
        # ── xếp hạng ──
        R = defaultdict(list)
        for x in c.get('rank_config') or ():
            a, b = i_(x.get('upper_limit') or x.get('rank_min')), i_(x.get('lower_limit') or x.get('rank_max'))
            t = str(x.get('type') or g.get('yaoling_rank') or {'ApTipTreasure': '80'}.get(ho, ''))
            R[t].append(['Hạng %d' % a if a == b else 'Hạng %d–%d' % (min(a, b), max(a, b)), self._mt_aw(x['awards']), 'Hoàn %s%%' % (i_(x['rate']) // 100) if x.get('rate') else ''])
        ds('xh', '', '', [[' '.join(self._mt_dong(self._mt_xh.get(t, {}).get('name'))) or 'Xếp hạng', L] for t, L in R.items()])
        # ── tên, nền theo nhân vật của đợt ──
        if g.get('lingjiang_theme_hero'):
            ten = self._vpl[self._sk_vp('6', g['lingjiang_theme_hero'])][0].replace('Mảnh ', '')
        if g.get('yaoling_id'):
            ten = self._vpl[self._sk_vp('52', g['yaoling_id'])][0].replace('Mảnh ', '')
        nen = next((p for rx, p in self.NENDOT if re.search(rx, ten)), nen)
        for the in list(luat):
            if the not in T and the not in ('quay', 'goi', 'nv', 'dd', 'tuan', 'troluc', 'nap'):
                chu(the, 'Máy chủ chỉ gửi luật cho mục này, xem ở phần luật.')
        tab = [dict(ten={'quay': {'ActPlanNewHero': 'Triệu Hồi', 'ActPlanAngleCommon': 'Triệu Hồi', 'ActPlanHoliday': 'Tụ Bảo Cầu Nguyện'}.get(ho, 'Rút Thưởng'), 'doi': {'ApSpringFestival': 'Chúc Mừng Giáng Sinh'}.get(ho, 'Đổi Thưởng')}.get(k, n), khoi=T[k], luat=luat.get(k, [])) for k, n in THE if T.get(k)]
        ve = {str(x['no']) for x in [dict(no=v.split(':')[1]) for k, v in g.items() if re.fullmatch(r'\d+:\d+:1', v)]}
        return dict(nhom=nhom, ten=ten, that=1, ma=sorted(ve), mo=[e['tu'], e.get('den') or 0] if e.get('tu') else None, ic=self._sk_nut(nut, '2'), nen=self._sk_hinh(nen), tab=tab)

    def _mt_build(self, nendot):
        """Ghi may_dung.json và may_anh.json nếu máy này có may.json; trả về bảng [khoá hình, hình] cho trang."""
        if os.path.exists(MAY):
            with open(MAY, encoding='utf-8') as f:
                kq = json.load(f)
            self.NENDOT = nendot
            giu = self._vpi, self._vpl
            self._vpi, self._vpl = {}, []
            self._mt_xh = {r['id']: r for r in self._sk_hang('Ranking_ranking')}
            self._mt_mau = {}
            for e in kq['sk'].values():
                for t in e['cfg'].get('task_config') or e['cfg'].get('Task') or ():
                    t = t.get('task_config') or t
                    n, s = ' '.join(self._mt_dong(t['name'])), str(t.get('cost'))
                    if n and s in n:
                        self._mt_mau.setdefault(str(t['type']), n.replace(s, '{n}', 1))
            dot = []
            for a, e in kq['sk'].items():
                try:
                    dot.append(self._mt_dot(e))
                except (KeyError, IndexError, TypeError, ValueError, AttributeError) as x:      # một đợt gửi kiểu lạ không được làm hỏng cả trang
                    print('::warning::Chưa dựng được sự kiện %s (%s).' % (a, type(x).__name__))
            for (_, ma), i in self._vpi.items():
                if ma in TENMOI:
                    self._vpl[i][0] = TENMOI[ma]
            anh = {}

            def k(f):
                if not f or f[0] == 'tex' and f[1] not in self._sk_goi and f[1] not in self.anh:
                    return None
                anh[':'.join(f)] = f
                return ':'.join(f)
            vp = [[a, k(b), c] for a, b, c in self._vpl]
            for d in dot:
                d['ic'], d['nen'] = k(d['ic']), k(d['nen'])
            self._vpi, self._vpl = giu
            with open(DUNG, 'w', encoding='utf-8') as f:
                json.dump(dict(vp=vp, dot=dot, lich=kq['lich']), f, ensure_ascii=False, sort_keys=True)
            with open(ANH, 'w', encoding='utf-8', newline='\n') as f:
                json.dump([anh[x] for x in sorted(anh)], f, ensure_ascii=False, indent=0)
        try:
            with open(ANH, encoding='utf-8') as f:
                return [[':'.join(x), x] for x in json.load(f)]
        except OSError:
            return []
