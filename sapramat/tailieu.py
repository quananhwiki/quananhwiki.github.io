# -*- coding: utf-8 -*-
"""Nguồn phụ: tài liệu Google "Tổng hợp trang bị" (Quang Anh) và các tài liệu kỹ năng tướng nó dẫn tới.

Chỉ đọc bản chia sẻ công khai. Dữ liệu game luôn đứng trước; tài liệu bù phần game chưa có (tên, ảnh, Linh kỹ, thứ tự ra).
"""
import collections
import hashlib
import html
import io
import json
import os
import re
import time
import unicodedata
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

from kho import DL, doc, ghi

GOC_TL = '10l-R3aVf9yyE059PMU2KjKq3MxgPD8CFA0N_MtVBWEQ'
NGUON = 'tài liệu của Quang Anh'
KHO = DL + '/tailieu'
MOI = 6 * 3600                                                            # tài liệu ít đổi: 6 giờ xem lại một lần
BAC = {'BẤT HỦ': ('Bất Hủ', 5), 'SỬ THI': ('Sử Thi', 4), 'HIẾM': ('Hiếm', 3)}
DAU = ((r'Yêu Linh\s*:\s*(.+)', 'yl', None), (r'Thần Thú Vô Song\s*:\s*(.+)', 'thu', 8), (r'Thần Thú Trân Phẩm\s*:\s*(.+)', 'thu', 9), (r'(.{2,30} Cẩm Nang\s*\(.+\))', 'cn', None),
       (r'(Chiến Linh .{2,20}\(.+\))', 'cn', None), (r'B[ảá][ou] Vật Vô Song\s*:\s*(.+)', 'bv', 8), (r'Nhân Hoàng Vô Song\s*:\s*(.+)', 'nh', 8), (r'Ngọc Tỷ Trân\s*:\s*(.+)', 'nt', 10), (r'Tên Chiến Mã\s*:\s*(.+)', 'cm', None))


def bo(s):
    s = unicodedata.normalize('NFD', s.replace('đ', 'd').replace('Đ', 'D'))
    return re.sub(r'\s+', ' ', re.sub(r'[\u0300-\u036f]', '', s)).strip().lower()


def ten_han(s):
    m = re.match(r'(.*?)\s*\(([^)]*[\u4e00-\u9fff][^)]*)\)\s*$', s.strip())
    return (m[1].strip(), m[2].strip()) if m else (s.strip(' :'), '')


def sach(s):
    s = html.unescape(re.sub(r'<[^>]+>', '', s)).replace('\xa0', ' ').replace('\ufeff', '').replace('**', '').replace('*(', '(').replace(')*', ')')
    return re.sub(r'[ \t]+', ' ', s.replace('【', ' [').replace('】', '] ')).replace('] :', ']:').replace(' .', '.').replace(' ,', ',').strip(' \t•')


