# -*- coding: utf-8 -*-
"""GitHub chạy: mở phần đã khoá gom.kin bằng mã trong mục bí mật PHIEN_GAME rồi chạy thử."""
import base64
import io
import json
import os
import sys
import tarfile
import tempfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ma = os.environ.pop('PHIEN_GAME', '').strip()
    if not ma:
        sys.exit('Chưa có mục bí mật PHIEN_GAME.')
    try:
        phien = json.loads(base64.b64decode(ma))
        with open(os.path.dirname(os.path.abspath(__file__)) + '/sapramat/gom.kin', 'rb') as f:
            b = f.read()
        goi = AESGCM(base64.b64decode(phien['k'])).decrypt(b[:12], b[12:], None)
    except Exception:
        sys.exit('Mã trong PHIEN_GAME không đúng, hãy lấy lại.')            # không in lỗi gốc: có thể lộ mã
    tam = tempfile.mkdtemp()
    with tarfile.open(fileobj=io.BytesIO(goi)) as t:
        t.extractall(tam, filter='data')
    sys.path[:0] = [tam, tam + '/core']
    import vao_game
    sys.exit(vao_game.main(phien))
