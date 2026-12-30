# -*- coding: utf-8 -*-
"""Sinh src/exams.json từ src/bank.json, src/lesson_questions.json.

- Đề theo chương: 20 câu; hai đề cùng chương trùng nhau 10–30%.
- Thi thử: 6 đề 40 câu, các đề không trùng nhau. Số câu mỗi chương theo tỉ lệ cộng dồn của 4 đề thật đầu tiên.
  Khoảng 75% số câu đã có trong đề theo chương; phần còn lại là câu để dành, chỉ gặp ở thi thử (hoặc thi thật).
- Thi thật: giữ đúng thứ tự câu của đề gốc.
- Đề thêm sau (THAT_MOI): chỉ thêm vào mục Thi thật. Câu mới KHÔNG tham gia sinh đề chương và thi thử,
  để danh sách câu của các đề đã có không đổi (người học đã lưu lịch sử làm bài theo đề).
Mọi câu gốc trong ngân hàng đều có mặt trong ít nhất một đề. Chạy lại cho kết quả y hệt (hạt giống cố định).
"""
import collections, itertools, json, pathlib, random
SRC = pathlib.Path(__file__).resolve().parent.parent / 'src'
TAT_CA = json.load(open(SRC / 'bank.json', encoding='utf-8'))
THAT_MOI = {'HK253': '253'}  # đề thật thêm sau khi đã chốt đề chương và thi thử
Q = [q for q in TAT_CA if q['id'].split('-')[0] not in THAT_MOI.values()]
LQ = json.load(open(SRC / 'lesson_questions.json', encoding='utf-8'))
bai = {i: l for l, ids in LQ.items() for i in ids}
rd = random.Random(2019)
THAT = {'HK211 ca 7h': '7h', 'HK211 ca 9h': '9h', 'HK203': '203', 'HK202': '202'}
# chương: (số đề, số câu để dành cho thi thử)
KH = {1: (3, 8), 2: (4, 15), 3: (3, 9), 4: (4, 12), 5: (1, 2), 6: (3, 9), 7: (2, 4)}
SO_THU = 6
QB = {q['id']: q for q in Q}


def rai(ids):
    """Trộn rồi xếp xen kẽ theo bài, để lấy đoạn nào cũng có đủ các bài."""
    nhom = collections.defaultdict(list)
    for i in rd.sample(ids, len(ids)): nhom[bai[i]].append(i)
    vt = [((k + rd.random()) / len(v), i) for v in nhom.values() for k, i in enumerate(v)]
    return [i for _, i in sorted(vt)]


real = {ten: sorted(i for i in QB if i.startswith(t + '-')) for ten, t in THAT.items()}
dem = collections.Counter(QB[i]['ch'] for ids in real.values() for i in ids)
tong = sum(dem.values())
le = {c: dem[c] * 40 / tong for c in KH}
moi = {c: int(le[c]) for c in KH}
for c in sorted(KH, key=lambda c: moi[c] - le[c])[:40 - sum(moi.values())]: moi[c] += 1

practice, danh, luyen = {}, {}, {}
for c, (k, d) in KH.items():
    ds = rai([q['id'] for q in Q if q['ch'] == c and q['group'] == q['id']])
    la_that = [i for i in ds if i.split('-')[0] in THAT.values()]
    a = rd.sample(la_that, d // 2)
    danh[c] = a + rd.sample([i for i in ds if i not in la_that], d - d // 2)
    luyen[c] = [i for i in ds if i not in danh[c]]
    cap = list(itertools.combinations(range(k), 2))
    thua = 20 * k - len(luyen[c])           # số câu xuất hiện ở hai đề
    de = [[] for _ in range(k)]
    ds = luyen[c][:]
    for n in range(thua):
        x, y = cap[n % len(cap)]; i = ds.pop(rd.randrange(len(ds))); de[x].append(i); de[y].append(i)
    for i in ds: min(de, key=len).append(i)  # rải đều phần không trùng
    for x in de: rd.shuffle(x)
    practice[str(c)] = de

mocks = [[] for _ in range(SO_THU)]
for c in KH:
    can = moi[c] * SO_THU
    d = rd.sample(danh[c], len(danh[c])); cu = rai(luyen[c])[:can - len(d)]
    # chia câu để dành cho đề đang có ít câu mới nhất, rồi bù bằng câu đã luyện
    cho = [moi[c]] * SO_THU
    for i in d:
        k = min((k for k in range(SO_THU) if cho[k]), key=lambda k: (sum(x in danh[QB[x]['ch']] for x in mocks[k]), rd.random()))
        mocks[k].append(i); cho[k] -= 1
    for k in range(SO_THU):
        for _ in range(cho[k]): mocks[k].append(cu.pop())
for m in mocks: rd.shuffle(m)

# ---------------------------------------------------------------- tự kiểm tra
luyen_het = set(sum(luyen.values(), []))
for c, de in practice.items():
    tr = [len(set(a) & set(b)) for a, b in itertools.combinations(de, 2)]
    assert all(len(x) == len(set(x)) == 20 for x in de) and all(2 <= t <= 6 for t in tr), (c, tr)
    print(f'Chương {c}: {len(de)} đề, {len(set(sum(de, [])))} câu khác nhau, trùng từng cặp {tr}')
for m in mocks:
    p = sum(i in luyen_het for i in m) / 40
    assert len(set(m)) == 40 and .3 <= p <= .8, p
    print('Thi thử:', dict(sorted(collections.Counter(QB[i]['ch'] for i in m).items())), f'đã gặp {p:.0%}')
CH = {q['id']: q['ch'] for q in TAT_CA}
real.update({ten: sorted(i for i in CH if i.startswith(t + '-')) for ten, t in THAT_MOI.items()})
goc = {q['id'] for q in TAT_CA if q['group'] == q['id']}
assert goc <= luyen_het | set(sum(mocks + list(real.values()), [])), 'còn câu chưa vào đề nào'


def trong_so(ids):
    d = collections.Counter(CH[i] for i in ids)
    return ' · '.join(f'C{c} {d[c]} ({d[c] / len(ids):.1%})' for c in KH)


for ten, ids in real.items(): print(f'Trọng số chương {ten} ({len(ids)} câu):', trong_so(ids))
print('4 đề thật đầu (dùng để chia thi thử):', trong_so([i for ten in THAT for i in real[ten]]))
print(f'Cả {len(real)} đề thật:', trong_so(sum(real.values(), [])))
json.dump(dict(practice=practice, mocks=mocks, real=real), open(SRC / 'exams.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
