# -*- coding: utf-8 -*-
"""Kiểm tra mọi câu trích của web với chữ giáo trình 2019 (đã đọc lại từ ảnh trang, để NGOÀI repo).

Mỗi câu trong src/giai_thich/c1..c7.json phải đạt:
  1. câu trích ("trich") có nguyên văn trong giáo trình (chỉ bỏ qua khoảng trắng, xuống dòng);
  2. "trang" đúng bằng trang IN chứa câu trích ("115" hoặc "115–116" nếu vắt trang);
  3. "muc" + "ten_muc" là đề mục có thật và trang trích nằm trong mục đó;
  4. đủ phần giải thích cho từng phương án, mã bài học đúng, không quá 60 từ trích;
  5. trích phụ trong lời giải dạng “...” (tr. N) cũng đúng nguyên văn và đúng trang.
Bài học (src/lessons/*.md) và thẻ (src/flashcards.txt): mọi “...” (tr. N) đúng nguyên văn, đúng trang.

Chạy:  python tools/verify_quotes.py              kiểm tra mọi câu đã viết
       python tools/verify_quotes.py --du         báo lỗi cả khi còn câu chưa viết
       python tools/verify_quotes.py --ngoac      liệt kê thêm chữ trong “...” không có trong giáo trình/đề
       python tools/verify_quotes.py --trang 115  in chữ của trang in 115
       python tools/verify_quotes.py --tim "..."  tìm một đoạn, cho biết trang in
Cần:   ../nguon/giao-trinh-text/trang-XXX.txt (hoặc biến môi trường GIAO_TRINH_TEXT)
"""
import collections, json, os, pathlib, re, sys, unicodedata

sys.stdout.reconfigure(encoding='utf-8')
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
TOI_DA_TU = 60
CUOI_SACH = 144
CHU_THICH = '[CHÚ THÍCH CUỐI TRANG]'

# Đề mục giáo trình: (chương, mục, tên, trang in bắt đầu). Dùng chung với trình đọc sách.
MUC = [tuple(m) for m in json.load(open(ROOT / 'assets' / 'doc-sach' / 'muc-luc.json', encoding='utf-8'))]


def bo_trang(s):
    return re.sub(r'\s+', '', unicodedata.normalize('NFC', s))


def doc_giao_trinh():
    """-> {trang in: chữ thân trang}, {trang in: chú thích cuối trang}. Trang in trùng trang PDF."""
    d = pathlib.Path(os.environ.get('GIAO_TRINH_TEXT') or ROOT.parent / 'nguon' / 'giao-trinh-text')
    than, chan = {}, {}
    for f in sorted(d.glob('trang-*.txt')):
        n = int(f.stem[-3:])
        t = unicodedata.normalize('NFC', f.read_text(encoding='utf-8'))
        than[n], _, chan[n] = t.partition(CHU_THICH)
    if len(than) != CUOI_SACH:
        raise SystemExit(f'Cần {CUOI_SACH} trang chữ trong {d}, thấy {len(than)}')
    return than, chan


class GiaoTrinh:
    def __init__(self):
        self.trang, self.chan = doc_giao_trinh()
        tho, so = [], []          # chữ không khoảng trắng + trang của từng chữ
        self.ranh = set()         # vị trí bắt đầu một từ
        for n in sorted(self.trang):
            for w in self.trang[n].split():
                self.ranh.add(len(tho))
                tho += w; so += [n] * len(w)
        self.chu, self.so = ''.join(tho), so

    def tim(self, s):
        """Mọi (trang đầu, trang cuối) chứa nguyên văn s, bắt đầu và kết thúc trọn từ."""
        k, out, i = bo_trang(s), [], -1
        while k and (i := self.chu.find(k, i + 1)) >= 0:
            j = i + len(k)
            dau = i in self.ranh or not (self.chu[i - 1].isalnum() and k[0].isalnum())
            cuoi = j >= len(self.chu) or j in self.ranh or not (self.chu[j].isalnum() and k[-1].isalnum())
            if dau and cuoi:
                out.append((self.so[i], self.so[j - 1]))
        # không có trong thân trang thì tìm ở chú thích cuối trang
        return out or [(n, n) for n, c in self.chan.items() if k and k in bo_trang(c)]


def ghi_trang(a, b):
    return str(a) if a == b else f'{a}–{b}'


