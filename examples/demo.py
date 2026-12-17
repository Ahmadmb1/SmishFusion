"""Show two licensed source records through real offline inference."""
import csv
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from SmishFusion import SmishFusion


def main():
    with (ROOT/'data/smishfusion_public_test.csv').open(encoding='utf-8',newline='') as f:
        records=list(csv.DictReader(f))
    engine=SmishFusion(online=False)
    for y in ('0','1'):
        r=next(row for row in records if row['label']==y)
        result=engine.analyze(r['text'])
        print(json.dumps({'source_id':r['id'],'source_label':r['source_label'],
            'message':r['text'],'classification':result['classification'],
            'score':result['evidence'].get('classifier',{}).get('score'),
            'decision_reason':result['decision_reason']},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
