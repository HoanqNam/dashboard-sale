#!/usr/bin/env python3
"""Tạo data.json cho dashboard công khai từ dữ liệu Google Sheet đã lưu ra file.

Dùng:
  python3 tools/build_data.py --chat tab_2026-11.json [tab_khac.json ...] \
      --phan-tich phan_tich.json --danh-gia danh_gia.json \
      [--bao-cao bao_cao.json --bo-qua bo_qua_cham.json --nhan-su nhan_su.json] --out data.json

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


def team_by_day(ns, phan_tich):
    """Gộp tab nhan_su thành số của CẢ ĐỘI theo ngày. Không giữ tên nhân viên, tên khách, nhận xét."""
    def num(x):
        try:
            return float(str(x).replace(',', '.'))
        except ValueError:
            return 0.0
    pt = {}
    for r in phan_tich[1:]:
        r = list(r) + [''] * (25 - len(r))
        pt[(r[0], r[1], r[2])] = r
    days, seen = {}, set()
    for r in ns[1:]:
        r = list(r) + [''] * (9 - len(r))
        key = (r[0], r[1], r[2])
        if not r[0] or key + (r[3],) in seen:
            continue
        seen.add(key + (r[3],))
        d = days.setdefault(r[0], {'khach': {}, 'diem': 0.0, 'cham': 0, 'ph': []})
        c = d['khach'].setdefault(key, [0, 0])
        c[0] = max(c[0], int(num(r[4])))
        c[1] = max(c[1], int(num(r[5])))
        if num(r[6]) > 0:
            d['ph'].append(round(num(r[7]) / num(r[6]), 2))
        if str(r[8]).strip():
            d['diem'] += num(r[8])
            d['cham'] += 1
    out = [['Ngày', 'Khách', 'Đơn', 'Mời chốt', 'Đơn hủy', 'Cần follow-up', 'Đã follow-up', 'Tổng điểm', 'Số đoạn chấm', 'Phút mỗi lượt']]
    for day, d in days.items():
        rows = [(g, m, pt.get(k)) for k, (g, m) in d['khach'].items()]
        need = [a for _, _, a in rows if a and a[12] == '1']
        out.append([day, len(rows), sum(g for g, _, _ in rows), sum(m for _, m, _ in rows),
                    sum(1 for g, _, a in rows if g and a and a[20] == '1'), len(need),
                    sum(1 for a in need if a[13] == '1'), round(d['diem'], 1), d['cham'],
                    ';'.join(str(x) for x in sorted(d['ph']))])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chat', nargs='+', required=True)
    ap.add_argument('--phan-tich', required=True)
    ap.add_argument('--danh-gia', required=True)
    ap.add_argument('--bao-cao')
    ap.add_argument('--bo-qua')
    ap.add_argument('--nhan-su', help='tab nhan_su; chỉ xuất số gộp cả đội theo ngày, không xuất tên')
    ap.add_argument('--ten-nhan-su', action='store_true', help='xuất thêm từng dòng có tên nhân viên, tên khách, điểm (không có nhận xét); người dùng yêu cầu 08/12/2026')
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
    # Ba phần dưới là tuỳ chọn: không truyền thì giữ lại phần đã có trong file --out cũ
    try:
        old = json.load(open(a.out, encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    if a.bao_cao:
        v = load_values(a.bao_cao)
        out['bao_cao'] = {'values': v[:1] + [[scrub(x) if i >= 2 else x for i, x in enumerate(r)] for r in v[1:] if r]}
    elif 'bao_cao' in old:
        out['bao_cao'] = old['bao_cao']
    if a.bo_qua:
        out['bo_qua'] = {'values': load_values(a.bo_qua)}
    elif 'bo_qua' in old:
        out['bo_qua'] = old['bo_qua']
    if a.nhan_su:
        out['doi_sale'] = {'values': team_by_day(load_values(a.nhan_su), phan_tich)}
    elif 'doi_sale' in old:
        out['doi_sale'] = old['doi_sale']
    if a.nhan_su and a.ten_nhan_su:
        v = load_values(a.nhan_su)
        out['nhan_su'] = {'values': [[scrub(x) if i in (1, 3) else x for i, x in enumerate((list(r) + [''] * 9)[:9])] for r in v if r]}
    elif 'nhan_su' in old:
        out['nhan_su'] = old['nhan_su']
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
