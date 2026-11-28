#!/usr/bin/env python3
"""Tạo data.json cho dashboard công khai từ dữ liệu Google Sheet đã lưu ra file.

Dùng:
  python3 tools/build_data.py --chat tab_2026-11.json [tab_khac.json ...] \
      --phan-tich phan_tich.json --danh-gia danh_gia.json --out data.json

Mỗi file đầu vào là kết quả get_values của Google Sheets: {"range":..., "values":[[...],...]}
(đúng định dạng file mà công cụ lưu ra). --chat có thể truyền nhiều tab tháng.

Quyền riêng tư: cột SĐT bị thay bằng 0000000000 (có SĐT) hoặc none; mọi dãy số giống SĐT
trong chữ tự do cũng bị thay bằng [ẩn]. Cột F (toàn bộ nội dung chat) KHÔNG đưa vào.
"""
import argparse, json, re, sys, datetime

PHONE_IN_TEXT = re.compile(r'(?<![\d.,])(?:\+?84|0)[\d .\-]{8,12}\d(?![\d.,])')
LONG_DIGITS = re.compile(r'(?<!\d)\d{9,}(?!\d)')


def load_values(path):
    txt = open(path, encoding='utf-8').read()
    try:
        d = json.loads(txt)
    except ValueError:
        d = json.loads(txt[txt.index('{'):])
    if isinstance(d, dict) and 'content' in d and 'values' not in d:
        d = d['content']
    return d.get('values', [])


def scrub(s):
    s = str(s)
    s = PHONE_IN_TEXT.sub('[ẩn]', s)
    s = LONG_DIGITS.sub('[ẩn]', s)
    return s


def mask_phone(c):
    c = str(c or '').strip()
    digits = re.sub(r'\D', '', c)
    if c.lower() == 'none' or len(digits) < 9:
        return 'none'
    return '0000000000'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chat', nargs='+', required=True)
    ap.add_argument('--phan-tich', required=True)
    ap.add_argument('--danh-gia', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    chat = [['Ngày', 'Tên khách hàng', 'SĐT', 'Thời gian', 'Giờ khách nhắn đầu, Giờ trả lời đầu']]
    tabs = []
    for p in a.chat:
        v = load_values(p)
        n = 0
        for r in v[1:]:
            if not r or not str(r[0]).strip():
                continue
            r = list(r) + [''] * (5 - len(r))
            chat.append([r[0], r[1], mask_phone(r[2]), r[3], r[4]])
            n += 1
            m = re.match(r'^\d{1,2}/(\d{1,2})/(\d{4})$', str(r[0]).strip())
            if m:
                t = '%s-%02d' % (m.group(2), int(m.group(1)))
                if t not in tabs:
                    tabs.append(t)
        print('chat', p, n, 'dòng', file=sys.stderr)

    pt = load_values(a.phan_tich)
    phan_tich = [pt[0]] if pt else []
    for r in pt[1:]:
        if not r or not str(r[0]).strip():
            continue
        r = [x for x in r]
        for i in range(8, len(r)):
            r[i] = scrub(r[i])
        phan_tich.append(r)

    dg = load_values(a.danh_gia)
    danh_gia = [dg[0]] if dg else []
    for r in dg[1:]:
        if not r or not str(r[0]).strip():
            continue
        danh_gia.append([r[0], r[1], scrub(r[2]) if len(r) > 2 else '', scrub(r[3]) if len(r) > 3 else '', r[4] if len(r) > 4 else ''])

    out = {
        'generated_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'chat': {'values': chat},
        'phan_tich': {'values': phan_tich},
        'danh_gia': {'values': danh_gia},
        'tabs': {'sheets': [{'properties': {'title': t}} for t in sorted(tabs)]},
    }
    s = json.dumps(out, ensure_ascii=False, separators=(',', ':'))

    # Kiểm tra cuối: không được còn dãy số giống SĐT (trừ mặt nạ 0000000000)
    leak = [m.group(0) for m in re.finditer(r'(?<!\d)(?:\+?84|0)\d{9,10}(?!\d)', s) if m.group(0) != '0000000000']
    leak += [m.group(0) for m in re.finditer(r'(?<!\d)\d{9,}(?!\d)', s) if set(m.group(0)) != {'0'}]
    if leak:
        print('LỖI: còn dãy số giống SĐT trong data.json, không ghi file:', len(leak), file=sys.stderr)
        sys.exit(2)
    open(a.out, 'w', encoding='utf-8').write(s)
    print('Đã ghi', a.out, len(s), 'byte;', len(chat) - 1, 'hội thoại;', len(phan_tich) - 1, 'dòng nhãn AI', file=sys.stderr)


if __name__ == '__main__':
    main()
