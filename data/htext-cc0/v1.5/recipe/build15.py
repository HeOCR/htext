"""htext-cc0 v1.5 = v1.4 + pby-v3.6 (27 dump works) + pby-v3.7 (133 PBY site works) + sefaria-v3.4-cc0 (Otzar Midrashim), minus 20 PBY works whose later editor's parts are not yet marked line by line (left out whole until marked):
creators who died in 1956, free as of 2027 (rights hold v14). Same dedupe as v1: exact (variant, text), first row in component
order kept, later components listed in `sources`. Untouched v1.4 shards are hard-linked."""
import gzip,json,hashlib,os,sys,collections
import pyarrow as pa, pyarrow.parquet as pq
# Usage: HTEXT_V14=<htext-cc0 v1.4 folder> python build15.py, run in the work folder holding out-pby-v3.6, out-pby-v3.7, out-sefaria-v3.4 and pbysite/
V14=os.environ['HTEXT_V14']; D=os.getcwd()+'/'; OUT=D+'htext-cc0-v1.5'
site={w['read_id']:w for w in json.load(open(D+'pbysite/works.json',encoding='utf-8'))}
rows=[]
def pby(rel,ver,ed_of):
    idx={}
    for l in gzip.open(D+f'out-pby-{ver}/pby_line_index.v1.jsonl.gz','rt'):
        r=json.loads(l); idx[r['sha256']]=r['pby_work_id']
    for sub in ('plain','niqqud'):
        for line in open(D+f'out-pby-{ver}/pby_lines_il_{sub}_{ver}.txt',encoding='utf-8'):
            t=line.rstrip('\n'); w=idx[hashlib.sha256(t.encode()).hexdigest()]
            rows.append(dict(text=t,variant=sub,lang='he',source='pby',source_release=rel,sources=[rel],licence='Public Domain',work_id=f'pby:{w}',edition=ed_of(w)))
pby('pby-v3.6','v3.6',lambda w:None)
pby('pby-v3.7','v3.7',lambda w:site[int(w)]['edition'] or None)
for sub,f in (('plain','sefaria_cc0_lines_plain_he_v3.4.txt'),('niqqud','sefaria_cc0_lines_niqqud_he_v3.4.txt')):
    for line in open(D+'out-sefaria-v3.4/'+f,encoding='utf-8'):
        rows.append(dict(text=line.rstrip('\n'),variant=sub,lang='he',source='sefaria',source_release='sefaria-v3.4-cc0',sources=['sefaria-v3.4-cc0'],licence='Public Domain',work_id='sefaria:Otzar Midrashim',edition='Otzar Midrashim, New York, 1915'))
HOLD={f'pby:{x}' for x in (8460,27915,30817,34142,54362,24670,27784,25404,26224,23738,44630,11772,42510,37695,38470,6837,41469,43852,54339,61842)}
held=collections.Counter(); heldv=collections.Counter(); heldrel=collections.Counter()
new={}; keep=[]; inner=0
for r in rows:
    k=(r['variant'],r['text'])
    if k in new:
        if r['source_release'] not in new[k]['sources']: new[k]['sources'].append(r['source_release'])
        inner+=1; continue
    new[k]=r; keep.append(r)
