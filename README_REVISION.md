# KGPROV: archived release for the revised article

This repository accompanies the article "Was the Right Answer Ever Available? Constraint Provenance for LLM-Based Knowledge Graph Construction" (Journal of Intelligent Information Systems, revised version). It contains the code of the case-study pipeline, the KGPROV vocabulary with its SHACL shapes and competency queries, and, in `revision/`, the provenance graph of the reported run with the corrections described in the article.

The code originates from the first author's master's thesis work. The original README is kept as `README.md`.

## What changed with respect to the original code

- `pipeline/phases.py`: the four constrained call sites now record `POST_VALIDATED` instead of `DECODE_TIME`. The run declared its enumerations in forced tool calls without the provider's strict mode, so decoding was not constrained and each response was checked afterwards. `tests/test_constraint_declaration.py` and the note attached to CQ11 in `tools/cq_queries.py` were updated accordingly.

Nothing else in the pipeline code was changed.

## The `revision/` folder

| File | Content |
|---|---|
| `stage1_weak_clean.ttl` | The provenance graph of the reported run, as originally released (552,179 triples). |
| `stage1_weak_rev.ttl` | The corrected graph (576,493 triples), produced by `fix_graph.py`. |
| `fix_graph.py` | The corrections, applied without any new model call (see below). Writes `fix_graph_report.json`. |
| `cq2.rq`, `cq2_oxi.py` | CQ2 as one SPARQL query over the corrected graph. Reproduces Table 6 of the article. |
| `shacl_check.py` | Validates a graph against `kgprov/ontology/kgprov-shapes.ttl`. |
| `rebuild_keys.py`, `check_log.py` | Rebuild each grounding request from the candidate list recorded in the graph, and look it up in the response log. |
| `results/` | The result tables of the run used by the scripts. |
| `retrieval_compare.py` | Reachability, stage attribution (three rules), the τ/k grid and clustered bootstrap intervals from a retrieval evaluation (Table S6). |

### Corrections applied by `fix_graph.py`

1. 7,437 nodes declared as activities in the ontology (tool invocations, verification checks, unbounded generations) were typed `prov:Entity`. They are retyped `prov:Activity`.
2. The 1,798 constraint spaces carried `DECODE_TIME`. They are relabelled `POST_VALIDATED`.
3. The suppressed pools had no recorded space. An empty space (cardinality 0) is added for each of the 879 suppressed decisions, so that CQ2 runs on the graph alone.
4. 402 links from grounding activities to the mentions they covered were missing. They are added.
5. `NO_MATCH`, which was offered to the model, is added as a member of the 1,339 grounding spaces.
6. The 1,947 relations are linked to their two mentions (`prov:wasDerivedFrom`) and to their source chunk (`prov:wasQuotedFrom`).
7. The gold assessments are recomputed: each pipeline mention is matched to the overlapping gold annotation of the same semantic type with the largest overlap (the run used the first overlapping annotation, whatever its type).

Nodes added by the script carry `rdfs:comment "added in revision 1"`.

## Reproducing the figures

The corpus and the ontology are not included. Place them as follows:

- BC5CDR development set: `data/bc5cdr/CDR_DevelopmentSet.PubTator.txt`
- MeSH 2025 descriptors: `data/mesh/desc2025.xml`
- For `rebuild_keys.py` only, the retrieval index built by the pipeline: `data/mesh/index_2025/surface_forms.pkl`

Then, from `revision/`, with `rdflib`, `pyoxigraph` and `pyshacl` installed:

```bash
python fix_graph.py                    # stage1_weak_rev.ttl and fix_graph_report.json
python cq2_oxi.py                      # Table 6: 929 reachability failures, 140 selection failures (86.9%)
python shacl_check.py stage1_weak_rev.ttl
python rebuild_keys.py                 # tier1_rebuilt_keys.json
python check_log.py <response_log_dir> tier1_rebuilt_keys.json
```

## Second corpus (NCBI Disease, Table S6)

`tools/eval_ncbi.py` runs the same retrieval chain, with no model call, on the NCBI Disease corpus, placed in `data/ncbi_disease/` (the three PubTator files `NCBItrainset_corpus.txt`, `NCBIdevelopset_corpus.txt` and `NCBItestset_corpus.txt`). From the repository root:

```bash
python -m tools.eval_ncbi
python revision/retrieval_compare.py out/results/reachability_ncbi.csv out/results/reachability_ncbi.reranked.pkl
```

## Not included

- The response logs of the model calls, which `check_log.py` needs. They are available from the corresponding author on request.
- The graph with full exclusion sets (587 MB), available on request.
