"""Re-fit the original six-feature IntentSVM. Offline; no URL lookups."""
import argparse, hashlib, importlib.metadata, json, platform, sys, time
from pathlib import Path
import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'engine'))
from pilot_v3 import norm
from pipeline_factory import build_pipeline
from pilot_v6_arabizi import arabizi_scores
REFERENCE = ROOT / 'engine/models/intent_SVM.joblib'
THRESHOLD = 0.5

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load_data(path):
    df = pd.read_csv(path, encoding='utf-8-sig', dtype=str, keep_default_na=False)
    required = {'id', 'text', 'label', 'group'}
    if not required.issubset(df.columns):
        raise ValueError(f'{path}: requires {sorted(required)}')
    if df.empty or any(df[c].str.strip().eq('').any() for c in required):
        raise ValueError(f'{path}: empty data or required field')
    if not set(df.label).issubset({'0', '1'}):
        raise ValueError(f'{path}: label must be 0 or 1')
    if df.id.duplicated().any():
        raise ValueError(f'{path}: duplicate IDs')
    df['label'] = df.label.astype(int)
    normalized = df.text.map(norm)
    if normalized.eq('').any():
        raise ValueError(f'{path}: empty normalized text')
    if pd.DataFrame({'text': normalized, 'label': df.label}).groupby('text').label.nunique().gt(1).any():
        raise ValueError(f'{path}: conflicting labels for normalized identical text')
    return df, normalized

def check_splits(sets):
    names = list(sets)
    for i, name in enumerate(names):
        a, an = sets[name]
        for other in names[i+1:]:
            b, bn = sets[other]
            counts = {c: len(set(a[c]) & set(b[c])) for c in ('id', 'group')}
            counts['normalized_text'] = len(set(an) & set(bn))
            if any(counts.values()):
                raise ValueError(f'Leakage {name}/{other}: {counts}. Fix splits before training.')

def evaluate(model, df, out, name):
    base, score, hits = arabizi_scores(model, df.text.tolist())
    pred = (score >= THRESHOLD).astype(int)
    tn, fp, fn, tp = map(int, confusion_matrix(df.label, pred, labels=[0,1]).ravel())
    r = dict(rows=len(df), TN=tn, FP=fp, FN=fn, TP=tp,
        accuracy=accuracy_score(df.label,pred), precision=precision_score(df.label,pred,zero_division=0),
        recall=recall_score(df.label,pred,zero_division=0), f1=f1_score(df.label,pred,zero_division=0),
        fpr=fp/(fp+tn) if fp+tn else None)
    pd.DataFrame({'id':df.id,'label':df.label,'prediction':pred,'score':score,'base_score':base,'arabizi_hits':hits}).to_csv(out/f'{name}_predictions.csv',index=False)
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train',type=Path,required=True,help='Path to a privately supplied training CSV')
    p.add_argument('--validation',type=Path,help='Optional separate validation CSV')
    p.add_argument('--test',type=Path,help='Optional final evaluation CSV; never used to fit or select parameters')
    p.add_argument('--out',type=Path,default=ROOT/'runs'/'retrained',help='New output directory (never overwrites deployed model)')
    a=p.parse_args()
    if a.out.exists(): raise SystemExit('Output already exists. Choose a new --out directory.')
    paths={'train':a.train}
    for name in ('validation','test'):
        if getattr(a,name) is not None: paths[name]=getattr(a,name)
    datasets={name:load_data(path) for name,path in paths.items()}
    check_splits(datasets)
    train=datasets['train'][0]
    if set(train.label)!={0,1}: raise ValueError('Training requires both classes')
    duplicate_count=int(datasets['train'][1].duplicated().sum())
    if duplicate_count: print(f'WARNING: {duplicate_count} same-label normalized repeats retained for exact reproduction; review before new research runs.',flush=True)
    if REFERENCE.exists():
        artifact=joblib.load(REFERENCE)
        if artifact['threshold']!=THRESHOLD: raise ValueError('Unexpected reference threshold')
        model=clone(artifact['pipeline'])
    else:
        model=build_pipeline()
    a.out.mkdir(parents=True,exist_ok=False)
    print(f'Training {len(train):,} rows from scratch...',flush=True)
    start=time.perf_counter(); model.fit(train.text,train.label); fit_seconds=time.perf_counter()-start
    dest=a.out/'intent_SVM.joblib'
    joblib.dump({'pipeline':model,'threshold':THRESHOLD},dest,compress=3)
    report={'model':'IntentSVM original, six intent features','threshold':THRESHOLD,
        'python':platform.python_version(),'dependencies':{x:importlib.metadata.version(x) for x in ('scikit-learn','numpy','scipy','pandas','joblib')},
        'reference_sha256':sha(REFERENCE) if REFERENCE.exists() else None,'model_sha256':sha(dest),'fit_seconds':fit_seconds,
        'pipeline_parameters':repr(model),'datasets':{k:{'path':str(paths[k]),'sha256':sha(paths[k]),'rows':len(v[0]),'class_counts':{str(i):int(n) for i,n in v[0].label.value_counts().items()}} for k,v in datasets.items()},
        'same_label_normalized_training_repeats':duplicate_count, 'evaluations':{}, 'limitations':['Label audit is provisional; source/campaign grouping depends on supplied metadata.','Historical test set was reused, not an independent holdout.','Text-only offline evaluation. Scores are not calibrated probabilities.']}
    for name in ('validation','test'):
        if name in datasets: report['evaluations'][name]=evaluate(model,datasets[name][0],a.out,name)
    (a.out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2),flush=True)
    print(f'Candidate saved to {dest}; deployed model unchanged.',flush=True)

if __name__=='__main__': main()
