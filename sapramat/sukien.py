# -*- coding: utf-8 -*-
"""Mục Sự Kiện: màn hình sự kiện dựng lại như trong game, chạy bằng bảng quay, nhiệm vụ, gói và luật gốc của game.

Chữ hiện trên trang chỉ lấy từ bảng của game. Điều game không lưu (đợt nào đang mở, ruột gói của sự kiện do máy chủ gửi) thì ghi là không có, không đoán.
"""
import re
from collections import Counter, defaultdict
from kho import hang
from maychu import MayChuMixin

A, L_ = 'Activity:', 'ActivityLocal:'
BN = '/Texture/MainCityBanner/huodong_'
# nền toàn màn hình theo số mẫu của sự kiện cố định
NENSK = {'1': L_ + 'NewServerRank/_ResStatic/Texture/chongci_jiqing_bg', '2': L_ + 'NewServerRank/_ResStatic/Texture/xinfuchongci_bj', '3': L_ + 'WishRecruit/_ResStatic/Texture/luanshiyj_bg',
         '4': A + 'LuckyTreasureHunt/_ResStatic/Texture/xingyunduoba_bj', '5': L_ + 'NewServerTotem/_ResStatic/Texture/shenshouzh_bg', '6': A + 'TreasureSecretRealm/Texture/zangbaomijing_zbj',
         '7': L_ + 'QunYingXianLi/_ResStatic/Texture/qunyingjiyu_bg', '16': A + 'WuSheng_ZhuGeLiang/_ResStatic/Texture/shenzhuge_bg', '18': L_ + 'QunYingXianLi/_ResStatic/Texture/qunyingjiyu_bg',
         '19': A + 'ActivityYaoLing/_ResStatic/Texture/ljxs_bg', '20': L_ + 'QunYingXianLi/_ResStatic/Texture/qunyingxianli_bg', '21': L_ + 'NewServerRankNew/_ResStatic/Texture/baizhu_bg',
         '22': A + 'QimenTrial/_ResStatic/Texture/qimen_tiaozhanbg', '24': A + 'ActivityJadeSeal/_ResStatic/Texture/lingtai_bj (1)', '25': A + 'ActivityJadeSeal_ShenGong/_ResStatic/Texture/shengong_bg',
         '57': A + 'ChargeLottery/_ResStatic/Texture/zxmz_bg'}
NENTEN = {'Quần Anh Tụ Hội': L_ + 'WishRecruit/_ResStatic/Texture/qunyingyunji_bg', 'Cẩm Nang Diệu Kế': A + 'WiseCounsel/_ResStatic/Texture/mjjn_bj', 'Gói Cẩm Nang Trợ Lực': A + 'WiseCounsel/_ResStatic/Texture/mjjn_bj'}
# hoạt động không ghi mã luật: nối với nhóm luật nói đúng hoạt động đó
LUAT_TEN = {**dict.fromkeys(('Đột Phá Thần Binh', 'Nghiên Cứu Cẩm Nang', 'Tinh Luyện Bảo Thạch', 'Võ Tướng Tập Kết'), '134'), 'Kim Ngọc Mãn Đường': '133', 'Bảo Rương Nhiệt Huyết': '139', 'Gói Trợ Lực': '140',
            'Cẩm Nang Diệu Kế': '145', 'Danh Tướng Tập Kết': '143', 'Thần Thú Giáng Lâm': '144', 'Bi Cơ Xảo': '174', 'Khiêu Chiến Cơ Xảo': '177', 'Mật Lệnh Cơ Xảo': '176'}
