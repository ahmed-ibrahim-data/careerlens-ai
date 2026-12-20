"""
CareerLens AI - ML model training & evaluation
================================================
Dataset : real IT/business job postings (141,897 rows, English) - parquet file, 45 job categories ("Primary Keyword")
Task A  : classify a posting/CV text into a job category (supervised, 45 classes) -> tells the user which career fields fit
Task B  : retrieval - rank job postings for a query text; relevant = same category (proxy for CV -> job matching)
Run     : python train_evaluate.py --data data/train-00000-of-00001.parquet
"""
import argparse, json, os, re, time
import numpy as np, pandas as pd, joblib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import sparse
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold, train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from parquet_lite import load_parquet
from skills import extract_skills, SKILLS

SEED, OUT, MIN_CLASS = 42, "outputs", 100
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.0f}s]", *a, flush=True)

# ============================================================== preprocessing
def clean_text(t: str) -> str:
    """Stateless cleaning - uses no statistic learned from data, so it cannot leak."""
    t = t.lower()
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", " ", t)      # urls / emails
    t = re.sub(r"[^a-z0-9+#./\s]", " ", t)                      # keep c++, c#, node.js, .net, ci/cd
    t = re.sub(r"(?<![a-z0-9])[./]+|[./]+(?![a-z0-9])", " ", t)
    return re.sub(r"\s+", " ", t).strip()

class KeywordOverlapClassifier(BaseEstimator, ClassifierMixin):
    """Baseline from the proposal: each class = its top-N keywords (document frequency inside the class
    minus outside); a text goes to the class sharing the most keywords."""
    def __init__(self, n_keywords=40): self.n_keywords = n_keywords
    def fit(self, X, y):
        cv = CountVectorizer(binary=True, stop_words="english", min_df=5, dtype=np.float32)
        B = cv.fit_transform(X); y = np.asarray(y); vocab = np.array(cv.get_feature_names_out())
        self.classes_ = np.unique(y); self.kw_ = {}
        for c in self.classes_:
            m = y == c
            diff = np.asarray(B[m].mean(axis=0)).ravel() - np.asarray(B[~m].mean(axis=0)).ravel()
            self.kw_[c] = set(vocab[np.argsort(diff)[::-1][: self.n_keywords]])
        return self
    def decision_function(self, X):
        return np.array([[len(set(d.split()) & self.kw_[c]) for c in self.classes_] for d in X], dtype=float)
    def predict(self, X): return self.classes_[self.decision_function(X).argmax(1)]

def scores_of(model, X):
    if hasattr(model, "decision_function"): return model.decision_function(X)
    return model.predict_log_proba(X) if hasattr(model, "predict_log_proba") else model.predict_proba(X)

def topk_acc(S, y, classes, k=3):
    top = np.argsort(-S, axis=1)[:, :k]; yi = np.searchsorted(classes, y)
    return float((top == yi[:, None]).any(1).mean())

def evaluate(model, X, y, classes, extra_text=None):
    pred = model.predict(X); S = scores_of(model, X)
    return {"accuracy": accuracy_score(y, pred), "macro_f1": f1_score(y, pred, average="macro"),
            "weighted_f1": f1_score(y, pred, average="weighted"), "top3_accuracy": topk_acc(S, y, classes)}, pred

def bootstrap_ci(y, pred, n=200, seed=SEED):
    rng = np.random.default_rng(seed); y = np.asarray(y); pred = np.asarray(pred); v = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y)); v.append(f1_score(y[i], pred[i], average="macro"))
    return [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]

# ============================================================== retrieval metrics (Task B)
def _sim(Q, D):
    """(queries x docs) similarity = D @ Q^T with a dense query block (fast for sparse D on one CPU)."""
    return np.asarray(D @ Q.T.toarray(), dtype=np.float32).T

def retrieval_scores(Q, D, kind, SQ=None, SD=None):
    """Q, D: L2-normalised TF-IDF (cosine = dot) or binary count matrices. SQ, SD: binary skill matrices."""
    if kind in ("cosine", "keyword"): return _sim(Q, D)
    inter = _sim(SQ, SD); sq = np.asarray(SQ.sum(1)); sd = np.asarray(SD.sum(1)).T
    return inter / np.maximum(sq + sd - inter, 1)                       # Jaccard on skills

def rank_metrics(S, yq, yd, rel_count, ks=(1, 5, 10)):
    top = np.argpartition(-S, 10, axis=1)[:, :10]
    rows = np.arange(len(S))[:, None]; top = top[rows, np.argsort(-S[rows, top], axis=1)]
    rel = (yd[top] == yq[:, None]).astype(float)
    disc = 1 / np.log2(np.arange(2, 12))
    dcg = (rel * disc).sum(1)
    idcg = np.array([disc[: min(int(c), 10)].sum() for c in rel_count])
    out = {f"P@{k}": rel[:, :k].mean() for k in ks}; out["NDCG@10"] = float((dcg / idcg).mean())
    return {k: round(float(v), 4) for k, v in out.items()}

