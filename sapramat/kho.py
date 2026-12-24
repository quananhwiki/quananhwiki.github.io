# -*- coding: utf-8 -*-
"""Kho dữ liệu công khai của game (cấu hình, ảnh, mô hình, giọng nói). Chỉ tải về đọc, không đăng nhập, không chạm tài khoản."""
import csv
import gzip
import io
import json
import os
import re
import struct
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(GOC))
from modules.hero_art import ROOT_URL, UA, VER_HINT, _get, _text, decode_uuid  # noqa: E402

DL = os.path.join(GOC, 'du_lieu')
DT_URL, DT_HINT = 'https://cdn-t023.playserver.vn/card2-update-vi/1.0.0.', 186
LOAI = {'cc.Texture2D': ('png', 'jpg'), 'cc.Asset': ('atlas',), 'sp.SkeletonData': ('bin',), 'cc.AudioClip': ('mp3',)}
import zlib as _zlib


def ghi(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'wb') as f:
        f.write(b if isinstance(b, bytes) else b.encode('utf-8'))
    os.replace(p + '.tmp', p)


def doc(p, mac_dinh=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return mac_dinh


def bang(raw):
    """Tệp cấu hình của game -> {tên bảng: chữ csv}."""
    i, out = 0, {}
    while i < len(raw):
        n = raw[i]
        ten = raw[i + 1:i + 1 + n].decode()
        i += 1 + n
        k, d = raw[i], b''
        i += 1
        for _ in range(k):
            ln = struct.unpack('>I', raw[i:i + 4])[0]
            x = gzip.decompress(raw[i + 4:i + 4 + ln])
            d += (b'\n' if d and not d.endswith(b'\n') and x[:1] not in (b'\r', b'\n') else b'') + x        # đoạn trước không có dấu xuống dòng ở cuối: thiếu thì dòng cuối đoạn này dính dòng đầu đoạn sau
            i += 4 + ln
        out[ten] = d.decode('utf-8', 'replace')
    return out


def hang(T, ten):
    return [r for r in csv.DictReader(io.StringIO(T.get(ten, ''))) if (next(iter(r.values())) or '')[:1].isdigit()]


def giai_bp(raw):
    """Bỏ lớp che beeplay của nhà phát hành: trả về bytes ảnh chuẩn (PNG/JPG) hoặc None."""
    if not raw or raw[:7] != b'beeplay':
        return raw
    d = raw[7:]
    if d[:8] == b'\x89PNG\r\n\x1a\n':
        w_fix = bytes(b ^ 0x44 for b in d[16:20])
        h_fix = bytes(b ^ 0x44 for b in d[20:24])
        ihdr = d[12:16] + w_fix + h_fix + d[24:29]
        crc = struct.pack('>I', _zlib.crc32(ihdr) & 0xffffffff)
        return d[:16] + w_fix + h_fix + d[24:29] + crc + d[33:]
    if d[:4] == b'\x13\xab\xa1\x5c':
        return _giai_astc(d)
    return None


def _giai_astc(d):
    """ASTC -> PNG bytes."""
    try:
        import astc_encoder as ae
        from PIL import Image
    except ImportError:
        return None
    bx, by = d[4], d[5]
    w = d[7] | d[8] << 8 | d[9] << 16
    h = d[10] | d[11] << 8 | d[12] << 16
    if w < 1 or h < 1 or w > 8192 or h > 8192:
        return None
    cfg = ae.ASTCConfig(ae.ASTCProfile.LDR_SRGB, bx, by)
    ctx = ae.ASTCContext(cfg)
    R, G, B, A = ae.ASTCSwizzleComponentSelector.R, ae.ASTCSwizzleComponentSelector.G, ae.ASTCSwizzleComponentSelector.B, ae.ASTCSwizzleComponentSelector.A
    out = ae.ASTCImage(ae.ASTCType.U8, w, h, 1)
    ctx.decompress(d[16:], out, ae.ASTCSwizzle(R, G, B, A))
    im = Image.frombytes('RGBA', (w, h), bytes(out.data))
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def lay_ben(url, cho=20):
    """Tải có thử lại: mạng chập chờn thì thử 3 lần, tệp không có (404) thì báo ngay."""
    for lan in range(3):
        try:
            return _get(url, min(cho, 20))
        except urllib.error.HTTPError as e:
            if e.code < 500 or lan == 2:
                raise
        except Exception:
            if lan == 2:
                raise
        time.sleep(1 + lan)


def luc_dang(url):
    """Lúc tệp được đưa lên máy chủ; 0 nếu không có tệp. Lỗi mạng thì thử lại rồi báo."""
    for lan in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA, method='HEAD'), timeout=15) as r:
                return parsedate_to_datetime(r.headers['Last-Modified']).timestamp()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return 0
            if lan == 2:
                raise
        except Exception:
            if lan == 2:
                raise
        time.sleep(1 + lan)