NENCHUNG = L_ + 'GashaponMachine/_ResStatic/Texture/BJ'
# sự kiện do máy chủ gửi: (tên, nút, nền, loại gói trong bảng nạp, hoạt động cùng loại có bảng quay thật, nhóm luật gần nhất, mẫu tên đợt hoặc tên vé, mã bảng xếp hạng)
MAYCHU = [
    ('Triệu Hồi Yêu Linh', '1005_1', A + 'ActivityYaoLing/_ResStatic/Texture/shenshoujianglin_bj', '10032 10011', '1100002', '158 159 160 161 173',
     'Bỉ Ngạn|Nại Hà|Linh Ảnh|Xích Vũ Viêm|Linh Trạch|Linh Đồng|Kim Linh|Thâm Lam|Điệp Dẫn|Linh Thử|Hoàng Thiên Hạ|Mị Cốt|Đào Yêu|Huyền Mị|Mặc Vận|Thụy Mã|Yêu Linh|Kết Duyên Long|@yl', '84'),
    ('Bí Bảo Cẩm Nang', '1002_3', A + 'LTH_JNMB/_ResStatic/Texture/jnmb_bg', '10030 10003', '407001', '145', 'Thưởng Cẩm Nang|Rương Cẩm Nang|Cẩm Nang Bí Bảo|Bí Bảo Cẩm Nang', '80'),
    ('Triệu Hồi Thần Thú', '1000_1', A + 'TotemNew/_ResStatic/Texture/bifangzhaohuan_bg', '10031 10002 10005', '271001', '261', '@thu|#Vé (?:Triệu|Chiêu|Huyền)|#^Linh Thạch(?! Hoán| Tàng)|Thần Thú|Thụy Lân', '83'),
    ('Võ Tướng Mới', '1013_1', A + 'EidolonHero/_ResStatic/Texture/cc_beijing', '10025 10026 10024 10006 10007', '410005', '241 242 243 244 245', '@tuong|Võ Tướng mới|Đông Lạnh|Triệu Hồi (?:Mục Thần|Độc Quyền)|Độn Thế|Chế Hành|Nhân Đức|Long Tương|Quát Vang|Ngọa Long Xuất|Nam Man Liệt|Sóc Nguyệt Ngân|Diệu Võ|Ngụy Võ|Lan Tâm|Kỵ Binh Bạch Mã|Huyền Môn|Triệu Hồi Võ Tướng', '75'),
    ('Bí Bảo Ngọc Tỷ', '24', A + 'ActivityJadeSeal/_ResStatic/Texture/lingtai_bj (1)', '', '1200001', '234 235 236 237', 'Rút Thưởng Ngọc Tỷ|Bí Bảo Ngọc Tỷ', ''),
    ('Huyền Thoại Băng Tuyết', '1002_2', A + 'LTH_Winter/_ResStatic/Texture/nuandongduobao_bj', '10004', '325001', '179', 'Đông Ấm Kỳ Mộng|May Mắn', ''),
    ('Sách Khởi Kỳ Mưu', '1019_1', A + 'QiMou/_ResStatic/Texture/ceqiqimou_liyu_mohubg', '10034', '', '', 'Sách Khởi', ''),
    ('Nhân Hoàng Giáng Thế', '200034_1', A + 'ActivityEmperor/_ResStatic/Texture/yxxl_bg', '10039 82', '', '', 'Nhân Hoàng', ''),
    ('Thần Công Đoán Dã', '25', A + 'ActivityJadeSeal_ShenGong/_ResStatic/Texture/shengong_bg', '10015', '1500001', '247 248 249 250', 'Thần Công Đoán', ''),
    ('Khổng Minh Cầu Nguyện', '1004', A + 'KongMingPray/_ResStatic/Texture/kmqy_qiyuan_bg', '10010', '', '', 'Khổng Minh Kỳ Nguyện|Khổng Minh Cầu Nguyện|Cầu Phúc Báu Vật', ''),
    ('Tàng Phẩm Bí Cảnh', '1011_1', A + 'AntiqueMJ/_ResStatic/TexTure/cangpinmj_bg', '10017', '', '188', 'Tàng Phẩm|WorldCup', ''),
    ('Giang Hồ Bách Thị', '1030_1', A + 'JiangHu/_ResStatic/Texture/jhbs_bj', '10021 10022', '', '', 'Giang Hồ|Phường Thị|Tào Vận', ''),
    ('Binh Gia Chí Bảo', '1151', A + 'BJZB/_ResStatic/Texture/bjzb_bg', '10018', '', '', 'Binh Gia', ''),
    ('Bát Trận Huyền Đồ', '1151', A + 'BaZhenTu/_ResStatic/Texture/bazhenxt_bg', '10019', '', '', 'Bát Trận', ''),
    ('Bí Hạp Tỏa Sáng', '1151', A + 'BaoWu/_ResStatic/Texture/bwqf_bg', '10020', '', '', 'Bí Hạp', ''),
    ('Lễ Hội Mùa Xuân', '1006_1', A + 'ActivityNewYear/ActivityNewYearOne/TexTure/xinchun_BJ2', '10012 10013 10014', '', '', 'Mùa Xuân|Xuân Mới|Hàng Tết|Trừ Họa|Niên Thú|Tân Xuân|Lễ kỷ niệm nửa năm|Gói Bánh|Tưng Bừng|Cầu Phúc Mùa Thu|Trung Thu|Ngày Lễ', ''),
    ('Mừng Sinh Nhật', '1020_1', A + 'Anniversary/_ResStatic/Texture/yizhounian_bg', '10035 10036 10037 10038', '', '', 'Sinh Nhật', ''),
    ('Mừng Giáng Sinh', '1006_5', A + 'ActivityNewYear_Christmas/ActivityNewYearOne/Texture/xinchun_BJ2_Christmas', '', '', '', 'Giáng Sinh', ''),
    ('Vấn Đỉnh Hành Trình Mới', '1040_1', A + 'Anniversary/_ResStatic/Texture/znqd_BJ1', '10041 10045', '', '', 'Vấn Đỉnh|Học Phủ|Tụ Bảo|Thiên Thu|Quế Nguyệt|Văn Thao', '126'),
    ('Đại Lễ 1.5', '1006_2', A + 'ActivityNewYear_DuanWu/Main/Texture/xinchun_BJ2_DuanWu', '', '', '', 'Đoan Ngọ|1\\.5|Quân Cơ|Kho Báu Xa Cơ|Anh Hùng Thiếu Niên|Mây Ngàn', ''),
    ('Phong Vân Tế Hội', '1017', A + 'JointService/_ResStatic/Texture/hefu_bg', '10016', '', '', 'Phong Vân', ''),
    ('Hợp tác Mục Thần Ký', '1152', A + 'MuShenJi/_ResStatic/Texture/mushen_bg1', '99999', '', '', 'Thạch Quật|Mục Thần', ''),
    ('Dao Đài Linh Giám', '1011_1', NENCHUNG, '', '', '', 'Dao Đài', ''),
    ('Sự Kiện Trang Phục', '18', L_ + 'QunYingXianLi/_ResStatic/Texture/qunyingjiyu_bg', '10001 20001', '', '', 'Trang Phục', ''),
    ('Sự kiện khác', '2', NENCHUNG, '', '', '', '.', ''),
]
BANG_VP = {'6': 'Item_HeroPieces', '8': 'equip_Equip', '9': 'Item_BeastPieces', '19': 'Item_WarpathPieces', '26': 'TigerPendant_TigerPendant', '52': 'Item_WraithsPieces', '58': 'Item_StratagemPieces', '76': 'EmperorSeal_seal', '82': 'Emperor_Emperor'}


def _chu(s):
    if not s or s == '0':
        return ''
    s = re.sub(r'(?<=\w)(?:<[^>]+>)+(?=\w)', ' ', str(s).replace('√', ','))      # chữ tô màu trong game hay viết liền, bỏ thẻ màu thì phải trả lại khoảng trắng
    return re.sub(r'<[^>]+>', '', s).replace(' ,', ',').strip()


def _so(s, m=0):
    try:
        return int(s)
    except (TypeError, ValueError):
        return m


# nền riêng của đợt, theo tên võ tướng, thần thú hoặc yêu linh của đợt đó
NENDOT = [(a, A + b) for a, b in (
    ('Tôn Quyền', 'EidolonHero_SunQuan/_ResStatic/Texture/lingsunquan_bg'), ('Vương Nguyên Cơ', 'EidolonHero_WangYuanJi/_ResStatic/Texture/wyj_lxmr_bg'), ('Trương Phi', 'EidolonHero_ZhangFei/_ResStatic/Texture/mzf_bg'),
    ('Mã Vân Lộc', 'WuSheng_MaYunLu/_ResStatic/Texture/mayunlu_bg'), ('Tư Mã Ý', 'WuSheng_SiMaYi/_ResStatic/Texture/simayi_bj'), ('Gia Cát Lượng', 'WuSheng_ZhuGeLiang/_ResStatic/Texture/shenzhuge_bg'), ('Tần Mục', 'MuShenJi/_ResStatic/Texture/mushen_bg1'),
    ('Cửu Sắc Lộc', 'TotemNew_JiuSeLu/_ResStatic/Texture/jiuselu_beijing'), ('Lục Ngô', 'TotemNew_LuWu/_ResStatic/Texture/luwu_tanxian_bg'), ('Ma Viên', 'TotemNew_MoYuan/_ResStatic/Texture/shenshou_moyuan_tanxianbg'),
    ('Niên Thú', 'TotemNew_NianShou/_ResStatic/Texture/jiuselu_taizibg'), ('Thao Thiết', 'TotemNew_TaoTie/_ResStatic/Texture/luwu_tanxian_bg'), ('Tỳ Hưu', 'Totem_PiXiu/_ResStatic/Texture/shenshou_pipiu_tanxianbg'),
    ('Thụy Lân', 'Totem_RuiLin/_ResStatic/Texture/shenshou_she_zhbg'), ('Tương Liễu', 'Totem_XiangLiu/_ResStatic/Texture/xiangliu_bg'), ('Quỳ Ngưu', 'Totem/_ResStatic/Texture/shenshou_niu_tanxianbg'), ('Tất Phương', 'TotemNew/_ResStatic/Texture/bifangzhaohuan_bg'),
    ('Mị Hồ|Mị Cốt', 'ActivityMengPo_MeiHu/_ResStatic/Texture/meihu_bg'))]


