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
# kho cập nhật của app iOS/Android: thường có bản mới trước bản web. Chỉ lấy bảng dữ liệu và giọng nói (để dạng thường); hình ở đây bị nhà phát hành che nên vẫn lấy hình của bản web
DT_URL, DT_HINT = 'https://cdn-t023.playserver.vn/card2-update-vi/1.0.0.', 186
LOAI = {'cc.Texture2D': ('png', 'jpg'), 'cc.Asset': ('atlas',), 'sp.SkeletonData': ('bin',), 'cc.AudioClip': ('mp3',)}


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
            d += gzip.decompress(raw[i + 4:i + 4 + ln])
            i += 4 + ln
        out[ten] = d.decode('utf-8', 'replace')
    return out


def hang(T, ten):
    return [r for r in csv.DictReader(io.StringIO(T.get(ten, ''))) if (next(iter(r.values())) or '')[:1].isdigit()]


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
            d = {k: v['md5'] for k, v in a.items() if k.startswith(('assets/Config/', 'assets/Music/'))}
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
        return self.goi_[b]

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
        return t[u]

    def cau_hinh(self):
        """(mã bản, nội dung) của tệp cấu hình đang chạy trên máy chủ."""
        v = self.vers['Config']
        d = json.loads(self.lay('%sassets/Config/config.%s.json' % (self.root, v), 60).decode('utf-8'))
        f = next(k for k in self.ke_khai() if k.startswith('assets/Config/native/'))
        url = '%s%d/hotupdateRes/%s' % (DT_URL, self.dt, f)
        web = '%sassets/Config/config.%s.json' % (self.root, v)
        if luc_dang(url) > luc_dang(web):                                     # bên nào đưa lên sau thì dùng bên đó
            h = self.ke_khai()[f][:5]
            p = '%s/cauhinh/%s.bin' % (self.dir, h)
            if os.path.exists(p):
                with open(p, 'rb') as g:
                    return h, g.read()
            raw = self.lay(url, 90)
            if 'Skill_SkillTable' not in bang(raw):
                raise RuntimeError('Không đọc được tệp cấu hình của bản điện thoại.')
            ghi(p, raw)
            return h, raw
        nat = d['versions']['native']
        for k, h in zip(nat[::2], nat[1::2]):
            u = decode_uuid(d['uuids'][k]) if isinstance(k, int) else k
            p = '%s/cauhinh/%s.bin' % (self.dir, h)
            if os.path.exists(p):
                with open(p, 'rb') as f:
                    return h, f.read()
            raw = self.lay('%sassets/Config/native/%s/%s.%s.bin' % (self.root, u[:2], u, h), 90)
            if raw[:1] != b'<' and 'Skill_SkillTable' in bang(raw):
                ghi(p, raw)
                return h, raw
        raise RuntimeError('Không đọc được tệp cấu hình của game.')

    def tai(self, b, duong, loai):
        """Tải một tệp gốc, trả về đường dẫn trên máy; None nếu game không có."""
        hit = self.goi(b).get((duong, loai))
        if not hit:
            return None
        for e in LOAI[loai]:
            p = '%s/goc/%s.%s.%s' % (self.dir, hit[0], hit[1], e)
            if os.path.exists(p):
                return p
        loi = None
        for e in LOAI[loai]:
            try:
                raw = self.lay('%s%d/hotupdateRes/assets/%s/native/%s/%s.%s' % (DT_URL, self.dt, b, hit[0][:2], hit[0], e) if b == 'Music' and (duong, loai) in self.cua_dt else
                               '%sassets/%s/native/%s/%s.%s.%s' % (self.root, b, hit[0][:2], hit[0], hit[1], e), 40)
            except Exception as x:
                loi = x
                continue
            if raw[:1] != b'<' and len(raw) > 20:
                p = '%s/goc/%s.%s.%s' % (self.dir, hit[0], hit[1], e)
                ghi(p, raw)
                return p
        if loi:
            raise loi
        return None
