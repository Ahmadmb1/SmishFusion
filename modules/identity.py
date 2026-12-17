import re,unicodedata as ud
from pilot_v2 import edit_distance
from processing_cache import shared

@shared
def key(s): return ' '.join(ud.normalize('NFC',s).casefold().split())
def identify(sender,text,registry):
    sender_key=key(sender); text_key=key(text)
    prepared=[(e,[key(a) for a in e['aliases']],{key(x) for x in e.get('verified_sender_ids',[])}) for e in registry]
    matches=[(e,ids) for e,aliases,ids in prepared if sender_key and sender_key in set(aliases).union(ids)]
    mentioned=[e['id'] for e,aliases,_ in prepared if any(re.search(r'(?<!\w)'+re.escape(a)+r'(?!\w)',text_key) for a in aliases)]
    ent,ids=matches[0] if len(matches)==1 else (None,set())
    near=sorted({e['id'] for e,aliases,_ in prepared for a in aliases if min(len(a),len(sender_key))>=5 and edit_distance(a,sender_key)==1}) if sender and ent is None else []
    return {'status':'CLAIMED_ENTITY' if ent else 'UNKNOWN' if sender else 'MISSING','claimed_entity':ent['id'] if ent else None,'sender_id_documented':bool(ent and sender_key in ids),'authenticated':False,'mentioned_entities':mentioned,'possible_lookalike_entities':near}

from modules.url_intelligence import domain_check
