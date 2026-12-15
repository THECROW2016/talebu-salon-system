import os, base64; os.environ.update(PUBLIC_BOOKINGS_PER_HOUR="1000", DATABASE_URL=os.environ.get("SMOKE_DATABASE_URL","sqlite:////tmp/t.db"), ADMIN_PASSWORD="Adm1nPassw0rd!", SECRET_KEY="s"*64+"a1B2")
import sys; sys.path.insert(0,".")
if os.path.exists('/tmp/t.db'): os.remove('/tmp/t.db')
from app.db import Base, engine; import app.models
if engine.dialect.name!='sqlite': Base.metadata.drop_all(engine)   # SMOKE_DATABASE_URL=postgresql://... runs this suite on PostgreSQL
Base.metadata.create_all(engine)
exec(open('seed.py').read())
from fastapi.testclient import TestClient; from app.main import app
c=TestClient(app); H={}
def ok(r,code=(200,201)):
    assert r.status_code in code,(r.request.url,r.status_code,r.text); return r.json()
t=ok(c.post("/api/auth/login",json={"email":"admin@example.com","password":"Adm1nPassw0rd!"}))["access_token"]; H={"Authorization":"Bearer "+t}
cl=ok(c.post("/api/clients",json={"full_name":"Amina Wanjiru","phone":"0712345678"},headers=H))["id"]
ok(c.post(f"/api/clients/{cl}/wallet",json={"kind":"deposit","amount":"5000"},headers=H))
assert c.post(f"/api/clients/{cl}/wallet",json={"kind":"deduct","amount":"9000"},headers=H).status_code==400
st=ok(c.post("/api/staff",json={"full_name":"Faith","commission_rate":"10"},headers=H))["id"]
sv=ok(c.post("/api/services",json={"name":"Braids","price":"4500","duration_min":180},headers=H))["id"]
pr=ok(c.post("/api/products",json={"name":"Gel","price":"600","cost":"350"},headers=H))["id"]
ok(c.post("/api/inventory/purchase",json={"product_id":pr,"qty":10,"unit_cost":"350"},headers=H))
ok(c.post("/api/staff/%d/clock-in"%st,headers=H)); ok(c.post("/api/staff/%d/clock-out"%st,headers=H))
a={"client_id":cl,"staff_id":st,"service_ids":[sv],"start_at":"2026-12-05T09:00:00+03:00"}
ok(c.post("/api/appointments",json=a,headers=H)); assert c.post("/api/appointments",json=a,headers=H).status_code==409
sale=ok(c.post("/api/pos/sales",json={"client_id":cl,"discount":"100","items":[{"service_id":sv,"staff_id":st},{"product_id":pr,"qty":2}],
  "payments":[{"method":"wallet","amount":"2000"},{"method":"mpesa","amount":"3600","reference":"QWE123"}]},headers=H)); print(sale["total"])
ok(c.post("/api/expenses",json={"category":"Rent","amount":"1000"},headers=H))
print(ok(c.get("/api/reports/summary?period=monthly",headers=H)))
print(ok(c.get("/api/staff/reports/commissions",headers=H)), ok(c.get("/api/staff/reports/performance",headers=H)))
print(ok(c.get("/api/reports/dashboard",headers=H))["low_stock_items"], len(ok(c.get("/api/audit-logs",headers=H))))
print(ok(c.put("/api/settings",json={"salon_name":"Talehu Beauty Parlour"},headers=H)))
print(ok(c.get(f"/api/clients/{cl}/wallet",headers=H))["balance"])
ap=ok(c.get("/api/appointments?day=2026-12-05T00:00:00%2B03:00",headers=H)); print(ap[0]["client_name"], ap[0]["services"])
print(ok(c.get("/api/reports/product-sales?period=monthly",headers=H)), len(ok(c.get("/api/reports/trend",headers=H))), len(ok(c.get("/api/sales",headers=H))))
print(ok(c.get(f"/api/pos/sales/{sale and 1}/receipt",headers=H))["receipt_no"][:2])
r=ok(c.post("/api/roles",json={"name":"Trainee","permissions":["clients.read"]},headers=H)); 
ok(c.post("/api/users",json={"email":"t@example.com","full_name":"Tess","password":"LongPassword12","role_id":r["id"]},headers=H))
tt=ok(c.post("/api/auth/login",json={"email":"t@example.com","password":"LongPassword12"}))["access_token"]
assert c.get("/api/expenses",headers={"Authorization":"Bearer "+tt}).status_code==403
assert c.post("/api/pos/sales",json={},headers={"Authorization":"Bearer "+tt}).status_code in (403,422)
codes=[c.post("/api/auth/login",json={"email":"x@example.com","password":"bad"}).status_code for _ in range(7)]; print(codes)
assert codes[-1]==429
print(c.get("/clients/1").headers["content-type"][:9], c.get("/api/nope").status_code, c.get("/assets/x.js").status_code)

