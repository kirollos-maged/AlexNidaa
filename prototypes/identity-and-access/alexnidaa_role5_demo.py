"""Local, synthetic control prototype; no cloud, real identities or external targets.
Python 3.10+, standard library only. Time is advanced deterministically.
"""
import hashlib, hmac, secrets, struct, json
from dataclasses import dataclass
from datetime import datetime, timezone

ROOM='MR-2026-ALEX-09'; INCIDENT='INC-8841'
@dataclass(frozen=True)
class User:
    role: str
    agency: str
    incident: str=INCIDENT
    active: bool=True

class Demo:
    def __init__(self):
        self.now=1796868000
        self.users={'doctor':User('doctor','hospital'), 'medic':User('paramedic','ems'),
            'officer':User('duty','command'), 'commander':User('commander','command'),
            'volunteer':User('volunteer','ngo'), 'dormant':User('volunteer','ngo',active=False),
            'outsider':User('doctor','other'), 'other_incident':User('doctor','hospital','INC-OTHER')}
        self.seeds={u:secrets.token_bytes(20) for u in self.users}
        self.otp_key=secrets.token_bytes(32); self.sms={}; self.used_totp=set()
        self.fail={}; self.lock={}; self.sessions={}; self.requests={}; self.rooms=set(); self.audit=[]
        self.authz_ok=True; self.kms_ok=True; self.audit_ok=True
        self.objects={'F-0001':(ROOM,INCIDENT,'medical','Restricted',{'hospital','ems'}),
                      'F-0002':('MR-OTHER','INC-OTHER','medical','Restricted',{'hospital'})}
    def log(self,event,actor,result,**kw):
        if not self.audit_ok:return False
        self.audit.append(dict(seq=len(self.audit)+1,timestamp=datetime.fromtimestamp(self.now,timezone.utc).isoformat(),event=event,actor_token=actor,result=result,**kw)); return True
    def tick(self,seconds):self.now+=seconds
    def totp(self,u):
        d=hmac.new(self.seeds[u],struct.pack('>Q',self.now//30),hashlib.sha1).digest(); off=d[-1]&15
        return f'{(int.from_bytes(d[off:off+4],"big")&0x7fffffff)%1000000:06d}'
    def mac(self,u,code):return hmac.new(self.otp_key,(u+':'+code).encode(),hashlib.sha256).digest()
    def issue_sms(self,u):
        if not self.users[u].active:return None
        code=f'{secrets.randbelow(1000000):06d}'; self.sms[u]=(self.mac(u,code),self.now+120); return code
    def login(self,u,primary_ok,code):
        # primary_ok represents verified upstream IdP assertion, not a password check.
        user=self.users[u]
        if not user.active or self.now<self.lock.get(u,0):
            self.log('auth_failure',u,'denied'); return None
        if not self.kms_ok or not self.audit_ok:return None
        if user.role=='volunteer':
            s=self.sms.get(u); valid=bool(s and self.now<s[1] and hmac.compare_digest(s[0],self.mac(u,code)))
        else:
            step=(u,self.now//30); valid=hmac.compare_digest(self.totp(u),code) and step not in self.used_totp
        if not (primary_ok and valid):
            self.fail[u]=self.fail.get(u,0)+1; self.log('auth_failure',u,'denied')
            if self.fail[u]>=5:
                self.lock[u]=self.now+900; self.fail[u]=0; self.log('account_locked',u,'denied',lock_seconds=900,admin_alert=True)
            return None
        if user.role=='volunteer':self.sms.pop(u,None)
        else:self.used_totp.add(step)
        self.fail[u]=0; token=secrets.token_urlsafe(32)
        self.sessions[self.digest(token)]=(u,self.now,self.now); self.log('auth_success',u,'success'); return token
    @staticmethod
    def digest(t):return hashlib.sha256(t.encode()).hexdigest()
    def session(self,t,touch=True):
        if not t:return None
        k=self.digest(t); s=self.sessions.get(k)
        if not s:return None
        u,last,issued=s
        if self.now-last>=900:
            self.sessions.pop(k); self.log('session_expired',u,'denied'); return None
        if touch:self.sessions[k]=(u,self.now,issued)
        return u
    def request(self,t):
        u=self.session(t)
        if not u or self.users[u].role!='duty' or not self.authz_ok or not self.audit_ok:return None
        rid=secrets.token_hex(8); self.requests[rid]=(u,self.now); self.log('room_requested',u,'success',room_id=ROOM); return rid
    def approve(self,t,rid,stepup):
        u=self.session(t); req=self.requests.get(rid)
        if not u or not req or not self.authz_ok or not self.kms_ok or not self.audit_ok:return False
        step=(u,self.now//30)
        if self.users[u].role!='commander' or req[0]==u or self.now-req[1]>300 or not hmac.compare_digest(self.totp(u),stepup) or step in self.used_totp:return False
        self.used_totp.add(step); self.requests.pop(rid); self.rooms.add(ROOM)
        self.log('room_approved',u,'success',room_id=ROOM); self.log('room_created',u,'success',room_id=ROOM); return True
    def access(self,t,object_id,action):
        # Generic error response for dependency failures; never return internal exceptions.
        if not self.authz_ok or not self.kms_ok:return (503,{'error':'Service unavailable'})
        u=self.session(t); obj=self.objects.get(object_id)
        if not u:return (401,{'error':'Authentication required'})
        if not obj:return (403,{'error':'Access denied'})
        user=self.users[u]; room,incident,folder,label,agencies=obj
        allowed=(user.active and room in self.rooms and user.incident==incident and user.agency in agencies and folder=='medical' and label=='Restricted' and ((user.role=='doctor' and action in ('read','upload')) or (user.role=='paramedic' and action=='upload')))
        if not allowed:return (403,{'error':'Access denied'})
        if not self.log('restricted_download' if action=='read' else 'file_uploaded',u,'success',room_id=room,object_id=object_id):return (503,{'error':'Service unavailable'})
        return (200,{'result':'authorized synthetic operation'})

results=[]
def check(id,description,expected,observed):
    ok=expected==observed; results.append((id,description,expected,observed,ok)); print(f'{id} | {description} | expected={expected} | observed={observed} | {"PASS" if ok else "FAIL"}')

def run():
    d=Demo(); login=lambda u:d.login(u,True,d.totp(u));
    check('E01-01','Official primary factor alone rejected',True,d.login('doctor',True,'bad') is None)
    check('E01-02','TOTP without primary factor rejected',True,d.login('doctor',False,d.totp('doctor')) is None)
    doc=login('doctor'); check('E01-03','Both staff factors accepted',True,bool(doc))
    check('E01-04','Same TOTP step replay rejected',True,login('doctor') is None)
    code=d.issue_sms('volunteer'); v=d.login('volunteer',True,code); check('E01-05','Activated volunteer SMS OTP accepted',True,bool(v))
    check('E01-06','SMS replay denied',True,d.login('volunteer',True,code) is None)
    check('E01-07','Dormant volunteer cannot obtain OTP or login',True,d.issue_sms('dormant') is None and d.login('dormant',True,'000000') is None)
    code=d.issue_sms('volunteer'); d.tick(120); check('E01-08','Expired SMS OTP denied',True,d.login('volunteer',True,code) is None)
    officer=login('officer'); commander=login('commander'); rid=d.request(officer)
    check('E02-01','Room remains absent after request',False,ROOM in d.rooms)
    d.tick(30); check('E02-02','Requester cannot self-approve',False,d.approve(officer,rid,d.totp('officer')))
    check('E02-03','Commander without fresh MFA denied',False,d.approve(commander,rid,'bad'))
    d.tick(270); consumed=rid; check('E02-04','Distinct commander plus fresh TOTP at 300 s creates room',True,d.approve(commander,rid,d.totp('commander')))
    rid=d.request(officer); d.tick(301); check('E02-05','Approval at 301 s rejected',False,d.approve(commander,rid,d.totp('commander')))
    check('E02-06','Consumed approval cannot be reused',False,d.approve(commander,consumed,d.totp('commander')))
    # Use a fresh account with no prior failures for the lockout sequence.
    for i in range(1,6):
        check(f'E03-0{i}','Failed login '+str(i)+'; locked status',(True,i==5),(d.login('medic',False,'bad') is None,d.now<d.lock.get('medic',0)))
    check('E03-06','Correct factors during lockout denied',True,login('medic') is None)
    check('E03-07','Admin alert recorded',True,any(e['event']=='account_locked' and e.get('admin_alert') for e in d.audit))
    d.tick(899); check('E03-08','Still locked at 899 s',True,login('medic') is None)
    d.tick(1); med=login('medic'); check('E03-09','Can authenticate at 900 s',True,bool(med))
    d.rooms.add('MR-OTHER')  # other active room: deny on attributes, not missing room
    doc=login('doctor'); out=login('outsider'); other=login('other_incident'); v=d.login('volunteer',True,d.issue_sms('volunteer'))
    for ident,desc,token,obj,act,expected in [
        ('01','Assigned treating doctor',doc,'F-0001','read',200),('02','Paramedic upload',med,'F-0001','upload',200),('03','Paramedic read',med,'F-0001','read',403),('04','Volunteer raw medical read',v,'F-0001','read',403),('05','Wrong agency',out,'F-0001','read',403),('06','Wrong active incident',other,'F-0001','read',403),('07','IDOR: change object ID',doc,'F-0002','read',403),('08','Unknown object ID',doc,'F-NONE','read',403)]:
        check('E04-'+ident,desc,expected,d.access(token,obj,act)[0])
    d.tick(899); check('E05-01','Session valid at 899 s inactivity',True,d.session(doc,touch=False) is not None)
    d.tick(1); check('E05-02','Session invalid at 900 s inactivity',401,d.access(doc,'F-0001','read')[0]); check('E05-03','Expired token removed',True,d.digest(doc) not in d.sessions)
    doc=login('doctor'); d.tick(800); check('E05-04','Activity refreshes idle timer',200,d.access(doc,'F-0001','read')[0]); d.tick(800); check('E05-05','Still valid 800 s after activity',200,d.access(doc,'F-0001','read')[0])
    for dep in ('authz_ok','kms_ok','audit_ok'):
        setattr(d,dep,False); status,body=d.access(doc,'F-0001','read'); check('E19-'+dep,dep+' outage yields generic denial',(503,{'error':'Service unavailable'}),(status,body)); setattr(d,dep,True)
    check('E19-04','Healthy dependencies restore authorized access',200,d.access(doc,'F-0001','read')[0])
    with open('audit_events.json','w',encoding='utf-8') as f:json.dump(d.audit,f,indent=2)
    print(f'\nRESULT: {sum(r[-1] for r in results)}/{len(results)} checks passed.')
    return all(r[-1] for r in results)
if __name__=='__main__':raise SystemExit(0 if run() else 1)
