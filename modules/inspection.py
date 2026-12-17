"""Diagnostic-only signals; no edits to input or classifier weights."""
import re,unicodedata as ud
from pilot_v2 import intent_features
from processing_cache import shared
from pilot_v6_arabizi import decode_arabizi
BIDI={0x061c,0x200e,0x200f,*range(0x202a,0x202f),*range(0x2066,0x206a)}

CONFUSABLES=set('аесорхуіјѕАВСЕНКМОРТХΥΑΒΕΖΗΙΚΜΝΟΡΤΧο')
DIALECT=('وش','ابغى','أبغى','الحين','مو','عساك','شلون','يعطيك','تبي','تبغى','ودي','هلا')
@shared
def script(c):
    if c.isalpha():
        name=ud.name(c,'')
        for s in ('ARABIC','LATIN','CYRILLIC','GREEK'):
            if s in name: return s
    return 'OTHER'
def unicode_scan(text):
    controls=[]; mixed=[]
    for i,c in enumerate(text):
        cp=ord(c)
        if ud.category(c)=='Cf' or cp in {0x034f,0x00ad,0x200b,0xfeff} or 0xfe00<=cp<=0xfe0f:
            controls.append({'offset':i,'codepoint':f'U+{cp:04X}','kind':'bidi' if cp in BIDI else 'format_or_invisible'})
    for m in re.finditer(r'[^\W\d_]+',text):
        scripts=sorted(set(script(c) for c in m.group())-{'OTHER'})
        if len(scripts)>1:
            mixed.append({'start':m.start(),'end':m.end(),'scripts':scripts,'limited_confusable_indicator':any(c in CONFUSABLES for c in m.group())})
    return {'controls':controls,'mixed_script_tokens':mixed,'status':'INDICATORS' if controls or mixed else 'NO_INDICATORS','scope':'limited format/mixed-script and confusable indicators; not proof of fraud'}
def language(text):
    counts=dict.fromkeys(('ARABIC','LATIN','CYRILLIC','GREEK'),0)
    for c in text:
        s=script(c)
        if s in counts: counts[s]+=1
    dialect=[w for w in DIALECT if re.search(r'(?<!\w)'+re.escape(w)+r'(?!\w)',text)]
    _,hits=decode_arabizi(text)
    return {'script_counts':counts,'mixed_script':bool(counts['ARABIC'] and counts['LATIN']),'natural_code_mix_verified':False,'saudi_dialect_markers':dialect,'arabizi_recognized_tokens':hits}
def intent(text):
    flags=zip(['sensitive','action','caution','sensitive_action_no_caution','sensitive_caution','notice'],intent_features(text))
    return {'flags':{k:bool(v) for k,v in flags},'scope':'heuristics already present in trained classifier; do not double count'}
def normalization_preview(text,spans):


    def clean(s):
        s=ud.normalize('NFC',s)
        s=re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u0640]','',s)
        s=s.translate(str.maketrans('أإآٱ','اااا'))
        return ''.join(' ' if c=='\u200b' else '' if ord(c) in BIDI else c for c in s)
    out=[];end=0
    for p in spans:
        if p['start']<end: continue
        out.extend([clean(text[end:p['start']]),text[p['start']:p['end']]]);end=p['end']
    out.append(clean(text[end:]));candidate=''.join(out)
    return {'status':'EXPERIMENTAL_SHADOW','changed':candidate!=text,'candidate':candidate,'used_for_classification':False,'limitations':'No context-aware word joining; not complete E3_EXT.'}
