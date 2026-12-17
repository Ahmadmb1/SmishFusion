"""Inference-only compatibility helpers for the frozen IntentSVM pipeline."""
from scipy.special import expit
from pilot_v2 import normalize
from processing_cache import shared

@shared
def norm(t):return normalize(t).lower()

def score(m,x):return m.predict_proba(x)[:,1] if hasattr(m,'predict_proba') else expit(m.decision_function(x))
