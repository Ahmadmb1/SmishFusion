"""URL intelligence: local domain checks, structural evidence, external routing.
Each sub-check has its original independent configuration switch.
No network policy or decision thresholds are changed.
"""
from modules.reputation import Reputation

def domain_check(urls,identity,registry):
    ent=next((e for e in registry if e['id']==identity['claimed_entity']),None)
    rows=[]
    for u in urls:
        host=u['ascii_host']; kind='UNKNOWN_SENDER' if ent is None else 'OFFICIAL_HOST_MATCH' if host in ent['official_hosts'] else 'AUTHORIZED_EXTERNAL_MATCH' if host in ent.get('authorized_external_hosts',[]) else 'NO_KNOWN_MATCH'
        if u['userinfo'] or u['scheme']!='https' or not u['explicit_scheme'] or any(ord(c)>127 for c in u['host']):
            kind='REVIEW_REQUIRED'
        rows.append({'host':host,'status':kind,'entity':identity['claimed_entity'],'proves_safety':False})
    return rows


def inspect_structure(urls, enabled):
    if not enabled: return {'status':'DISABLED'}
    return [{'host':u['ascii_host'],'userinfo':u['userinfo'],'idn':u['ascii_host'].startswith('xn--') or '.xn--' in u['ascii_host'],'non_https':u['scheme']!='https','explicit_scheme':u['explicit_scheme']} for u in urls]

def route_reputation(urls, evidence, cfg, provider):
    m=cfg['modules']; rows=[]
    if not urls: return rows
    flags=evidence['intent'].get('flags',{})
    unicode=evidence['unicode']
    suspect=flags.get('sensitive_action_no_caution',False) or (m['unicode'] and bool(unicode['text']['controls'] or unicode['sender']['controls'] or unicode['sender']['mixed_script_tokens'] or unicode['text']['mixed_script_tokens']))
    for u,d in zip(urls,evidence['domain']):
        known=d['status'] in ('OFFICIAL_HOST_MATCH','AUTHORIZED_EXTERNAL_MATCH')
        route='ALL_URLS_POLICY' if cfg['reputation_policy']=='all' else 'LOCAL_MATCH' if known and not suspect else 'ESCALATED'
        r={'status':'DISABLED'} if not m['url_reputation'] else {'status':'SKIPPED_LOCAL_MATCH'} if route=='LOCAL_MATCH' else {'status':'WITHHELD_CREDENTIALS'} if u['userinfo'] else provider.check(u['lookup_url'])
        rows.append({'host':u['ascii_host'],'route':route,**r})
    return rows
