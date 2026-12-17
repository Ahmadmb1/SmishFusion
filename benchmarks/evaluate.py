"""Offline evaluation of a trusted model, with aggregate metrics only."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.classifier import IntentClassifier


def metrics(y, prediction):
    tn, fp, fn, tp = (int(n) for n in confusion_matrix(y, prediction, labels=[0, 1]).ravel())
    return {
        'rows': len(y), 'TN': tn, 'FP': fp, 'FN': fn, 'TP': tp,
        'accuracy': float(accuracy_score(y, prediction)),
        'precision': float(precision_score(y, prediction, zero_division=0)),
        'recall': float(recall_score(y, prediction, zero_division=0)),
        'f1': float(f1_score(y, prediction, zero_division=0)),
        'fpr': fp / (fp + tn) if fp + tn else None,
    }


def evaluate(data_path, model_path=None):
    frame = pd.read_csv(data_path, dtype={'id': str}, keep_default_na=False)
    classifier = IntentClassifier(model_path)
    _, scores, _ = classifier.batch(frame.text.tolist())
    pred = (np.asarray(scores) >= 0.5).astype(int)
    result = {
        'dataset_sha256': hashlib.sha256(Path(data_path).read_bytes()).hexdigest(),
        'evaluation': 'offline text-only at fixed threshold 0.50; no reputation calls',
        'metrics': metrics(frame.label, pred),
    }
    for dimension in ('language', 'category'):
        if dimension in frame:
            result[dimension] = {value: metrics(frame.loc[frame[dimension] == value, 'label'],
                pred[frame[dimension] == value]) for value in sorted(frame[dimension].unique())}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=ROOT/'data/smishfusion_public_test.csv')
    p.add_argument('--model', type=Path)
    p.add_argument('--output', type=Path, default=ROOT/'results/public_test_metrics.json')
    a = p.parse_args()
    result = evaluate(a.data, a.model)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result['metrics'], indent=2))


if __name__ == '__main__':
    main()
