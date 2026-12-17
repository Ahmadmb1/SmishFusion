"""Inference-only compatibility helpers for the frozen IntentSVM pipeline."""
import re
import numpy as np
from pilot_v3 import score
from processing_cache import shared

ARABIZI_WORDS = {
    'عربي': ('3arabi','3araby','3arbi'),
    'حبيبي': ('7abibi','7abeby','7abibi'),
    'مرحبا': ('mar7aba','mar7ba','mar7abah'),
    'على': ('3ala','3la','3alaa'), 'عن': ('3an','3n'),
    'مع': ('ma3','m3','ma3a'), 'عبر': ('3abr','3aber'),
    'خلال': ('5ilal','5elal','5lal'), 'غير': ('ghair',),
    'ساعة': ('sa3a','sa3ah','sa3at'), 'عادي': ('3adi','3ady'),
    'عند': ('3ind','3nd','3end'), 'بعد': ('ba3d','b3d','ba3ad'),
    'قبل': ('8abl','8bel','8bl'), 'فقط': ('fa8at','fa8a6','f8t'),
    'خدمة': ('5idma','5edma','5adma'), 'تطبيق': ('ta6bee8','ta6bi8','t6bi8'),
    'عرض': ('3ard','3ar6'), 'خصم': ('5asm','5a9m','5sm'),
    'صالح': ('9ale7','9ali7'), 'صالحة': ('9al7a','9al7ah'),
    'صباح': ('9aba7','9ba7'), 'مساء': ('masa2','masa2a'),
    'شكرا': ('shokran','shukran','shokra'), 'طريق': ('6aree8','6ari8'),
    'حساب': ('7isab','7sab','7esab'), 'حسابك': ('7isabak','7sabk','7esabk'),
    'تحديث': ('ta7deeth','ta7dith','t7dith','ta7deet'),
    'تحقق': ('ta7a88u8','ta7a9o9','t7a88o8'),
    'رقم': ('ra8m','r8m','ra8am'), 'خاص': ('5a9','5as'),
    'الخاص': ('al5a9','el5as'), 'العميل': ('al3ameel','al3amil'),
    'عزيزي': ('3azizi','3azeezi'), 'معلومات': ('ma3lumat','ma3loomat','m3lomat'),
    'حماية': ('7imaya','7emaya'), 'دفع': ('daf3','df3'),
    'صح': ('9a7','9a77'), 'حجز': ('7ajz','7gz'), 'موعد': ('maw3id','mow3ed','mo3ed'),
    'الاشتراك': ('alishtirak','alashtrak'), 'الآن': ('al2an','al2aan'),
    'خارج': ('5arij','5arej'), 'داخل': ('da5il','da5el'),
}

LEXICON = {}

for arabic, forms in ARABIZI_WORDS.items():
    for word in forms:
        if any(c.isdigit() for c in word):
            if word in LEXICON and LEXICON[word] != arabic:
                raise ValueError('Ambiguous dictionary entry')
            LEXICON[word] = arabic

PROTECTED = re.compile(r'https?://[^\s<>]+|www\.[^\s<>]+|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|(?:[\w-]+\.)+[a-zA-Z]{2,}(?:/[^\s<>]*)?|[@#][\w]+|[A-Za-z0-9]+(?:[-_/][A-Za-z0-9]+)+', re.I)

TOKEN = re.compile(r'(?<![\w])(?=[a-z0-9]*[2356789])(?=[a-z0-9]*[a-z])[a-z0-9]{3,}(?![\w])')

@shared
def decode_arabizi(text):
    text = str(text)
    chunks=[]; start=0; hits=0
    def decode(part):
        nonlocal hits
        def replace(m):
            nonlocal hits
            word=m.group()
            if word in LEXICON:
                hits+=1
                return LEXICON[word]
            return word
        return TOKEN.sub(replace,part)
    for m in PROTECTED.finditer(text):
        chunks.extend([decode(text[start:m.start()]),m.group()]); start=m.end()
    chunks.append(decode(text[start:]))
    return ''.join(chunks), hits

def arabizi_scores(model, texts):
    originals=list(map(str,texts)); converted=[decode_arabizi(x) for x in originals]
    base=score(model,originals); fused=base.copy(); indices=[i for i,(_,h) in enumerate(converted) if h]
    if indices:
        translated=score(model,[converted[i][0] for i in indices])
        fused[indices]=(base[indices]+translated)/2.0
    return base, fused, np.array([h for _,h in converted])
