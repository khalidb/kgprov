import sys, time, rdflib
from pyshacl import validate
O='../kgprov/ontology/'
sh=rdflib.Graph(); sh.parse(O+'kgprov-shapes.ttl')
for f in sys.argv[1:]:
    t=time.time(); g=rdflib.Graph(); g.parse(f)
    ok, rg, txt = validate(g, shacl_graph=sh, inference='none')
    print(f, 'conforms', ok, round(time.time()-t,1),'s'); 
    if not ok: print(txt[:1500])
