# -*- coding: utf-8 -*-
"""Mục Sự Kiện: liệt kê tất cả sự kiện cố định, hạn giờ, lặp lại."""
from collections import defaultdict
from kho import hang


def _chu(s):
    if not s or s == '0':
        return ''
    return str(s).replace('√', '\n').strip()


OPEN_TYPE = {'3': 'Theo ngày server', '4': 'Lặp lại', '5': 'Hàng tháng'}

RES_NAME = {
    '100001': 'EXP', '100002': 'Nguyên Bảo', '100003': 'Bạc Khóa',
    '100004': 'Bạc', '100005': 'Thể Lực', '100006': 'Công Huân',
    '100007': 'Vinh Dự', '100008': 'Điểm Liên Server',
    '100009': 'Mảnh Hồn', '100010': 'EXP Tướng',
    '100011': 'Danh Vọng', '100012': 'Vinh Dự PVP',
    '100037': 'Tích Điểm', '100046': 'Điểm Sự Kiện',
}


class SuKienMixin:

    def sk_su_kien(self):
        try:
            self._sk_build()
        except (KeyError, IndexError, ValueError) as e:
            import traceback
            traceback.print_exc()
            print('Sự kiện không dựng được:', repr(e)[:150], flush=True)

    # ── helpers ──

    def _sk_items_map(self):
        if not hasattr(self, '_sk_items'):
            self._sk_items = {r['id']: r for r in hang(self.T, 'Item_ItemBase')}
        return self._sk_items

    def _sk_heroes_map(self):
        if not hasattr(self, '_sk_heroes'):
            try:
                self._sk_heroes = {r['id']: r for r in hang(self.T, 'Hero_HeroBase')}
            except Exception:
                self._sk_heroes = {}
        return self._sk_heroes

    def _sk_item_name(self, item_id):
        it = self._sk_items_map().get(str(item_id))
        return _chu(it.get('name', '')) if it else ''

    def _sk_item_icon(self, item_id):
        it = self._sk_items_map().get(str(item_id))
        if it:
            icon_id = it.get('icon', '')
            if icon_id and icon_id != '0':
                return self.tex('Item/ItemIcon/item_icon_' + icon_id,
                                'Item/ItemIcon/item_icon_' + str(item_id))
        return None

    def _sk_reward(self, reward_str):
        if not reward_str or reward_str == '0':
            return ''
        items = self._sk_items_map()
        heroes = self._sk_heroes_map()
        parts = []
        for seg in reward_str.split('#'):
            f = seg.split(':')
            if len(f) < 3:
                continue
            rtype, rid, cnt = f[0], f[1], f[2]
            if not cnt.isdigit() or int(cnt) == 0:
                continue
            cs = format(int(cnt), ',').replace(',', '.')
            if rtype == '1':
                name = RES_NAME.get(rid, self._sk_item_name(rid) or 'res:' + rid)
            elif rtype == '7':
                h = heroes.get(rid)
                name = 'thẻ %s %s sao' % (_chu(h['name']), h.get('star', '?')) if h else 'thẻ tướng ' + rid
            elif rtype in ('6', '9', '10', '52', '57', '58', '82', '98'):
                name = self._sk_item_name(rid) or 'mảnh ' + rid
            elif rtype == '26':
                name = self._sk_item_name(rid) or 'hổ phù ' + rid
            elif rtype == '27':
                name = self._sk_item_name(rid) or 'võ hồn ' + rid
            else:
                name = self._sk_item_name(rid) or 'vật phẩm ' + rid
            parts.append('%s ×%s' % (name, cs))
        return ' + '.join(parts)

    # ── load all data ──

    def _sk_load(self):
        AA = list(hang(self.T, 'Activity_Activity'))
        AD = {r['id']: r for r in hang(self.T, 'Activity_ActivityDetail')}

        AP = defaultdict(list)
        for r in hang(self.T, 'Activity_Progress'):
            AP[r['ActivityId']].append(r)

        ASI = defaultdict(list)
        for r in hang(self.T, 'Activity_SignIn'):
            ASI[r['ActivityId']].append(r)

        AT = defaultdict(list)
        for r in hang(self.T, 'Task_ActivityTask'):
            AT[r['sub']].append(r)

        DG = defaultdict(list)
        for r in hang(self.T, 'Drop_DropGroup'):
            DG[r['ActivityId']].append(r)
        DGA = defaultdict(list)
        for r in hang(self.T, 'Drop_DropGroupAwards'):
            DGA[r['GroupId']].append(r)

        AG = defaultdict(list)
        for r in hang(self.T, 'Charge_ActivityGifts'):
            AG[r['activity']].append(r)

        BE = defaultdict(list)
        for r in hang(self.T, 'Bonus_exchange'):
            BE[r['activityid']].append(r)

        BAE = defaultdict(list)
        for r in hang(self.T, 'Bonus_activityexchange'):
            BAE[r['sub']].append(r)

        by_stencil = defaultdict(list)
        for r in AA:
            sn = r.get('Stencilname', '')
            if sn:
                by_stencil[sn].append(r)

        return AA, AD, AP, ASI, AT, DG, DGA, AG, BE, BAE, by_stencil

    # ── render sub-tables (returns list of [title, columns, rows]) ──

    def _sk_tbl_tasks(self, task_id, AT):
        tasks = AT.get(task_id, [])
        if not tasks:
            return []
        rows = []
        for t in sorted(tasks, key=lambda x: int(x.get('cost', '0') or '0')):
            name = _chu(t.get('name', ''))
            cost = t.get('cost', '')
            award = self._sk_reward(t.get('award', ''))
            if name and award:
                cost_txt = ' (×%s)' % cost if cost and cost != '0' else ''
                rows.append([name + cost_txt, award])
        if not rows:
            return []
        return [['Nhiệm vụ (%d)' % len(rows), ['Nhiệm vụ', 'Phần thưởng'], rows]]

    def _sk_tbl_progress(self, act_id, AP):
        progs = AP.get(act_id, [])
        if not progs:
            return []
        rows = []
        for p in sorted(progs, key=lambda x: int(x.get('Progressx', '0'))):
            px = p.get('Progressx', '')
            award = self._sk_reward(p.get('Awards', ''))
            if award:
                rows.append(['Mốc %s' % px, award])
        if not rows:
            return []
        return [['Mốc thưởng (%d)' % len(rows), ['Mốc', 'Phần thưởng'], rows]]

    def _sk_tbl_signin(self, act_id, ASI):
        days = ASI.get(act_id, [])
        if not days:
            return []
        rows = []
        for d in sorted(days, key=lambda x: int(x.get('dayIdx', '0'))):
            award = self._sk_reward(d.get('Awards', ''))
            if award:
                rows.append(['Ngày %s' % d.get('dayIdx', ''), award])
        if not rows:
            return []
        return [['Điểm danh (%d ngày)' % len(rows), ['Ngày', 'Phần thưởng'], rows]]

    def _sk_tbl_drop(self, drop_id, DG, DGA):
        groups = DG.get(drop_id, [])
        if not groups:
            return []
        tables = []
        for g in groups:
            gid = g['GroupId']
            awards = DGA.get(gid, [])
            if not awards:
                continue
            rows = []
            must = g.get('MustOut', '')
            not_out = g.get('NotOut', '')
            for a in sorted(awards, key=lambda x: -int(x.get('Weight', '0') or '0')):
                aw_text = self._sk_reward(a.get('Awards', ''))
                weight = a.get('Weight', '0')
                ws = a.get('Weight_Show', '')
                tips = a.get('Tips', '')
                w = ws if ws and ws != '0' else weight
                note = ''
                if a.get('MustOut', '') and a['MustOut'] != '0':
                    note = ' (bảo đảm %s lần)' % a['MustOut']
                if tips == '1':
                    note += ' ★'
                elif tips == '2':
                    note += ' ★★'
                if aw_text:
                    rows.append([aw_text, w + note])
            if rows:
                extra = ''
                if must and must != '0':
                    extra += ' — bảo đảm sau %s lần' % must
                if not_out and not_out != '0':
                    extra += ' — tối đa %s lần không trúng' % not_out
                tables.append(['Rút thăm (%d giải%s)' % (len(rows), extra),
                                ['Phần thưởng', 'Tỷ trọng'], rows])
        return tables

    def _sk_tbl_charge(self, charge_id, AG):
        gifts = AG.get(charge_id, [])
        if not gifts:
            return []
        rows = []
        for g in sorted(gifts, key=lambda x: int(x.get('sort', '0') or '0')):
            name = _chu(g.get('name', ''))
            award = self._sk_reward(g.get('award_show', ''))
            limit = g.get('limit', '')
            refresh = g.get('refresh', '0')
            price = g.get('show_price', '')
            info = name
            if limit and limit != '0' and limit != '99':
                info += ' (×%s)' % limit
            if refresh and refresh != '0':
                info += ' ↻'
            rows.append([info, award or '—',
                         price if price and price != '0' else 'Miễn phí'])
        if not rows:
            return []
        return [['Gói (%d)' % len(rows), ['Gói', 'Phần thưởng', 'Giá'], rows]]

    def _sk_tbl_exchange(self, bonus_id, BE, BAE):
        items_be = BE.get(bonus_id, [])
        items_bae = BAE.get(bonus_id, [])
        all_ex = items_be + items_bae
        if not all_ex:
            return []

        by_period = defaultdict(list)
        for r in all_ex:
            p = r.get('actualperiod', '1')
            by_period[p].append(r)

        tables = []
        for period in sorted(by_period.keys(), key=lambda x: int(x) if x.isdigit() else 0):
            rows = []
            for r in sorted(by_period[period], key=lambda x: int(x.get('sort', '0') or '0')):
                cost_str = r.get('item', '0')
                reward = self._sk_reward(r.get('reward', ''))
                cost = self._sk_reward(cost_str) if cost_str and cost_str != '0' else 'Miễn phí'
                limit = r.get('limit', '')
                limit_txt = ' (×%s)' % limit if limit and limit != '0' and limit != '9999' else ''
                if reward:
                    rows.append([reward + limit_txt, cost])
            if rows:
                title = 'Đổi thưởng'
                if len(by_period) > 1:
                    title += ' — Chu kỳ %s' % period
                tables.append(['%s (%d món)' % (title, len(rows)),
                                ['Nhận', 'Chi phí'], rows])
        return tables

    # ── build ──

    def _sk_build(self):
        AA, AD, AP, ASI, AT, DG, DGA, AG, BE, BAE, by_stencil = self._sk_load()

        lt = list(hang(self.T, 'Task_LimitTask'))
        wt = list(hang(self.T, 'Task_Weeklytask'))
        si = list(hang(self.T, 'Bonus_sign_in'))
        bp = list(hang(self.T, 'Charge_BattlePass'))

        try:
            WR = list(hang(self.T, 'WishRecruit_WishRecruit'))
        except Exception:
            WR = []
        try:
            WP = list(hang(self.T, 'WishRecruit_WishPrivileges'))
        except Exception:
            WP = []
        try:
            WT_wish = list(hang(self.T, 'WishRecruit_WishTask'))
        except Exception:
            WT_wish = []
        try:
            GW = list(hang(self.T, 'WishRecruit_GiftWish'))
        except Exception:
            GW = []
        try:
            RG = list(hang(self.T, 'WishRecruit_RoleGift'))
        except Exception:
            RG = []
        try:
            WK = list(hang(self.T, 'WishRecruit_Week'))
        except Exception:
            WK = []

        k = []
        H = []

        STENCIL_DESC = {
            1: 'Sự kiện 7 ngày đầu khi mở server mới. Hoàn thành nhiệm vụ hàng ngày để nhận quà lớn.',
            2: 'Sự kiện tích nạp/mua gói trong thời gian giới hạn.',
            3: 'Chiêu mộ tướng theo đợt với tỉ lệ UP. Dùng xu chiêu mộ hoặc nguyên bảo.',
            4: 'Quay vòng may mắn với các phần thưởng giá trị. Mỗi lần quay tốn xu hoặc nguyên bảo.',
            5: 'Kết duyên thần thú, nhận mảnh và phần thưởng qua các giai đoạn.',
            6: 'Mê cung tàng bảo — khám phá mê cung để nhận vật phẩm tăng sao.',
            7: 'Mua gói trang phục và trang sức đặc biệt với giá ưu đãi.',
            8: 'Danh tướng mới ra mắt. Hoàn thành nhiệm vụ để nhận mảnh tướng.',
            9: 'Thần ma giáng lâm — boss đặc biệt với phần thưởng hiếm.',
            10: 'Tập kết võ tướng — tích điểm triệu hồi để đổi thưởng.',
            12: 'Đột phá thần binh — nâng cấp vũ khí thần binh với chi phí giảm.',
            13: 'Nghiên cứu cẩm nang — đầu tư cẩm nang nhận thưởng hoàn trả.',
            14: 'Tinh luyện bảo thạch — nâng cấp ngọc với chi phí giảm.',
            15: 'Nhiệm vụ tích điểm theo tháng hoặc theo đợt.',
            16: 'Võ Thánh giáng lâm — thí luyện boss với phần thưởng hiếm.',
            17: 'Gói quà đặc biệt dành cho chúa công.',
            18: 'Mua trang phục đặc biệt giới hạn thời gian.',
            19: 'Long Cơ hiện thế — kết duyên Long Cơ với phần thưởng đặc biệt.',
            20: 'Hiến lễ đổi thưởng — dùng vật phẩm thường đổi vật phẩm hiếm.',
            21: 'Bài châu nhã hí — mini game với phần thưởng.',
            22: 'Thí luyện kỳ môn — chơi bi cơ xảo nhận thưởng.',
            24: 'Bí bảo ngọc tỷ — rút thăm nhận ngọc tỷ và ấn hiếm.',
            25: 'Thần công rèn đúc — rút thăm nhận mảnh thần võ.',
            28: 'Kim ngọc mãn đường — thu thập ngọc quý.',
            29: 'Châu ngọc quý hiếm — sự kiện ngọc hiếm 14 ngày.',
            57: 'Quà tặng cả ngày — đăng nhập mỗi ngày nhận quà miễn phí.',
        }

        # ═══ Tab 1: Sự kiện cố định (Config) ═══
        sk_items = []
        for sn in sorted(by_stencil.keys()):
            items_in = by_stencil[sn]
            dong = []
            bc = []
            rep = items_in[0]
            stencil = rep['Stencil']

            slogan = _chu(rep.get('Slogan', ''))
            if slogan:
                dong.append(['Giới thiệu', slogan])

            desc = STENCIL_DESC.get(int(stencil), '')
            if desc:
                dong.append(['Cách chơi', desc])

            durations = sorted(set(r.get('Duration', '') for r in items_in
                                   if r.get('Duration', '0') != '0'))
            ot = set(r.get('OpenType', '') for r in items_in)
            levels = sorted(set(r.get('RoleLevel', '') for r in items_in
                                if r.get('RoleLevel', '0') not in ('0', '999', '')))
            circulate = any(r.get('circulate', '0') != '0' for r in items_in)
            act_names = sorted(set(r['ActivityName'] for r in items_in))

            dur_text = ', '.join('%s ngày' % d for d in durations) if durations else '—'
            dong.append(['Thời hạn', dur_text])
            dong.append(['Loại', ', '.join(OPEN_TYPE.get(o, o) for o in sorted(ot))])
            if circulate:
                dong.append(['Lặp lại', 'Có (chu kỳ)'])
            if levels:
                dong.append(['Cấp yêu cầu', 'Cấp ' + ', '.join(levels)])
            dong.append(['Hoạt động', ' · '.join(act_names)])

            # WishRecruit hero pool cho sự kiện này
            act_ids = set(r['id'] for r in items_in)
            wr_heroes = []
            for r in WR:
                if r['activity'] in act_ids and r.get('name'):
                    wr_heroes.append(r)
            if wr_heroes:
                hero_names = []
                for h in wr_heroes[:20]:
                    up = ' ★UP' if h.get('UP', '0') != '0' else ''
                    hero_names.append(_chu(h['name']) + up)
                dong.append(['Pool chiêu mộ', ' · '.join(hero_names)])
                if len(wr_heroes) > 20:
                    dong.append(['', '... và %d tướng khác' % (len(wr_heroes) - 20)])

            seen = set()
            for r in sorted(items_in, key=lambda x: int(x.get('Entrance', '0') or '0')):
                aname = r['ActivityName']
                aid = r['id']
                d = AD.get(aid, {})
                act_key = aname + '|' + aid
                if act_key in seen:
                    continue
                seen.add(act_key)

                task_id = d.get('task', '0')
                if task_id and task_id != '0':
                    for t in self._sk_tbl_tasks(task_id, AT):
                        bc.append([aname + ' — ' + t[0], t[1], t[2]])
                for t in self._sk_tbl_progress(aid, AP):
                    bc.append([aname + ' — ' + t[0], t[1], t[2]])
                for t in self._sk_tbl_signin(aid, ASI):
                    bc.append([aname + ' — ' + t[0], t[1], t[2]])
                drop_id = d.get('drop', '0')
                if drop_id and drop_id != '0':
                    for t in self._sk_tbl_drop(drop_id, DG, DGA):
                        bc.append([aname + ' — ' + t[0], t[1], t[2]])
                bonus_id = d.get('bonus', '0')
                if bonus_id and bonus_id != '0':
                    for t in self._sk_tbl_exchange(bonus_id, BE, BAE):
                        bc.append([aname + ' — ' + t[0], t[1], t[2]])
                charge_id = d.get('charge', '0')
                if charge_id and charge_id != '0':
                    for t in self._sk_tbl_charge(charge_id, AG):
                        bc.append([aname + ' — ' + t[0], t[1], t[2]])

            sk_items.append(dict(nhan=sn, ten=sn, dong=dong, bc=bc))

        k += self.ph('Sự kiện cố định', self.chon(
            '%d bộ sự kiện trong dữ liệu game (server mới, lặp lại)' % len(sk_items),
            sk_items, 0, False) | {'mo': 1})

        # ═══ Tab 2: Sự kiện server (hạn giờ, do server gửi) ═══
        sv_items = []

        SERVER_EVENTS = [
            ('Triệu Hồi Yêu Linh', 1000,
             'Sự kiện triệu hồi yêu linh hiếm. Dùng xu triệu hồi hoặc nguyên bảo để rút thăm nhận yêu linh mới. '
             'Có cơ chế bảo đảm (pity) — sau số lần nhất định chắc chắn nhận yêu linh UP.'),
            ('Bí Bảo Cẩm Nang Trân Phẩm', 1002,
             'Rút thăm nhận cẩm nang trân phẩm (cam/đỏ). Mỗi đợt có cẩm nang UP khác nhau. '
             'Dùng Chìa Khóa Bí Bảo hoặc nguyên bảo. Có bảo đảm sau 10 lần rút.'),
            ('Huyền Thoại Băng Tuyết', 1003,
             'Sự kiện đặc biệt theo mùa. Thu thập điểm sự kiện qua nhiệm vụ hàng ngày, '
             'đổi phần thưởng giới hạn: skin, khung avatar, hiệu ứng đặc biệt.'),
            ('Ra Mắt Linh Tướng Mới', 1005,
             'Linh tướng mới ra mắt với tỉ lệ UP. Triệu hồi để nhận mảnh linh tướng. '
             'Thường kèm nhiệm vụ sưu tầm và đổi thưởng.'),
            ('Sách Khởi Kỳ Mưu', 1006,
             'Sự kiện sách chiến thuật. Hoàn thành nhiệm vụ chiến đấu để nhận sách hiếm, '
             'nâng cấp kỹ năng và chiến thuật đặc biệt.'),
            ('Ra Mắt Thần Thú Mới', 1007,
             'Thần thú mới ra mắt. Triệu hồi hoặc ghép mảnh để nhận thần thú. '
             'Kèm sự kiện tặng mảnh miễn phí khi đăng nhập.'),
            ('Nhân Hoàng Giáng Thế', 1008,
             'Nhân Hoàng (tướng huyền thoại) giáng thế. Sự kiện triệu hồi đặc biệt '
             'với tỉ lệ cao hơn thường. Có phần thưởng tích lũy theo số lần triệu hồi.'),
            ('Tần Trình Vấn Đỉnh', 1009,
             'Thử thách chiến đấu với boss mạnh theo từng tầng. '
             'Vượt qua mỗi tầng nhận phần thưởng, càng lên cao càng khó và thưởng tốt hơn.'),
            ('Cầu Phúc Báu Vật', 1010,
             'Cầu phúc để nhận báu vật hiếm. Dùng nguyên bảo hoặc vật phẩm đặc biệt '
             'để cầu phúc, nhận phần thưởng ngẫu nhiên với giá trị lớn.'),
            ('Thần Công Rèn Đúc', 1013,
             'Rèn đúc thần binh — rút thăm nhận mảnh thần võ. '
             'Có nhiều đợt với pool tướng khác nhau. Bảo đảm sau số lần quy định.'),
        ]

        for ev_name, stencil_num, ev_desc in SERVER_EVENTS:
            dong = []
            dong.append(['Nguồn', 'Server gửi xuống định kỳ (không có sẵn trong config)'])
            dong.append(['Cách chơi', ev_desc])
            dong.append(['Thời hạn', 'Thường 7 ngày (do server quyết định)'])
            sv_items.append(dict(nhan=ev_name, ten=ev_name, dong=dong))

        # Chiêu Mộ Tâm Nguyện (WishRecruit) — pool tướng server gửi
        if WP:
            dong_wp = []
            dong_wp.append(['Nguồn', 'Server gửi xuống khi có sự kiện chiêu mộ'])
            dong_wp.append(['Cách chơi',
                'Chiêu mộ tâm nguyện — chọn tướng ưu tiên từ danh sách. '
                'Khi triệu hồi, tướng ưu tiên có tỉ lệ cao hơn. '
                'Mỗi đợt có danh sách tướng và quà khác nhau.'])
            bc_wp = []
            # Tướng ưu tiên
            wp_rows = []
            for r in sorted(WP, key=lambda x: int(x.get('cycle', '0'))):
                name = _chu(r.get('name', ''))
                camp_map = {'1': 'Ngụy', '2': 'Thục', '3': 'Ngô', '4': 'Quần'}
                camp = camp_map.get(r.get('camp', ''), r.get('camp', ''))
                rec = '★' if r.get('recommend') == '1' else ''
                hero_aw = self._sk_reward(r.get('heroid', ''))
                if name:
                    wp_rows.append([name, camp, hero_aw or '—', rec])
            if wp_rows:
                bc_wp.append(['Tướng ưu tiên (%d)' % len(wp_rows),
                              ['Tướng', 'Phe', 'Phần thưởng', ''], wp_rows])

            # Quà tặng theo cấp
            if RG:
                rg_rows = []
                for r in sorted(RG, key=lambda x: int(x.get('level', '0'))):
                    name = _chu(r.get('name', ''))
                    level = r.get('level', '')
                    award = self._sk_reward(r.get('award', ''))
                    money = r.get('money', '0')
                    if name and award:
                        rg_rows.append([name, 'Cấp %s' % level, award, '%s NB' % money if money != '0' else 'Miễn phí'])
                if rg_rows:
                    bc_wp.append(['Quà theo cấp (%d)' % len(rg_rows),
                                  ['Gói', 'Cấp YC', 'Phần thưởng', 'Giá'], rg_rows])

            # Thẻ tuần
            if WK:
                wk_rows = []
                seen_names = set()
                for r in sorted(WK, key=lambda x: int(x.get('id', '0'))):
                    name = _chu(r.get('name', ''))
                    if name in seen_names:
                        continue
                    seen_names.add(name)
                    aw7 = r.get('award7', '')
                    ret = self._sk_reward(r.get('return_rewards', ''))
                    daily_parts = aw7.split('#') if aw7 else []
                    daily_aw = self._sk_reward(daily_parts[0]) if daily_parts else ''
                    wk_rows.append([name, '%d ngày' % len(daily_parts) if daily_parts else '7 ngày',
                                    daily_aw + ' mỗi ngày' if daily_aw else '—',
                                    'Hoàn trả: ' + ret if ret else '—'])
                if wk_rows:
                    bc_wp.append(['Thẻ tuần (%d loại)' % len(wk_rows),
                                  ['Thẻ', 'Thời hạn', 'Thưởng', 'Hoàn trả'], wk_rows])

            # Nhiệm vụ chiêu mộ
            if WT_wish:
                wt_rows = []
                for r in sorted(WT_wish, key=lambda x: int(x.get('cost', '0') or '0')):
                    cost = r.get('cost', '')
                    free = self._sk_reward(r.get('free', ''))
                    if free:
                        wt_rows.append(['%s lần' % cost, free])
                if wt_rows:
                    bc_wp.append(['Mốc triệu hồi (%d mốc)' % len(wt_rows),
                                  ['Số lần triệu hồi', 'Thưởng miễn phí'], wt_rows])

            sv_items.append(dict(nhan='Chiêu Mộ Tâm Nguyện', ten='Chiêu Mộ Tâm Nguyện',
                                 dong=dong_wp, bc=bc_wp))

        # GiftWish — Quà tặng sự kiện server
        if GW:
            dong_gw = []
            dong_gw.append(['Nguồn', 'Server gửi kèm sự kiện Danh Tướng / Thần Ma'])
            dong_gw.append(['Cách chơi',
                'Chọn tướng yêu thích từ danh sách. Khi sự kiện kết thúc, '
                'nhận mảnh tướng đã chọn. Mỗi quốc gia có danh sách riêng.'])
            bc_gw = []
            camp_map = {'1': 'Ngụy', '2': 'Thục', '3': 'Ngô', '4': 'Quần'}
            for camp_id in sorted(set(r.get('country', '') for r in GW)):
                rows = [r for r in GW if r.get('country', '') == camp_id]
                camp_name = camp_map.get(camp_id, camp_id)
                gw_rows = []
                for r in rows:
                    name = _chu(r.get('describe', ''))
                    skill = _chu(r.get('word_dsc', ''))
                    award = self._sk_reward(r.get('award', ''))
                    rec = '★' if r.get('recommend') == '1' else ''
                    if name:
                        gw_rows.append([name, skill, award, rec])
                if gw_rows:
                    bc_gw.append(['%s (%d tướng)' % (camp_name, len(gw_rows)),
                                  ['Tướng', 'Kỹ năng nổi bật', 'Phần thưởng', ''], gw_rows])
            if bc_gw:
                sv_items.append(dict(nhan='Quà Tặng Sự Kiện', ten='Quà Tặng Sự Kiện',
                                     dong=dong_gw, bc=bc_gw))

        if sv_items:
            k += self.ph('Sự kiện server', self.chon(
                '%d loại sự kiện do server gửi (hạn giờ, không có trong config tĩnh)' % len(sv_items),
                sv_items, 0, False) | {'mo': 1})

        # ═══ Tab 3: Nhiệm vụ hạn giờ ═══
        if lt:
            by_name = defaultdict(list)
            for t in lt:
                by_name[t.get('name', t.get('activity', ''))].append(t)
            limit_items = []
            for name in sorted(by_name.keys()):
                tasks = by_name[name]
                dong = []
                for t in sorted(tasks, key=lambda x: int(x.get('cost', '0') or '0')):
                    desc = _chu(t.get('desc', ''))
                    cost = t.get('cost', '')
                    award = self._sk_reward(t.get('award', ''))
                    if desc and award:
                        dong.append([desc + (' (×%s)' % cost if cost and cost != '0' else ''),
                                     award])
                if dong:
                    limit_items.append(dict(nhan=name, ten=name, dong=dong))
            if limit_items:
                k += self.ph('Nhiệm vụ hạn giờ', self.chon(
                    'Nhiệm vụ hạn giờ (%d nhóm, do server gửi mỗi 7 ngày)' % len(limit_items),
                    limit_items, 0, False) | {'mo': 1})

        # ═══ Tab 4: Nhiệm vụ tuần ═══
        if wt:
            rows = []
            for t in sorted(wt, key=lambda x: int(x.get('sort', '0') or '0')):
                name = _chu(t.get('name', ''))
                act_pt = t.get('activity', '')
                award = self._sk_reward(t.get('award', ''))
                cost = t.get('cost', '')
                if name and award:
                    rows.append([name, cost, '+%s' % act_pt if act_pt else '', award])
            if rows:
                k += self.ph('Nhiệm vụ tuần', self.bang(
                    'Nhiệm vụ hàng tuần (%d)' % len(rows),
                    ['Nhiệm vụ', 'Yêu cầu', 'Điểm', 'Phần thưởng'],
                    rows, 'Nhiệm vụ hàng tuần cố định.'))

        # ═══ Tab 5: Điểm danh ═══
        if si:
            by_turn = defaultdict(list)
            for r in si:
                by_turn[r.get('turn', '1')].append(r)
            signin_items = []
            for turn in sorted(by_turn.keys(), key=lambda x: int(x)):
                days = sorted(by_turn[turn], key=lambda x: int(x.get('day', '0')))
                dong = []
                for d in days:
                    award = self._sk_reward(d.get('award', ''))
                    if award:
                        dong.append(['Ngày %s' % d.get('day', ''), award])
                if dong:
                    label = 'Tháng %s' % turn
                    signin_items.append(dict(nhan=label, ten=label, dong=dong))
            if signin_items:
                k += self.ph('Điểm danh', self.chon(
                    'Phần thưởng điểm danh (%d tháng)' % len(signin_items),
                    signin_items, 0, False) | {'mo': 1})

        # ═══ Tab 6: Chiến Lệnh ═══
        if bp:
            by_type = defaultdict(list)
            for r in bp:
                by_type[_chu(r.get('name', ''))].append(r)
            bp_items = []
            for name in sorted(by_type.keys()):
                rows = sorted(by_type[name], key=lambda x: int(x.get('stage', '0')))
                dong = []
                for r in rows:
                    stage = r.get('stage', '')
                    level = r.get('showlevel', '')
                    award = self._sk_reward(r.get('award', ''))
                    if award:
                        dong.append(['Giai đoạn %s (Cấp %s)' % (stage, level), award])
                if dong:
                    bp_items.append(dict(nhan=name, ten=name, dong=dong))
            if bp_items:
                k += self.ph('Chiến Lệnh', self.chon(
                    'Chiến Lệnh / Battle Pass (%d loại)' % len(bp_items),
                    bp_items, 0, False) | {'mo': 1})

        # ═══ Tab 7: Thống kê ═══
        n_sv = len([1 for _ in SERVER_EVENTS]) + (1 if WP else 0) + (1 if GW else 0)
        stats = [
            ['Sự kiện cố định', '%d bộ, %d hoạt động' % (len(by_stencil), len(AA))],
            ['Sự kiện server', '%d loại đã biết' % n_sv],
            ['Nhiệm vụ hạn giờ', str(len(lt))],
            ['Nhiệm vụ tuần', str(len(wt))],
            ['Điểm danh', '%d tháng' % len(set(r.get('turn', '') for r in si))],
            ['Battle Pass', str(len(bp))],
            ['Pool Chiêu Mộ', '%d tướng' % len(WR)],
        ]
        k += self.ph('Thống kê', self.bang(
            'Thống kê sự kiện', ['Mục', 'Số lượng'], stats,
            'Sự kiện cố định = trong config client. '
            'Sự kiện server = do server gửi định kỳ, không có trong config tĩnh.'))

        self._tn('sukien', 'Sự Kiện', 'Toàn đội', 20, k, H,
                 '%d bộ cố định + %d loại server' % (len(by_stencil), n_sv),
                 'Hướng dẫn tất cả sự kiện — cách chơi, phần thưởng, pool tướng.')
