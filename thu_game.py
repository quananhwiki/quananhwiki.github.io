# -*- coding: utf-8 -*-
"""GitHub chạy: mở phần đã khoá gom.kin bằng mã trong mục bí mật PHIEN_GAME rồi vào game nghe sự kiện.

python thu_game.py      chỉ thử, không lưu gì.
python thu_game.py gom  ghép sự kiện mới vào may_goc.kin; có gì mới thì để lại may.json cho dung.py dựng.
"""
import base64
import io
import json
import os
import sys
import tarfile
import tempfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC + '/sapramat')
import gom_may  # noqa: E402
import may_goc  # noqa: E402

MOI = gom_may.DL + '/may_moi.txt'                                         # có tệp này thì dung.py dựng lại phần sự kiện


def ghep(khoa, tam):
    cu = may_goc.mo(khoa)
    with open(gom_may.RA, 'w', encoding='utf-8') as f:
        json.dump(cu, f, ensure_ascii=False)
    moi = gom_may.gom(tam)
    if moi == may_goc.mo(khoa):
        os.remove(gom_may.RA)                                             # không có gì mới: giữ nguyên may.kin đang đăng
        print('Không có sự kiện mới.')
        return
    may_goc.ghi(moi, khoa)
    with open(MOI, 'w') as f:
        f.write('1')
    print('Có nội dung mới: %d đợt sự kiện (trước đó %d).' % (len(moi['sk']), len(cu['sk'])))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ma = os.environ.pop('PHIEN_GAME', '').strip()
    if not ma:
        print('Chưa có mục bí mật PHIEN_GAME, bỏ qua phần vào game.')
        sys.exit(0 if 'gom' in sys.argv else 1)
    try:
        phien = json.loads(base64.b64decode(ma))
        khoa = base64.b64decode(phien['k'])
        with open(GOC + '/sapramat/gom.kin', 'rb') as f:
            b = f.read()
        goi = AESGCM(khoa).decrypt(b[:12], b[12:], None)
    except Exception:
        sys.exit('Mã trong PHIEN_GAME không đúng, hãy lấy lại.')            # không in lỗi gốc: có thể lộ mã
    tam = tempfile.mkdtemp()
    with tarfile.open(fileobj=io.BytesIO(goi)) as t:
        t.extractall(tam, filter='data')
    sys.path[:0] = [tam, tam + '/core']
    import vao_game
    r = vao_game.main(phien, tam)
    if not r and 'gom' in sys.argv:
        ghep(khoa, tam)
    sys.exit(r)
