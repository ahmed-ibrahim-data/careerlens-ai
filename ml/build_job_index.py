"""Build the job index used by the web app: a stratified sample of real postings + their TF-IDF vectors
(using the SAME TF-IDF that the trained model uses). Run once after train_evaluate.py.
python ml/build_job_index.py --data data/train-00000-of-00001.parquet
Then run: python ml/export_lite.py   (the web app loads the light export)"""
import argparse, re, joblib, numpy as np, pandas as pd
from parquet_lite import load_parquet
from textproc import clean_text
from skills import extract_skills

ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data/train-00000-of-00001.parquet")
ap.add_argument("--per_class", type=int, default=350); a = ap.parse_args()
model = joblib.load("outputs/cv_classifier.joblib"); tf = model.named_steps["tfidf"]; known = set(model.classes_)
df = load_parquet(a.data).dropna(subset=["Position", "Long Description", "Primary Keyword"])
df = df[(df["Long Description_lang"] == "en") & df["Primary Keyword"].isin(known)]
df = pd.concat([g.sample(min(len(g), a.per_class), random_state=42) for _, g in df.groupby("Primary Keyword")]).reset_index(drop=True)
text = (df["Position"] + " . " + df["Long Description"]).map(clean_text)
keep = (text.str.split().str.len() >= 30).to_numpy(); df, text = df[keep].reset_index(drop=True), text[keep].reset_index(drop=True)
def snippet(t): return re.sub(r"\s+", " ", re.sub(r"[*#_]+", " ", t)).strip()[:240]
jobs = [{"title": r["Position"].strip(), "company": r["Company Name"], "field": r["Primary Keyword"], "exp": r["Exp Years"],
         "snippet": snippet(r["Long Description"]), "skills": sorted(extract_skills(t))} for (_, r), t in zip(df.iterrows(), text)]
joblib.dump({"jobs": jobs, "X": tf.transform(text).astype(np.float32).tocsr()}, "outputs/job_index.joblib", compress=3)
print("indexed", len(jobs), "jobs across", df["Primary Keyword"].nunique(), "fields")
