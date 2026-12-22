"""v1.1 of the adult copy sheets: the same ids; prompts that share 6 words with an excluded text are swapped for unused
candidates of the same kind, and 10 speech prompts give way to Hebrew Wikinews sentences with Latin words (CC BY 2.5)."""
import json, re, random, collections, sys
random.seed(11)
import importlib.util
V1 = [json.loads(l) for l in open('adult_drive_v1.before.jsonl')]
C = [json.loads(l) for l in open('cands.jsonl')]; L = [json.loads(l) for l in open('../wikinews/latin_cands.jsonl')]
EXCL = [json.loads(l)['text'] for l in open('../hw_sentence_pool_v1.jsonl')] + [l.strip() for l in open('excluded_rounds.txt') if l.strip()]
for p in sys.argv[1:]: EXCL += [l.strip() for l in open(p) if l.strip()]
norm = lambda s: re.sub(r'[^\u05d0-\u05eaA-Za-z0-9 ]', '', s).split()
def grams(s, n=6):
    w = norm(s); return {' '.join(w[i:i+n]) for i in range(max(1, len(w) - n + 1))}
BAD = set().union(*(grams(t) for t in EXCL))
spec = importlib.util.spec_from_file_location('pp', 'pick_prompts.py')   # reuse kind() and the filters' regexes without running it
src = open('pick_prompts.py').read(); ns = {}
exec(src.split("pool = collections.defaultdict")[0].split("C = [json.loads")[0] + src[src.index('PROC ='):src.index('QUOTA =')], ns)
kind, PROC = ns['kind'], ns['PROC']
JUNK = re.compile(r"- -|–\s*–|עמ'|\s\d+[;.]$|\bנוסח חדש\b|\(תיקון|תתוקן|בטל ;|לפרט \d|נתקבל|^\d+\s")
used = {r['text'] for r in V1}; per = collections.Counter(r['work_id'] for r in V1)
pool = collections.defaultdict(list)
for r in C:
    if r['text'] in used or grams(r['text']) & BAD or JUNK.search(r['text']): continue
    k = kind(r)
    if k in ('speech', 'date', 'digits') and PROC.search(r['text']): continue
    if k == 'list' and len(re.findall(r'\(\S{1,3}\)', r['text'])) > 2: continue
    pool[k].append(dict(r, kind=k))
for k in pool: random.shuffle(pool[k])
out, swapped = [], 0
for r in V1:
    if grams(r['text']) & BAD or re.match(r'^\d+[,.]', r['text']):   # overlap, or a fragment cut at its start
        new = next(c for c in pool[r['kind']] if per[c['work_id']] < 2 and c['text'] not in used)
        used.add(new['text']); per[new['work_id']] += 1; per[r['work_id']] -= 1; out.append(dict(new, id=r['id'])); swapped += 1
    else: out.append(r)
LAT = [r for r in L if not grams(r['text']) & BAD and not re.search(r'RPG|קראק|נפצע|נהרג', r['text'])]
random.shuffle(LAT); seen = set(); lat = []
for r in LAT:
    if r['work_id'] not in seen: seen.add(r['work_id']); lat.append(r)
    if len(lat) == 10: break
slots = [i for i, r in enumerate(out) if r['kind'] == 'speech'][-10:]
for i, r in zip(slots, lat): out[i] = dict(r, id=out[i]['id'], kind='latin')
LET = [chr(c) for c in range(0x5d0, 0x5eb)]; cv = collections.Counter(ch for r in out for ch in r['text'])
keys = ('id', 'text', 'kind', 'source', 'work_id', 'words', 'shard', 'row_group', 'title', 'revision')
with open('adult_drive_v1.1.jsonl', 'w') as f:
    for r in out: f.write(json.dumps({k: r[k] for k in keys if k in r}, ensure_ascii=False) + '\n')
print('swapped for overlap', swapped, '| latin', len(lat), '| kinds', collections.Counter(r['kind'] for r in out), '| rarest', sorted(((l, cv[l]) for l in LET), key=lambda x: x[1])[:4])
