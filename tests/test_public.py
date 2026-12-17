"""Model-independent regression tests; the original artifact is optional."""
import copy
import csv
import hashlib
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'engine'))
from SmishFusion import SmishFusion
from modules.decision import decide
from modules.extraction import extract
from modules.inspection import unicode_scan, normalization_preview
from modules.reputation import Reputation
from pilot_v3 import norm
from pipeline_factory import build_pipeline
from benchmarks.evaluate import metrics

DATA = ROOT/'data/smishfusion_public_test.csv'


class FixtureClassifier:
    def __init__(self, score):
        self.score = score
        self.calls = 0

    def analyze(self, text):
        self.calls += 1
        return {'model': 'synthetic test fixture', 'score': self.score, 'score_is_probability': False}


class PublicTests(unittest.TestCase):
    def engine(self, score=.2, status='NOT_LISTED', online=False):
        f = FixtureClassifier(score)
        provider = Reputation('mock', online,
            lambda url, key: {'status': status, 'threats': []},
            lambda: set())
        return SmishFusion(classifier=f, reputation=provider), f

    def test_threshold_and_below(self):
        self.assertEqual(decide({'classifier': {'score': .5}}, .5)[0], 'FRAUD')
        self.assertEqual(decide({'classifier': {'score': .499}}, .5)[0], 'NOT_FLAGGED')

    def test_missing_evidence_is_not_safe(self):
        self.assertEqual(decide({}, .5)[0], 'UNAVAILABLE')

    def test_binary_reputation_override(self):
        self.assertEqual(decide({'reputation':[{'status':'MALICIOUS'}],
                                 'classifier':{'score':.1}}, .5)[2], 'MALICIOUS_URL_OVERRIDE')

    def test_pipeline_offline(self):
        v, f = self.engine(.1)
        result = v.analyze('موعد الاجتماع غدًا. https://example.test/info')
        self.assertEqual(result['classification'], 'NOT_FLAGGED')
        self.assertEqual(result['evidence']['reputation'][0]['status'], 'OFFLINE')
        self.assertEqual(f.calls, 1)

    def test_reputation_override_bypasses_classifier(self):
        v, f = self.engine(.1, 'LISTED', True)
        result = v.analyze('Test message https://example.test/notice')
        self.assertEqual(result['decision_reason'], 'MALICIOUS_URL_OVERRIDE')
        self.assertEqual(f.calls, 0)

    def test_sender_claim_not_authenticated(self):
        v, _ = self.engine()
        r = v.analyze('موعدك مؤكد.', 'SNB')
        self.assertFalse(r['evidence']['sender']['authenticated'])

    def test_unicode_control(self):
        self.assertEqual(unicode_scan('مرح\u200bبا')['controls'][0]['codepoint'], 'U+200B')

    def test_url_preserved(self):
        t = 'مَرْحَبًا https://example.test/a'
        self.assertTrue(normalization_preview(t, extract(t)['protected_spans'])['candidate'].endswith('https://example.test/a'))

    def test_pipeline_configuration(self):
        p = build_pipeline().get_params()
        self.assertEqual(p['features__word__max_features'], 20000)
        self.assertEqual(p['features__char__ngram_range'], (2,5))
        self.assertEqual(p['classifier__class_weight'], 'balanced')

    def test_metrics_positive_class(self):
        r = metrics([0,0,1,1], [0,1,0,1])
        self.assertEqual((r['TN'],r['FP'],r['FN'],r['TP']), (1,1,1,1))
        self.assertEqual(r['fpr'], .5)

    def test_dataset_balance_and_uniqueness(self):
        with DATA.open(encoding='utf-8',newline='') as fh: rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({r['id'] for r in rows}), 48)
        self.assertEqual(len({norm(r['text']) for r in rows}), 48)
        self.assertEqual(Counter((r['label'],r['language']) for r in rows),
                         {(label,'en'):24 for label in ('0','1')})

    def test_dataset_provenance_and_hash(self):
        with DATA.open(encoding='utf-8',newline='') as fh: rows = list(csv.DictReader(fh))
        for r in rows:
            self.assertEqual(r['license'],'CC BY 4.0')
            self.assertEqual(r['source'],'Mishra_Soni_2022')
            self.assertGreater(int(r['source_record']),0)
            self.assertEqual(r['source_label'], 'ham' if r['label']=='0' else 'smishing')
        expected=json.loads((ROOT/'data/public_test_manifest.json').read_text())['sha256']
        self.assertEqual(hashlib.sha256(DATA.read_bytes()).hexdigest(),expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
