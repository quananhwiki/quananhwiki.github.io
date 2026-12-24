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

        k = []
        H = []

        # ═══ Tab 1: Tổng quan ═══
        tong = []
        for sn in sorted(by_stencil.keys()):
            items_in = by_stencil[sn]
            durations = sorted(set(r.get('Duration', '') for r in items_in
                                   if r.get('Duration', '0') != '0'))
            ot = set(r.get('OpenType', '') for r in items_in)
            loai = ', '.join(OPEN_TYPE.get(o, o) for o in sorted(ot))
            dur_text = ', '.join('%s ngày' % d for d in durations) if durations else '—'
            n_acts = len(items_in)
            has_detail = any(
                any(AD.get(r['id'], {}).get(f, '0') not in ('0', '')
                    for f in ('task', 'drop', 'charge', 'bonus'))
                or AP.get(r['id'])
                or ASI.get(r['id'])
                for r in items_in
            )
            detail = '✦' if has_detail else ''
            tong.append([sn, '%d hoạt động' % n_acts, dur_text, loai, detail])
        k += self.ph('Tổng quan', self.bang(
            'Tất cả bộ sự kiện (%d bộ, %d hoạt động)' % (len(by_stencil), len(AA)),
            ['Bộ sự kiện', 'Quy mô', 'Thời hạn', 'Loại', ''],
            tong, '✦ = có dữ liệu chi tiết. Bấm tab "Chi tiết" để xem.'))

        # ═══ Tab 2: Chi tiết từng bộ (giống game) ═══
        sk_items = []
        for sn in sorted(by_stencil.keys()):
            items_in = by_stencil[sn]
            dong = []
            bc = []

            # ── Thông tin chung ──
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

            # ── Chi tiết từng hoạt động con → bc ──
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

        k += self.ph('Chi tiết', self.chon(
            'Chi tiết %d bộ sự kiện' % len(sk_items),
            sk_items, 0, False) | {'mo': 1})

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
        stats = [
            ['Tổng bộ sự kiện', str(len(by_stencil))],
            ['Tổng hoạt động', str(len(AA))],
            ['Nhiệm vụ hạn giờ', str(len(lt))],
            ['Nhiệm vụ tuần', str(len(wt))],
            ['Điểm danh', '%d tháng' % len(set(r.get('turn', '') for r in si))],
            ['Battle Pass', str(len(bp))],
        ]
        k += self.ph('Thống kê', self.bang(
            'Thống kê sự kiện', ['Mục', 'Số lượng'], stats,
            'Dữ liệu client; sự kiện hạn giờ 7 ngày do server gửi.'))

        self._tn('sukien', 'Sự Kiện', 'Toàn đội', 20, k, H,
                 '%d bộ sự kiện, %d hoạt động' % (len(by_stencil), len(AA)),
                 'Tất cả sự kiện cố định, hạn giờ, lặp lại — quy tắc, phần thưởng.')
