"""Read-only extraction. Offsets refer to original text. No network."""
import re
from urllib.parse import urlsplit
URL_RE = re.compile(r'(?i)(?:https?://|www\.)[^\s<>"\'،؛؟]+')
MAIL_RE = re.compile(r'(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b')
NUMBER_RE = re.compile(r'\d+(?:[.,٫]\d+)*')
PHONE_RE = re.compile(r'(?<!\w)(?:\+966\s?|00966\s?|0)5\d{8}(?!\w)')
IBAN_RE = re.compile(r'(?i)(?<!\w)SA\d{2}(?:[ ]?\d){20}(?!\w)')
OTP_RE = re.compile(r'(?i)(?:\botp\b|verification code|رمز التحقق|رمز الدخول)\s*[:：-]?\s*(\d{4,8})(?!\d)')
AMOUNT_RE = re.compile(r'(?i)\d+(?:[.,٫]\d+)*\s*(?:SAR\b|ريال)')

def extract(text,sender=''):
    if not isinstance(text,str) or not text.strip() or len(text)>10000: raise ValueError('Input must contain 1–10000 characters')
    if not isinstance(sender,str) or len(sender)>200: raise ValueError('Invalid sender')
    urls=[]; spans=[]; invalid=[]
    for m in URL_RE.finditer(text):
        raw=m.group().rstrip('.,;!?)]}')
        span={'start':m.start(),'end':m.start()+len(raw),'kind':'url'};spans.append(span)
        effective=raw if not raw.lower().startswith('www.') else 'https://'+raw
        try:
            p=urlsplit(effective); host=p.hostname or ''; p.port
            if not host or any(ord(c)<33 for c in effective) or '\\' in effective: raise ValueError('invalid host or URL')
            ascii_host=host.rstrip('.').encode('idna').decode('ascii').lower()
            if not ascii_host: raise ValueError('empty host')
            urls.append(dict(raw=raw,lookup_url=effective,host=host,ascii_host=ascii_host,scheme=p.scheme,explicit_scheme=not raw.lower().startswith('www.'),userinfo=p.username is not None,span=span))
        except (ValueError,UnicodeError): invalid.append(span)
    numbers=[]
    for kind,rx in [('email',MAIL_RE),('iban_candidate',IBAN_RE),('phone_candidate',PHONE_RE),('amount_candidate',AMOUNT_RE),('otp_context_candidate',OTP_RE),('number',NUMBER_RE)]:
        for m in rx.finditer(text):
            start,end=m.span(1) if kind=='otp_context_candidate' else m.span()
            if any(start<s['end'] and end>s['start'] for s in spans): continue
            s={'start':start,'end':end,'kind':kind};spans.append(s);numbers.append(s)
    return {'text':text,'sender':sender,'urls':urls,'invalid_url_spans':invalid,'protected_spans':sorted(spans,key=lambda s:s['start']),'structured_fields':numbers}
