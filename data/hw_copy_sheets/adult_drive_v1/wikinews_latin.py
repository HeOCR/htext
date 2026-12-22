"""Sentences with a few Latin words from the Hebrew Wikinews dump (CC BY 2.5). Out: latin_cands.jsonl"""
import bz2, json, re, random, xml.etree.ElementTree as ET, unicodedata
RES = {int(x.split(':')[1]) for x in json.load(open('../reserved_wikinews.json'))}
NS = '{http://www.mediawiki.org/xml/export-0.11/}'
def clean(t):
    t = re.sub(r'<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->', '', t, flags=re.S)
    for _ in range(3): t = re.sub(r'\{\{[^{}]*\}\}', '', t)
    t = re.sub(r'\[\[(?:קובץ|File|Image|תמונה|קטגוריה|Category):[^\]]*\]\]', '', t)
    t = re.sub(r'\[\[[^\]|]*\|([^\]]*)\]\]', r'\1', t); t = re.sub(r'\[\[([^\]]*)\]\]', r'\1', t)
    t = re.sub(r'\[https?://\S+ ([^\]]*)\]', r'\1', t); t = re.sub(r'\[https?://\S+\]', '', t)
    t = re.sub(r"'{2,}", '', t); t = re.sub(r'<[^>]+>', '', t)
    return t
SPLIT = re.compile(r'(?<=[.?!])\s+(?=[\u05d0-\u05ea"(0-9A-Za-z])')
OK = re.compile('^[\u05d0-\u05ea A-Za-z0-9 ,.;:?!\'"\\-()\u05f3\u05f4–/%₪&]+$')
out = []
for ev, el in ET.iterparse(bz2.open('hewikinews-latest-pages-articles.xml.bz2'), events=('end',)):
    if el.tag != NS + 'page': continue
    if el.findtext(NS + 'ns') != '0' or el.find(NS + 'redirect') is not None: el.clear(); continue
    pid = int(el.findtext(NS + 'id')); title = el.findtext(NS + 'title'); txt = el.findtext(f'{NS}revision/{NS}text') or ''; rev = el.findtext(f'{NS}revision/{NS}id'); el.clear()
    if pid in RES: continue
    for para in clean(txt).split('\n'):
        if para.startswith(('*', '#', '=', '|', '{', '!', ':')): continue
        for s in SPLIT.split(para.strip()):
            w = s.split()
            lat = [x for x in w if re.search(r'[A-Za-z]{2,}', x)]
            if not 6 <= len(w) <= 12 or not 1 <= len(lat) <= 2 or not OK.match(s) or s[-1] not in '.?!' or not re.match('[\u05d0-\u05ea"(]', s): continue
            if s.count('"') % 2 or s.count('(') != s.count(')') or sum(bool(re.search('[\u05d0-\u05ea]', x)) for x in w) < len(w) - 2: continue
            out.append(dict(text=unicodedata.normalize('NFC', s), source='hewikinews', work_id=f'hewikinews:{pid}', title=title, revision=rev, words=len(w)))
with open('latin_cands.jsonl', 'w') as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(out), 'from', len({r['work_id'] for r in out}), 'articles'); random.seed(2)
for r in random.sample(out, 15): print(r['work_id'], '|', r['text'])
