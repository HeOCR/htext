"""Pick 300 copy prompts from cands.jsonl: registers by quota, every Hebrew letter (finals too) covered at least MIN times,
nothing that shares a 6-word run with an excluded text (the hw pool and earlier rounds)."""
import json, random, re, sys, collections
random.seed(1222); MIN = 12
C = [json.loads(l) for l in open('cands.jsonl')]
EXCL = [json.loads(l)['text'] for l in open('../hw_sentence_pool_v1.jsonl')]
for p in sys.argv[2:]:
    for l in open(p):
        l = l.strip()
        if not l: continue
        try: o = json.loads(l); EXCL += [o['text']] if isinstance(o, dict) and 'text' in o else [x['text'] for x in o.get('lines', [])] if isinstance(o, dict) else []
        except json.JSONDecodeError: EXCL.append(l)
norm = lambda s: re.sub(r'[^\u05d0-\u05eaA-Za-z0-9 ]', '', s).split()
def grams(s, n=6):
    w = norm(s); return {' '.join(w[i:i+n]) for i in range(max(1, len(w) - n + 1))}
BAD = set().union(*(grams(t) for t in EXCL)); FULL = {' '.join(norm(t)) for t in EXCL}
PROC = re.compile(r'חבר הכנסת|חברת הכנסת|חברי הכנסת|היושב|יושב-ראש|יושבת-ראש|רבותי|אדוני|גבירתי|קריאה|הצבעה|הסתייגות|מליאה|במליאה|נצביע|בעד|נגד')
DATE = re.compile(r'\b(19\d\d|20\d\d)\b|\d+ ב(ינואר|פברואר|מרס|מרץ|אפריל|מאי|יוני|יולי|אוגוסט|ספטמבר|אוקטובר|נובמבר|דצמבר)')
def kind(r):
    t = r['text']
    if r['source'] == 'knesset-laws': return 'list' if re.match(r'^\(\S{1,3}\)', t) else 'law'
    if r['source'] == 'pby': return 'prose'
    if DATE.search(t): return 'date'
    if re.search(r'\d', t): return 'digits'
    return 'speech'
QUOTA = {'speech': 130, 'date': 35, 'digits': 40, 'list': 30, 'law': 20, 'prose': 45}
pool = collections.defaultdict(list); dropped = 0
for r in C:
    if ' '.join(norm(r['text'])) in FULL or grams(r['text']) & BAD: dropped += 1; continue
    k = kind(r)
    if re.search(r'- -|–\s*–|עמ\'|\s\d+[;.]$|\bנוסח חדש\b|\(תיקון|תתוקן|בטל ;|לפרט \d|נתקבל|^\d+\s', r['text']): continue
    if k in ('speech', 'date', 'digits') and PROC.search(r['text']): continue
    if k == 'list' and len(re.findall(r'\(\S{1,3}\)', r['text'])) > 2: continue
    pool[k].append(dict(r, kind=k))
for k in pool: random.shuffle(pool[k])
pick, per = [], collections.Counter()
for k, q in QUOTA.items():
    n = 0
    for r in pool[k]:
        if per[r['work_id']] >= 2: continue
        pick.append(r); per[r['work_id']] += 1; n += 1
        if n == q: break
LET = [chr(c) for c in range(0x5d0, 0x5eb)]
def cover(P): c = collections.Counter(ch for r in P for ch in r['text']); return {l: c[l] for l in LET}
for _ in range(400):                                # swap in a sentence of the same kind that holds the rarest letter
    cv = cover(pick); low = min(LET, key=lambda l: cv[l])
    if cv[low] >= MIN: break
    i = max(range(len(pick)), key=lambda j: sum(cv[ch] for ch in pick[j]['text'] if ch in LET) / max(1, len(pick[j]['text'])) if low not in pick[j]['text'] else -1)
    k = pick[i]['kind']; cand = next((r for r in pool[k] if low in r['text'] and r not in pick and per[r['work_id']] < 2), None)
    if cand is None: break
    per[pick[i]['work_id']] -= 1; pick[i] = cand; per[cand['work_id']] += 1
random.shuffle(pick)
for n, r in enumerate(pick, 1): r['id'] = f'ad1-{n:03d}'
with open('adult_drive_v1.jsonl', 'w') as f:
    for r in pick: f.write(json.dumps({k: r[k] for k in ('id', 'text', 'kind', 'source', 'work_id', 'words', 'shard', 'row_group')}, ensure_ascii=False) + '\n')
cv = cover(pick); print(len(pick), collections.Counter(r['kind'] for r in pick), 'excluded by overlap', dropped, 'rarest', sorted(cv.items(), key=lambda x: x[1])[:6])
