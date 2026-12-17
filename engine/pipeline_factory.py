"""Reconstruct the IntentSVM pipeline without access to fitted vocabulary."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC
from pilot_v2 import IntentTransformer
from pilot_v3 import norm


def build_pipeline():
    return Pipeline([
        ('features', FeatureUnion([
            ('word', TfidfVectorizer(
                max_features=20000, ngram_range=(1, 2),
                preprocessor=norm, sublinear_tf=True)),
            ('char', TfidfVectorizer(
                analyzer='char', max_features=40000, ngram_range=(2, 5),
                preprocessor=norm, sublinear_tf=True)),
            ('intent', IntentTransformer())
        ])),
        ('classifier', LinearSVC(class_weight='balanced', max_iter=10000, random_state=42))
    ])
