import sys
from pathlib import Path
import joblib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from pilot_v6_arabizi import arabizi_scores
class IntentClassifier:
    def __init__(self,model_path=None):
        path=Path(model_path or ROOT/'engine/models/intent_SVM.joblib')
        if not path.is_file():
            raise FileNotFoundError('Trusted IntentSVM model not found. Train a model or supply --model.')
        artifact=joblib.load(path)
        if artifact['threshold'] != 0.5: raise ValueError('Unexpected model threshold')
        self.model=artifact['pipeline']
    def batch(self,texts): return arabizi_scores(self.model,list(texts))
    def analyze(self,text):
        base,score,hits=self.batch([text]);return {'model':'IntentSVM','weight':1.0,'score':float(score[0]),'original_score':float(base[0]),'arabizi_hits':int(hits[0]),'score_is_probability':False}
