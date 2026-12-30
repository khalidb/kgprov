"""CQ2 as one SPARQL query (cq2.rq) over the corrected graph; MeSH 2025
membership is checked afterwards. Usage: python cq2_oxi.py [graph.ttl]"""
import re, time, collections, json, sys, pyoxigraph as ox
f=sys.argv[1] if len(sys.argv)>1 else 'stage1_weak_rev.ttl'
st=ox.Store(); st.bulk_load(path=f, format=ox.RdfFormat.TURTLE)
Q=open('cq2.rq').read()
t=time.time(); res=list(st.query(Q)); qt=round(time.time()-t,2)
mesh=set(re.findall(r'<DescriptorUI>(D\d+)</DescriptorUI>', open('../data/mesh/desc2025.xml',encoding='utf-8').read()))
seen=set(); c=collections.Counter(); multi=collections.Counter()
for r in res:
    gold=r['gold'].value; multi[gold]+=1
    if gold in seen: continue
    seen.add(gold); gv=r['gv'].value
    if gv not in mesh: c['EXCL']+=1; continue
    card=int(r['card'].value); inpool=r['inpool'] is not None; sel=r['sel'].value if r['sel'] is not None else None
    if card==0: o='U_supp'
    elif not inpool: o='U_pool'
    elif sel==gv: o='C'
    elif sel=='NO_MATCH': o='S_decl'
    else: o='S_wrong'
    c[o]+=1
R=c['U_supp']+c['U_pool']; S=c['S_decl']+c['S_wrong']
out={'graph':f,'query_seconds':qt,'rows':len(res),'golds':len(seen),'golds_with_several_rows':sum(1 for v in multi.values() if v>1),'counts':dict(c),'reachability':R,'selection':S,'pct':round(100*R/(R+S),2) if R+S else None}
print(out); json.dump(out,open('cq2_sparql_result.json','w'),indent=1)
