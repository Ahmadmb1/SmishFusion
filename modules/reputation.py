import time
import link_reputation as lr
class Reputation:
    def __init__(self,key='',online=False,google_fn=None,feed_fn=None):
        self.key=key;self.online=online;self.google_fn=google_fn or lr.google;self.feed_fn=feed_fn or lr.fetch_feed;self.feed=None;self.refreshed=None
    def check(self,url):
        if not self.online: return {'status':'OFFLINE','google':{'status':'NOT_CHECKED'},'openphish':'NOT_CHECKED'}
        if self.refreshed is None or time.monotonic()-self.refreshed> (43200 if self.feed is not None else 60):
            self.feed=self.feed_fn();self.refreshed=time.monotonic()
        g=self.google_fn(url,self.key) if self.key else {'status':'UNAVAILABLE','reason':'NO_KEY'}
        op='UNAVAILABLE' if self.feed is None else 'LISTED' if url in self.feed else 'NOT_LISTED'
        status='MALICIOUS' if 'LISTED' in (g['status'],op) else 'INCOMPLETE_CHECK' if 'UNAVAILABLE' in (g['status'],op) else 'NOT_LISTED'
        return {'status':status,'google':g,'openphish':op}
