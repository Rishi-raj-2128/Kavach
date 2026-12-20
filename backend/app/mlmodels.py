"""Loads the lightweight scikit-learn models. Falls back gracefully (rules only) if models are missing."""
import logging
import re
from functools import lru_cache
import joblib
from . import config
from .features import feature_vector

log = logging.getLogger("scamshield")


@lru_cache(maxsize=1)
def _load():
    out = {}
    for name in ("url_model", "sms_model"):
        path = config.MODEL_DIR / f"{name}.joblib"
        try:
            out[name] = joblib.load(path) if path.exists() else None
        except Exception as e:  # e.g. scikit-learn version mismatch -> run rules-only, tell the operator how to fix
            log.warning("Could not load %s (%s). Using rules only. Fix: run `python ml/train.py` with this environment.", name, e)
            out[name] = None
    return out


def url_probability(url: str) -> float | None:
    m = _load()["url_model"]
    if m is None:
        return None
    try:
        return float(m.predict_proba([feature_vector(url)])[0][1])
    except Exception as e:
        log.warning("URL model failed (%s); rules only", e)
        return None


def sms_probability(text: str):
    """Returns (probability, top_terms) where top_terms are the n-grams pushing toward 'scam'."""
    bundle = _load()["sms_model"]
    if bundle is None:
        return None, []
    try:
        vec, clf = bundle["vectorizer"], bundle["classifier"]
        X = vec.transform([text])
        prob = float(clf.predict_proba(X)[0][1])
        terms = vec.get_feature_names_out()
        contrib = X.multiply(clf.coef_[0]).tocoo()
        top = sorted(((v, terms[j]) for j, v in zip(contrib.col, contrib.data) if v > 0.35), reverse=True)[:4]
        return prob, [t for _, t in top]
    except Exception as e:
        log.warning("SMS model failed (%s); rules only", e)
        return None, []