class SuKienMixin(MayChuMixin):

    def _sk_hang(self, b):
        return hang(self.T, b) if b in self.T else ()

    def sk_su_kien(self):
        try:
            self._sk_build()
        except (KeyError, IndexError, ValueError) as e:
            import traceback
            traceback.print_exc()
            print('Sự kiện không dựng được:', repr(e)[:150], flush=True)

    # ── vật phẩm ──
    def _sk_hinh(self, *ds):
        """Hình đầu tiên có trong gói của game; hai gói Activity không nằm trong self.anh nên dò riêng."""
        if not hasattr(self, '_sk_goi'):
            self._sk_goi = {b + ':' + p for b in ('Activity', 'ActivityLocal') for p, t in self.tep.get(b, ()) if t == 'cc.Texture2D'}
        for p in ds:
            if p and p in self._sk_goi:
                return ['tex', p]
            if p and p in self.anh:
                return self.tex(p)
        return None

    def _sk_nut(self, *ds):
        if not hasattr(self, '_sk_nutb'):
            self._sk_nutb = {}
            for p in sorted(self.anh):
                m = re.search(r'/huodong_stencil_(\w+)$', p)
                if m and 'Banner' not in p:
                    self._sk_nutb.setdefault(m[1], p)
        return next((self.tex(self._sk_nutb[x]) for x in ds if x in self._sk_nutb), None)

    def _sk_vp(self, loai, ma):
        """Số thứ tự của vật phẩm trong bảng chung của trang; bảng chung giữ [tên, hình, phẩm chất]."""
        k = (loai, ma)
        if k in self._vpi:
            return self._vpi[k]
        r, hinh = None, None
        if loai == '7':
            r = self._vpb['Hero_HeroBase'].get(ma)
            if r:
                self._vpl.append(['Thẻ %s %s sao' % (_chu(r['name']), r['star']), self._sk_hinh('Hero/HeroHead/hero_head_' + ma[:-1] + '0', 'Hero/HeroHead/hero_head_' + ma[:-2] + '00'), 5])
        else:
            r = (self._vpb[BANG_VP[loai]].get(ma) if loai in BANG_VP else None) or self._vpb['Item_ItemBase'].get(ma) or next((b[ma] for b in self._vpb.values() if ma in b), None)
            if r:
                ten, ic = _chu(r['name']), r.get('icon') or ma
                if loai in ('6', '9', '52', '58', '82') and not ten.startswith('Mảnh'):
                    ten = 'Mảnh ' + ten
                if loai in ('13', '14') and not ten.startswith('Khung'):       # một bộ trang phục có khung avatar, khung chat cùng tên
                    ten = ('Khung avatar ' if loai == '13' else 'Khung chat ') + ten
                if loai in BANG_VP and ic != ma:                                 # game điền tạm một hình cho hàng loạt món (91 mảnh tướng cùng ghi hình Mã Lương): bỏ, thà trống còn hơn sai hình
                    if loai not in self._vpc:
                        self._vpc[loai] = Counter(x.get('icon') for x in self._vpb[BANG_VP[loai]].values())
                    if self._vpc[loai][ic] >= 10:
                        ic = ma
                hinh = self._sk_hinh(*['Hero/HeroHead/hero_head_' + ma] * (loai == '6'), 'Item/ItemIcon/item_icon_' + ic, 'Item/ItemIcon/item_icon_' + ma)
                if not hinh:                                                     # khung và trang phục: hình ghi ở bảng trang phục của game
                    t = next((x for x in self._sk_theo('Dress_Dress', 'id')[ma] + self._sk_theo('Dress_Role_skin', 'id')[ma]), {})
                    hinh = self._sk_hinh(*['Item/ItemIcon/item_icon_' + x for x in (t.get('icon'),) if x], *['Hero/HeroHead/hero_head_' + x for x in (t.get('headIcon'), t.get('headIcon_m'), t.get('head_m')) if x])
                self._vpl.append([ten, hinh, _so(r.get('show_quality') or r.get('quality'), 1)])
        if not r:
            r = next((x for L in self._sk_b['WishRecruit_WishRecruit'].values() for x in L if x['heroid'].startswith(loai + ':' + ma + ':')), None)
            if not r:
                self._vpt.add(':'.join(k))
            self._vpl.append([_chu(r['name']) if r else 'Khung avatar mới' if loai == '13' else 'Vật phẩm mã ' + ma, self._sk_hinh('Item/ItemIcon/item_icon_' + ma, *['JadeSeal:' + x.split(':', 1)[-1] for x in self.anh if r and x.endswith('_' + r['hero'])]), 5 if r else 0])
        v = self._vpl[-1]
        if not v[1]:                                                          # mượn hình của trang cùng tên trong wiki (cẩm nang, thần thú...)
            if not hasattr(self, '_sk_ten'):
                self._sk_ten = {}
                for t in self.the.values():
                    h = next((x['f'] for n in ('Chân dung', 'Mảnh', 'Biểu tượng', '') for x in t['hinh'] if x['ten'] == n), None)
                    if h:
                        self._sk_ten.setdefault(t['ten'].lower(), h)
            v[1] = self._sk_ten.get(v[0].lower()) or self._sk_ten.get(re.sub('^(?:Mảnh|Cẩm Nang) ', '', v[0]).lower())
        self._vpi[k] = len(self._vpl) - 1
        return self._vpi[k]

    def _sk_qua(self, s):
        """'2:110033:50#...' -> [[số thứ tự vật phẩm, số lượng]]."""
        o = []
        for p in str(s or '').split('#'):
            p = p.split(':')
            if len(p) >= 3 and p[2].isdigit() and int(p[2]):
                o.append([self._sk_vp(p[0], p[1]), int(p[2])])
        return o

    def _sk_reward(self, s):
        return ', '.join('%s ×%s' % (self._vpl[i][0], format(n, ',').replace(',', '.')) for i, n in self._sk_qua(s))

    # ── luật gốc ──
    def _sk_luat(self, nhom):
        o = []
        for g in nhom:
            for r in self._sk_lb.get(g, ()):
                dong = [x.strip() for x in _chu(r['content']).split('&') if x.strip()]
                if dong:
                    o.append([_chu(r['subtitle']) or _chu(r['title']), dong])
        return o

    # ── bảng quay ──
    def _sk_quay(self, a, nguon, ten):
        """Khối quay của hoạt động `a`: giải và trọng số lấy ở Drop_lottery, Drop_card hoặc Drop_DropGroup; giá và mốc bảo hiểm lấy ở bảng biến của hoạt động."""
        v = self._sk_bien.get(a, {})
        R = next((self._sk_b['Drop_lottery'][x] for x in nguon if self._sk_b['Drop_lottery'].get(x)), [])
        the = [] if R else next((self._sk_b['Drop_card'][x] for x in nguon + ([str(int(a) + 0)] if a.isdigit() else []) if self._sk_b['Drop_card'].get(x)), [])
        nhom = [] if R or the else next((self._sk_b['Drop_DropGroup'][x] for x in nguon if self._sk_b['Drop_DropGroup'].get(x)), [])
        lay = lambda *t: next((v[x] for x in t if v.get(x)), '')
        bh = _so(lay('kuiniu_zhaohuan_baodi', 'jinnang_baodi', 'baizhuyaxi_baodi1', 'longjibaozang_baodi'))
        giai, vong, rieng = [], defaultdict(list), []
        cho = '0'
        for r in R or the:
            lon = r['awards'] == '0'
            b = (r.get('big_prize') or '0').split('#')
            if len(b) == 2:
                lon = True
            if r['id'] == v.get('drop_grand_award'):
                lon = True
            q = self._sk_qua(r['awards'])
            giai.append([q[0][0] if q else -1, q[0][1] if q else 1, _so(r['weight']), int(lon), _chu(r['awards_name']) if not q else ''])
            rieng.append(_so(b[1]) if len(b) == 2 and _so(b[1]) < 1000 else 0)
            vong[(r.get('Round') or '0') if (r.get('turn') or '0') == '0' else r['turn']].append(giai[-1] + [_so(r.get('awards_number'), 1) or 1])
        if nhom:
            tg = sum(_so(g['Weight']) for g in nhom)
            for g in nhom:
                L = [x for x in self._sk_b['Drop_DropGroupAwards'].get(g['GroupId'], []) if _so(x['Weight'])]
                t = sum(_so(x['Weight']) for x in L)
                lon = _so(g.get('MustOut'))
                bh = bh or lon
                for x in L:
                    q = self._sk_qua(x['Awards'])
                    if q:
                        giai.append([q[0][0], q[0][1], round(_so(g['Weight']) / tg * _so(x['Weight']) / t * 1e6), int(bool(lon)), ''])
        if not giai:
            return None
        o = dict(k='quay', ten=ten, giai=giai)
        buoc = self._sk_qua('#'.join(v.get('kuiniu_hanshu_cost%d' % i, '') for i in range(1, 11))) or self._sk_qua_0(v.get('lucky_draw_cost', ''))
        if buoc or v.get('Extract_consumption'):                               # rút không hoàn lại: hết vòng này mới sang vòng sau
            o.update(kieu='het', vong=[vong[x] for x in sorted(vong, key=_so)], giai=[])
            o['buoc'] = buoc or [[-1, _so(x.split('_')[1])] for x in v['Extract_consumption'].split('#')]
            return o
        ve = self._sk_qua(lay('WishRecruit_jsqx_cost', 'raffle_item_cost', 'item_recruit_cost', 'LuckyMarbles_per', 'longjibaozang_cost'))
        ngoc = self._sk_qua(lay('WishRecruit_jsqx_goldcost', 'raffle_pay_cost'))
        o.update(kieu='bt', ve=ve[0] if ve else None, free=_so(lay('WishRecruit_jsqx_free', 'number_of_raffle_free', 'free_recruit_cnt')), ngoc=ngoc[0] if ngoc else None, ngocn=_so(lay('WishRecruit_jsqx_gold', 'number_of_raffle_pay')))
        chon, thay = [], set()                                                # giải tâm nguyện: người chơi tự chọn trong danh sách của game
        for r in self._sk_b['WishRecruit_WishRecruit'].get(a, []):
            q = self._sk_qua(r['heroid'])
            if q and r['heroid'] not in thay and any(g[0] < 0 for g in giai):
                thay.add(r['heroid'])
                chon.append([q[0][0], q[0][1], 0 if a == '407001' else _so(r['times'])])
        if v.get('baizhuyaxi1'):
            chon = [[i, n, 0] for i, n in self._sk_qua(v['baizhuyaxi1'])]
        if chon:
            o['chon'] = chon
        if any(rieng):
            bh = min(x for x in rieng if x)
            for g, x, r in zip(giai, rieng, R):
                if g[3] and x != bh and r['awards'] != '0':                    # giải lớn phụ: đếm bảo hiểm riêng, 50000 trong dữ liệu coi như không có
                    g[3] = 2
                    g.append(x)
        if bh and any(g[3] for g in giai):
            o['bh'] = bh
        return o

    def _sk_qua_0(self, s):
        """Như _sk_qua nhưng giữ cả lượt giá 0 (lượt đầu miễn phí)."""
        return [[self._sk_vp(*p.split(':')[:2]), int(p.split(':')[2])] for p in s.split('#') if p.count(':') == 2]

    def _sk_gia(self, pay, item=''):
        q = self._sk_qua(item)
        if q:
            return '%s %s' % (format(q[0][1], ',').replace(',', '.'), self._vpl[q[0][0]][0])
        r = self._sk_nap.get(pay)
        if not r:
            return 'Miễn phí' if str(item).endswith(':0') else ''
        return 'Miễn phí' if _so(r['rmb']) == 0 else r['rmb'] + ' NP'

    # ── các khối danh sách của một hoạt động ──
    def _sk_khoi(self, a, d):
        ma = [x for x in dict.fromkeys([a, d.get('task'), d.get('charge'), d.get('bonus'), d.get('drop'), d.get('rankreward')]) if x and x != '0']
        B, o = self._sk_b, []

        def ds(ten, nut, nhom):
            nhom = [[n, L] for n, L in nhom if L]
            if nhom:
                o.append(dict(k='ds', ten=ten, nut=nut, nhom=nhom))
        q = self._sk_quay(a, [x for x in (a, d.get('drop')) if x], '')
        if q:
            o.append(q)
        lay = lambda b, *c: next((B[b][x] for x in c or ma if B[b].get(x)), [])
        g = defaultdict(list)
        for r in lay('Activity_Progress', a):
            g[''].append(['Mốc %s' % r['Progressx'], self._sk_qua(r['Awards']), '', _so(r['Progressx'])])
        ds('Mốc thưởng', 'Nhận', g.items())
        v = self._sk_bien.get(a, {})
        ds('Mức nạp ít nhất để vào bảng', '', [['', [['Hạng ' + x.split(':')[0], [], x.split(':')[1] + ' NP'] for x in v.get('charge_min', '').split('#') if ':' in x]]])
        qua = [['Thưởng lời nhắn của tôi', v.get('qunyingjiyu_wdjy_award')], ['Thưởng lời nhắn của nhà phát triển', v.get('qunyingjiyu_chjy_awards')], ['Quà Tốt Đăng Nhập', v.get('qunyingxianli_award1')],
               ['Quà Tốt Đặt Hẹn', v.get('qunyingxianli_award2')], ['Trực tuyến 30 phút', v.get('qunyingxianli_award3')], ['Đạt đến cấp 30', v.get('qunyingxianli_award4')]]
        ds('Quà', 'Nhận', [['', [[n, self._sk_qua(x), ''] for n, x in qua if x]]])
        ds('Thưởng lớn vòng', 'Nhận', [['', [['Làm hết nhiệm vụ vòng %d' % i, self._sk_qua(v['awards_turn%d' % i]), ''] for i in range(1, 11) if v.get('awards_turn%d' % i)]]])
        ruong = lay('CrazyBox_BoxContent', a)
        ds('Mở rương', 'Mở', [['', [[_chu(r['name']), self._sk_qua(r['content']), ''] for r in ruong]]])
        them = defaultdict(dict)
        for r in lay('CrazyBox_BoxAdditionAwards', a):
            them[r['itemid']][r['level']] = self._sk_qua(r['awards'])
        ds('Quà cộng thêm theo cấp rương', '', [['Cấp %s%s' % (r['level'], ' · lên cấp tiếp cần ' + self._sk_gia('', r['cost']) if self._sk_qua(r['cost']) else ''), [[_chu(x['name']), them[x['itemid']].get(r['level'], []), ''] for x in ruong if them[x['itemid']].get(r['level'])]] for r in lay('CrazyBox_BoxIncome', a)])
        g = defaultdict(list)
        for r in lay('Task_RankingTask', a):
            g['Vòng ' + r['phase'] if len({x['phase'] for x in lay('Task_RankingTask', a)}) > 1 else ''].append([_chu(r['name']), self._sk_qua(r['award']), ''])
        ds('Nhiệm vụ', 'Nhận', g.items())
        for r in lay('Charge_BattlePass', a):
            if 'Đông Ấm' in r['name'] or r['name'].startswith('Thần Thú'):      # dùng chung mã nhưng là chiến lệnh của sự kiện khác
                continue
            L = B['Task_BattlePassTask'].get(r['id'], [])
            ds(_chu(r['name']), 'Nhận', [['Miễn phí', [[_chu(x['name']), self._sk_qua(x['free']), ''] for x in L if self._sk_qua(x['free'])]], ['Mua chiến lệnh' + (' · ' + self._sk_gia(r['payid']) if self._sk_gia(r['payid']) else ''), [['Nhận ngay khi mua', self._sk_qua(r['award']), '']] + [[_chu(x['name']), self._sk_qua(x['Paid']), ''] for x in L if self._sk_qua(x['Paid'])]]])
        L = [B['Charge_SkinGifts'][x][0] for x in dict.fromkeys(r['skingifts_id'] for r in lay('WishRecruit_WishRecruitSkin', a)) if B['Charge_SkinGifts'].get(x)]
        ds('Trang phục bán lần lượt theo kỳ', 'Mua', [['', [[_chu(r['skin_word']) or _chu(r['name']), self._sk_qua(r['award2'] + '#' + r['fixed_award']), self._sk_gia(r['pay_id']) or r['money'] + ' NP', 0, _so(r['limit']), 'Chọn thêm %s trong: %s' % (v.get('fixed_reward_number', '4') + ' món', ', '.join('%s ×%d' % (self._vpl[i][0], n) for i, n in self._sk_qua(r['optional_award'])))] for r in L]]])
        ds('Điểm danh', 'Nhận', [['', [['Ngày ' + r['dayIdx'], self._sk_qua(r['Awards']), ''] for r in lay('Activity_SignIn', a)]]])
        g = defaultdict(list)
        T = lay('Task_ActivityTask', *[x for x in (a, d.get('task')) if x])
        ky = {r['phase'] for r in T}
        for r in T:
            n = r['period'].split('_')
            nhan = ' · '.join(x for x in ('Kỳ ' + r['phase'] if len(ky) > 1 else '', 'Ngày ' + n[0] if len(n) == 2 else '') if x)
            g[nhan].append([_chu(r['name']), self._sk_qua(r['award']), ''])
        ds('Nhiệm vụ', 'Nhận', g.items())
        g = defaultdict(list)
        for r in lay('Task_LimitTask', a):
            g['Kỳ %s · %s' % (r['period'], _chu(r['name']))].append([_chu(r['desc']), self._sk_qua(r['award']), ''])
        if not T:
            ds('Nhiệm vụ', 'Nhận', g.items())
        g = defaultdict(list)
        for r in lay('Task_HreoArrive', a):
            q = self._sk_qua('6:%s:1' % r['heroId'])
            g[self._vpl[q[0][0]][0].replace('Mảnh ', '')].append([_chu(r['desc']) or _chu(r['name']), self._sk_qua(r['reward']), ''])
        ds('Nhiệm vụ', 'Nhận', g.items())
        for b, ten in (('WishRecruit_WishTask', 'Mốc tăng sao'), ('Bonus_activityfree', 'Mốc tăng sao')):
            ds(ten, 'Nhận', [['', [['Mốc %s' % r['cost'], self._sk_qua(r['free']), ''] for r in lay(b, a)]]])
        g = defaultdict(list)
        for r in lay('WishRecruit_Week', *[x for x in (a, d.get('charge')) if x]):
            n = [self._sk_qua(x) for x in r['award7'].split('#')]
            g[(_chu(r['name']) + (' · kỳ ' + r['period'] if _so(r['period']) > 1 else '')) + (' · ' + self._sk_gia(r['pay_id']) if self._sk_gia(r['pay_id']) else '')] = [['Ngày %d' % (i + 1), x, ''] for i, x in enumerate(n) if x]
        thay = {}
        for n, L in g.items():
            thay.setdefault(repr(L), (n.replace(' · kỳ ' + n.split(' · kỳ ')[-1].split(' · ')[0], '') if ' · kỳ ' in n else n, L))
        ds('Thẻ tuần', 'Nhận', thay.values())
        g = defaultdict(list)
        for r in sorted(lay('Charge_ActivityGifts', *[x for x in ma if x != d.get('task')], *[x for x in (d.get('para') or '').split('#') if x.isdigit() and len(x) > 5]), key=lambda r: (_so(r.get('Open_day')), _so(r['sort']))):
            han = _so(r['limit'])
            g['Ngày ' + r['Open_day'] if _so(r.get('Open_day')) else ''].append([_chu(r['name']), self._sk_qua(r['award_show']), self._sk_gia(r['pay_id'], r['item']), 0, han if 0 < han < 99 else 0])
        ds('Gói', 'Mua', g.items())
        g = defaultdict(list)
        E = lay('Bonus_exchange') or lay('Bonus_activityexchange')
        ky = {r['actualperiod'] for r in E}
        for r in sorted(E, key=lambda r: _so(r['sort'])):
            han, x = _so(r['limit']), self._sk_qua(r['reward'])
            if x:
                g['Kỳ ' + r['actualperiod'] if len(ky) > 1 else ''].append([self._vpl[x[0][0]][0], x, self._sk_gia('', r['item']) or 'Miễn phí', 0, han if 0 < han < 99 else 0])
        ds('Đổi thưởng', 'Đổi', sorted(g.items()))
        g = defaultdict(list)
        for r in lay('Ranking_activityreward', *[x for x in (a, d.get('rankreward')) if x]):
            m = r['rank'].split('_')
            g['Vòng ' + r['round'] if _so(r.get('round'), 1) > 1 else ''].append(['Hạng ' + (m[0] if m[0] == m[-1] else '–'.join(m)), self._sk_qua(r['awards']), ''])
        ds('Xếp hạng', '', g.items())
        g = defaultdict(list)
        for r in lay('WishRecruit_GiftWish', a):
            q = self._sk_qua(r['award'])
            g[''].append([_chu(r['describe']) + (' · ' + _chu(r['word_dsc']) if _chu(r['word_dsc']) else ''), q, ''])
        ds('Chọn quà tâm nguyện', 'Chọn', g.items())
        ds('Gói Chúa Công', 'Mua', [['', [[_chu(r['name']), self._sk_qua(r['award']), self._sk_gia(r['pay_id']), 0, _so(r['limit'])] for r in lay('WishRecruit_RoleGift', a)]]])
        self._sk_them(a, ds)
        return o

    def _sk_theo(self, b, c):
        """Các dòng của bảng `b` chia theo cột `c`, nhớ lại để khỏi đọc nhiều lần."""
        n = self.__dict__.setdefault('_sk_nho', {})
        if (b, c) not in n:
            g = n[b, c] = defaultdict(list)
            for r in self._sk_hang(b):
                g[r.get(c) or ''].append(r)
        return n[b, c]

    def _sk_them(self, a, ds):
        """Các bảng ít gặp: đua nạp, mốc sát thương, đổi điểm, chém hoa quả, tỉ lệ rương, nhiệm vụ tập kết."""
        g = defaultdict(list)
        for r in self._sk_theo('Ranking_Charge', 'activityid')[a]:
            m = r['rank_ap'].split('_')
            g['Ngày ' + r['day']].append(['Hạng ' + (m[0] if m[0] == m[-1] else '–'.join(m)), self._sk_qua(r['award']), ''])
        ds('Xếp hạng nạp', '', g.items())
        g = defaultdict(list)
        for r in self._sk_theo('Task_ValkyrieTask', 'activityid')[a]:
            m = [format(_so(x), ',').replace(',', '.') for x in r['cost'].split('_')]
            g['Vòng ' + r['round'] if _so(r.get('round')) else ''].append(['%s: %s' % (_chu(r['des']), ' – '.join(m)), self._sk_qua(r['awards']), ''])
        ds('Thưởng theo sát thương', 'Nhận', g.items())
        ds('Mốc đổi thưởng', 'Nhận', [['', [['Đủ ' + self._sk_reward(r['task_lev']), self._sk_qua(r['award']), ''] for r in self._sk_theo('Task_Luckyawards', 'activity_mapping')[a]]]])
        ds('Điểm từng loại', '', [['', [[_chu(r['awards_name']), [], ('+' if _so(r['awards']) >= 0 else '') + r['awards'] + ' điểm'] for r in self._sk_theo('Drop_fruitninja', 'type')[a] if _so(r['awards'])]]])
        for b in ('CrazyBox_EquipProbability', 'CrazyBox_JadeProbability'):
            L = self._sk_theo(b, 'activityid')[a]
            ds('Tỉ lệ mở rương', '', [['Rương cấp %d' % i, [[_chu(r['name']), [], r['lev%d' % i].replace('.', ',') + '%'] for r in L if r.get('lev%d' % i) not in (None, '', '0')]] for i in range(1, 21)])
        b = {'407003': 'Task_ReviewsTask', '407004': 'Task_GreatSoldier', '407005': 'Task_MythicalAnimals'}.get(a)
        if b:
            g, nhan = defaultdict(list), {}
            for r in self._sk_hang(b):
                n = _chu(r.get('desc') or r['name'])
                nhan.setdefault(r['type'], re.sub(r'\d[\d.]*', 'N', n, count=1))
                g[nhan[r['type']]].append([n, self._sk_qua(r.get('task_reward') or r.get('award')), ''])
            ds('Nhiệm vụ', 'Nhận', g.items())

    def _sk_dk(self, r):
        mo = {'3': 'Mở ngày thứ %s của server', '4': 'Sự kiện lặp lại, mốc mở %s', '5': 'Hằng tháng, từ ngày %s'}.get(r['OpenType'], 'Mốc mở %s') % r['OpenTime']
        cap = 'cần cấp %s' % r['RoleLevel']
        if r['OpenTime'] == '999' or r['RoleLevel'] == '999':
            return 'Đang tắt trong dữ liệu game · kéo dài %s ngày' % r['Duration']
        return '%s · kéo dài %s ngày · %s' % (mo, r['Duration'], cap)

    # ── sự kiện cố định ──
    def _sk_co_dinh(self):
        ct = {r['id']: r for r in hang(self.T, 'Activity_ActivityDetail')}
        nh = {}
        for r in hang(self.T, 'Activity_Activity'):
            if r.get('Stencilname'):
                nh.setdefault(_chu(r['Stencilname']), {}).setdefault((r['StencilID'], r['OpenTime']), []).append(r)
        o = []
        for ten, dots in nh.items():
            D = []
            for i, L in enumerate(dots.values()):
                L.sort(key=lambda r: _so(r['Entrance']))
                r0, tab, mau = L[0], [], L[0]['Stencil']
                for r in L:
                    d = ct.get(r['id'], {})
                    n = _chu(r['ActivityName'])
                    luat = self._sk_luat([x for x in (d.get('Desc') or '').split('#') if x and x != '0'] or LUAT_TEN.get(n, '175' if n.startswith('Thí Luyện ') and r['Stencil'] == '22' else '').split())
                    if n == 'Thần Thú Giáng Lâm' and r['Stencil'] != '15':      # thẻ đua top cùng tên, luật khác
                        luat = self._sk_luat(['134'])
                    if n == 'Gói Trợ Lực' and r['Stencil'] == '16':
                        luat = []
                    if r['Stencil'] == '16':                                  # luật Võ Thánh chia sẵn năm phần theo đúng thứ tự năm thẻ
                        luat = self._sk_luat(['147'])[_so(r['Entrance']) - 1:_so(r['Entrance'])]
                    tab.append(dict(ten=_chu(r['ActivityName']), slogan=_chu(r['Slogan']), luat=luat, khoi=self._sk_khoi(r['id'], d)))
                D.append(dict(ten='Đợt %d' % (i + 1), dk=self._sk_dk(r0), ma=[r['id'] for r in L], tab=tab,
                              nen=self._sk_hinh(NENTEN.get(ten), NENSK.get(mau), NENCHUNG), bn=self._sk_hinh(*[g + BN + 'banner' + x for x in [r['id'] for r in L] for g in (A + '_Common', L_ + 'Common')])))
            o.append(dict(ten=ten, ic=self._sk_nut(mau, {'3': '1003_1', '4': '1002_1', '6': '1002_3', '8': '1013_5', '9': '1003_2', '15': '10', '16': '1003_1', '17': '2', '29': '14', '50': '10', '51': '11', '52': '12', '53': '13', '54': '14'}.get(mau, '2')), dot=D))
        return o

    # ── sự kiện do máy chủ gửi ──
    def _sk_may_chu(self, co):
        """Tên đợt, vé, thư thu hồi, gói nạp là của game; bảng quay mượn sự kiện cùng loại có trong dữ liệu và ghi rõ là mượn."""
        dot = {}
        for ma, ve, sk in self.ve():
            sk = sk.split(' (')[0].replace(' kỳ này', '')
            dot.setdefault(sk.lower(), dict(ten=sk, ve=[], thu=[]))['ve'].append(str(ma))
        for r in hang(self.T, 'Mail_Mail'):
            m = re.search(r'(?:Sự kiện|Hoạt động|sự kiện|hoạt động) (.+?) (?:kỳ này |lần này )?đã kết thúc', _chu(r['content']))
            if m and len(m[1]) < 40 and m[1] not in ('hạn giờ', 'võ tướng', 'Yêu Linh') and not re.search(r'[\u4e00-\u9fff]', _chu(r['title'])):
                e = dot.setdefault(m[1].lower(), dict(ten=m[1], ve=[], thu=[]))
                e['thu'].append([_chu(r['title']), _chu(r['content'])])
        mon = {t['sukien'].lower(): t for t in self.the.values() if t.get('sukien')}
        for k, e in dot.items():
            t = mon.get(k) or mon.get(k.replace('uỵ', 'ụy'))
            if t:
                e.update(lk=t['khoa'], loai=t['loai'], mo=bool(t['hien']), mt=t['ten'], hinh=t['hinh'][0]['f'] if t['hinh'] else None)
        nap = defaultdict(list)
        for r in self._sk_nap.values():
            nap[r['type']].append(r)
        xh = {r['id']: r for r in hang(self.T, 'Ranking_ranking')}
        codinh = {t['ten'].lower() for t in co} | {t['ten'].lower() for e in co for d in e['dot'] for t in d['tab']}
        dung, o = set(), []
        for ten, ic, nen, gois, muon, luat, mau, bxh in MAYCHU:
            D = []
            for k, e in dot.items():
                if k in dung or k in codinh and k != ten.lower():
                    continue
                hop = False
                for m in re.split(r'\|(?![^(]*\))', mau):
                    hop = hop or (e.get('loai') == m[1:] if m[0] == '@' else any(re.search(m[1:], self._vpb['Item_ItemBase'][x]['name']) for x in e['ve']) if m[0] == '#' else bool(re.search(m, e['ten'], re.I)))
                if hop and not (e.get('loai') and '@' in mau and '@' + e['loai'] not in mau and ten != 'Sự kiện khác'):
                    dung.add(k)
                    ds = [[_chu(self._vpb['Item_ItemBase'][x]['name']), [[self._sk_vp('98', x), 1]], '', 0, 0, _chu(self._vpb['Item_ItemBase'][x]['desc'])] for x in e['ve']]
                    khoi = [dict(k='gioi', hinh=e.get('hinh'), lk=e.get('lk'), ten=e.get('mt', ''), mo=e.get('mo'))] if e.get('lk') else []
                    if ds:
                        khoi.append(dict(k='ds', ten='Vật phẩm của đợt này', nut='', nhom=[['', ds]]))
                    if e['thu']:
                        khoi.append(dict(k='thu', ten='Thư game gửi khi kết thúc', ds=e['thu']))
                    D.append(dict(ten=e['ten'], dk=('Chưa có ngày mở sự kiện' if e['mo'] else 'Chưa mở trong dữ liệu game') if e.get('lk') else '', tt=max([_so(x) for x in e['ve']] or [0]), tab=[dict(ten='Đợt này', khoi=khoi, luat=[])]))
            D.sort(key=lambda d: -d.pop('tt'))
            chung = []
            if muon:
                a = next((x for x in hang(self.T, 'Activity_Activity') if x['id'] == muon), None)
                q = self._sk_quay(muon, [muon], '')
                if a and q:
                    chung.append(dict(ten='Quay thử', luat=[], khoi=[dict(k='chu', chu='Bảng quay dưới đây là của sự kiện cùng loại “%s” có trong dữ liệu game. Giải và tỉ lệ của đợt đang mở do máy chủ gửi, có thể khác.' % _chu(a['Stencilname'])), q]))
            g, thay = defaultdict(list), set()
            for t in gois.split():
                for r in nap.get(t, []):
                    n = _chu(r['name'])
                    if (n, r['rmb']) in thay or re.search(r'[\u4e00-\u9fff]', n) or n.startswith('Thưởng giao diện'):
                        continue
                    thay.add((n, r['rmb']))
                    g[_chu(r['functype']) or 'Khác'].append([n, self._sk_qua(r['reward']) if r['rmb'] == '0' else [], self._sk_gia(r['id'])])
            for L in g.values():
                L.sort(key=lambda x: _so(x[2].split()[0]))
            if g:
                chung.append(dict(ten='Gói nạp', luat=[], khoi=[dict(k='chu', chu='Tên và giá gói lấy từ bảng nạp của game. Ruột từng gói do máy chủ gửi nên không có ở đây.'), dict(k='ds', ten='', nut='', nhom=[[a, b] for a, b in g.items()])]))
            r = xh.get(bxh)
            if r:
                moc = [x.split(':') for x in r['conditions'].split('#') if ':' in x]
                chung.append(dict(ten='Xếp hạng', luat=[], khoi=[dict(k='chu', chu=_chu(r['name']) + '. Muốn đứng hạng dưới đây phải đạt đủ số điểm hoặc số lượt tối thiểu.'),
                                                                  dict(k='ds', ten='', nut='', nhom=[['', [['Hạng ' + a.split('_')[0], [], 'từ ' + b] for a, b in moc]]])]))
            if not D and not chung:
                continue
            mu = next((x for x in hang(self.T, 'Activity_Activity') if x['id'] == muon), None) if muon else None
            L = self._sk_luat(luat.split())
            o.append(dict(ten=ten, ic=self._sk_nut(ic, '2'), nen=self._sk_hinh(nen, NENCHUNG), dot=D or [dict(ten=ten, dk='', tab=[])], chung=chung, luat=L,
                          luatghi='' if not L else 'Luật gốc của sự kiện cùng loại%s trong dữ liệu game.' % (' (%s)' % _chu(mu['Stencilname']) if mu else '')))
        return o

    # ── dựng trang ──
    def _sk_build(self):
        self._vpi, self._vpl, self._vpt, self._vpc = {}, [], set(), {}
        self._vpb = {b: {r['id']: r for r in hang(self.T, b)} for b in ('Item_ItemBase', 'Hero_HeroBase', *BANG_VP.values()) if b in self.T}
        self._sk_nap = {r['id']: r for r in hang(self.T, 'Charge_charge')}
        self._sk_lb = defaultdict(list)
        for r in hang(self.T, 'Text_Instruction'):
            self._sk_lb[r['group']].append(r)
        self._sk_bien = defaultdict(dict)
        for r in hang(self.T, 'General_ActivityVariables'):
            c = list(r.values())
            self._sk_bien[c[2]].setdefault(c[1], c[3])
        self._sk_b = defaultdict(lambda: defaultdict(list))
        for b, c in (('Drop_lottery', 'type'), ('Drop_card', 'type'), ('Drop_DropGroup', 'ActivityId'), ('Drop_DropGroupAwards', 'GroupId'), ('Activity_Progress', 'ActivityId'), ('Activity_SignIn', 'ActivityId'),
                     ('Task_ActivityTask', 'sub'), ('Task_LimitTask', 'activity'), ('Task_HreoArrive', 'activityId'), ('WishRecruit_WishTask', 'activity'), ('Bonus_activityfree', 'activity'), ('WishRecruit_Week', 'activity'),
                     ('Charge_ActivityGifts', 'activity'), ('Bonus_exchange', 'activityid'), ('Bonus_activityexchange', 'sub'), ('Ranking_activityreward', 'activity'), ('WishRecruit_GiftWish', 'activity_id'),
                     ('WishRecruit_RoleGift', 'activity_id'), ('WishRecruit_WishRecruit', 'activity'),
                     ('Task_RankingTask', 'sub'), ('Charge_BattlePass', 'system'), ('Task_BattlePassTask', 'type'), ('CrazyBox_BoxContent', 'activityid'), ('CrazyBox_BoxAdditionAwards', 'activityid'), ('CrazyBox_BoxIncome', 'turn'),
                     ('WishRecruit_WishRecruitSkin', 'activity'), ('Charge_SkinGifts', 'id')):
            for r in hang(self.T, b) if b in self.T else ():
                self._sk_b[b][r[c]].append(r)
        lt, wt = list(hang(self.T, 'Task_LimitTask')), list(hang(self.T, 'Task_Weeklytask'))
        si, bp = list(hang(self.T, 'Bonus_sign_in')), list(hang(self.T, 'Charge_BattlePass'))
        k = []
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
                    'Nhiệm vụ hạn giờ (%d nhóm)' % len(limit_items),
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

        co = self._sk_co_dinh()
        mc = self._sk_may_chu(co)
        self._tn('sukien', 'Sự Kiện', 'Toàn đội', 20, k, [], '%d sự kiện cố định, %d nhóm sự kiện máy chủ' % (len(co), len(mc)), 'Sự kiện dựng lại như trong game: luật, quà, bảng quay, gói.')
        may = self._mt_build(NENDOT)
        self.the['tn:sukien']['gl'] = dict(vp=self._vpl, may=may, nhom=[['Sự kiện cố định', co], ['Sự kiện máy chủ gửi', mc]])
        if self._vpt:
            print('Sự kiện: chưa tra được tên', sorted(self._vpt)[:20], flush=True)
