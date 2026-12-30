"""Look up the rebuilt Tier 1 requests (tier1_rebuilt_keys.json, from
rebuild_keys.py) in the response log, and compare the logged answers with the
decisions recorded for the run.

Usage: python check_log.py <response_log_dir> tier1_rebuilt_keys.json
"""
import collections, json, os, sys
log_dir, keys_file = sys.argv[1], sys.argv[2]
keys = json.load(open(keys_file))
c = collections.Counter()
for k in keys:
    f = os.path.join(log_dir, k['key'] + '.json')
    if not os.path.exists(f):
        c['request_not_found'] += 1
        continue
    ans = json.load(open(f))
    mapped = str((ans.get('tool_input') or {}).get('mapped_id', 'NO_MATCH'))
    pool = {x for x in k['candidates'].split('|') if x}
    if mapped not in pool | {'NO_MATCH'}:
        c['answer_outside_list'] += 1
    expected = k['mapped_id'] if k['outcome'] == 'SELECTED' else 'NO_MATCH'
    c['answer_agrees' if mapped == expected else 'answer_disagrees'] += 1
print(len(keys), 'requests:', dict(c))
