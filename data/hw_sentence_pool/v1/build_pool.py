"""Sentence pool for handwriting rounds: real sentences of 6-14 words from htext-cc0 v1.2 (Ben-Yehuda prose, plain; Knesset
plenary 1949-1975, transcription). Lines of one work are joined in order and split into sentences. Reserved works and units
(eval's reservations at restricted-eval main) are left out. Usage: build_pool.py OUT.jsonl"""
import json, random, re, sys, collections, hashlib, unicodedata
import pyarrow.parquet as pq, fsspec
R, REV = 'HeOCR/htext-cc0', 'e7aee62785f66f86a03113f3e537f141885c2fe6'
RES_PBY = set(json.load(open('reserved_pby.json'))); RES_PLEN = set(json.load(open('reserved_plenary.json')))
HEB = re.compile('[\u05d0-\u05ea]'); BAD = re.compile(r'[A-Za-z0-9\u0591-\u05c7\[\]{}<>*#@/\\|_=+~^%$&]|\.\.|--|׳׳')
OK_CHARS = re.compile('^[\u05d0-\u05ea ,.;:?!\'"\\-()\u05f3\u05f4–]+$')
SPLIT = re.compile(r'(?<=[.?!])\s+(?=[\u05d0-\u05ea"(])')
ARCHAIC = re.compile(r'(?:^|\s)(?:הנה|אנכי|ויאמר|ותאמר|לאמר|ויהי|ותהי|ויען|ותען|הנני|אנוכי|לכן|עליכם)(?:\s|$)')
PROCEDURE = re.compile(r'חבר הכנסת|חברת הכנסת|חברי הכנסת|היושב|יושב-ראש|יושבת-ראש|רבותי|אדוני|גבירתי|קריאה|קריאות|הצבעה|הסתייגות|מליאה|במליאה|סעיף')
def sentences(rows):
    by = collections.defaultdict(list)
    for r in rows: by[r['work_id']].append(r['text'].strip())
    for w, lines in by.items():
        if not lines: continue
        ends = sum(l[-1:] in ',.;:!?' for l in lines) / len(lines)
        if w.startswith('pby:') and ends > 0.4: continue                     # verse, not prose
        text = re.sub(r'(?<=\S)-\s+(?=\S)', '', ' '.join(lines)); text = re.sub(r'\s+', ' ', text)
        for s in SPLIT.split(text): yield w, s.strip()
def keep(s):
    if not s or s[-1] not in '.?!' or not HEB.match(s[0]) or BAD.search(s) or not OK_CHARS.match(s) or ':' in s: return False
    w = s.split(); 
    if not 6 <= len(w) <= 14 or any(len(x.strip('.,;?!"\'()')) > 14 for x in w) or ARCHAIC.search(s) or PROCEDURE.search(s) or '־' in s: return False
    if s.count('"') % 2 or s.count('(') != s.count(')') or sum(len(x) <= 1 for x in w) > 2: return False
    return True
def main(out):
    random.seed(20261222); fs = fsspec.filesystem('https'); pool = {}; seen = set(); counts = collections.Counter()
    plan = [('pby', 'plain', k) for k in (15, 16, 17, 18, 19, 20)] * 2 + [('knesset-plenary', 'transcription', k) for k in (27, 29, 31, 33, 35, 37)] * 2
    used = set()
    for src, var, k in plan:
        with fs.open(f'https://huggingface.co/datasets/{R}/resolve/{REV}/data/train-{k:05d}.parquet', 'rb') as f:
            pf = pq.ParquetFile(f); g = random.choice([g for g in range(pf.num_row_groups) if (k, g) not in used]); used.add((k, g))
            rows = [r for r in pf.read_row_group(g, columns=['text', 'variant', 'source', 'work_id']).to_pylist() if r['source'] == src and r['variant'] == var]
        for w, s in sentences(rows):
            wid = w.split(':', 1)[1]
            if (w.startswith('pby:') and wid in RES_PBY) or w in RES_PLEN: counts['reserved'] += 1; continue
            if not keep(s): continue
            key = re.sub(r'[^\u05d0-\u05ea]', '', s)
            if key in seen: continue
            seen.add(key); pool[key] = dict(text=unicodedata.normalize('NFC', s), source=src, work_id=w, words=len(s.split()), shard=k, row_group=g)
        counts[src] = sum(v['source'] == src for v in pool.values())
    rows = list(pool.values()); random.shuffle(rows)
    per = collections.defaultdict(int); final = []
    for r in rows:                                    # at most 3 sentences of one work, so the pool is varied
        if per[r['work_id']] < (3 if r['source'] == 'pby' else 60): per[r['work_id']] += 1; final.append(r)
    take = {'knesset-plenary': 6000, 'pby': 4000}; got = collections.Counter(); final2 = []
    for r in final:
        if got[r['source']] < take[r['source']]: got[r['source']] += 1; final2.append(r)
    final = final2
    with open(out, 'w') as f:
        for r in final: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(dict(counts), 'kept', len(final), collections.Counter(r['source'] for r in final), 'works', len(per))
main(sys.argv[1])
