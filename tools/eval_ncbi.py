"""Retrieval-level reachability on the NCBI Disease corpus.

Runs the same retrieval chain as pipeline/retrieval_eval.py (same index,
same parameters) on the gold mentions of the NCBI Disease corpus, with no
model call. Mentions are typed "Disease"; "MESH:" prefixes are stripped;
composite identifiers ("|" or "+") are scored against the first one, as for
BC5CDR; OMIM identifiers are absent from MeSH and are reported separately.

Run from ~/kgprov:
    python -m tools.eval_ncbi
"""
from __future__ import annotations

import json
from pathlib import Path

from pipeline.loaders import Document, GoldMention, parse_mesh_xml
from pipeline.retrieval import MeshIndex, RetrievalParams
from pipeline.retrieval_eval import run_eval

NCBI_DIR = Path("data/ncbi_disease")
FILES = ["NCBItrainset_corpus.txt", "NCBIdevelopset_corpus.txt",
         "NCBItestset_corpus.txt"]


def _first_id(raw: str) -> tuple[str | None, bool]:
    raw = raw.strip()
    if not raw or raw == "-1":
        return None, False
    compound = "|" in raw or "+" in raw
    first = raw.replace("+", "|").split("|", 1)[0].strip()
    if first.startswith("MESH:"):
        first = first[5:]
    return first, compound


def load_ncbi() -> list[Document]:
    docs: dict[str, Document] = {}
    for name in FILES:
        for line in (NCBI_DIR / name).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            if "|t|" in line or "|a|" in line:
                pmid, kind, text = line.split("|", 2)
                d = docs.setdefault(pmid, Document(pmid, "", "", ""))
                if kind == "t":
                    d.title = text
                else:
                    d.abstract = text
                continue
            p = line.split("\t")
            if len(p) < 6:
                continue
            mid, comp = _first_id(p[5])
            docs[p[0]].mentions.append(GoldMention(
                start=int(p[1]), end=int(p[2]), text=p[3],
                entity_type="Disease", mesh_id=mid, is_compound=comp))
    for d in docs.values():
        d.full_text = d.title + " " + d.abstract
        # PMID 8528200 appears twice in the corpus: keep one copy of each mention
        seen, uniq = set(), []
        for m in d.mentions:
            if (m.start, m.end, m.mesh_id) not in seen:
                seen.add((m.start, m.end, m.mesh_id)); uniq.append(m)
        d.mentions = uniq
    return list(docs.values())


def main() -> None:
    docs = load_ncbi()
    print(f"[ncbi] {len(docs)} documents, "
          f"{sum(len(d.mentions) for d in docs)} gold mentions")
    ontology = parse_mesh_xml("data/mesh/desc2025.xml", "2025")
    index = MeshIndex.build_or_load(ontology, "data/mesh/index_2025")
    params = RetrievalParams(dense_top_k=200, sparse_top_k=200, rrf_k=60,
                             fused_top_k=100, rerank_top_k=5, score_floor=0.15)
    out_csv = Path("out/results/reachability_ncbi.csv")
    summary = run_eval(docs, ontology, index, params, out_csv,
                       emit_reranked_pkl=out_csv.with_suffix(".reranked.pkl"),
                       run_id=out_csv.stem)
    out_csv.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2)[:1500])
    print(f"[ncbi] wrote {out_csv}")


if __name__ == "__main__":
    main()
