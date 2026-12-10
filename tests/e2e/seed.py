import httpx, datetime as dt
B="http://127.0.0.1:8000/api"; EAT=dt.timezone(dt.timedelta(hours=3))
c=httpx.Client(base_url=B,timeout=30)
t=c.post("/auth/login",json={"email":"admin@example.com","password":"Adm1nPassw0rd!"}).json()["access_token"]; c.headers["Authorization"]="Bearer "+t
def ok(r): assert r.status_code in (200,201),(r.request.url,r.status_code,r.text); return r.json()
today=dt.datetime.now(EAT).date()
sv={n:ok(c.post("/services",json={"name":n,"price":p,"duration_min":d}))["id"] for n,p,d in [("Braids",4500,180),("Silk press",3500,90),("Wash and set",1500,60),("Manicure",1200,45)]}
pr=ok(c.post("/products",json={"name":"Hair gel","price":600,"cost":350,"low_stock_threshold":5}))["id"]
pr2=ok(c.post("/products",json={"name":"Relaxer","price":1800,"cost":1100,"low_stock_threshold":5}))["id"]
ok(c.post("/inventory/purchase",json={"product_id":pr,"qty":12,"unit_cost":350})); ok(c.post("/inventory/purchase",json={"product_id":pr2,"qty":3,"unit_cost":1100}))
allw=[0,1,2,3,4,5,6]
st={n:ok(c.post("/staff",json={"full_name":n,"title":ti,"commission_rate":r,"work_days":allw,"shift_start":a,"shift_end":b2,"skills":sk}))["id"] for n,ti,r,a,b2,sk in
    [("Faith","Senior stylist",10,"08:00","18:00",[]),("Brian","Stylist",8,"09:00","17:00",[sv["Silk press"],sv["Wash and set"]]),("Njeri","Nail technician",12,"10:00","19:00",[sv["Manicure"]])]}
cl={n:ok(c.post("/clients",json={"full_name":n,"phone":p}))["id"] for n,p in [("Amina Wanjiru","0712345678"),("Grace Otieno","0722111222"),("Lucy Mwangi","0733987654"),("Mercy Achieng","0701555010")]}
ok(c.post(f"/clients/{cl['Amina Wanjiru']}/wallet",json={"kind":"deposit","amount":5000}))
def at(h,m=0): return dt.datetime(today.year,today.month,today.day,h,m,tzinfo=EAT).isoformat()
for who,stf,svcs,h,m in [("Amina Wanjiru","Faith",["Braids"],9,0),("Grace Otieno","Brian",["Silk press"],11,30),("Lucy Mwangi","Njeri",["Manicure"],14,0),("Mercy Achieng","Faith",["Wash and set"],16,30)]:
    ok(c.post("/appointments",json={"client_id":cl[who],"staff_id":st[stf],"service_ids":[sv[s] for s in svcs],"start_at":at(h,m)}))
ok(c.post(f"/appointments/1/status/completed"))
for items,pays in [([{"service_id":sv["Braids"],"staff_id":st["Faith"]},{"product_id":pr,"qty":2}],[{"method":"mpesa","amount":5700,"reference":"QWE123"}]),
                   ([{"service_id":sv["Silk press"],"staff_id":st["Brian"]}],[{"method":"cash","amount":3500}]),
                   ([{"service_id":sv["Manicure"],"staff_id":st["Njeri"]}],[{"method":"wallet","amount":1200}])]:
    ok(c.post("/pos/sales",json={"client_id":cl["Amina Wanjiru"],"items":items,"payments":pays}))
for k,(cat,amt,desc,meth,ago) in enumerate([("Rent",40000,"Shop rent","Bank",min(4,today.day-1)),("Utilities",3200,"Electricity tokens","M-Pesa",0),("Transport",1200,"Delivery","Cash",0),("Marketing",3500,"Instagram ads","Card",min(2,today.day-1))]):
    when=(dt.datetime.now(EAT)-dt.timedelta(days=ago,minutes=2)).isoformat()
    ok(c.post("/expenses",json={"category":cat,"amount":amt,"description":desc,"method":meth,"incurred_on":when}))
print("seeded", len(st),"staff,",len(cl),"clients, today",today)
