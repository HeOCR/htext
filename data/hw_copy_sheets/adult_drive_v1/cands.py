import json, random, re, collections, unicodedata, sys
import pyarrow.parquet as pq, fsspec
R, REV = 'HeOCR/htext-cc0', 'e7aee62785f66f86a03113f3e537f141885c2fe6'
RES_PBY = {'pby:'+w for w in json.load(open('../reserved_pby.json'))}; RES_PLEN = set(json.load(open('../reserved_plenary.json')))
SPLIT = re.compile(r'(?<=[.?!;])\s+(?=[\u05d0-\u05ea"(0-9])')
OK = re.compile('^[\u05d0-\u05ea A-Za-z0-9 ,.;:?!\'"\\-()\u05f3\u05f4–/%₪]+$')
def sents(rows):
    by = collections.defaultdict(list)
    for r in rows: by[r['work_id']].append(r['text'].strip())
    for w, lines in by.items():
        if w.startswith('pby:') and sum(l[-1:] in ',.;:!?' for l in lines) / len(lines) > 0.4: continue
        text = re.sub(r'\s+', ' ', re.sub(r'(?<=[\u05d0-\u05ea])-\s+(?=[\u05d0-\u05ea])', '', ' '.join(lines)))
        for s in SPLIT.split(text): yield w, s.strip()
fs = fsspec.filesystem('https'); random.seed(int(sys.argv[2])); out = {}
plan = [('knesset-plenary', 'transcription', k) for k in range(27, 38)] + [('knesset-laws', 'plain', 21)] + [('pby', 'plain', k) for k in range(15, 21)]
for src, var, k in plan:
    with fs.open(f'https://huggingface.co/datasets/{R}/resolve/{REV}/data/train-{k:05d}.parquet', 'rb') as f:
        pf = pq.ParquetFile(f); gs = [0] if src == 'knesset-laws' else random.sample(range(pf.num_row_groups), 2)
        for g in gs:
            rows = [r for r in pf.read_row_group(g, columns=['text', 'variant', 'source', 'work_id']).to_pylist() if r['source'] == src and r['variant'] == var]
            for w, s in sents(rows):
                if w in RES_PBY or w in RES_PLEN: continue
                n = len(s.split())
                if not 6 <= n <= 12 or not OK.match(s) or not re.match('[\u05d0-\u05ea0-9"(]', s) or s[-1] not in '.?!;': continue
                if s.count('"') % 2 or s.count('(') != s.count(')') or any(len(x) > 16 for x in s.split()): continue
                key = re.sub(r'[^\u05d0-\u05eaA-Za-z0-9]', '', s)
                out.setdefault(key, dict(text=unicodedata.normalize('NFC', s), source=src, work_id=w, words=n, shard=k, row_group=g))
with open(sys.argv[1], 'w') as f:
    for r in out.values(): f.write(json.dumps(r, ensure_ascii=False) + '\n')
c = list(out.values()); print(len(c), collections.Counter(r['source'] for r in c), 'digits', sum(bool(re.search(r'\d', r['text'])) for r in c), 'latin', sum(bool(re.search(r'[A-Za-z]{2,}', r['text'])) for r in c))