class Kho:
    def __init__(self, thu_muc=DL, lay=lay_ben):
        self.dir, self.lay, self.goi_, self.vers, self.root, self.dt, self.cua_dt = thu_muc, lay, {}, {}, '', 0, {}

    def tim(self):
        """Tìm bản game mới nhất: máy chủ đánh số thư mục tăng dần, bản cũ vẫn còn nên phải lấy số lớn nhất."""
        dau = int((doc(self.dir + '/kho.json') or {}).get('so', VER_HINT))

        def thu(v):
            root = '%s%d/' % (ROOT_URL, v)
            try:
                m = re.search(r'((?:src/)?settings\.[0-9a-f]+\.js)', _text(self.lay(root + 'index.html')))
                h = m and re.search(r'bundleVers"?\s*:\s*(\{[^}]*\})', _text(self.lay(root + m.group(1))))
                return v, root, json.loads(h.group(1))
            except Exception:
                return None
        with ThreadPoolExecutor(6) as ex:
            ok = [x for x in ex.map(thu, range(dau, dau + 6)) if x]
        if not ok:
            raise RuntimeError('Không kết nối được kho dữ liệu của game.')
        so, self.root, self.vers = max(ok, key=lambda x: x[0])
        dau = int((doc(self.dir + '/kho.json') or {}).get('dt', DT_HINT))
        with ThreadPoolExecutor(8) as ex:                                     # số bản có thể nhảy cóc vài số
            co = [n for n, t in zip(range(dau, dau + 16), ex.map(lambda n: luc_dang('%s%d/hotupdateRes/version.manifest' % (DT_URL, n)), range(dau, dau + 16))) if t]
        if not co:                                                            # không lùi về bản web: dữ liệu sẽ cũ đi và sinh lịch sử sai
            raise RuntimeError('Không kết nối được kho cập nhật của bản điện thoại.')
        self.dt = max(co)
        ghi(self.dir + '/kho.json', json.dumps({'so': so, 'dt': self.dt}))
        return self.vers

    def ke_khai(self):
        """{tệp: mã md5} của bản điện thoại."""
        p = '%s/goi/dt.%d.json' % (self.dir, self.dt)
        d = doc(p)
        if d is None:
            a = json.loads(self.lay('%s%d/hotupdateRes/project.manifest' % (DT_URL, self.dt), 60).decode('utf-8'))['assets']
            d = {k: v['md5'] for k, v in a.items()}
            ghi(p, json.dumps(d))
        return d

    def nhac_dt(self):
        """Giọng nói chỉ bản điện thoại có: {(đường dẫn, loại): (uuid, mã bản)}."""
        p = '%s/goi/dt.Music.%d.json' % (self.dir, self.dt)
        d = doc(p)
        if d is None:
            raw = self.lay('%s%d/hotupdateRes/assets/Music/config.json' % (DT_URL, self.dt), 60)
            d = json.loads(raw.decode('utf-8'))
            ghi(p, raw)
        m, o = self.ke_khai(), {}
        for k, x in d['paths'].items():
            u = decode_uuid(d['uuids'][int(k)])
            h = m.get('assets/Music/native/%s/%s.mp3' % (u[:2], u))
            if h and d['types'][x[1]] == 'cc.AudioClip':
                o[(x[0].strip(), 'cc.AudioClip')] = (u, h[:5])
        return o

    def goi(self, b):
        """{(đường dẫn, loại): (uuid, mã bản)} của một gói."""
        if b not in self.goi_:
            v = self.vers.get(b)
            if not v:
                return {}
            p = '%s/goi/%s.%s.json' % (self.dir, b, v)
            d = doc(p)
            if d is None:
                raw = self.lay('%sassets/%s/config.%s.json' % (self.root, b, v), 60)
                d = json.loads(raw.decode('utf-8'))
                ghi(p, raw)
            nat = d['versions']['native']
            nv = {nat[i]: nat[i + 1] for i in range(0, len(nat), 2)}
            self.goi_[b] = {(x[0].strip(), d['types'][x[1]]): (decode_uuid(d['uuids'][int(k)]), nv[int(k)]) for k, x in d['paths'].items() if int(k) in nv}
            if b == 'Music':
                self.cua_dt = {k: v for k, v in self.nhac_dt().items() if k not in self.goi_[b]}
                self.goi_[b].update(self.cua_dt)
            else:
                dt = self._goi_dt(b)
                them = {k: v for k, v in dt.items() if k not in self.goi_[b]}
                if them:
                    self.cua_dt.update(them)
                    self.goi_[b].update(them)
        return self.goi_[b]

    def _goi_dt(self, b):
        """Danh mục gói b từ kho điện thoại: {(đường dẫn, loại): (uuid, md5[:5])}."""
        p = '%s/goi/dt.%s.%d.json' % (self.dir, b, self.dt)
        d = doc(p)
        if d is None:
            try:
                raw = self.lay('%s%d/hotupdateRes/assets/%s/config.json' % (DT_URL, self.dt, b), 60)
            except Exception:
                return {}
            d = json.loads(raw.decode('utf-8'))
            ghi(p, raw)
        m, o = self.ke_khai(), {}
        for k, x in d['paths'].items():
            u = decode_uuid(d['uuids'][int(k)])
            t = d['types'][x[1]]
            exts = list(LOAI.get(t, ())) + (['astc'] if t == 'cc.Texture2D' else [])
            for e in exts:
                h = m.get('assets/%s/native/%s/%s.%s' % (b, u[:2], u, e))
                if h:
                    o[(x[0].strip(), t)] = (u, h[:5])
                    break
        return o

    def khung(self, b, duong):
        """Hình nhỏ mà game xếp chung trong một tấm lớn (khung bậc, biểu tượng...) -> ảnh đã cắt ra; None nếu không có."""
        from PIL import Image
        self.goi(b)
        d = doc('%s/goi/%s.%s.json' % (self.dir, b, self.vers.get(b)))
        hit = [int(i) for i, x in (d or {}).get('paths', {}).items() if x[0].strip() == duong and d['types'][x[1]] == 'cc.SpriteFrame']
        if not hit:
            return None
        ver = {k: dict(zip(v[::2], v[1::2])) for k, v in d['versions'].items()}
        i = hit[0]
        if i in ver['import']:
            u, h = decode_uuid(d['uuids'][i]), ver['import'][i]
        else:
            u = next(p for p, L in d['packs'].items() if i in L)
            h = ver['import'][u]
        j = json.loads(self.lay('%sassets/%s/import/%s/%s.%s.json' % (self.root, b, u[:2], u, h), 30).decode('utf-8'))
        ten, s = duong.split('/')[-1], None
        for m in ([j[5:]] if i in ver['import'] else j[5]):                       # tệp riêng: một đoạn; tệp gộp: nhiều đoạn cùng dạng
            if m[0] and isinstance(m[0][0], dict) and m[0][0].get('name') == ten:
                s, tam = m[0][0], j[1][m[5][0]]
        if not s:
            return None
        k = next(n for n, x in enumerate(d['uuids']) if x == tam)
        g = Image.open(io.BytesIO(self._tam(b, decode_uuid(tam) if len(tam) > 9 else tam, ver['native'][k]))).convert('RGBA')
        x, y, w, c = s['rect']
        im = g.crop((x, y, x + c, y + w)).transpose(Image.Transpose.ROTATE_90) if s.get('rotated') else g.crop((x, y, x + w, y + c))
        W, H = s['originalSize']
        o = Image.new('RGBA', (W, H))
        o.paste(im, (round((W - w) / 2 + s['offset'][0]), round((H - c) / 2 - s['offset'][1])))
        return o

    def _tam(self, b, u, h):
        t = self.__dict__.setdefault('tam_', {})
        if u not in t:
            for e in ('png', 'jpg'):
                try:
                    t[u] = self.lay('%sassets/%s/native/%s/%s.%s.%s' % (self.root, b, u[:2], u, h, e), 60)
                    break
                except urllib.error.HTTPError:
                    if e == 'jpg':
                        raise
            if u not in t or (t[u][:7] == b'beeplay'):
                raw = t.get(u, b'')
                if raw[:7] == b'beeplay':
                    d = giai_bp(raw)
                    if d:
                        t[u] = d
                        return t[u]
                for e in ('astc', 'png', 'jpg'):
                    md5 = self.ke_khai().get('assets/%s/native/%s/%s.%s' % (b, u[:2], u, e))
                    if md5:
                        try:
                            raw = self.lay('%s%d/hotupdateRes/assets/%s/native/%s/%s.%s' % (DT_URL, self.dt, b, u[:2], u, e), 60)
                            d = giai_bp(raw) if raw[:7] == b'beeplay' else raw
                            if d and d[:1] != b'<':
                                t[u] = d
                                break
                        except Exception:
                            continue
        return t[u]

    def _cau_hinh_dt(self):
        """(mã, raw) cấu hình bản điện thoại."""
        f = next(k for k in self.ke_khai() if k.startswith('assets/Config/native/'))
        h = self.ke_khai()[f][:5]
        p = '%s/cauhinh/%s.bin' % (self.dir, h)
        if os.path.exists(p):
            with open(p, 'rb') as g:
                return h, g.read()
        raw = self.lay('%s%d/hotupdateRes/%s' % (DT_URL, self.dt, f), 90)
        ghi(p, raw)
        return h, raw

    def _cau_hinh_web(self):
        """(mã, raw) cấu hình bản web."""
        v = self.vers['Config']
        d = json.loads(self.lay('%sassets/Config/config.%s.json' % (self.root, v), 60).decode('utf-8'))
        nat = d['versions']['native']
        for k, h in zip(nat[::2], nat[1::2]):
            u = decode_uuid(d['uuids'][k]) if isinstance(k, int) else k
            p = '%s/cauhinh/%s.bin' % (self.dir, h)
            if os.path.exists(p):
                with open(p, 'rb') as f:
                    return h, f.read()
            raw = self.lay('%sassets/Config/native/%s/%s.%s.bin' % (self.root, u[:2], u, h), 90)
            if raw[:1] != b'<':
                ghi(p, raw)
                return h, raw
        raise RuntimeError('Không đọc được tệp cấu hình bản web.')

    def cau_hinh(self):
        """(mã bản, nội dung) của tệp cấu hình đang chạy trên máy chủ."""
        f = next(k for k in self.ke_khai() if k.startswith('assets/Config/native/'))
        url = '%s%d/hotupdateRes/%s' % (DT_URL, self.dt, f)
        web = '%sassets/Config/config.%s.json' % (self.root, self.vers['Config'])
        if luc_dang(url) > luc_dang(web):
            h, raw = self._cau_hinh_dt()
            if 'Skill_SkillTable' not in bang(raw):
                raise RuntimeError('Không đọc được tệp cấu hình của bản điện thoại.')
            return h, raw
        h, raw = self._cau_hinh_web()
        if 'Skill_SkillTable' not in bang(raw):
            raise RuntimeError('Không đọc được tệp cấu hình của game.')
        return h, raw

    def cau_hinh_gop(self):
        """Config ghép: Android làm gốc, web bổ sung. Mỗi bảng lấy bên nào nhiều dòng hơn. Trả về (mã, {bảng: csv})."""
        h, raw_dt = self._cau_hinh_dt()
        T = bang(raw_dt)
        if 'Skill_SkillTable' not in T:
            raise RuntimeError('Không đọc được tệp cấu hình của bản điện thoại.')
        try:
            _, raw_w = self._cau_hinh_web()
            Tw = bang(raw_w)
            for bk, bv in Tw.items():
                if bk not in T or bv.count('\n') > T[bk].count('\n'):
                    T[bk] = bv
        except Exception:
            pass
        return h, T

    def tai(self, b, duong, loai):
        """Tải một tệp gốc, trả về đường dẫn trên máy; None nếu game không có."""
        hit = self.goi(b).get((duong, loai))
        if not hit:
            return None
        for e in LOAI[loai]:
            p = '%s/goc/%s.%s.%s' % (self.dir, hit[0], hit[1], e)
            if os.path.exists(p):
                return p
        tu_dt = (duong, loai) in self.cua_dt
        loi = None
        exts_web = list(LOAI[loai])
        exts_dt = list(LOAI[loai]) + (['astc'] if loai == 'cc.Texture2D' else [])
        nguon = []
        if not tu_dt:
            nguon += [('web', e) for e in exts_web]
        nguon += [('dt', e) for e in exts_dt]
        for src, e in nguon:
            try:
                if src == 'dt':
                    md5 = self.ke_khai().get('assets/%s/native/%s/%s.%s' % (b, hit[0][:2], hit[0], e))
                    if not md5:
                        continue
                    raw = self.lay('%s%d/hotupdateRes/assets/%s/native/%s/%s.%s' % (DT_URL, self.dt, b, hit[0][:2], hit[0], e), 40)
                else:
                    raw = self.lay('%sassets/%s/native/%s/%s.%s.%s' % (self.root, b, hit[0][:2], hit[0], hit[1], e), 40)
            except Exception as x:
                loi = x
                continue
            if raw[:7] == b'beeplay':
                raw = giai_bp(raw)
                if not raw:
                    continue
                e = 'png'
            if raw[:1] != b'<' and len(raw) > 20:
                p = '%s/goc/%s.%s.%s' % (self.dir, hit[0], hit[1], e)
                ghi(p, raw)
                return p
        if loi:
            raise loi
        return None
