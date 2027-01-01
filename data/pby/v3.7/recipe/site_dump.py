"""Wrap PBY site texts of two creators who died in 1956 (Dvora Baron, Jacob Levy) as a public_domain_dump-shaped folder,
so htext's own PBY builder processes them. Only works PBY itself marks "נחלת הכלל" are taken.
Usage: python -I site_dump.py SITE_DIR CREATORS_IN OUT_DUMP CREATORS_OUT"""
import csv,json,sys,os,hashlib
site,cin,out,cout=sys.argv[1:5]
W=json.load(open(f'{site}/works.json',encoding='utf-8'))
WD=json.load(open(f'{site}/wikidata-lookup.json',encoding='utf-8'))
Q={'647':'Q15133288','2893':'Q7063104','857':'Q45765','859':'Q124926','860':'Q271457','864':'Q93841','865':'Q228546','193':'Q5685','4656':'Q42156','4184':'Q43444'}
HE={'647':'דבורה בארון','2893':'יעקב לוי','857':"ג'ק לונדון",'859':'יעקב שאפנר','860':'אלכסנדר קופרין','864':'פטר רוזגר','865':'אלפונס דודה','193':"אנטון צ'כוב",'4656':'אנרי ברגסון','4184':'גוסטב פלובר'}
LANG={'אנגלית':'en','גרמנית':'de','רוסית':'ru','צרפתית':'fr','יידיש':'yi'}
KEEP=set('\u05BE\u05C0\u05C3\u05C6\u05BD\u05BF')
import re
YEAR=r'(ת[רש]["\'״׳]?[א-ת]{0,2}["\'״׳]?[א-ת]?|\d{4}|גל[\'׳]|חוב[\'׳])'
PAREN=re.compile(r'^\(.*'+YEAR+r'.*\)\.?$')
PERIODICAL=re.compile(r'^[^,()]{2,25}, .*ת[רש].*\(.*\d{1,2}\.\d{1,2}\.\d{4}.*\)\.?$|^[^,()]{2,25}, .*ת[רש]["\'״׳]?[א-ת]*["\'״׳]?[א-ת]? \([^)]*\d{4}[^)]*\)\.?$')
WORDS=('חיבור זה נדפס','מן העזבון','תורגם על ידי ד','נדפס ב"','נדפס בחתימה','סיפור זה תורגם')
def is_note(l):
    t=l.strip(); return bool(t) and (PAREN.match(t) or PERIODICAL.match(t) or any(w in t for w in WORDS))
def clean_baron(text, log):
    L=text.split('\n'); end=len(L)
    for i,l in enumerate(L):
        if 'הפיקו מתנדבי' in l or '↩' in l: end=i; break
    body=[i for i in range(1,end) if L[i].strip()]
    drop=set(i for i in body if PAREN.match(L[i].strip()))
    tail=body[-8:]
    first=next((i for i in tail if is_note(L[i])),None)
    if first is not None: drop|={i for i in body if i>=first}
    for i in sorted(drop): log.append(L[i]); L[i]=''
    return '\n'.join(L)
def strip(s): return ''.join(ch for ch in s if not ('\u0591'<=ch<='\u05C7' and ch not in KEEP))
os.makedirs(f'{out}/txt/site',exist_ok=True); os.makedirs(f'{out}/txt_stripped/site',exist_ok=True)
rows=[]; taken=[]; removed={}
for w in W:
    if w['pby_mark']!='public_domain' or not w['genre']: continue
    i=w['read_id']; others=[a for a in w['authors_linked'] if a not in ('647','2893','760')]
    me=[a for a in w['authors_linked'] if a in ('647','2893')]
    assert len(me)==1, (i,w['authors_linked'])
    if w['orig_lang']:
        assert len(others)==1,(i,others); au,tr=others,me
    else:
        assert not others,(i,others); au,tr=me,[]
    t=open(f'{site}/txt/{i}.txt',encoding='utf-8').read()
    if me==['647']:
        log=[]; t=clean_baron(t,log); removed[i]=log
    open(f'{out}/txt/site/m{i}.txt','w',encoding='utf-8').write(t)
    open(f'{out}/txt_stripped/site/m{i}.txt','w',encoding='utf-8').write(strip(t))
    rows.append({'ID':str(i),'path':f'/site/m{i}','title':w['title'].split(' / ')[0],'authors':', '.join(HE[a] for a in au),'translators':', '.join(HE[a] for a in tr),
        'author_uris':', '.join('https://wikidata.org/wiki/'+Q[a] for a in au),'translator_uris':', '.join('https://wikidata.org/wiki/'+Q[a] for a in tr),
        'original_language':LANG.get(w['orig_lang'],'') if w['orig_lang'] else '','genre':'Translation missing: he.'+w['genre'],'source_edition':w['edition'] or ''})
    taken.append(i)
with open(f'{out}/pseudocatalogue.csv','w',encoding='utf-8',newline='') as f:
    x=csv.DictWriter(f,fieldnames=list(rows[0])); x.writeheader(); x.writerows(rows)
json.dump(removed,open(f'{out}/removed-editor-notes.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
open(f'{out}/VERSION','w').write('pby-site-2027-01-01\n')
C=json.load(open(cin,encoding='utf-8')); have={c['qid'] for c in C['creators']}
add=[]
for a,q in Q.items():
    if q in have: continue
    for e in WD.get(a,[]):
        if e[0]==q:
            add.append({'qid':q,'label_he':HE[a],'label_en':e[1],'death_year':int(e[4][0].lstrip('+')),'death_year_precision':'year','birth_year':int(e[3][0].lstrip('+')) if e[3] else None,'wikidata_revision':e[5]})
missing=[q for a,q in Q.items() if q not in have and q not in {r['qid'] for r in add}]
C['creators']=C['creators']+add; json.dump(C,open(cout,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('works',len(rows),'added creators',[(r['qid'],r['death_year']) for r in add],'still missing',missing)
