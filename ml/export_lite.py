"""Export the trained model and the job index to a light format that needs only numpy at run time.
Why: the web app on Vercel or in Docker must stay small and start fast; scikit-learn + scipy alone are about 190 MB.
The export is exact: TF-IDF vocabulary + idf, logistic-regression weights, and the job TF-IDF matrix in CSR form.
Run after training / build_job_index.py:   python ml/export_lite.py"""
import json
from pathlib import Path
import joblib, numpy as np

OUT = Path("outputs")
model = joblib.load(OUT / "cv_classifier.joblib"); tf, clf = model.named_steps["tfidf"], model.named_steps["clf"]
assert tf.ngram_range == (1, 1) and tf.sublinear_tf and tf.use_idf and tf.norm == "l2" and tf.lowercase and not tf.binary and tf.strip_accents is None, \
    "export_lite supports the unigram, sublinear, l2-normalised TF-IDF used by train_evaluate.py"
assert type(clf).__name__ == "SGDClassifier" and clf.loss == "log_loss", "export_lite supports the SGD logistic-regression model"
terms = np.array(sorted(tf.vocabulary_, key=tf.vocabulary_.get))
np.savez_compressed(OUT / "model_lite.npz", terms=terms, idf=tf.idf_.astype(np.float32), coef=clf.coef_.astype(np.float32),
                    intercept=clf.intercept_.astype(np.float32), classes=np.array([str(c) for c in clf.classes_]))
idx = joblib.load(OUT / "job_index.joblib"); X = idx["X"].tocsr()
np.savez_compressed(OUT / "job_index_lite.npz", data=X.data.astype(np.float32), indices=X.indices.astype(np.int32), indptr=X.indptr.astype(np.int64), n_terms=np.array(X.shape[1]))
(OUT / "job_meta.json").write_text(json.dumps(idx["jobs"], separators=(",", ":")))
print("exported:", {p.name: f"{p.stat().st_size / 1e6:.1f} MB" for p in (OUT / "model_lite.npz", OUT / "job_index_lite.npz", OUT / "job_meta.json")})