def tai(ma, kieu, toi_da=40 << 20):
    if not re.fullmatch(r'[\w-]{20,80}', ma):
        raise ValueError('mã tài liệu lạ')
    q = urllib.request.Request('https://docs.google.com/document/d/%s/export?format=%s' % (ma, kieu), headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(q, timeout=60) as r:
        b = r.read(toi_da + 1)
    if len(b) > toi_da:
        raise ValueError('tài liệu quá lớn')
    return b


def doc_chinh(z):
    """Tệp zip (html + ảnh) -> ([món], [(tên tướng, nghề, mã tài liệu)])."""
    Z = zipfile.ZipFile(io.BytesIO(z))
    h = Z.read(next(n for n in Z.namelist() if n.endswith('.html'))).decode('utf-8')
    h = re.sub(r'<style.*?</style>', '', h, flags=re.S)
    tuong = []
    for u, t, sau in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>((?:(?!<a |</p>).)*)', h, re.S):
        m = re.search(r'docs\.google\.com/document/d/([\w-]+)', html.unescape(u))
        if m and sach(t):
            tuong.append((sach(t), sach(sau).strip(' ()'), m[1]))
    h = re.sub(r'<img[^>]*src="([^"]+)"[^>]*>', r'\n@@ANH \1\n', h)
    L = [sach(x) for x in re.sub(r'</(p|h\d|li|td)>|<br[^>]*>', '\n', h).split('\n')]
    muc, anh, bac, x, cap = [], None, ('', None), None, None
    for s in L:
        if not s or re.fullmatch(r'[—–\-\s]+', s):
            continue
        if s.startswith('@@ANH '):                                       # ảnh nằm ngay trên tên món
            b = Z.read(s[6:])
            anh = hashlib.sha1(b).hexdigest()[:16]
            os.makedirs(KHO + '/anh', exist_ok=True)
            if not os.path.exists(KHO + '/anh/' + anh):
                ghi(KHO + '/anh/' + anh, b)
            continue
        if s.upper() in BAC:
            bac = BAC[s.upper()]
            continue
        for ma, loai, q in DAU:
            m = re.fullmatch(ma, s, re.I)
            if m:
                t, han = ten_han(m[1])
                x = dict(loai=loai, ten=t, han=han, hang=q if q else bac[1] if loai == 'cm' else None, bac=bac[0] if loai == 'cm' else '', anh=anh, kn=[], stt=len(muc))
                muc.append(x)
                anh, cap = None, None
                break
        else:
            if x is None or s == 'CHIẾN LINH':
                continue
            m = re.match(r'(Tên K[ĩỹ] Năng|K[ĩỹ] Năng (?:Cộng Hưởng|Vô Song|Trân Phẩm))\s*:\s*(.*)', s, re.I)
            if m:
                t, han = ten_han(m[2])
                x['kn'].append(dict(loai='Kỹ năng' if m[1].lower().startswith('tên') else re.sub('^[Kk][ĩỹ] Năng', 'Kỹ năng', m[1], flags=re.I), ten=t, bac=[]))
                cap = None
                continue
            m = re.match(r'(Lv ?\d+|Cấp \d+|Kích hoạt|\d+ sao)\s*:\s*(.*)', s, re.I)
            if m:
                if not x['kn']:
                    x['kn'].append(dict(loai='Hiệu quả', ten='', bac=[]))
                cap = [re.sub(r'^Lv ?', 'Cấp ', m[1]), m[2]]
                x['kn'][-1]['bac'].append(cap)
            elif cap:
                cap[1] += ' & ' + s
    for x in muc:
        x['kn'] = [k for k in x['kn'] if k['bac']]
    return muc, tuong


def doc_tuong(t):
    """Tài liệu một tướng (dạng chữ) -> [{loai, ten, bac}]."""
    K, cap = [], None
    for s in t.splitlines():
        s = sach(s)
        if not s:
            continue
        m = re.match(r'(Kỹ năng Nộ(?: khí)?|(?:Kỹ năng )?Bị động|Tuyệt kỹ|(?:Kỹ năng )?Thiên phú|Linh kỹ|Hồn kỹ|Kỹ năng Thần Liên|Thần binh|(?:Bộ )?Tàng phẩm độc quyền)\s*(?:[–:-]+\s*(.*))?$', s, re.I)
        if m:
            l = m[1].lower()
            loai = next(v for k, v in (('nộ', 'Kỹ năng Nộ'), ('bị động', 'Bị động'), ('tuyệt', 'Tuyệt chiêu'), ('thiên phú', 'Thiên phú'), ('linh kỹ', 'Linh kỹ'), ('hồn kỹ', 'Hồn kỹ'), ('thần liên', 'Kỹ năng Thần Liên'),
                                       ('thần binh', 'Vũ khí riêng'), ('tàng', 'Bộ Cổ Vật riêng')) if k in l)
            K.append(dict(loai=loai, ten=ten_han((m[2] or '').strip(' –:-'))[0], bac=[]))
            cap = None
            continue
        m = re.fullmatch(r'(?:Lv ?(\d+)|(?:Cường hóa )?\+(\d+)|(\d)(?: Tàng|/\d) đỏ)', s, re.I)
        if m and K:
            cap = ['Cấp ' + (m[1] or m[2]) if m[1] or m[2] else m[3] + ' món Đỏ', '']
            K[-1]['bac'].append(cap)
        elif cap:
            cap[1] += (' & ' if cap[1] else '') + s
    return [k for k in K if k['bac']]


def lay(ep=False):
    """Đọc lại tài liệu nếu tới hạn. Trả về {vet, muc, tuong}; mất mạng thì dùng bản đã lưu."""
    cu = doc(KHO + '/tailieu.json', {}) or {}
    phien = hashlib.md5(open(os.path.abspath(__file__), 'rb').read()).hexdigest()[:8]
    if cu.get('phien') == phien and not ep and time.time() - cu.get('luc', 0) < MOI:
        return cu
    try:
        chu = tai(GOC_TL, 'txt', 5 << 20)
        v0 = hashlib.md5(chu).hexdigest()
        if cu.get('phien') == phien and cu.get('v0') == v0:
            muc, dan = cu['muc'], cu['dan']
        else:
            muc, dan = doc_chinh(tai(GOC_TL, 'zip'))
        with ThreadPoolExecutor(5) as ex:
            T = list(ex.map(lambda d: tai(d[2], 'txt', 2 << 20).decode('utf-8'), dan))
        tuong = [dict(ten=t, nghe=n, stt=i, kn=doc_tuong(b)) for i, ((t, n, _), b) in enumerate(zip(dan, T))]
        if len(muc) < 10 or not all(x['kn'] for x in tuong):
            raise ValueError('tài liệu đổi cách trình bày')
        for i, x in enumerate(tuong):                                     # chép nhầm từ tướng khác: nhắc tên tướng khác mà không nhắc mình, hoặc trùng tên kỹ năng
            truoc = {k['ten'] for y in tuong[:i] for k in y['kn'] if k['ten']}
            kia = [re.sub('^(Linh|Hồn) ', '', y['ten']) for y in tuong if y is not x]
            for k in x['kn']:
                if k['ten'] in truoc:
                    k['ten'] = ''
                for b in k['bac']:
                    if any(n in b[1] for n in kia if len(n.split()) > 2):
                        b.append('nham')
        d = dict(phien=phien, luc=time.time(), v0=v0, dan=dan, muc=muc, tuong=tuong)
        d['vet'] = hashlib.md5(json.dumps([muc, tuong], ensure_ascii=False).encode()).hexdigest()[:10]
        ghi(KHO + '/tailieu.json', json.dumps(d, ensure_ascii=False))
        return d
    except Exception as e:
        if cu.get('muc'):
            cu.update(luc=time.time() - MOI + 1800, loi=repr(e)[:150])      # nửa giờ sau thử lại
            ghi(KHO + '/tailieu.json', json.dumps(cu, ensure_ascii=False))
        return cu


# ---- ghép vào thẻ của game
def so_(s):
    return collections.Counter(re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'\.(?=\d{3})', '', s)))


