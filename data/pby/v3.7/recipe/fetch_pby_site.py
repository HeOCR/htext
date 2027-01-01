"""Fetch the texts (txt, pointed as PBY serves them) and read-page metadata of PBY works by two authors who died in 1956. 2 s between requests, generic UA."""
# Run in the work folder; save the author pages a<id>.html there first.
import re,json,subprocess,time,hashlib,os,html
W=os.getcwd()+'/'; D=W+'pbysite/'; os.makedirs(D+'txt',exist_ok=True); os.makedirs(D+'read',exist_ok=True)
UA='research-crawler/1.0'
def get(u,out):
    r=subprocess.run(['curl','-s','-f','-L','-A',UA,'--retry','2','-o',out,'-w','%{http_code}',u],capture_output=True,text=True); time.sleep(2); return r.stdout
A={'647':'דבורה בארון','2893':'יעקב לוי'}; rows=[]
for a,name in A.items():
    h=open(f'{W}a{a}.html',encoding='utf-8').read()
    ids=list(dict.fromkeys(re.findall(r'href="/read/(\d+)"',h)))
    for i in ids:
        rp=D+f'read/{i}.html'; tp=D+f'txt/{i}.txt'
        if not os.path.exists(rp): get(f'https://benyehuda.org/read/{i}',rp)
        if not os.path.exists(tp): get(f'https://benyehuda.org/download/{i}?format=txt',tp)
        r=open(rp,encoding='utf-8',errors='replace').read() if os.path.exists(rp) else ''
        t=open(tp,'rb').read() if os.path.exists(tp) else b''
        title=html.unescape((re.search(r'<title>([^<]*)',r) or [None,''])[1]).strip()
        people=sorted(set(re.findall(r'href="/author/(\d+)"',r)))
        rows.append(dict(author_page=a,author=name,read_id=int(i),title=title[:200],authors_linked=people,txt_bytes=len(t),txt_sha256=hashlib.sha256(t).hexdigest() if t else None))
    print(name,len(ids),flush=True)
json.dump(rows,open(D+'works.json','w'),ensure_ascii=False,indent=1); print('DONE',len(rows))