# ---- schedule / availability rules, expenses CRUD, new report endpoints
from datetime import datetime, timedelta, timezone
EAT=timezone(timedelta(hours=3)); today=datetime.now(EAT).replace(hour=0,minute=0,second=0,microsecond=0)
def nxt(wd,hh=10): # next date (>= 2 days ahead) falling on weekday wd (Mon=0..Sun=6)
    d=today+timedelta(days=2)
    while d.weekday()!=wd: d+=timedelta(days=1)
    return d.replace(hour=hh).isoformat()
sv2=ok(c.post("/api/services",json={"name":"Manicure","price":"1200","duration_min":45},headers=H))["id"]
bad=c.post("/api/staff",json={"full_name":"Bad Shift","shift_start":"18:00","shift_end":"09:00"},headers=H); assert bad.status_code==422,bad.text
assert c.post("/api/staff",json={"full_name":"faith"},headers=H).status_code==409   # duplicate (case-insensitive)
nj=ok(c.post("/api/staff",json={"full_name":"Njeri","title":"Nail technician","work_days":[2,3,4,5,6],"shift_start":"10:00","shift_end":"19:00","skills":[sv2],"commission_rate":"12","email":"njeri@example.com"},headers=H))
assert nj["title"]=="Nail technician" and nj["work_days"]==[2,3,4,5,6] and nj["skills"]==[sv2]
book=lambda stf,svc,when:c.post("/api/appointments",json={"client_id":cl,"staff_id":stf,"service_ids":svc,"start_at":when},headers=H)
r=book(nj["id"],[sv2],nxt(0)); assert r.status_code==400 and "does not work on Mondays" in r.text,r.text     # Monday is a day off
r=book(nj["id"],[sv2],nxt(2,9)); assert r.status_code==400 and "works 10:00 - 19:00" in r.text,r.text        # before shift start
r=book(nj["id"],[sv2],nxt(2,19)); assert r.status_code==400,r.text                                           # runs past close
r=book(nj["id"],[sv],nxt(2,11)); assert r.status_code==400 and "does not offer Braids" in r.text,r.text     # skill missing
r=book(st,[sv],nxt(2,21)); assert r.status_code==400 and "opening hours" in r.text,r.text                   # outside opening hours
good=ok(book(nj["id"],[sv2],nxt(2,11))); print("rules ok; booked",good["id"])
# reschedule is checked too
assert c.post(f"/api/appointments/{good['id']}/reschedule",json={"start_at":nxt(0,11)},headers=H).status_code==400
# public booking uses the same rules
pub=lambda when:c.post("/api/public/bookings",json={"full_name":"Walk In","phone":"0788123456","staff_id":nj["id"],"service_ids":[sv2],"start_at":when})
assert pub(nxt(0,11)).status_code==400 and pub(nxt(3,11)).status_code==201
# cannot deactivate with upcoming bookings; can after cancelling
body={"full_name":"Njeri","commission_rate":"12","is_active":False,"work_days":[2,3,4,5,6],"shift_start":"10:00","shift_end":"19:00","skills":[sv2]}
r=c.put(f"/api/staff/{nj['id']}",json=body,headers=H); assert r.status_code==409 and "upcoming" in r.text,r.text
for a in ok(c.get("/api/appointments",headers=H)):
    if a["staff_id"]==nj["id"] and a["status"]=="booked" and a["start_at"]>datetime.now(timezone.utc).isoformat(): c.post(f"/api/appointments/{a['id']}/status/cancelled",headers=H)
