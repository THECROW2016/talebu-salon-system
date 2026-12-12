import os, base64; os.environ.update(DATABASE_URL="sqlite:////tmp/t.db", ADMIN_PASSWORD="Adm1nPassw0rd!", SECRET_KEY="s"*64+"a1B2", PEPPER="p"*32+"zZ9",
    DATA_KEYS="k1:"+base64.b64encode(bytes(range(32))).decode(), PII_INDEX_KEY=base64.b64encode(bytes(range(100,132))).decode())
import sys; sys.path.insert(0,".")
if os.path.exists('/tmp/t.db'): os.remove('/tmp/t.db')
from app.db import Base, engine; import app.models; Base.metadata.create_all(engine)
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

# ===================== quantum-safety checks =====================
import sqlite3, subprocess, sys, json as _json, bcrypt, jwt as _jwt
from app import crypto
from app.config import settings
from app.security import hash_password, verify_password, DUMMY_HASH
raw=sqlite3.connect("/tmp/t.db")
c2=ok(c.post("/api/clients",json={"full_name":"Wawira Kamau","phone":"+254 799 123 456","email":"wawira@example.com","notes":"Allergic to ammonia"},headers=H))
assert "phone_idx" not in c2 and "phone_tail" not in c2, "blind indexes must never be returned by the API"
row=raw.execute("select phone,email,notes from clients where id=?",(c2["id"],)).fetchone()
assert all(v.startswith("v1:k1:") for v in row) and not any(x in "".join(row) for x in ("799","wawira","ammonia")), row
print("PII is stored encrypted (AES-256-GCM); plaintext not present in the database")
assert ok(c.get(f"/api/clients/{c2['id']}",headers=H))["client"]["email"]=="wawira@example.com"       # ...but reads back transparently
for q,expect in [("wawira",1),("0799123456",1),("+254799123456",1),("254 799 123 456",1),("3456",2),("799123",0),("0000",0)]:
    n=len(ok(c.get("/api/clients",params={"q":q},headers=H))); assert n==expect,(q,n,expect)
print("search works by name, full number in any format, or last 4 digits")
assert c.post("/api/clients",json={"full_name":"Dup","phone":"0799123456"},headers=H).status_code==409     # same number, different format
ok(c.put(f"/api/clients/{c2['id']}",json={"full_name":"Wawira Kamau","phone":"0788000111"},headers=H))
assert not ok(c.get("/api/clients",params={"q":"0799123456"},headers=H)) and len(ok(c.get("/api/clients",params={"q":"0788000111"},headers=H)))==1
assert ok(c.get("/api/clients",params={"q":"0788000111"},headers=H))[0]["email"] is None                    # PUT replaced the profile (email omitted)
n_before=len(ok(c.get("/api/clients",headers=H))); pub2=lambda when,ph:c.post("/api/public/bookings",json={"full_name":"Walk In","phone":ph,"staff_id":st,"service_ids":[sv],"start_at":when})
assert pub2(nxt(3,9),"0788123456").status_code==201 and pub2(nxt(3,13),"+254 788 123 456").status_code==201     # same person, two number formats
assert len(ok(c.get("/api/clients",headers=H)))==n_before                                                     # ...no duplicate client created
zw=ok(c.post("/api/staff",json={"full_name":"Zawadi","phone":"0711222333","email":"zawadi@example.com"},headers=H)); assert zw["phone"]=="0711222333"
stf=raw.execute("select phone,email from staff where full_name='Zawadi'").fetchone(); assert all(v.startswith("v1:k1:") for v in stf) and "0711222333" not in stf[0], stf
print("staff phone and email encrypted; public portal reuses the encrypted client record")
# --- encryption integrity
t1,t2=crypto.encrypt("hello","a.b"),crypto.encrypt("hello","a.b"); assert t1!=t2, "nonce must be random per value"
assert crypto.decrypt(t1,"a.b")=="hello"
for bad,why in [(t1,"c.d"),(t1[:-4]+("AAAA" if not t1.endswith("AAAA") else "BBBB"),"a.b"),(t1.replace(":k1:",":k9:"),"a.b")]:
    try: crypto.decrypt(bad,why); raise SystemExit("tampering not detected: "+why)
    except crypto.DecryptionError: pass
