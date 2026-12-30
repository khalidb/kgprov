"""Reachability, stage attribution (three rules), tau/k grid and clustered
bootstrap intervals from a retrieval_eval CSV and its reranked pickle (Table S6)."""
import re, unicodedata, sys, json
import pandas as pd, numpy as np
import pickle
class _Safe(pickle.Unpickler):
    def find_class(self, mod, name):
        raise pickle.UnpicklingError(f"blocked {mod}.{name}")
def load(p):
    with open(p,'rb') as f: return _Safe(f).load()
_WS=re.compile(r"\s+"); _TP=re.compile(r"[\s.,;:!?]+$")
def norm(s):
    s=unicodedata.normalize("NFKC",s).casefold(); s=_WS.sub(" ",s).strip(); return _TP.sub("",s)
def analyse(csv,pkl,only=None,label=""):
    df=pd.read_csv(csv,dtype=str); pk=load(pkl)
    g=df[~df.outcome.isin(["GOLD_NOT_IN_ONTOLOGY","NO_GOLD"])].copy()
    if only: g=g[g.semantic_category==only]
    def info(r):
        rr=pk[(norm(r.mention_text),r.semantic_category)]["reranked"]; ranks=[u for u,_ in rr]
        return pd.Series({"rk":ranks.index(r.gold_mesh_id)+1 if r.gold_mesh_id in ranks else np.nan,"best":rr[0][1] if rr else np.nan})
    g=g.join(g.apply(info,axis=1))
    T=lambda c: g[c]=="True"
    pre=~(T("gold_in_dense_top200")|T("gold_in_sparse_top200")); fus=~pre&~T("gold_in_fused_top100"); typ=~pre&~fus&~T("gold_survived_type_filter")
    up=pre|fus|typ
    reach=lambda t,k:(~up)&(g.rk<=k)&(g.best>=t)
    cut=~up&~(g.rk<=5); flo=~up&(g.best<0.15)
    A=int((cut&flo).sum());B=int((flo&~cut).sum());C=int((cut&~flo).sum())
    tot=int(pre.sum()+fus.sum()+typ.sum()+A+B+C); n=len(g)
    pc=lambda v: round(100*v/tot,1)
    out={"label":label,"n":n,"reachable":int(reach(0.15,5).sum()),"reach%":round(reach(0.15,5).mean()*100,2),"losses":tot,
      "never":int(pre.sum()),"never%":pc(pre.sum()),"fusion":int(fus.sum()),"fusion%":pc(fus.sum()),"type":int(typ.sum()),
      "last_cut":C,"last_cut%":pc(C),"last_floor":A+B,"last_floor%":pc(A+B),
      "chain_cut":A+C,"chain_cut%":pc(A+C),"chain_floor":B,"chain_floor%":pc(B),
      "shap_cut":C+A/2,"shap_cut%":pc(C+A/2),"shap_floor":B+A/2,"shap_floor%":pc(B+A/2),
      "two_final%":pc(A+B+C),"suppressed_pools%":round(100*(g.best<0.15).mean(),1),"both":A}
    out["grid"]={t:[round(reach(t,k).mean()*100,2) for k in (5,20,100)] for t in (-1e9,-1.0,0.0,0.15,2.0)}
    g["key"]=g.mention_text.map(norm)+"|"+g.semantic_category
    g["r"]=reach(0.15,5); g["l"]=~g.r; g["fin"]=(cut|flo)
    a=g.groupby("key").agg(n=("r","size"),r=("r","sum"),l=("l","sum"),f=("fin","sum")).to_numpy()
    out["keys"]=len(a); out["perkey_reach%"]=round(float((a[:,1]/a[:,0]).mean()*100),1)
    rng=np.random.default_rng(0);R=[];F=[];K=[]
    for _ in range(2000):
        s=a[rng.integers(0,len(a),len(a))]; R.append(s[:,1].sum()/s[:,0].sum()*100); F.append(s[:,3].sum()/s[:,2].sum()*100); K.append((s[:,1]/s[:,0]).mean()*100)
    out["reach_CI"]=list(np.percentile(R,[2.5,97.5]).round(1)); out["twofinal_CI"]=list(np.percentile(F,[2.5,97.5]).round(1)); out["perkey_CI"]=list(np.percentile(K,[2.5,97.5]).round(1))
    # proxy: reranker top1 wrong among reachable
    rr=g[g.r]; out["proxy_top1_wrong_among_reachable%"]=round(100*(rr.gold_rank_in_final!="1").mean(),1)
    return out
if __name__=="__main__":
    # usage: python retrieval_compare.py <reachability.csv> <reranked.pkl> [Disease|Chemical]
    import sys
    only=sys.argv[3] if len(sys.argv)>3 else None
    print(json.dumps(analyse(sys.argv[1],sys.argv[2],only=only,label=sys.argv[1]),default=float,indent=1))
