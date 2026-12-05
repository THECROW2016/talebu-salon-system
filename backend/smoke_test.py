import os; os.environ.update(DATABASE_URL="sqlite:////tmp/t.db", SECRET_KEY="x"*32, ADMIN_PASSWORD="Adm1nPassw0rd!")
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
print("ALL OK")