def run_retrieval(Qt, Dt, Qb, Db, SQ, SD, yq, yd, alphas, chunk=150):
    """Return metrics for: keyword baseline, tf-idf cosine, skills only, hybrid(alpha) for each alpha."""
    classes, counts = np.unique(yd, return_counts=True); cnt = dict(zip(classes, counts))
    rel_count = np.array([cnt.get(c, 0) for c in yq]); res = {}
    acc = {}
    for s in range(0, len(yq), chunk):
        sl = slice(s, s + chunk)
        kw = retrieval_scores(Qb[sl], Db, "keyword"); co = retrieval_scores(Qt[sl], Dt, "cosine")
        sk = retrieval_scores(None, None, "skills", SQ[sl], SD)
        cands = {"Keyword overlap (baseline)": kw, "TF-IDF cosine": co, "Skill overlap only": sk}
        for a in alphas: cands[f"Hybrid cosine+skills (alpha={a})"] = (1 - a) * co + a * sk
        for name, S in cands.items():
            acc.setdefault(name, []).append((rank_metrics(S, yq[sl], yd, rel_count[sl]), len(S)))
    for name, lst in acc.items():
        w = np.array([n for _, n in lst], float)
        res[name] = {k: round(float(np.average([m[k] for m, _ in lst], weights=w)), 4) for k in lst[0][0]}
    prior = np.mean([cnt.get(c, 0) / len(yd) for c in yq])
    res["Random ranking (expected)"] = {"P@1": round(float(prior), 4), "P@5": round(float(prior), 4), "P@10": round(float(prior), 4), "NDCG@10": None}
    return res

def near_dup_rate(Xq, Xd, n=800, thr=0.9, seed=SEED):
    idx = np.random.default_rng(seed).choice(Xq.shape[0], min(n, Xq.shape[0]), replace=False)
    best = np.concatenate([_sim(Xq[idx[i:i+100]], Xd).max(axis=1) for i in range(0, len(idx), 100)])
    return round(float((best >= thr).mean()), 4)