assert crypto.norm_phone("0712345678")==crypto.norm_phone("+254712345678")==crypto.norm_phone("254 712 345 678")
print("AES-GCM detects tampering, wrong column binding and unknown keys; phone numbers normalise")
c_strict=TestClient(app,raise_server_exceptions=False)
good=raw.execute("select email from clients where id=?",(c2["id"],)).fetchone()   # (None after the PUT) -> re-add one to tamper with
ok(c.put(f"/api/clients/{c2['id']}",json={"full_name":"Wawira Kamau","phone":"0788000111","email":"w@example.com"},headers=H))
val=raw.execute("select email from clients where id=?",(c2["id"],)).fetchone()[0]
raw.execute("update clients set email=? where id=?",(val[:-3]+("AAA" if not val.endswith("AAA") else "BBB"),c2["id"])); raw.commit()
assert c_strict.get(f"/api/clients/{c2['id']}",headers=H).status_code==500, "a tampered row must fail closed"
raw.execute("update clients set email=? where id=?",(val,c2["id"])); raw.commit()
assert ok(c.get(f"/api/clients/{c2['id']}",headers=H))["client"]["email"]=="w@example.com"
print("tampered database value is rejected (fails closed), restored value reads fine")
# --- passwords
h=hash_password("correct horse battery"); assert h.startswith("$argon2id$")
assert verify_password("correct horse battery",h)[0] and not verify_password("wrong",h)[0] and not verify_password("x",DUMMY_HASH)[0]
assert hash_password("x")!=hash_password("x")                              # per-hash salt
assert not verify_password("p"*5,"$argon2id$v=19$m=19456,t=3,p=1$bad$bad")[0]  # malformed hash handled
old=bcrypt.hashpw(b"LegacyPass123",bcrypt.gensalt(4)).decode()
okk,new=verify_password("LegacyPass123",old); assert okk and new.startswith("$argon2id$")
raw.execute("insert into users(email,full_name,password_hash,role_id,is_active) values('legacy@example.com','Legacy',?,1,1)",(old,)); raw.commit()
ok(c.post("/api/auth/login",json={"email":"legacy@example.com","password":"LegacyPass123"}))
assert raw.execute("select password_hash from users where email='legacy@example.com'").fetchone()[0].startswith("$argon2id$")
assert c.post("/api/auth/login",json={"email":"legacy@example.com","password":"nope"}).status_code in (401,429)
print("passwords: Argon2id + pepper; old bcrypt accounts keep working and upgrade on next login")
# --- tokens
tok=ok(c.post("/api/auth/login",json={"email":"admin@example.com","password":"Adm1nPassw0rd!"}))["access_token"]
assert _jwt.get_unverified_header(tok)["alg"]=="HS512"
now=int(datetime.now().timestamp()); claims={"sub":"1","iss":"talehu-salon","exp":now+600}
forged=[_jwt.encode(claims,settings.SECRET_KEY,algorithm="HS256"),_jwt.encode(claims,"wrong"*20,algorithm="HS512"),
        _jwt.encode({**claims,"exp":now-10},settings.SECRET_KEY,algorithm="HS512"),_jwt.encode({**claims,"iss":"other"},settings.SECRET_KEY,algorithm="HS512"),
        base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').decode().rstrip("=")+"."+base64.urlsafe_b64encode(_json.dumps(claims).encode()).decode().rstrip("=")+"."]
for f in forged: assert c.get("/api/auth/me",headers={"Authorization":"Bearer "+f}).status_code==401, f[:30]
oldkey="o"*64; settings.SECRET_KEY_PREVIOUS=oldkey
assert c.get("/api/auth/me",headers={"Authorization":"Bearer "+_jwt.encode(claims,oldkey,algorithm="HS512")}).status_code==200   # rotation window
settings.SECRET_KEY_PREVIOUS=""
assert c.get("/api/auth/me",headers={"Authorization":"Bearer "+_jwt.encode(claims,oldkey,algorithm="HS512")}).status_code==401   # ...closed again
print("tokens: HS512 only; HS256 / alg=none / wrong key / expired / wrong issuer all rejected; key rotation works")
# --- startup refuses weak secrets
good=dict(os.environ)
for label,patch in [("short SECRET_KEY",{"SECRET_KEY":"short"}),("placeholder",{"PEPPER":"change-me-"+"x"*30}),("16-byte data key",{"DATA_KEYS":"k1:"+base64.b64encode(b"x"*16).decode()}),
                    ("not base64",{"PII_INDEX_KEY":"!!notbase64!!"}),("same secret twice",{"PEPPER":good["SECRET_KEY"]}),("missing DATA_KEYS",{"DATA_KEYS":""})]:
    r=subprocess.run([sys.executable,"-c","import app.config"],env={**good,**patch},capture_output=True,text=True,cwd=".")
    assert r.returncode!=0, f"app started with {label}"
print("the app refuses to start with weak, placeholder, duplicated or malformed secrets")
# --- headers / docs
r=c.get("/health"); hd=r.headers
assert "max-age=31536000" in hd["strict-transport-security"] and hd["x-content-type-options"]=="nosniff" and hd["x-frame-options"]=="DENY" and "default-src 'self'" in hd["content-security-policy"]
d1,d2=c.get("/docs"),c.get("/openapi.json")   # 404 on a bare API; the single-page app's index.html when the UI is built. Never swagger or the schema
assert "swagger" not in d1.text.lower() and '"openapi"' not in d2.text and '"paths"' not in d2.text, "API docs must be off by default"
assert c.get("/api/auth/me",headers=H).headers["cache-control"]=="no-store"
print("QUANTUM-SAFETY CHECKS OK")
print("ALL OK")
