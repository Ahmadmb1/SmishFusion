"""Offline tests; synthetic reserved URLs, mocked provider responses, real frozen inference."""
import copy,hashlib,json,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from SmishFusion import SmishFusion,ROOT
from modules.classifier import IntentClassifier
from modules.reputation import Reputation
from modules.extraction import extract
from modules.inspection import unicode_scan,normalization_preview
import link_reputation as lr
CFG=json.loads((ROOT/'config/modules.json').read_text())
TEXT='السلام عليكم، تم تأكيد موعد اجتماع الفريق غدًا الساعة العاشرة.'
MOCK_URL='https://example.test/'
def hashes():return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'engine/models').glob('*.joblib')}
@unittest.skipUnless((ROOT/'engine/models/intent_SVM.joblib').is_file(),'Trusted trained artifact is not distributed in the public repository')
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.classifier=IntentClassifier();cls.before=hashes()
    def make(self,g='NOT_LISTED',feed=None,cfg=None,online=True):
        self.calls=[]
        def google(u,k):self.calls.append(u);return {'status':g,'threats':[]}
        return SmishFusion(config=cfg,reputation=Reputation('mock',online,google,lambda:set() if feed is None else feed),classifier=self.classifier)
    def test_user_plain(self):self.assertFalse(self.make().analyze('كيف حالك عساك بخير')['flagged'])
    def test_user_otp(self):self.assertTrue(self.make().analyze('لقد ربحت جائزة فقط نريد منك الرمز المرسل otp')['flagged'])
    def test_user_account(self):self.assertTrue(self.make().analyze('سيتم ايقاف حسابك حدث على الرابط')['flagged'])
    def test_user_normal_link(self):self.assertFalse(self.make().analyze(TEXT+' https://example.org/')['flagged'])
    def test_google_override(self):
        r=self.make('LISTED').analyze(TEXT+' '+MOCK_URL);self.assertEqual(r['decision_reason'],'MALICIOUS_URL_OVERRIDE');self.assertEqual(r['evidence']['classifier']['status'],'SKIPPED_HARD_OVERRIDE')
    def test_openphish_override(self):self.assertEqual(self.make(feed={MOCK_URL}).analyze(TEXT+' '+MOCK_URL)['decision_reason'],'MALICIOUS_URL_OVERRIDE')
    def test_multi_link(self):self.assertTrue(self.make(feed={MOCK_URL}).analyze(TEXT+' https://example.org/ '+MOCK_URL)['flagged'])
    def test_offline(self):
        r=self.make(online=False).analyze(TEXT+' '+MOCK_URL);self.assertEqual(r['evidence']['reputation'][0]['status'],'OFFLINE');self.assertEqual(self.calls,[])
    def test_google_failure(self):self.assertEqual(self.make('UNAVAILABLE').analyze(TEXT+' '+MOCK_URL)['evidence']['reputation'][0]['status'],'INCOMPLETE_CHECK')
    def test_no_urls(self):
        self.make().analyze(TEXT);self.assertEqual(self.calls,[])
    def test_sender_claim_not_authentication(self):
        r=self.make().analyze(TEXT,'SNB')['evidence']['sender'];self.assertEqual(r['claimed_entity'],'SNB');self.assertFalse(r['authenticated']);self.assertFalse(r['sender_id_documented'])
    def test_local_official_host(self):
        r=self.make().analyze(TEXT+' https://www.alahli.com/','SNB');self.assertEqual(r['evidence']['domain'][0]['status'],'OFFICIAL_HOST_MATCH');self.assertEqual(self.calls,[]);self.assertEqual(r['evidence']['reputation'][0]['status'],'SKIPPED_LOCAL_MATCH')
    def test_mismatch_escalated(self):
        r=self.make().analyze(TEXT+' '+MOCK_URL,'SNB');self.assertEqual(r['evidence']['domain'][0]['status'],'NO_KNOWN_MATCH');self.assertEqual(self.calls,[MOCK_URL])
    def test_unknown_sender_escalated(self):self.make().analyze(TEXT+' '+MOCK_URL);self.assertEqual(self.calls,[MOCK_URL])
    def test_exact_host_not_substring(self):
        r=self.make().analyze(TEXT+' https://www.alahli.com.example.test/','SNB');self.assertEqual(r['evidence']['domain'][0]['status'],'NO_KNOWN_MATCH');self.assertEqual(len(self.calls),1)
    def test_all_urls_mode(self):
        c=copy.deepcopy(CFG);c['reputation_policy']='all';self.make(cfg=c).analyze(TEXT+' https://www.alahli.com/','SNB');self.assertEqual(len(self.calls),1)
    def test_official_with_format_control_escalation(self):self.make().analyze(TEXT+'\u200b https://www.alahli.com/','SNB');self.assertEqual(len(self.calls),1)
    def test_disabled_domain_escalation(self):
        c=copy.deepcopy(CFG);c['modules']['domain']=False;self.make(cfg=c).analyze(TEXT+' https://www.alahli.com/','SNB');self.assertEqual(len(self.calls),1)
    def test_disabled_classifier(self):
        c=copy.deepcopy(CFG);c['modules']['text_classifier']=False;self.assertIsNone(self.make(cfg=c).analyze(TEXT)['flagged'])
    def test_disabled_reputation(self):
        c=copy.deepcopy(CFG);c['modules']['url_reputation']=False;self.make(cfg=c).analyze(TEXT+' '+MOCK_URL);self.assertEqual(self.calls,[])
    def test_zwsp(self):self.assertEqual(unicode_scan('مرح\u200bبا')['controls'][0]['codepoint'],'U+200B')
    def test_bidi(self):self.assertEqual(unicode_scan('hello\u202eworld')['controls'][0]['kind'],'bidi')
    def test_mixed_script(self):self.assertTrue(unicode_scan('hеllo')['mixed_script_tokens'][0]['limited_confusable_indicator'])
    def test_legit_bilingual_is_not_mixed_token(self):self.assertFalse(unicode_scan('مرحبا hello')['mixed_script_tokens'])
    def test_numeric_boundary_preview(self):
        t='100\u200b99 ابغى';p=normalization_preview(t,extract(t)['protected_spans']);self.assertEqual(p['candidate'],'100 99 ابغى');self.assertFalse(p['used_for_classification'])
    def test_protected_url(self):
        t='مَرْحَبًا https://example.org/a?x=123';p=normalization_preview(t,extract(t)['protected_spans']);self.assertTrue(p['candidate'].endswith('https://example.org/a?x=123'))
    def test_arabizi(self):self.assertGreater(self.make().analyze('mar7aba')['evidence']['language']['arabizi_recognized_tokens'],0)
    def test_invalid_input(self):
        with self.assertRaises(ValueError):self.make().analyze(' ')
    def test_disabled_diagnostics_do_not_change_score(self):
        c=copy.deepcopy(CFG)
        for k in c['diagnostic_only']:c['modules'][k]=False
        a=self.make().analyze(TEXT);b=self.make(cfg=c).analyze(TEXT);self.assertEqual(a['evidence']['classifier'],b['evidence']['classifier'])
    def test_future_missing_not_safe(self):
        c=copy.deepcopy(CFG);c['modules']['behavior']=True;r=self.make(cfg=c).analyze(TEXT);self.assertEqual(r['evidence']['behavior']['status'],'NOT_IMPLEMENTED_NO_VERIFIED_HISTORY')
    def test_structured_fields(self):
        t='OTP: 123456، 250 ريال';c=extract(t);self.assertEqual({p['kind'] for p in c['structured_fields']},{'otp_context_candidate','amount_candidate'})
    def test_optional_extension(self):
        c=copy.deepcopy(CFG);c['modules']['example']=True
        v=self.make(cfg=c);v.extensions['example']=lambda components,evidence:{'length':len(components['text'])}
        r=v.analyze(TEXT);self.assertEqual(r['evidence']['extensions']['example']['result']['length'],len(TEXT));self.assertFalse(r['flagged'])
    def test_extension_error(self):
        c=copy.deepcopy(CFG);c['modules']['example']=True;v=self.make(cfg=c)
        def fail(*args):raise ValueError('fixture')
        v.extensions['example']=fail;self.assertEqual(v.analyze(TEXT)['evidence']['extensions']['example']['status'],'UNAVAILABLE')
    def test_credential_url_not_sent(self):
        r=self.make().analyze(TEXT+' https://user:pass@example.test/');self.assertEqual(self.calls,[]);self.assertEqual(r['evidence']['reputation'][0]['status'],'WITHHELD_CREDENTIALS')
    def test_single_model_artifact(self):self.assertEqual(set(hashes()),{'intent_SVM.joblib'})
    def test_model_unchanged(self):self.assertEqual(self.before,hashes())
    def test_shared_cache_lifetime_and_exception(self):
        from processing_cache import shared,processing_scope,_cache
        calls=[]
        @shared
        def fn(t):calls.append(t);return t.upper()
        with processing_scope():
            self.assertEqual(fn('abc'),fn('abc'));self.assertEqual(len(calls),1)
        self.assertIsNone(_cache.get())
        with self.assertRaises(RuntimeError):
            with processing_scope():fn('abc');raise RuntimeError('fixture')
        self.assertIsNone(_cache.get());self.assertEqual(len(calls),2)
        fn('abc');self.assertEqual(len(calls),3)
    def test_shared_cache_nested_scope(self):
        from processing_cache import shared,processing_scope
        calls=[]
        @shared
        def fn(t):calls.append(t);return t
        with processing_scope():
            fn('hello');fn('hello')
            with processing_scope():fn('hello');fn('hello')
            fn('hello')
        self.assertEqual(len(calls),2)
    def test_independent_language_toggle_with_arabizi(self):
        cfg=copy.deepcopy(CFG);cfg['modules']['language']=False
        a=self.make().analyze('mar7aba كيف حالك');b=self.make(cfg=cfg).analyze('mar7aba كيف حالك')
        self.assertEqual(a['evidence']['classifier'],b['evidence']['classifier']);self.assertEqual(b['evidence']['language']['status'],'DISABLED')
    def test_independent_intent_toggle_with_arabizi(self):
        cfg=copy.deepcopy(CFG);cfg['modules']['intent']=False
        a=self.make().analyze('mar7aba كيف حالك');b=self.make(cfg=cfg).analyze('mar7aba كيف حالك')
        self.assertEqual(a['evidence']['classifier'],b['evidence']['classifier']);self.assertEqual(b['evidence']['intent']['status'],'DISABLED')
    def test_independent_url_structure_toggle(self):
        cfg=copy.deepcopy(CFG);cfg['modules']['url_structure']=False
        a=self.make().analyze(TEXT+' '+MOCK_URL,'SNB');b=self.make(cfg=cfg).analyze(TEXT+' '+MOCK_URL,'SNB')
        self.assertEqual(a['evidence']['domain'],b['evidence']['domain']);self.assertEqual(a['evidence']['reputation'],b['evidence']['reputation']);self.assertEqual(b['evidence']['url_structure']['status'],'DISABLED')
    def test_shared_values_not_mutable(self):
        from processing_cache import processing_scope
        from pilot_v2 import intent_features
        with processing_scope():
            a=intent_features(TEXT);b=intent_features(TEXT);a[:]=42
            self.assertFalse((b==42).any());self.assertTrue((b==intent_features(TEXT)).all())
    def test_real_work_reuse(self):
        import sys,collections
        from pilot_v2 import normalize,_intent_values
        from pilot_v3 import norm
        from pilot_v6_arabizi import decode_arabizi
        tracked={f.__wrapped__.__code__:f.__name__ for f in (normalize,_intent_values,norm,decode_arabizi)};counts=collections.Counter()
        def trace(frame,event,arg):
            if event=='call' and frame.f_code in tracked:counts[tracked[frame.f_code]]+=1
        v=self.make(online=False)
        prev=sys.getprofile();sys.setprofile(trace)
        try:v.analyze('مرحبا كيف حالك')
        finally:sys.setprofile(prev)
        self.assertEqual(dict(counts),{'normalize':1,'_intent_values':1,'norm':1,'decode_arabizi':1})
    def test_protobuf_parser(self):

        self.assertEqual(lr.decode(b'\x12\x02\x08\x3c'),([],60))
if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    class Result(unittest.TextTestResult):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);self.passed=[]
        def addSuccess(self,test):super().addSuccess(test);self.passed.append(test._testMethodName)
    r=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
    (ROOT/'results/modular_tests.json').write_text(json.dumps({'passed':len(r.passed),'total':r.testsRun,'tests':r.passed,'failures':[(str(t),s) for t,s in r.failures+r.errors],'live_api':False,'model_sha256':hashes()},indent=2))
    raise SystemExit(not r.wasSuccessful())
