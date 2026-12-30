"""Rebuild the Tier 1 grounding requests from the recorded candidate lists and hash them
as kgprov/llm.py does, so the hashes can be looked up in the response log."""
import ast, csv, hashlib, json, pickle, collections
src = open('../pipeline/phases.py').read(); tree = ast.parse(src)
ns = {'json': json}
for node in tree.body:
    if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') in ('PHASE2_TIER1_SYSTEM', 'CONFIDENCE_LEVELS') for t in node.targets):
        exec(compile(ast.Module([node], []), 'p', 'exec'), ns)
    if isinstance(node, ast.FunctionDef) and node.name in ('_tier1_schema', '_tier1_user'):
        exec(compile(ast.Module([node], []), 'p', 'exec'), ns)
meta = pickle.load(open('../data/mesh/index_2025/surface_forms.pkl', 'rb'))
forms = collections.defaultdict(list)
for s, u in meta['surface_forms']: forms[u].append(s)
def cand(ui):
    sf = forms.get(ui, []); pref = sf[0] if sf else ui
    syns = []
    for s in sf:
        if s != pref and s not in syns: syns.append(s)
        if len(syns) >= 4: break
    return {"id": ui, "preferred_name": pref, "synonyms": syns, "entity_types": sorted(meta['types_by_ui'].get(ui, set()))}
M = 'us.anthropic.claude-haiku-4-5-20251001-v1:0'
ments = {m['entity_id']: m for m in csv.DictReader(open('results/mention_table.csv'))}
out = []
for r in csv.DictReader(open('results/tier1_arm_decisions.csv')):
    if r['arm'] != 'weak_arm' or r['outcome'] == 'NOT_CALLED': continue
    ents = [e for e in r['covered_entity_ids'].split('|') if e]
    q = ments[ents[0]]['resolved_string']
    cands = [cand(u) for u in r['candidate_ids'].split('|') if u]
    user = ns['_tier1_user'](q, r['dedup_category'], cands)
    payload = json.dumps({"mode": "constrained", "m": M, "s": ns['PHASE2_TIER1_SYSTEM'], "u": user,
                          "t": "submit_mapping", "ts": ns['_tier1_schema'](cands)}, sort_keys=True)
    out.append({'key': hashlib.sha256(payload.encode()).hexdigest()[:32], 'mapped_id': r['mapped_id'],
                'outcome': r['outcome'], 'candidates': r['candidate_ids']})
json.dump(out, open('tier1_rebuilt_keys.json', 'w'))
print(len(out), 'requests rebuilt')
