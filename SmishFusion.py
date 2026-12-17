"""SmishFusion: extract -> independently inspect -> decide. Frozen IntentSVM only."""
import argparse,json,os,getpass,copy,sys
from pathlib import Path
from modules.classifier import IntentClassifier
from modules.extraction import extract
from modules.inspection import unicode_scan,language,intent,normalization_preview
from modules.identity import identify
from modules.url_intelligence import Reputation,domain_check,inspect_structure,route_reputation
from processing_cache import processing_scope
from modules.decision import decide
ROOT=Path(__file__).resolve().parent
class SmishFusion:
    def __init__(self,online=False,key='',config=None,registry=None,reputation=None,classifier=None,extensions=None):
        self.cfg=copy.deepcopy(config if config is not None else json.loads((ROOT/'config/modules.json').read_text(encoding='utf8')))
        self.registry=registry if registry is not None else json.loads((ROOT/'knowledge_base/entities.json').read_text(encoding='utf8'))['entities']
        self.reputation=reputation if reputation is not None else Reputation(key,online)
        self.classifier=classifier
        self.extensions=dict(extensions or {})
    def analyze(self,text,sender=''):
        with processing_scope():
            return self._analyze(text,sender)
    def _analyze(self,text,sender=''):
        c=extract(text,sender);m=self.cfg['modules'];e={}; skipped={'status':'DISABLED'}
        e['unicode']={'text':unicode_scan(text),'sender':unicode_scan(sender)} if m['unicode'] else skipped
        e['sender']=identify(sender,text,self.registry) if m['sender'] else {'status':'DISABLED','claimed_entity':None,'authenticated':False,'mentioned_entities':[]}
        e['domain']=domain_check(c['urls'],e['sender'],self.registry) if m['domain'] else [{'status':'DISABLED','host':u['ascii_host']} for u in c['urls']]

        e['intent']=intent(text) if m['intent'] else skipped
        e['url_structure']=inspect_structure(c['urls'],m['url_structure'])
        e['reputation']=route_reputation(c['urls'],e,self.cfg,self.reputation)
        e['language']=language(text) if m['language'] else skipped
        e['normalization']=normalization_preview(text,c['protected_spans']) if m['normalization_preview'] else skipped
        e['relationship']={'sender_domain_statuses':[d['status'] for d in e['domain']],'sender_vs_mentioned':('REVIEW' if e['sender']['claimed_entity'] and any(x!=e['sender']['claimed_entity'] for x in e['sender']['mentioned_entities']) else 'NO_CONFLICT_DETECTED'),'diagnostic_only':True} if m['relationship'] else skipped
        e['behavior']={'status':'NOT_IMPLEMENTED_NO_VERIFIED_HISTORY'} if m['behavior'] else skipped
        e['service_policy']={'status':'NOT_IMPLEMENTED_NO_VERIFIED_POLICIES'} if m['service_policy'] else skipped
        if any(r['status']=='MALICIOUS' for r in e['reputation']):
            e['classifier']={'status':'SKIPPED_HARD_OVERRIDE'}
        elif not m['text_classifier']:
            e['classifier']=skipped
        else:
            if self.classifier is None:self.classifier=IntentClassifier()
            e['classifier']=self.classifier.analyze(text)
        e['extensions']={}
        for name,fn in self.extensions.items():
            if not m.get(name,False):e['extensions'][name]=skipped;continue
            try:e['extensions'][name]={'status':'DIAGNOSTIC_ONLY','result':fn(copy.deepcopy(c),copy.deepcopy(e))}
            except Exception as exc:e['extensions'][name]={'status':'UNAVAILABLE','error_type':type(exc).__name__}
        label,flag,reason=decide(e,self.cfg['threshold'])
        review=[]
        if e['sender'].get('possible_lookalike_entities'):review.append('SENDER_SIMILARITY_REVIEW')
        if c['invalid_url_spans']:review.append('URL_PARSE_INCOMPLETE')
        if any(d['status'] in ('NO_KNOWN_MATCH','REVIEW_REQUIRED') for d in e['domain']):review.append('DOMAIN_REVIEW')
        if any(r['status'] in ('OFFLINE','INCOMPLETE_CHECK','DISABLED','SKIPPED_LOCAL_MATCH','WITHHELD_CREDENTIALS') for r in e['reputation']):review.append('URL_REPUTATION_NOT_FULLY_CHECKED')
        if m['unicode'] and any(v['status']=='INDICATORS' for v in e['unicode'].values()):review.append('UNICODE_INDICATORS')
        return {'version':'SmishFusion-1.1','classification':label,'flagged':flag,'decision_reason':reason,'threshold':self.cfg['threshold'],'review_indicators':review,'components':{'sender':sender,'urls':c['urls'],'structured_fields':c['structured_fields'],'invalid_url_spans':c['invalid_url_spans'],'text_length':len(text)},'evidence':e,'decision_policy':'Only confirmed URL reputation and frozen text classifier affect binary label; other signals are diagnostic.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path,help='Trusted locally trained candidate model');p.add_argument('--text');p.add_argument('--sender',default='');p.add_argument('--online',action='store_true');p.add_argument('--all-urls',action='store_true');p.add_argument('--config',type=Path);p.add_argument('--registry',type=Path);a=p.parse_args()
    cfg=json.loads((a.config or ROOT/'config/modules.json').read_text(encoding='utf8'));registry=json.loads(a.registry.read_text(encoding='utf8'))['entities'] if a.registry else None
    if a.all_urls:cfg['reputation_policy']='all'
    key=os.getenv('WEB_RISK_API_KEY','').strip() if a.online else ''
    if a.online and not key:key=getpass.getpass('Google Safe Browsing key (optional; Enter skips Google): ').strip()
    if a.online:print('ONLINE: selected full URLs are sent to Google; OpenPhish feed is downloaded. Do not submit private or token-bearing URLs without authorization.',file=sys.stderr)
    v=SmishFusion(a.online,key,cfg,registry,classifier=IntentClassifier(a.model) if a.model else None)
    def run(t,s):
        try: print(json.dumps(v.analyze(t,s),ensure_ascii=False,indent=2))
        except FileNotFoundError:print(json.dumps({'classification':'UNAVAILABLE','error_type':'FileNotFoundError','message':'Trusted model missing. Train a model or pass --model.'}))
        except Exception as err:print(json.dumps({'classification':'UNAVAILABLE','error_type':type(err).__name__}))
    if a.text is not None:run(a.text,a.sender);return
    print('SmishFusion / IntentSVM. Type exit to quit. Sender may be blank.')
    while True:
        try:
            t=input('Message> ')
            if t.strip().lower()=='exit':break
            s=a.sender or input('Sender (optional)> ');run(t,s)
        except (EOFError,KeyboardInterrupt):break
if __name__=='__main__':main()