def giong(a, b):
    """0..1: hai đoạn mô tả có cùng bộ số không (bản dịch khác chữ nhưng số giữ nguyên)."""
    a, b = so_(a), so_(b)
    return 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values()))


def khac(a, b):
    a, b = so_(a), so_(b)
    lon = lambda c: any(float(x.replace(',', '.')) >= 5 for x in c)
    return lon(a - b) and lon(b - a)


def than(kn):
    return ' '.join(k['bac'][-1][1] for k in kn if k['bac'] and k['loai'] not in ('Chỉ số', 'Duyên', 'Chỉ số theo sao', 'Thưởng theo sao', 'Thức tỉnh', 'Hiệu quả bộ'))


def ghep(the, d):
    """Gắn từng mục của tài liệu vào đúng thẻ. Trả về [(khoá, mục, điểm)] để kiểm tra."""
    ra, dung = [], set()
    cap = []
    for x in d.get('muc', []):
        for k, t in the.items():
            if t['loai'] == x['loai'] and t['kynang']:
                a = giong(than(x['kn']), than(t['kynang']))
                if re.sub(' ?cam nang ?', '', bo(t['ten'])) == re.sub(' ?cam nang ?', '', bo(x['ten'])):
                    a += 1
                cap.append((a, not t['hien'], k, x))
    xong = set()
    for a, _, k, x in sorted(cap, key=lambda c: (-c[0], not c[1])):
        if a < 0.55 or k in dung or id(x) in xong:
            continue
        dung.add(k)
        xong.add(id(x))
        ra.append((k, x, round(a, 2)))
    for x in d.get('muc', []):
        if id(x) not in xong:
            ra.append((None, x, 0))
    ten = {(t['phu'], bo(t['ten'])): k for k, t in the.items() if t['loai'] == 'tuong' and k[6:] >= '460000'}
    for x in d.get('tuong', []):
        hon = any(k['loai'] == 'Hồn kỹ' for k in x['kn'])
        phu = 'Hồn tướng' if hon else 'Linh tướng'
        ra.append((ten.get((phu, bo(re.sub('^(Linh|Hồn) ', '', x['ten'])))), dict(x, loai='tuong', phu=phu, hang=47 if hon else 46), 1))
    for k, x, _ in ra:
        t_ = re.sub('^(Linh|Hồn) ', '', x['ten']) if x['loai'] == 'tuong' else x['ten']
        if k is None:                                                     # game chưa có gì: thẻ chỉ từ tài liệu
            k = x['loai'] + ':tl-' + re.sub(r'\W+', '-', bo(t_))
            the[k] = dict(khoa=k, loai=x['loai'], hien=False, ten=t_, phu=x.get('phu', ''), sukien='', nhan='tailieu', cancu=NGUON + '; dữ liệu game chưa có', dacdiem='', kynang=[], hinh=[], giong=[])
        t = the[k]
        t.update(han=x.get('han', ''), tl=True, tl_stt=x['stt'], tl_hang=x.get('hang'), tl_bac=x.get('bac', ''))
        if x.get('nghe'):
            t['nghe'] = x['nghe']
        if t['nhan'] != 'chac' and not (t['nhan'] == 'kynang' and t['loai'] in ('cn', 'cm', 'nt')):   # ba loại này game đã có tên riêng
            if bo(t['ten']) != bo(t_):
                t['tenkhac'] = t['ten'] if t['ten'] != 'Chưa rõ tên' and not re.match('Thần thú hệ|Bảo Châu số', t['ten']) else ''
                t['ten'] = t_
            if k.split(':')[1][:2] != 'tl':
                t.update(nhan='tailieu', cancu=NGUON + ', khớp số liệu kỹ năng trong game')
        elif re.sub(' ?cam nang ?', '', bo(t['ten'])) != re.sub(' ?cam nang ?', '', bo(t_)) and x['loai'] != 'tuong':
            t['tenkhac'] = t_
        if x.get('anh'):
            t['hinh'].append(dict(f=['tl', x['anh']], ten='Ảnh tài liệu'))
        for q in x['kn']:
            bac = [[b[0], b[1] + (' & (Tài liệu có thể chép nhầm dòng này từ tướng khác.)' if len(b) > 2 else '')] for b in q['bac']]
            m = dict(ten=q['ten'], loai=q['loai'], bac=bac, moi=False, tab='tailieu', ghichu='', icon=None, tl=True)
            co = [y for y in t['kynang'] if y['loai'] == q['loai']]
            if q['loai'] in ('Linh kỹ', 'Hồn kỹ') and not (co and not co[0]['ghichu']):
                m.update(tab='linhky', moi=True, ghichu='Theo %s, vì game chưa có bảng %s của tướng này. Khi game có, trang tự đổi sang bản của game.' % (NGUON, q['loai']))
                for y in co:                                              # phần đọc từ hiệu ứng trận đấu: giữ lại để đối chiếu
                    y.update(loai='Hiệu ứng đọc từ game', ghichu='Đọc từ hiệu ứng trận đấu trong game, để đối chiếu với tài liệu.')
                t['kynang'].insert(min([i for i, y in enumerate(t['kynang']) if y in co] or [len(t['kynang'])]), m)
                continue
            if q['bac'] and co and co[0]['bac']:
                doi = ('Bị động', 'Tuyệt chiêu')                             # tài liệu có khi đảo tên hai mục này
                ss = [y for y in t['kynang'] if not y.get('tl') and y['bac'] and (y['loai'] == q['loai'] or y['loai'] in doi and q['loai'] in doi)]
                m['ghichu'] = 'Có số khác với game, nên tin bản của game.' if ss and all(khac(q['bac'][-1][1], y['bac'][-1][1]) for y in ss) else ''
            if q['loai'] in ('Vũ khí riêng', 'Bộ Cổ Vật riêng', 'Kỹ năng Thần Liên') and not co or k.split(':')[1][:2] == 'tl':
                m.update(tab='linhky' if 'Liên' in q['loai'] else 'kynang', moi=q['loai'] in ('Vũ khí riêng', 'Bộ Cổ Vật riêng', 'Kỹ năng Thần Liên'), ghichu='' if k.split(':')[1][:2] == 'tl' else 'Theo ' + NGUON + '.')
            t['kynang'].append(m)
    return ra
