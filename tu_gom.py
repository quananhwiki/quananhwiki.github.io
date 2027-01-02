# -*- coding: utf-8 -*-
"""Lịch Windows trên máy có ứng dụng gọi tệp này: gom sự kiện máy chủ mới, dựng lại rồi đẩy lên mạng. Không có gì mới thì thôi.

Chạy: py -X utf8 tu_gom.py <thư mục ứng dụng> [--ngay]. Có --ngay (nút Quét ngay): dù không có sự kiện mới vẫn gọi GitHub xem game có phiên bản mới. Nhật ký: sapramat/du_lieu/tu_gom.log.
GitHub cũng tự gom bằng nick phụ (thu_game.py); hai bên ghép chung qua may_goc.kin.
Chỉ đẩy may.kin, may_goc.kin (đã khoá) và may_anh.json; đang có tệp khác sửa dở trong kho thì dừng, lần sau thử lại.
"""
import json
import os
import subprocess
import sys
import time

GOC = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(GOC, 'sapramat', 'du_lieu')
sys.path.insert(0, os.path.join(GOC, 'sapramat'))
import gom_may  # noqa: E402
import may_goc  # noqa: E402

NHAT_KY = os.path.join(DL, 'tu_gom.log')
QUET = 'sapramat/quet.txt'                                                # đổi tệp này rồi đẩy lên là GitHub quét phiên bản ngay
DAY = ['sapramat/may.kin', 'sapramat/may_anh.json', 'sapramat/may_goc.kin', QUET]
SINH = ['sapramat/du_lieu/dang.json', 'sapramat/du_lieu/so.json', 'sapramat/du_lieu/kho.json']      # lần dựng nào cũng ghi lại, GitHub giữ bản chuẩn
MT = dict(os.environ, PYTHONUTF8='1', GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never')


def ghi(s):
    with open(NHAT_KY, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%d/%m/%Y %H:%M:%S ') + s + '\n')
    if sys.stdout:
        print(s)


def chay(*lenh, cho=300):
    r = subprocess.run(lenh, cwd=GOC, env=MT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=cho,
                       encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if r.returncode:
        raise RuntimeError('%s hỏng: %s' % (' '.join(lenh[:3]), r.stdout.strip()[-600:]))
    return r.stdout


def git(*a):
    return chay('git', '-c', 'core.quotepath=false', *a)


def sua_do():
    return [x for x in git('diff', '--name-only', 'HEAD').split('\n') if x]


def keo():
    try:
        git('pull', '-q', '--rebase')
    except RuntimeError:
        if os.path.isdir(GOC + '/.git/rebase-merge') or os.path.isdir(GOC + '/.git/rebase-apply'):
            git('rebase', '--abort')
        raise


def main(ung_dung):
    if not os.path.isfile(ung_dung + '/user/su_kien.json'):
        raise RuntimeError('Không thấy dữ liệu sự kiện của ứng dụng.')
    if git('branch', '--show-current').strip() != 'main':
        raise RuntimeError('Kho không ở nhánh main.')
    git('fetch', '-q', 'origin')
    la = [x for x in sua_do() + git('diff', '--name-only', 'origin/main...HEAD').split('\n') if x and x not in SINH + DAY]
    if la:
        raise RuntimeError('Có tệp đang sửa dở hoặc chưa đẩy, chưa đăng: ' + ', '.join(la))
    git('checkout', 'HEAD', '--', *SINH)
    if not sua_do():
        keo()
    with open(DL + '/gom/gom.khoa', 'rb') as f:
        khoa = f.read()
    cu = may_goc.mo(khoa)
    with open(gom_may.RA, 'w', encoding='utf-8') as f:
        json.dump(may_goc.tron(may_goc.mo(khoa), gom_may.doc(gom_may.RA) or dict(sk={}, lich={})), f, ensure_ascii=False)
    moi = gom_may.gom(ung_dung)
    if moi == cu and not sua_do() and git('rev-list', '--count', 'origin/main..HEAD').strip() == '0':
        return 'Không có sự kiện mới.'
    with open(DL + '/may_moi.txt', 'w') as f:
        f.write('1')
    kq = chay(sys.executable, '-X', 'utf8', 'dung.py', '--luon-dung', cho=2400)
    if 'doi=true' not in kq:
        raise RuntimeError('Dựng không xong: ' + kq.strip()[-600:])
    git('checkout', 'HEAD', '--', *SINH)
    if moi != cu:
        may_goc.ghi(moi, khoa)
    co = [x for x in sua_do() if x in DAY]
    if co:
        git('commit', '-q', '-m', 'Sự kiện máy chủ gửi: gom tự động ' + time.strftime('%Y-%m-%d'), '--', *co)
        keo()
    if git('rev-list', '--count', 'origin/main..HEAD').strip() != '0':     # kể cả lần trước ghi rồi mà chưa đẩy được
        git('push', '-q', 'origin', 'HEAD:main')
    return 'Đã đẩy sự kiện mới lên mạng.' if co else 'Có mốc mới nhưng trang không đổi.'


def goi_github():
    with open(os.path.join(GOC, QUET), 'w', encoding='utf-8', newline='\n') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S\n'))
    git('add', QUET)
    git('commit', '-q', '-m', 'Quét ngay ' + time.strftime('%Y-%m-%d %H:%M'), '--', QUET)
    keo()
    git('push', '-q', 'origin', 'HEAD:main')
    return 'Đã gọi GitHub quét phiên bản mới.'


if __name__ == '__main__':
    try:
        kq = main(sys.argv[1])
        ghi(kq)
        if '--ngay' in sys.argv:
            ghi('Đã gọi GitHub quét phiên bản mới.' if kq.startswith('Đã đẩy') else goi_github())
    except Exception as e:
        ghi('LỖI: ' + (str(e) or repr(e)))
        sys.exit(1)
