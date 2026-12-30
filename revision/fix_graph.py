"""Corrections to the released KGPROV graph of run stage1_weak (revision 1).

Input:  stage1_weak_clean.ttl and the run's result tables (same folder),
        BC5CDR development set (../data/bc5cdr).
Output: stage1_weak_rev.ttl and fix_graph_report.json.

Every added or retyped node keeps its original IRI where one exists; nodes
added by this script carry rdfs:comment "added in revision 1".
"""
import csv, collections, hashlib, json, rdflib
from rdflib import Literal, URIRef, BNode
from rdflib.namespace import RDF, RDFS, XSD
P = rdflib.Namespace('http://www.w3.org/ns/prov#')
K = rdflib.Namespace('https://w3id.org/kgprov#')
RUN = 'https://w3id.org/kgprov/run/'
def run(x): return URIRef(RUN + x)
NOTE = Literal('added in revision 1')
rep = {}
g = rdflib.Graph(); g.parse('stage1_weak_clean.ttl', format='turtle')
rep['triples_in'] = len(g)

# 1. Activities typed as entities
n = 0
for cls in ('ToolInvocation', 'VerificationCheck', 'UnboundedGeneration'):
    for s in list(g.subjects(RDF.type, K[cls])):
        if (s, RDF.type, P.Entity) in g:
            g.remove((s, RDF.type, P.Entity)); g.add((s, RDF.type, P.Activity)); n += 1
rep['retyped_as_activity'] = n

# 2. Enforcement mode
n = 0
for s in list(g.subjects(K.constraintEnforcement, Literal('DECODE_TIME'))):
    g.set((s, K.constraintEnforcement, Literal('POST_VALIDATED'))); n += 1
rep['enforcement_relabelled'] = n

# Grounding activities and decisions
rows = [r for r in csv.DictReader(open('results/tier1_arm_decisions.csv')) if r['arm'] == 'weak_arm']
acts = set(g.subjects(K.phase, Literal('phase2_tier1_weak_arm')))
ent2act = {}
for a in acts:
    for o in g.objects(a, P.used):
        if '/run/E_' in str(o): ent2act[str(o).split('/run/')[1]] = a
key_act = {}
for r in rows:
    for e in r['covered_entity_ids'].split('|'):
        if e in ent2act: key_act[(r['dedup_norm'], r['dedup_category'])] = ent2act[e]
added_used = 0; nomatch_added = 0
NM = run('NO_MATCH')
g.add((NM, RDF.type, P.Entity)); g.add((NM, K.memberValue, Literal('NO_MATCH'))); g.add((NM, RDFS.comment, NOTE))
done_nm = set()
empty = 0
for r in rows:
    key = (r['dedup_norm'], r['dedup_category'])
    ents = [e for e in r['covered_entity_ids'].split('|') if e]
    if r['outcome'] == 'NOT_CALLED':
        # 5. empty space for a suppressed pool
        h = hashlib.sha1(('|'.join(key) + '|' + ','.join(sorted(ents))).encode()).hexdigest()[:12]
        a, s = run('ACT_nc_' + h), run('CS_empty_' + h)
        for t, c in ((s, P.Collection), (s, K.ConstraintSpace), (s, K.DerivedConstraintSpace)):
            g.add((t, RDF.type, c))
        g.add((s, K.cardinality, Literal(0, datatype=XSD.integer)))
        g.add((s, K.constraintEnforcement, Literal('POST_VALIDATED')))
        g.add((s, K.spaceKind, Literal('top_k'))); g.add((s, RDFS.comment, NOTE))
        g.add((a, RDF.type, P.Activity)); g.add((a, K.phase, Literal('phase2_tier1_weak_arm')))
        g.add((a, K.wasConstrainedBy, s)); g.add((a, P.used, s)); g.add((a, RDFS.comment, NOTE))
        for e in ents: g.add((a, P.used, run(e)))
        empty += 1
        continue
    a = key_act.get(key)
    if a is None: continue
    for e in ents:
        if (a, P.used, run(e)) not in g: g.add((a, P.used, run(e))); added_used += 1
    # 6. NO_MATCH as a member of the grounding space
    s = next(g.objects(a, K.wasConstrainedBy))
    if s not in done_nm:
        done_nm.add(s)
        m = BNode(); g.add((s, P.hadMember, NM)); g.add((s, K.qualifiedMembership, m))
        g.add((m, RDF.type, K.SpaceMembership)); g.add((m, K.member, NM))
        g.add((m, K.wasSelected, Literal(r['outcome'] == 'DECLINED')))
        card = next(g.objects(s, K.cardinality), None)
        if card is not None: g.set((s, K.cardinality, Literal(int(card) + 1, datatype=XSD.integer)))
        nomatch_added += 1
rep['empty_spaces_added'] = empty; rep['used_links_added'] = added_used; rep['no_match_members_added'] = nomatch_added

# 3. Relations linked to their mentions and source chunk
n = 0
for r in csv.DictReader(open('results/relationship_table.csv')):
    rel = run(r['relation_id'])
    if (rel, None, None) not in g: continue
    for e in (r['subject_entity_id'], r['object_entity_id']):
        g.add((rel, P.wasDerivedFrom, run(e)))
    g.add((rel, P.wasQuotedFrom, run(f"chunk_{r['doc_id']}_{r['chunk_id']}"))); n += 1
rep['relations_linked'] = n

# 4. Gold assessments: same semantic type, largest overlap
for s in list(g.subjects(RDF.type, K.GoldAnnotation)):
    g.remove((s, None, None))
gold = collections.defaultdict(list)
for line in open('../data/bc5cdr/CDR_DevelopmentSet.PubTator.txt', encoding='utf-8'):
    p = line.rstrip('\n').split('\t')
    if len(p) >= 6 and p[1].isdigit() and p[5] not in ('-1', ''):
        gold[p[0]].append((int(p[1]), int(p[2]), p[4], p[5].split('|')[0]))
n = 0
for m in csv.DictReader(open('results/mention_table.csv')):
    s0 = int(m['doc_start_char']); e0 = s0 + int(m['end_char']) - int(m['start_char'])
    ov = [x for x in gold[m['doc_id']] if x[0] < e0 and s0 < x[1] and x[2] == m['semantic_category']]
    if not ov: continue
    best = max(ov, key=lambda x: (min(e0, x[1]) - max(s0, x[0]), -x[0]))
    gn = run('gold_' + m['entity_id'])
    g.add((gn, RDF.type, P.Entity)); g.add((gn, RDF.type, K.GoldAnnotation))
    g.add((gn, K.goldValue, Literal(best[3]))); g.add((gn, K.assesses, run(m['entity_id'])))
    g.add((gn, P.wasInfluencedBy, run(m['entity_id']))); g.add((gn, P.wasAttributedTo, run('corpus_annotator')))
    n += 1
rep['gold_assessments'] = n
rep['triples_out'] = len(g)
g.serialize('stage1_weak_rev.ttl', format='turtle')
json.dump(rep, open('fix_graph_report.json', 'w'), indent=1)
print(rep)
