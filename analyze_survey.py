"""Smart-Strategy survey analysis. Usage: python3 analyze_survey.py data.csv|xlsx [outdir]
Input: one row per respondent; 21 answer columns (letters A-D or option text starting 'A)').
Question columns are auto-detected: the 21 columns whose values are mostly A-D."""
import sys, re, os, numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

DIMS = ["Risk Tolerance","Investment Horizon","Investment Discipline","Portfolio Concentration",
        "Decision Basis","Capital Allocation","Market Downturn"]
SC = {"A":0,"B":33,"C":67,"D":100}

def _norm(s): return re.sub(r"\s+"," ",str(s).replace("\u2013","-").replace("\u2014","-").replace("\u2019","'").strip()).lower()

def parse_questionnaire(path):
    opts, cur = {}, None
    for l in open(path, encoding="utf8").read().splitlines():
        l = re.sub(r"^\s*\d+\t", "", l)
        m = re.match(r"\s*Q(\d+)\.", l)
        if m: cur = int(m.group(1)); opts[cur] = {}; continue
        m = re.match(r"\s*([A-D])\)\s*(.+)", l)
        if m and cur: opts[cur][_norm(m.group(2))] = m.group(1)
    return opts

def load(path, qfile="questionnaire_src.txt"):
    """Answers as option TEXT (Google Forms) are mapped to A-D using the questionnaire file.
    Columns 3..23 (after timestamp and score) are assumed to be Q1..Q21 in order."""
    df = pd.read_excel(path) if path.endswith(("xlsx","xls")) else pd.read_csv(path)
    opts = parse_questionnaire(qfile); cols = list(df.columns[2:23]); q = pd.DataFrame(index=df.index)
    for i, c in enumerate(cols, 1):
        q[f"Q{i}"] = df[c].map(lambda v: opts[i].get(_norm(v)))   # None = invalid / multi-select / unmatched
    return df, q

def clean(q):
    n0 = len(q)
    q = q.dropna()                                   # incomplete or invalid (e.g. multiple options ticked)
    q = q[~(q.nunique(axis=1) == 1)]                 # straight-liners (same letter x21)
    return q, n0

def main(path, out="out"):
    os.makedirs(out, exist_ok=True)
    raw, q = load(path); q, n0 = clean(q)
    S = q.apply(lambda c: c.map(SC)).astype(float)
    D = pd.DataFrame({DIMS[i]: S[[f"Q{3*i+1}",f"Q{3*i+2}",f"Q{3*i+3}"]].mean(axis=1) for i in range(7)})
    SUM = D * 3                                  # exact integer rule: mean<=100/3 <=> sum<=100 (avoids float error)
    lvl = SUM.apply(lambda c: pd.cut(c.round(0), [-1, 100, 200, 301], labels=["Low","Medium","High"]))
    r = {}
    r["n"] = f"raw={n0}, valid={len(q)}, excluded={n0-len(q)}"
    # descriptives
    desc = D.agg(["mean","std","min","max"]).T.round(1)
    desc = desc.join(lvl.apply(lambda c: c.value_counts()).T.fillna(0).astype(int)[["Low","Medium","High"]])
    desc.to_csv(f"{out}/descriptives.csv")
    # item distributions
    q.apply(lambda c: c.value_counts()).fillna(0).astype(int).T.to_csv(f"{out}/item_distribution.csv")
    # spearman
    rho = D.corr(method="spearman").round(2); rho.to_csv(f"{out}/spearman.csv")
    # cronbach
    def alpha(X):
        k = X.shape[1]; return k/(k-1)*(1 - X.var(ddof=1).sum()/X.sum(axis=1).var(ddof=1))
    rows = []
    for i,d in enumerate(DIMS):
        X = S[[f"Q{3*i+1}",f"Q{3*i+2}",f"Q{3*i+3}"]]
        ic = X.corr(method="spearman").values[np.triu_indices(3,1)].mean()
        rows.append((d, round(alpha(X),2), round(ic,2)))
    ca = pd.DataFrame(rows, columns=["Dimension","Cronbach_alpha","Mean_inter_item_rho"]); ca.to_csv(f"{out}/cronbach.csv",index=False)
    # clustering
    X = D.values; res = []
    for k in range(2,8):
        if len(X) <= k+1: break
        km = KMeans(k, init="k-means++", n_init=20, random_state=0).fit(X)
        labs = [KMeans(k, init="k-means++", n_init=1, random_state=s).fit_predict(X) for s in range(10)]
        ari = np.mean([adjusted_rand_score(labs[0],l) for l in labs[1:]])
        res.append((k, round(km.inertia_,0), round(silhouette_score(X,km.labels_),3), round(ari,3),
                    "/".join(map(str,sorted(np.bincount(km.labels_),reverse=True)))))
    cl = pd.DataFrame(res, columns=["k","inertia","silhouette","stability_ARI","sizes"]); cl.to_csv(f"{out}/clustering.csv",index=False)
    # figures
    fig,ax = plt.subplots(1,2,figsize=(10,3.6))
    ax[0].plot(cl.k,cl.inertia,"o-"); ax[0].set(title="Elbow",xlabel="k",ylabel="Inertia")
    ax[1].plot(cl.k,cl.silhouette,"o-",label="silhouette"); ax[1].plot(cl.k,cl.stability_ARI,"s--",label="stability (ARI)")
    ax[1].set(title="Silhouette and stability",xlabel="k"); ax[1].legend(); plt.tight_layout(); plt.savefig(f"{out}/cluster_selection.png",dpi=150); plt.close()
    ct = lvl.apply(lambda c: c.value_counts(normalize=True)).T[["Low","Medium","High"]].fillna(0)*100
    ct.plot(kind="barh",stacked=True,figsize=(7,3.6),color=["#9ecae1","#6baed6","#08519c"]); plt.xlabel("% of respondents")
    plt.tight_layout(); plt.savefig(f"{out}/level_distribution.png",dpi=150); plt.close()
    print(r["n"]); print(desc); print(ca); print(rho); print(cl)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else "out")