ok(c.put(f"/api/staff/{nj['id']}",json=body,headers=H)); assert c.post(f"/api/staff/{nj['id']}/clock-in",headers=H).status_code==400
# expenses
meta=ok(c.get("/api/expenses/meta",headers=H)); assert "Rent" in meta["categories"] and meta["budgets"]["Rent"]==40000
assert c.post("/api/expenses",json={"category":"Stock","amount":"100"},headers=H).status_code==422                 # not a category
assert c.post("/api/expenses",json={"category":"Rent","amount":"100","incurred_on":(datetime.now(EAT)+timedelta(days=3)).isoformat()},headers=H).status_code==422
ex=ok(c.post("/api/expenses",json={"category":"Marketing","amount":"9500","description":"Billboard","method":"M-Pesa"},headers=H))
assert ex["method"]=="M-Pesa"
e2=ok(c.put(f"/api/expenses/{ex['id']}",json={"category":"Marketing","amount":"4000","description":"Billboard","method":"Card"},headers=H)); assert e2["amount"]==4000 and e2["method"]=="Card"
lst=ok(c.get("/api/expenses?period=monthly",headers=H)); assert any(x["id"]==ex["id"] for x in lst)
assert ok(c.put("/api/expenses/budgets",json={"Marketing":15000},headers=H))["Marketing"]==15000 and ok(c.get("/api/expenses/meta",headers=H))["budgets"]["Marketing"]==15000
assert c.put("/api/expenses/budgets",json={"Nope":1},headers=H).status_code==400
ok(c.delete(f"/api/expenses/{ex['id']}",headers=H)); assert c.delete(f"/api/expenses/{ex['id']}",headers=H).status_code==404
# reports
sm=ok(c.get("/api/reports/summary?period=monthly",headers=H)); assert sm["sales_count"]>=1
ser=ok(c.get(f"/api/reports/series?start={today.date()-timedelta(days=6)}&end={today.date()}",headers=H)); assert len(ser)==7 and sum(x["revenue"] for x in ser)>0
assert c.get("/api/reports/series?start=2026-01-01&end=2026-12-31",headers=H).status_code==400
sv_r=ok(c.get("/api/reports/services?period=monthly",headers=H)); assert sv_r and sv_r[0]["name"]=="Braids" and sv_r[0]["count"]>=1
at=ok(c.get("/api/staff/reports/attendance-today",headers=H)); assert any(x["staff_id"]==st for x in at)
naive=ok(c.post("/api/expenses",json={"category":"Other","amount":"50","incurred_on":(datetime.now(EAT)-timedelta(hours=1)).replace(tzinfo=None).isoformat()},headers=H)); c.delete(f"/api/expenses/{naive['id']}",headers=H)  # naive timestamp accepted as Nairobi time
done_=ok(book(st,[sv],nxt(4,13))); c.post(f"/api/appointments/{done_['id']}/status/completed",headers=H)
assert book(st,[sv],nxt(4,14)).status_code==409          # a completed appointment still occupies its slot
print("NEW BACKEND CHECKS OK")

from app.config import settings
import re
from sqlalchemy import text
from app.db import engine as _engine
class _Raw:   # direct database access that works on SQLite and PostgreSQL
    def __init__(self): self.cn=_engine.connect()
    def execute(self,sql,params=()):
        k=iter(range(1,99)); self.res=self.cn.execute(text(re.sub(r"\?",lambda m:f":p{next(k)}",sql)),{f"p{i+1}":v for i,v in enumerate(params)}); return self
    def fetchone(self): r=self.res.fetchone(); return tuple(r) if r else None
    def commit(self): self.cn.commit()
raw=_Raw()