def kiem_tra(gt):
    loi, n = [], 0
    canh_bao = []
    for i, (ch, muc, ten, tr) in enumerate(MUC):
        # tên chương in hoa trong sách nên so không phân biệt hoa thường
        co = bo_trang(ten).lower() in bo_trang(gt.trang[tr]).lower() if not muc else any(a == tr for a, _ in gt.tim(ten))
        if not co:
            loi.append(f'MỤC {ch}/{muc}: không thấy đề mục "{ten}" ở trang {tr} (thấy ở {gt.tim(ten)[:5]})')
    Q = {q['id']: q for q in json.load(open(SRC / 'bank.json', encoding='utf-8'))}
    LQ = json.load(open(SRC / 'lesson_questions.json', encoding='utf-8'))
    bai = {i: b for b, ids in LQ.items() for i in ids}
    thuong = gt.chu.lower()
    nhom = collections.Counter(q['group'] for q in Q.values())
    nhom.update({i: 1 for i, q in Q.items() if q['group'] != i})
    da = set()
    for ch in range(1, 8):
        p = SRC / 'giai_thich' / f'c{ch}.json'
        if not p.exists():
            continue
        for qid, g in json.loads(p.read_text(encoding='utf-8')).items():
            n += 1
            L = lambda s: loi.append(f'{qid}: {s}')
            if qid not in Q: L('id câu không có trong ngân hàng'); continue
            if qid in da: L('viết trùng')
            da.add(qid); q = Q[qid]
            if q['ch'] != ch: L(f'câu của chương {q["ch"]} nằm trong c{ch}.json')
            for k in ('chuong', 'muc', 'ten_muc', 'trang', 'bai', 'trich', 'giai_thich', 'sai'):
                if not g.get(k) and not (k == 'sai' and len(q['ans']) == len(q['opts'])): L(f'thiếu "{k}"')
            if g['bai'] not in LQ: L(f'không có bài {g["bai"]}')
            if g['bai'] != bai.get(qid if qid in bai else q['group']): L(f'bài {g["bai"]} khác bài gắn với câu ({bai.get(qid if qid in bai else q["group"])})')
            if len(g['trich'].split()) > TOI_DA_TU: L(f'câu trích dài {len(g["trich"].split())} từ')
            cho = [ghi_trang(a, b) for a, b in gt.tim(g['trich'])]
            if not cho: L('KHÔNG thấy câu trích trong giáo trình'); continue
            if g['trang'] not in cho: L(f'sai số trang: ghi {g["trang"]}, đúng là {", ".join(cho)}')
            dau, cuoi = int(g['trang'].split('–')[0]), int(g['trang'].split('–')[-1])
            khop = [k for k, m in enumerate(MUC) if m[:3] == (g['chuong'], g['muc'], g['ten_muc'])]
            if not khop:
                L(f'không có mục {g["chuong"]}/{g["muc"]}: {g["ten_muc"]}')
            else:
                k = khop[0]
                # mục kết thúc ở đề mục kế tiếp không nằm bên trong nó
                het = next((m[3] for m in MUC[k + 1:] if m[0] != MUC[k][0] or not m[1].startswith(MUC[k][1] + '.')), CUOI_SACH)
                if not (MUC[k][3] <= dau and cuoi <= het): L(f'trang {g["trang"]} nằm ngoài mục (tr. {MUC[k][3]}–{het})')
            can = {'ABCDEFGH'[i] for i in range(len(q['opts'])) if i not in q['ans']}
            if set(g['sai']) != can: L(f'phần "sai" có {sorted(g["sai"])}, cần {sorted(can)}')
            if len(q['ans']) > 1 and set(g.get('dung', {})) != {'ABCDEFGH'[i] for i in q['ans']}:
                L('câu nhiều đáp án phải có "dung" cho từng đáp án')
            loi_van = [g['giai_thich'], *g['sai'].values(), *g.get('dung', {}).values(), g.get('meo', ''), g.get('ghi_chu', '')]
            de = bo_trang(q['q'] + '|' + '|'.join(q['opts'])).lower()
            for t in loi_van:
                for m in re.finditer(r'“([^”]+)”(?: \(tr\. (\d+(?:–\d+)?)\))?', t):
                    o = gt.tim(m.group(1))
                    if m.group(2):      # trích thêm trong lời giải có ghi trang: phải đúng nguyên văn và đúng trang
                        if m.group(2) not in [ghi_trang(*x) for x in o]: L(f'trích phụ sai chữ hoặc sai trang: “{m.group(1)}” (tr. {m.group(2)})')
                    elif not o and bo_trang(m.group(1)).lower() not in de and bo_trang(m.group(1)).lower() not in thuong:
                        canh_bao.append(f'{qid}: chữ trong ngoặc kép không có trong giáo trình/đề: “{m.group(1)}”')
            if nhom[qid] > 1 and re.search(r'\b[Pp]hương án [A-H]\b|\b[Đđ]áp án [A-H]\b', ' '.join(loi_van)):
                L('câu có bản trùng ở đề khác (thứ tự phương án khác): đừng nhắc chữ cái A/B/C/D trong lời văn')
    nb = 0
    for f in [*sorted((SRC / 'lessons').glob('*.md')), SRC / 'flashcards.txt']:
        for m in re.finditer(r'“([^”]+)”[*=!%]*\s*\(tr\. (\d+(?:–\d+)?)\)', f.read_text(encoding='utf-8')):
            nb += 1
            t = re.sub(r'\*\*|==|!!|%%', '', m.group(1))
            if m.group(2) not in [ghi_trang(*x) for x in gt.tim(t)]:
                loi.append(f'{f.stem}: trích sai chữ hoặc sai trang: “{t}” (tr. {m.group(2)})')
    print(f'Bài học và thẻ: {nb} câu trích có ghi trang')
    goc = {i for i, q in Q.items() if q['group'] == i}
    return loi, canh_bao, n, sorted(goc - da)


def main():
    a = sys.argv[1:]
    gt = GiaoTrinh()
    if a[:1] == ['--trang']:
        for n in range(int(a[1]), int(a[-1]) + 1):
            print(f'===== trang in {n}'); print(re.sub(r'\s+', ' ', gt.trang[n]))
        return
    if a[:1] == ['--tim']:
        print([ghi_trang(*x) for x in gt.tim(a[1])] or 'không thấy'); return
    loi, canh_bao, n, thieu = kiem_tra(gt)
    if '--ngoac' in a:
        for x in canh_bao: print('! xem lại:', x)
    for x in loi: print('✗', x)
    sai = len({x.split(':')[0] for x in loi})
    print(f'Đã kiểm tra {n} câu · đạt {n - sai if sai <= n else 0}/{n} · còn {len(thieu)} câu gốc chưa viết')
    if loi or ('--du' in a and thieu):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
