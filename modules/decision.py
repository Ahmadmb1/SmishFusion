"""Binary policy independent of model and evidence producers. No unvalidated weights."""
def decide(evidence,threshold):
    if any(r['status']=='MALICIOUS' for r in evidence.get('reputation',[])):
        return 'FRAUD',True,'MALICIOUS_URL_OVERRIDE'
    score=evidence.get('classifier',{}).get('score')
    if score is None:return 'UNAVAILABLE',None,'CLASSIFIER_DISABLED_OR_UNAVAILABLE'
    flag=score>=threshold
    return ('FRAUD' if flag else 'NOT_FLAGGED'),flag,'INTENTSVM_THRESHOLD'
