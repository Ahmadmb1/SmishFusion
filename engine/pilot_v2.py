"""Inference-only compatibility helpers for the frozen IntentSVM pipeline."""
import re, unicodedata
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from scipy.sparse import csr_matrix
from processing_cache import shared

URL = re.compile(r'https?://[^\s<>]+|www\.[^\s<>]+', re.I)

AR_MARKS = re.compile(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')

@shared
def normalize(text):


    def clean(s):
        s = ''.join(c for c in unicodedata.normalize('NFKC', s) if unicodedata.category(c) != 'Cf')
        s = AR_MARKS.sub('', s).translate(str.maketrans('أإآٱى','ااااي'))
        return s
    text = str(text)
    parts=[]; end=0
    for m in URL.finditer(text):
        parts.extend([clean(text[end:m.start()]),m.group()]); end=m.end()
    parts.append(clean(text[end:])); return re.sub(r'\s+', ' ', ''.join(parts)).strip()

SECURITY = re.compile(r'\botp\b|\bpin\b|password|verification code|security code|credential|كلمه المرور|كلمة المرور|رمز التحقق|رمز الدخول|الرقم السري|بيانات الحساب',re.I)

ACTION = re.compile(r'\b(?:share|send|provide|enter|submit|confirm|update)\b|شارك|ارسل|ارسال|ادخل|ادخال|قدم|زود|اكد|تاكيد|حدث|تحديث',re.I)

CAUTION = re.compile(r"\b(?:never|do not|don't|not share|will not ask)\b|لا تشارك|لا ترسل|عدم مشاركة|لن نطلب|لا تفصح|لا تعطي|لا تعط|احذر",re.I)

NOTICE = re.compile(r'\b(?:receipt|notification|reminder|appointment|purchase|deposit|confirmed)\b|اشعار|موعد|ايداع|شراء|تم استلام|تم تأكيد|تم تاكيد',re.I)

@shared
def _intent_values(text):
    t=normalize(text).lower()
    sensitive=bool(SECURITY.search(t)); action=bool(ACTION.search(t)); caution=bool(CAUTION.search(t))
    return (sensitive, action, caution, sensitive and action and not caution, sensitive and caution, bool(NOTICE.search(t)))

def intent_features(text):

    return np.array(_intent_values(text),dtype=float)

class IntentTransformer(BaseEstimator, TransformerMixin):
    def fit(self,X,y=None): return self
    def transform(self,X): return csr_matrix(np.array([intent_features(t) for t in X]))

def edit_distance(a,b):
    last=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        row=[i]
        for j,d in enumerate(b,1): row.append(min(row[-1]+1,last[j]+1,last[j-1]+(c!=d)))
        last=row
    return last[-1]
