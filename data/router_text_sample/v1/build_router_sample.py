"""Labelled text sample for a print-kind signal (Bible / rabbinic / modern): lines from htext-cc0 v1.2, random row groups,
eval's reserved works and ranges left out. Usage: build_router_sample.py OUT.jsonl [LINES_PER_CLASS]"""
import json, random, re, sys, collections
import pyarrow.parquet as pq, fsspec
R, REV = 'HeOCR/htext-cc0', 'e7aee62785f66f86a03113f3e537f141885c2fe6'
RES = json.load(open('reserved_rabbinic.json')); RES_SEF = {'sefaria:' + w for w in RES['sefaria']}
RES_PBY = {'pby:' + w for w in json.load(open('reserved_pby.json'))}; RES_PLEN = set(json.load(open('reserved_plenary.json')))
RES_TAN = re.compile(r'^tanakh:(?:Ezek\.40|Ezra\.2|Neh\.3|Neh\.7)\.')   # reserved ranges and the parallel, whole chapters
HEB = re.compile('[\u05d0-\u05ea]')
PLAN = {  # class: (source, variants, shards)
    'bible': ('tanakh', ('plain', 'niqqud'), (0,)),
    'rabbinic': ('sefaria', ('plain', 'niqqud'), tuple(range(1, 15))),
    'modern_prose': ('pby', ('plain',), tuple(range(15, 21))),
    'modern_speech': ('knesset-plenary', ('transcription',), tuple(range(27, 38))),
}
def main(out, n):
    random.seed(1222); fs = fsspec.filesystem('https'); rows = []; dropped = collections.Counter()
    for cls, (src, variants, shards) in PLAN.items():
        pool = []
        for k in random.sample(shards, min(10 if cls == 'rabbinic' else 4, len(shards))):
            with fs.open(f'https://huggingface.co/datasets/{R}/resolve/{REV}/data/train-{k:05d}.parquet', 'rb') as f:
                pf = pq.ParquetFile(f); g = 0 if cls == 'bible' else random.randrange(pf.num_row_groups)   # all Tanakh rows are in shard 0, row group 0
                t = pf.read_row_group(g, columns=['text', 'variant', 'source', 'work_id', 'edition']).to_pylist()
            for r in t:
                if r['source'] != src or r['variant'] not in variants: continue
                w = r['work_id'] or ''
                if w in RES_SEF or w in RES_PBY or w in RES_PLEN or RES_TAN.match(w): dropped[cls] += 1; continue
                if len(r['text'].split()) < 4 or len(HEB.findall(r['text'])) < 10: continue
                pool.append(dict(text=r['text'], label=cls, source=src, variant=r['variant'], work_id=w, edition=r['edition'], shard=k, row_group=g))
        random.shuffle(pool); per = collections.Counter(); take = []
        for r in pool:                                   # at most 2% of a class from one work
            if per[r['work_id']] < max(20, n // 50): per[r['work_id']] += 1; take.append(r)
            if len(take) == n: break
        rows += take; print(cls, len(take), 'works', len(per), 'variants', dict(collections.Counter(r['variant'] for r in take)))
    random.shuffle(rows)
    with open(out, 'w') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('dropped as reserved', dict(dropped))
main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10000)
