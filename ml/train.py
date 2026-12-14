"""Train the lightweight URL (RandomForest on 21 lexical features) and SMS (TF-IDF + LogisticRegression) models."""
import json, sys, time
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support, accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split, GroupShuffleSplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))
sys.path.insert(0, str(HERE))
from app.features import feature_vector  # noqa: E402
import data_gen  # noqa: E402

OUT = HERE / "models"; OUT.mkdir(exist_ok=True)


def metrics(y, p):
    pr, rc, f1, _ = precision_recall_fscore_support(y, p, average="binary", zero_division=0)
    return {"accuracy": round(accuracy_score(y, p), 4), "precision": round(pr, 4), "recall": round(rc, 4), "f1": round(f1, 4),
            "confusion_matrix": confusion_matrix(y, p).tolist()}


def train_url():
    urls, y = data_gen.url_dataset(4000)
    X = np.array([feature_vector(u) for u in urls])
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.25, random_state=1, stratify=y)
    clf = RandomForestClassifier(n_estimators=60, max_depth=10, min_samples_leaf=3, random_state=1, n_jobs=-1).fit(Xtr, ytr)
    m = metrics(yte, clf.predict(Xte))
    clf.fit(X, y)
    joblib.dump(clf, OUT / "url_model.joblib", compress=3)
    return m


def train_sms():
    rows = data_gen.sms_dataset(60)
    texts, y, groups = [r[0] for r in rows], np.array([r[1] for r in rows]), np.array([r[2] for r in rows])
    # Hold out entire *templates* so the test measures generalisation to unseen wording patterns
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=.25, random_state=3).split(texts, y, groups))
    mk = lambda: (TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, lowercase=True, max_features=15000),
                  LogisticRegression(C=2.0, max_iter=1000, class_weight="balanced"))
    vec, clf = mk()
    clf.fit(vec.fit_transform([texts[i] for i in tr]), y[tr])
    m = metrics(y[te], clf.predict(vec.transform([texts[i] for i in te])))
    vec, clf = mk()
    clf.fit(vec.fit_transform(texts), y)
    joblib.dump({"vectorizer": vec, "classifier": clf}, OUT / "sms_model.joblib", compress=3)
    return m


if __name__ == "__main__":
    t = time.time()
    res = {"url_model": train_url(), "sms_model": train_sms(),
           "note": "Trained on SYNTHETIC pattern-based data. Metrics are optimistic and NOT a measure of real-world accuracy."}
    (OUT / "metrics.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2)); print(f"done in {time.time() - t:.1f}s")
    for f in OUT.glob("*.joblib"): print(f.name, round(f.stat().st_size / 1e6, 2), "MB")