# ============================================================== main
def main(path, ngram):
    os.makedirs(OUT, exist_ok=True)
    df = load_parquet(path)
    n_raw = len(df); log("loaded", df.shape)

    # ---- 1) dataset quality checks (report in the defence) ------------------------------------
    df = df.rename(columns={"Primary Keyword": "label", "Company Name": "company"})
    df = df.dropna(subset=["Position", "Long Description", "label"])
    df = df[df["Long Description_lang"] == "en"]
    df["text"] = (df["Position"] + " . " + df["Long Description"]).map(clean_text)
    df = df[df.text.str.split().str.len() >= 20]                                  # drop near-empty postings
    n_clean = len(df)
    df = df.drop(columns=["Long Description"])                                     # free memory
    df = df.drop_duplicates(subset="text").reset_index(drop=True)                  # duplicates removed BEFORE splitting
    vc0 = df.label.value_counts(); rare = vc0[vc0 < MIN_CLASS].to_dict()                # classes too small to split/evaluate
    df = df[~df.label.isin(rare)].reset_index(drop=True); vc = df.label.value_counts()
    quality = {"dropped_rare_classes(<%d posts)" % MIN_CLASS: rare, "rows_raw": n_raw, "rows_after_cleaning": n_clean, "rows_after_dedup": len(df), "n_classes": int(len(vc)),
               "imbalance_ratio_max_min": round(float(vc.max() / vc.min()), 1), "largest_class": [vc.index[0], int(vc.iloc[0])],
               "smallest_class": [vc.index[-1], int(vc.iloc[-1])], "median_words": int(df.text.str.split().str.len().median()),
               "n_companies": int(df.company.nunique()), "top10_company_share": round(float(df.company.value_counts().head(10).sum() / len(df)), 4),
               "published_range": [df.Published.min()[:10], df.Published.max()[:10]], "class_counts": vc.to_dict()}
    log("quality", {k: v for k, v in quality.items() if k != "class_counts"})

    # ---- 2) split FIRST. Grouped by company: reposts of the same job by one company can never sit in train AND test
    y_all = df.label.to_numpy(dtype=object); groups = df.company.to_numpy(dtype=object); texts = df.text.to_numpy(dtype=object)
    folds = list(StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=SEED).split(texts, y_all, groups))
    te_idx, va_idx = folds[0][1], folds[1][1]
    tr_idx = np.setdiff1d(np.arange(len(df)), np.concatenate([te_idx, va_idx]))
    assert not set(groups[tr_idx]) & set(groups[te_idx]) and not set(groups[tr_idx]) & set(groups[va_idx])
    Xtr, Xva, Xte = texts[tr_idx], texts[va_idx], texts[te_idx]
    ytr, yva, yte = y_all[tr_idx], y_all[va_idx], y_all[te_idx]
    split_info = {"train": len(tr_idx), "val": len(va_idx), "test": len(te_idx), "group_overlap_train_test": 0}
    log("split", split_info)

    # ---- 3) features: TF-IDF fitted on TRAIN only
    tf = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, ngram), min_df=5, max_df=0.8,
                         max_features=60000, dtype=np.float32)
    Atr = tf.fit_transform(Xtr); Ava = tf.transform(Xva); Ate = tf.transform(Xte); classes = np.unique(ytr)
    log("tfidf", Atr.shape)

    # ---- 4) model comparison on VALIDATION set (test set untouched) --------------------------
    cands = {"Baseline-1 Majority class": (DummyClassifier(strategy="most_frequent"), "raw"),
             "Baseline-2 Keyword overlap": (KeywordOverlapClassifier(), "raw"),
             "TFIDF + ComplementNB": (ComplementNB(alpha=0.3), "tfidf"),
             "TFIDF + SGD logistic regression": (SGDClassifier(loss="log_loss", alpha=2e-6, class_weight="balanced", max_iter=15, tol=None, random_state=SEED), "tfidf")}
    for C in (0.1, 0.5):
        cands[f"TFIDF + LinearSVC (C={C})"] = (LinearSVC(C=C, class_weight="balanced"), "tfidf")
    val_rows, fitted = [], {}
    for name, (m, kind) in cands.items():
        t = time.time(); m.fit(Xtr if kind == "raw" else Atr, ytr)
        r, _ = evaluate(m, Xva if kind == "raw" else Ava, yva, classes)
        val_rows.append({"model": name, **{k: round(v, 4) for k, v in r.items()}, "fit_seconds": round(time.time() - t, 1)})
        fitted[name] = (m, kind); log("val", name, val_rows[-1])
    val_df = pd.DataFrame(val_rows); val_df.to_csv(f"{OUT}/validation_results.csv", index=False)
    best_name = val_df[val_df.model.str.startswith("TFIDF")].sort_values("macro_f1", ascending=False).iloc[0].model
    best = fitted[best_name][0]; log("best on validation:", best_name)

    # ---- 5) FINAL one-time test evaluation
    test_rows, preds = {}, {}
    for name in ("Baseline-1 Majority class", "Baseline-2 Keyword overlap", best_name):
        m, kind = fitted[name]; r, p = evaluate(m, Xte if kind == "raw" else Ate, yte, classes)
        test_rows[("Proposed: " if name == best_name else "") + name] = {k: round(v, 4) for k, v in r.items()}; preds[name] = p
    test_rows["Proposed: " + best_name]["macro_f1_95ci"] = bootstrap_ci(yte, preds[best_name])
    log("test", json.dumps(test_rows, indent=1))
    pd.DataFrame(test_rows).T.to_csv(f"{OUT}/test_results.csv")

    pred = preds[best_name]
    rep = pd.DataFrame(classification_report(yte, pred, output_dict=True, zero_division=0)).T.round(3)
    rep.to_csv(f"{OUT}/classification_report.csv")
    cm = confusion_matrix(yte, pred, labels=classes); cmn = cm / np.maximum(cm.sum(1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(15, 13)); im = ax.imshow(cmn, cmap="Blues")
    ax.set_xticks(range(len(classes))); ax.set_xticklabels(classes, rotation=90, fontsize=7)
    ax.set_yticks(range(len(classes))); ax.set_yticklabels(classes, fontsize=7)
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title(f"Normalised confusion matrix (test) - {best_name}")
    fig.colorbar(im, fraction=0.03); plt.tight_layout(); plt.savefig(f"{OUT}/confusion_matrix.png", dpi=140); plt.close()
    f1c = rep.loc[classes, "f1-score"].sort_values()
    fig, ax = plt.subplots(figsize=(8, 10)); ax.barh(f1c.index, f1c.values, color="#0F7C86"); ax.set_xlabel("F1 per class (test)")
    plt.tight_layout(); plt.savefig(f"{OUT}/f1_per_class.png", dpi=140); plt.close()
    cm0 = cm.copy(); np.fill_diagonal(cm0, 0)
    pairs = sorted(((int(cm0[i, j]), classes[i], classes[j]) for i in range(len(cm0)) for j in range(len(cm0)) if cm0[i, j]), reverse=True)[:10]
    top_terms = {}
    if hasattr(best, "coef_"):
        vocab = np.array(tf.get_feature_names_out())
        top_terms = {c: vocab[np.argsort(best.coef_[i])[::-1][:10]].tolist() for i, c in enumerate(best.classes_)}

    # ---- 6) leakage sensitivity: why we split by company
    log("leakage experiment (random split vs company-grouped split)")
    r_tr, r_te = train_test_split(np.arange(len(df)), test_size=len(te_idx), stratify=y_all, random_state=SEED)
    tf2 = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, ngram), min_df=5, max_df=0.8, max_features=60000, dtype=np.float32)
    A2tr = tf2.fit_transform(texts[r_tr]); A2te = tf2.transform(texts[r_te])
    m2 = clone(best).fit(A2tr, y_all[r_tr])                       # SAME model type, only the split differs
    leak = {"random_split_macro_f1": round(float(f1_score(y_all[r_te], m2.predict(A2te), average="macro")), 4),
            "company_grouped_macro_f1": round(float(f1_score(yte, pred, average="macro")), 4),
            "random_split_near_duplicate_rate(cos>=0.9)": near_dup_rate(A2te, A2tr),
            "company_grouped_near_duplicate_rate(cos>=0.9)": near_dup_rate(Ate, Atr),
            "random_split_company_overlap_share": round(float(np.isin(groups[r_te], groups[r_tr]).mean()), 4)}
    log("leakage", leak)

    # ---- 7) Task B: retrieval (query = held-out posting, pool = TRAIN postings, relevant = same category)
    log("skills extraction")
    skill_names = sorted(SKILLS); sidx = {s: i for i, s in enumerate(skill_names)}
    def skill_matrix(texts):
        rows, cols = [], []
        for i, t in enumerate(texts):
            for s in extract_skills(t): rows.append(i); cols.append(sidx[s])
        return sparse.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(len(texts), len(skill_names)))
    Str = skill_matrix(Xtr); rng = np.random.default_rng(SEED)
    qv = rng.choice(len(Xva), min(1000, len(Xva)), replace=False); qt = rng.choice(len(Xte), min(1500, len(Xte)), replace=False)
    Bbin = CountVectorizer(binary=True, stop_words="english", min_df=5, max_features=60000, dtype=np.float32).fit(Xtr)
    Dbin = Bbin.transform(Xtr)
    def queries(X, A, idx, skills_only):
        if not skills_only: return A[idx], Bbin.transform(X[idx]), skill_matrix(X[idx])
        sk_txt = [" ".join(sorted(extract_skills(X[i]))) or "none" for i in idx]       # CV-like query: skills list only
        return tf.transform(sk_txt), Bbin.transform(sk_txt), skill_matrix(X[idx])
    alphas = [0.1, 0.2, 0.3, 0.5]; retrieval = {}; chosen_alpha = {}
    for variant, so in (("full_text_query", False), ("skills_only_query", True)):
        log("retrieval", variant)
        Qt, Qb, SQ = queries(Xva, Ava, qv, so)
        rv = run_retrieval(Qt, Atr, Qb, Dbin, SQ, Str, yva[qv], ytr, alphas)         # tune alpha on VALIDATION queries
        a_best = max(alphas, key=lambda a: rv[f"Hybrid cosine+skills (alpha={a})"]["NDCG@10"]); chosen_alpha[variant] = a_best
        Qt, Qb, SQ = queries(Xte, Ate, qt, so)
        rt = run_retrieval(Qt, Atr, Qb, Dbin, SQ, Str, yte[qt], ytr, [a_best])        # report on TEST queries
        retrieval[variant] = rt; log(variant, "alpha", a_best, json.dumps(rt, indent=1))
    pd.concat({v: pd.DataFrame(r).T for v, r in retrieval.items()}).to_csv(f"{OUT}/retrieval_results.csv")

    # ---- 8) save
    final = Pipeline([("tfidf", tf), ("clf", best)])
    joblib.dump(final, f"{OUT}/cv_classifier.joblib", compress=3)
    json.dump({"dataset_quality": quality, "split": split_info, "validation_results": val_rows, "best_model": best_name,
               "test_results": test_rows, "most_confused_pairs": pairs, "top_terms_per_class": top_terms,
               "leakage_experiment": leak, "retrieval_test": retrieval, "hybrid_alpha_chosen_on_validation": chosen_alpha,
               "f1_lowest5": f1c.head(5).round(3).to_dict(), "f1_highest5": f1c.tail(5).round(3).to_dict()},
              open(f"{OUT}/metrics.json", "w"), indent=2, default=str)
    log("done -> outputs/")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/train-00000-of-00001.parquet")
    ap.add_argument("--ngram", type=int, default=1, help="1 = unigrams (default), 2 = add bigrams (needs more RAM)")
    a = ap.parse_args(); main(a.data, a.ngram)