print('rows',len(rows),'after inner dedupe',len(keep),flush=True)
os.makedirs(OUT+'/data',exist_ok=True)
hit=collections.Counter(); M=json.load(open(V14+'/build_manifest.json',encoding='utf-8')); files={}
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
shards=sorted(f for f in os.listdir(V14+'/data') if f.endswith('.parquet'))
for f in shards:
    p=pq.ParquetFile(f'{V14}/data/{f}'); o=f'{OUT}/data/{f}'; touched=False; tables=[]
    for g in range(p.num_row_groups):
        t=p.read_row_group(g)
        wid=t.column('work_id').to_pylist(); mask=[x not in HOLD for x in wid]
        if not all(mask):
            touched=True
            for x,ok,v,rl in zip(wid,mask,t.column('variant').to_pylist(),t.column('source_release').to_pylist()):
                if not ok: held[x]+=1; heldv[v]+=1; heldrel[rl]+=1
            t=t.filter(pa.array(mask))
        tx=t.column('text').to_pylist(); va=t.column('variant').to_pylist()
        m=[j for j,(a,b) in enumerate(zip(va,tx)) if (a,b) in new]
        if m:
            touched=True; src=t.column('sources').to_pylist()
            for j in m:
                r=new.pop((va[j],tx[j])); keep.remove(r) if False else None; r['_dup']=True
                src[j]=src[j]+[x for x in r['sources'] if x not in src[j]]; hit[r['source_release']]+=1
            t=t.set_column(t.schema.get_field_index('sources'),'sources',pa.array(src,type=t.schema.field('sources').type))
        tables.append(t)
    if touched:
        w=pq.ParquetWriter(o,p.schema_arrow,compression='zstd')
        for t in tables: w.write_table(t,row_group_size=200000)
        w.close()
    else: os.link(f'{V14}/data/{f}',o)
    files['data/'+f]=dict(rows=sum(x.num_rows for x in tables),sha256=sha(o),bytes=os.path.getsize(o),changed=touched)
    print(f,'touched' if touched else 'linked',flush=True)
add=[r for r in keep if not r.get('_dup')]
schema=pq.ParquetFile(f'{V14}/data/{shards[0]}').schema_arrow
name=f'train-{len(shards):05d}.parquet'; o=f'{OUT}/data/{name}'
tbl=pa.Table.from_pylist([{k:r[k] for k in schema.names} for r in add],schema=schema); pq.write_table(tbl,o,compression='zstd',row_group_size=200000)
files['data/'+name]=dict(rows=tbl.num_rows,sha256=sha(o),bytes=os.path.getsize(o),changed=True)
st=M['stats']; old=json.loads(json.dumps(st)); st['rows_in']+=len(rows); st['rows_out']+=len(add)-sum(held.values())
for k,v in heldv.items(): st['by_variant'][k]-=v
for k,v in heldrel.items(): st['by_source'][k]-=v
by_rel=collections.Counter(r['source_release'] for r in add); by_var=collections.Counter(r['variant'] for r in add)
for k,v in by_rel.items(): st['by_source'][k]=st['by_source'].get(k,0)+v
for k,v in by_var.items(): st['by_variant'][k]+=v
M['order']=M['order']+['pby-v3.6','pby-v3.7','sefaria-v3.4-cc0']
M['files']=files
per=collections.Counter((r['source_release'],r['work_id'],r['variant']) for r in add)
M['post_filter_v1_5']=dict(release='v1.5',added_to='htext-cc0 v1.4',rule='creators who died in 1956 are public domain in Israel from 1 January 2027 (HeOCR rights hold v14, restricted-eval c1e8afe5); builds with as_of 2027',
    rows_offered=len(rows),dropped_inner_duplicates=inner,already_in_v1_4=dict(hit),rows_added=len(add),added_by_source_release=dict(by_rel),added_by_variant=dict(by_var),
    left_out_until_marked=dict(rule='PBY works that mix the author\'s text with a later editor\'s text whose boundaries are not yet marked line by line; left out whole, back when marked',rows_removed=sum(held.values()),by_work=dict(held),by_variant=dict(heldv),by_source_release=dict(heldrel)))
json.dump(M,open(OUT+'/build_manifest.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(dict(left_out=dict(held),added={f'{a}|{b}|{c}':v for (a,b,c),v in per.items()},already_in_v1_4=dict(hit),old=old,new=st),open(D+'diff-v1.5.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('left out',sum(held.values()),dict(held));print('added',len(add),dict(by_rel),dict(by_var),'already in v1.4',dict(hit),'rows_out',st['rows_out'])
