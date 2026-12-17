import getpass
import json
import os
import re
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError

API = 'https://safebrowsing.googleapis.com/v5/urls:search'
FEED = 'https://raw.githubusercontent.com/openphish/public_feed/refs/heads/main/feed.txt'
THREATS = {1:'MALWARE', 2:'SOCIAL_ENGINEERING', 3:'UNWANTED_SOFTWARE', 4:'POTENTIALLY_HARMFUL_APPLICATION'}
CACHE = {}

def varint(data, pos):
    value = 0
    for shift in range(0, 70, 7):
        b = data[pos]; pos += 1
        value |= (b & 127) << shift
        if b < 128:
            return value, pos
    raise ValueError('Invalid varint')

def fields(data):
    pos = 0
    while pos < len(data):
        tag, pos = varint(data, pos)
        number, wire = tag >> 3, tag & 7
        if not number: raise ValueError('Invalid field')
        if wire == 0:
            value, pos = varint(data, pos)
        elif wire in (1,2,5):
            if wire == 2: size, pos = varint(data, pos)
            else: size = 8 if wire == 1 else 4
            if pos + size > len(data): raise ValueError('Truncated response')
            value = data[pos:pos+size]; pos += size
        else: raise ValueError('Unsupported wire type')
        yield number, wire, value

def decode(raw):
    matches = []; ttl = None
    for n,w,v in fields(raw):
        if n == 1 and w == 2:
            match = {'url':'', 'threat_types':[]}
            for a,b,c in fields(v):
                if a == 1 and b == 2: match['url'] = c.decode('utf-8')
                if a == 2:
                    if b == 0: codes = [c]
                    elif b == 2:
                        p = 0; codes = []
                        while p < len(c):
                            code,p = varint(c,p); codes.append(code)
                    else: continue
                    match['threat_types'].extend(THREATS.get(x, f'UNKNOWN_{x}') for x in codes)
            if not match['url'] or not match['threat_types']: raise ValueError('Invalid threat record')
            matches.append(match)
        elif n == 2 and w == 2:
            d = {a:c for a,b,c in fields(v) if b == 0}
            ttl = d.get(1,0) + d.get(2,0)/1e9
    if ttl is None: raise ValueError('Missing cache duration')
    return matches, max(0,ttl)

def google(url, key):
    cached = CACHE.get(url)
    if cached and cached[0] > time.monotonic(): return cached[1]
    try:
        q = urlencode({'key':key,'urls':url})
        with urlopen(API+'?'+q, timeout=20) as response:
            matches, ttl = decode(response.read())
        result = {'status':'LISTED' if matches else 'NOT_LISTED','threats':matches}
        CACHE[url] = (time.monotonic()+ttl, result)
        return result
    except HTTPError as e: return {'status':'UNAVAILABLE','http_status':e.code}
    except Exception as e: return {'status':'UNAVAILABLE','error_type':type(e).__name__}

def extract(text):
    out = []
    for s in re.findall(r'https?://[^\s<>"\'\u060c\u061b\u061f]+', text, re.I):
        s = s.rstrip('.,;!?)]}')
        try:
            p = urlsplit(s)
            if p.hostname and s not in out: out.append(s)
        except ValueError: continue
    return out

def fetch_feed():
    try:
        with urlopen(Request(FEED, headers={'User-Agent':'V7-Link-Research/1.0'}),timeout=20) as r:
            urls = {line.strip() for line in r.read(8_000_000).decode('utf-8-sig').splitlines() if line.strip().startswith(('https://','http://'))}
        return urls if urls else None
    except Exception: return None

def classify(text, key, feed):
    rows = []
    for url in extract(text):
        g = google(url,key)
        op = 'UNAVAILABLE' if feed is None else 'LISTED' if url in feed else 'NOT_LISTED'
        verdict = 'MALICIOUS' if 'LISTED' in (g['status'],op) else 'INCOMPLETE_CHECK' if 'UNAVAILABLE' in (g['status'],op) else 'NOT_LISTED'
        rows.append({'url':url,'google':g,'openphish':op,'classification':verdict})
    states = {r['classification'] for r in rows}
    verdict = 'MALICIOUS' if 'MALICIOUS' in states else 'INCOMPLETE_CHECK' if 'INCOMPLETE_CHECK' in states else 'NOT_LISTED' if rows else 'NO_URL'
    return {'classification':verdict,'decision_basis':'URL_REPUTATION_ONLY','flagged':verdict=='MALICIOUS','links_checked':len(rows),'links':rows}