# ===================== everyday behaviour that must not regress =====================
cw=ok(c.post("/api/clients",json={"full_name":"Wawira Kamau","phone":"+254 799 123-456","email":"wawira@example.com","notes":"Allergic to ammonia"},headers=H))
assert cw["phone"]=="+254799123456" and cw["email"]=="wawira@example.com", cw       # spaces and dashes accepted, stored tidy
assert c.post("/api/clients",json={"full_name":"Dup","phone":"254799123456"},headers=H).status_code in (201,409)
assert c.post("/api/clients",json={"full_name":"Dup 2","phone":"+254799123456"},headers=H).status_code==409   # exact duplicate refused with a message, not a crash
assert len(ok(c.get("/api/clients",params={"q":"wawira"},headers=H)))==1 and len(ok(c.get("/api/clients",params={"q":"799123"},headers=H)))>=1   # name and partial-number search
print("EVERYDAY CHECKS OK")
# ===================== launch-readiness checks =====================
r=c.get("/health/ready"); assert r.status_code==200 and r.json()["status"]=="ready"
# change own password
ok(c.post("/api/users",json={"email":"cashier@example.com","full_name":"Cashier","password":"FirstPassword1","role_id":ok(c.get("/api/roles",headers=H))["roles"][2]["id"]},headers=H))
ct=ok(c.post("/api/auth/login",json={"email":"cashier@example.com","password":"FirstPassword1"}))["access_token"]; CH={"Authorization":"Bearer "+ct}
assert c.post("/api/auth/change-password",json={"current_password":"wrong-password","new_password":"SecondPassword2"},headers=CH).status_code==400
assert c.post("/api/auth/change-password",json={"current_password":"FirstPassword1","new_password":"short"},headers=CH).status_code==422
assert c.post("/api/auth/change-password",json={"current_password":"FirstPassword1","new_password":"FirstPassword1"},headers=CH).status_code==400
ok(c.post("/api/auth/change-password",json={"current_password":"FirstPassword1","new_password":"SecondPassword2"},headers=CH))
assert c.post("/api/auth/login",json={"email":"cashier@example.com","password":"FirstPassword1"}).status_code==401
ok(c.post("/api/auth/login",json={"email":"cashier@example.com","password":"SecondPassword2"}))
for i in range(5): c.post("/api/auth/change-password",json={"current_password":"bad%d"%i,"new_password":"ThirdPassword3"},headers=CH)
assert c.post("/api/auth/change-password",json={"current_password":"SecondPassword2","new_password":"ThirdPassword3"},headers=CH).status_code==429   # guessing is locked out
assert any(a["action"]=="password_changed" for a in ok(c.get("/api/audit-logs",headers=H)))
# public booking limit
from app.routers import public as _pub
settings.PUBLIC_BOOKINGS_PER_HOUR=3; _pub._HITS.clear()
codes=[c.post("/api/public/bookings",json={"full_name":"Spam Bot","phone":f"07220000{i:02d}","staff_id":st,"service_ids":[sv],"start_at":nxt(i,10)}).status_code for i in range(5)]
assert codes[:3]==[201,201,201] and codes[3:]==[429,429], codes
settings.PUBLIC_BOOKINGS_PER_HOUR=1000; _pub._HITS.clear()

# ---- public page only offers bookable times
dayx=nxt(2,0)[:10]
sl=lambda staff,svc,d=dayx: c.get("/api/public/slots",params={"staff_id":staff,"date":d,"service_ids":",".join(map(str,svc))}).json()["slots"]
fs=sl(nj["id"] if False else st,[sv]); assert fs and fs[0]>="08:00" and fs[-1]<="15:00", fs                      # Faith: 08-18 shift, 3h service -> last start 15:00
br=ok(c.post("/api/staff",json={"full_name":"Short Shift","work_days":[1,2,3,4,5,6,0],"shift_start":"09:00","shift_end":"13:00","skills":[sv2]},headers=H))
bs=sl(br["id"],[sv2]); assert bs[0]=="09:00" and bs[-1]=="12:00" and "08:30" not in bs and "12:30" not in bs, bs         # 45-min service in a 09-13 shift
assert sl(br["id"],[sv])==[]                                                                                         # does not offer Braids
assert sl(br["id"],[sv2],"2020-01-01")==[] and sl(999999,[sv2])==[]
ok(c.post("/api/appointments",json={"client_id":cl,"staff_id":br["id"],"service_ids":[sv2],"start_at":dayx+"T10:00:00+03:00"},headers=H))
after=sl(br["id"],[sv2]); assert after==["09:00","11:00","11:30","12:00"], after   # a 10:00-10:45 booking removes 09:30, 10:00 and 10:30 starts
print("PUBLIC SLOTS OK")
print("LAUNCH-READINESS CHECKS OK")
print("ALL OK")
