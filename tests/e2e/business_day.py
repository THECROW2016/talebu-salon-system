import re, traceback, datetime as dt
from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:8000"; SH="./shots/"; R=[]
def ok(c,m): R.append(("PASS " if c else "FAIL ")+m); print(R[-1])
def sect(name,fn,*a):
    try: fn(*a)
    except Exception as e: ok(False,f"{name} stopped: {str(e).splitlines()[0][:230]}"); a[0].screenshot(path=SH+f"stop_{name}.png")
EAT=dt.timezone(dt.timedelta(hours=3)); tomorrow=(dt.datetime.now(EAT)+dt.timedelta(days=1)).date().isoformat()
PW_ESTHER="Receptionist#2026"; PW_NEW="Brand-new pass 77"
def nav(pg,name): pg.get_by_role("link",name=name,exact=True).first.click(); pg.wait_for_timeout(500)
def login(pg,email,pw):
    pg.goto(BASE+"/login"); pg.get_by_label("Email").fill(email); pg.get_by_label("Password").fill(pw); pg.get_by_role("button",name="Sign in").click()
def logout(pg): pg.get_by_role("button",name=re.compile("Sign out")).click(); pg.wait_for_url(re.compile("/login"))
def row(pg,text): return pg.get_by_role("row",name=re.compile(text)).first
def add(pg): pg.get_by_role("button",name="Add",exact=True).click()

def catalog(pg):
    nav(pg,"Services"); pg.get_by_label("Name").fill("Gel nails"); pg.get_by_label("Price (KES)").fill("2500"); pg.get_by_label("Duration (min)").fill("75"); add(pg)
    pg.wait_for_selector("text=Saved"); ok(row(pg,"Gel nails").is_visible() and "75" in row(pg,"Gel nails").inner_text(),"services: new service appears in the list")
    nav(pg,"Suppliers"); pg.get_by_label("Name").fill("Beauty Hub"); pg.get_by_label("Phone").fill("0711000111"); add(pg); pg.wait_for_selector("text=Saved"); ok(row(pg,"Beauty Hub").is_visible(),"suppliers: supplier added")
    nav(pg,"Inventory"); pg.wait_for_selector("[role=alert]"); ok("Relaxer" in pg.get_by_role("alert").inner_text(),"inventory: low-stock banner names Relaxer (3 left, alert at 5)")
    pg.get_by_label("Name").fill("Shampoo 1L"); pg.get_by_label("SKU").fill("SHP-1"); pg.get_by_label("Price (KES)").fill("950"); pg.get_by_label("Cost (KES)").fill("600"); pg.get_by_label("Low-stock alert level").fill("5"); add(pg); pg.wait_for_selector("text=Saved")
    row(pg,"Shampoo 1L").get_by_role("button",name="Record purchase").click(); pg.wait_for_selector("text=Stock updated"); pg.wait_for_timeout(500)
    ok(re.search(r"\b20\b",row(pg,"Shampoo 1L").inner_text()) is not None,"inventory: purchase of 20 units recorded -> stock 20")
    row(pg,"Shampoo 1L").get_by_role("button",name="Adjust").click(); pg.wait_for_timeout(900)
    ok(re.search(r"\b18\b",row(pg,"Shampoo 1L").inner_text()) is not None,"inventory: adjustment of -2 (damaged) -> stock 18")
    mv=pg.locator("text=Stock movements").locator("xpath=ancestor::div[contains(@class,'rounded-xl')][1]").inner_text(); ok("purchase" in mv and "adjustment" in mv,"inventory: movement history shows purchase and adjustment")

def clients_wallet(pg):
    nav(pg,"Clients"); pg.get_by_label("Full name").fill("Test Client"); pg.get_by_label("Phone (e.g. 0712345678)").fill("0755 123 456"); pg.get_by_label("Email").fill("test@example.com"); pg.get_by_label("Notes").fill("Prefers Brian"); add(pg); pg.wait_for_selector("text=Saved")
    pg.get_by_label("Search").fill("3456"); pg.wait_for_timeout(700); ok(pg.get_by_role("link",name="Test Client").is_visible(),"clients: registered with a spaced number (stored tidy); found by its last digits")
    pg.get_by_label("Search").fill("0000"); pg.wait_for_timeout(600); ok(pg.get_by_role("link",name="Test Client").count()==0,"clients: search with non-matching digits finds nothing"); pg.get_by_label("Search").fill("")
    pg.get_by_label("Phone (e.g. 0712345678)").fill("0755 123 456"); pg.get_by_label("Full name").fill("Duplicate"); add(pg); pg.wait_for_selector("text=already registered"); ok(True,"clients: the same number typed again is refused as a duplicate")
    pg.get_by_label("Search").fill("Test Client"); pg.wait_for_timeout(600); pg.get_by_role("link",name="Test Client").click(); pg.wait_for_selector("text=Wallet balance")
    def wallet(kind,amt): pg.get_by_label("Action").select_option(kind); pg.get_by_label("Amount (KES)").fill(str(amt)); pg.get_by_role("button",name="Post").click(); pg.wait_for_selector("text=Wallet updated"); pg.wait_for_timeout(600)
    wallet("deposit",5000); wallet("deduct",500); wallet("refund",200)
    ok("4,700" in pg.locator("text=Wallet balance").locator("xpath=..").inner_text(),"wallet: deposit 5,000, deduct 500, refund 200 -> balance KES 4,700")
    body=pg.locator("text=Wallet ledger").locator("xpath=ancestor::div[contains(@class,'rounded-xl')][1]").inner_text(); ok(all(w in body for w in ("deposit","deduct","refund")) and "4,700" in body,"wallet: ledger lists every transaction with the running balance")
    pg.get_by_label("Action").select_option("deduct"); pg.get_by_label("Amount (KES)").fill("999999"); pg.get_by_role("button",name="Post").click(); pg.wait_for_selector("text=Insufficient"); ok(True,"wallet: overdraw refused with a clear message")

def pos(pg):
    nav(pg,"Point of sale"); pg.get_by_label("Find client").fill("Test"); pg.wait_for_timeout(700); pg.get_by_label("Client",exact=True).select_option(label="Test Client"); pg.wait_for_selector("text=Wallet balance"); ok("4,700" in pg.get_by_text("Wallet balance").inner_text(),"pos: client's wallet balance shown")
    pg.get_by_role("button",name=re.compile(r"^Silk press")).click(); pg.get_by_role("button",name=re.compile(r"^Shampoo 1L")).click(); pg.get_by_label("Stylist").select_option(label="Brian"); pg.get_by_label("Discount (KES)").fill("100")
    ok("4,350" in pg.locator("p:has-text('Total')").first.inner_text(),"pos: total = 3,500 + 950 - 100 discount = KES 4,350")
    pg.get_by_role("button",name=re.compile(r"^Charge")).click(force=True) if False else None
    ok(pg.get_by_role("button",name=re.compile(r"^Charge")).is_disabled(),"pos: Charge stays disabled until payments match the total")
    pg.get_by_label("Wallet",exact=True).fill("1000"); pg.get_by_label("M-Pesa",exact=True).fill("1000"); pg.get_by_label("M-Pesa code").fill("QWE123ABC")
    pg.get_by_role("button",name=re.compile(r"^Put KES .* on cash")).click(); pg.wait_for_selector("text=Payments match")
    pg.get_by_role("button",name=re.compile(r"^Charge KES 4,350")).click(); pg.wait_for_selector("text=Thank you!")
    rc=pg.locator("text=Thank you!").locator("xpath=ancestor::div[contains(@class,'rounded-xl')][1]").inner_text()
    parts={"number":re.search(r"RC\d{6}-[0-9A-F]{6}",rc),"silk press":"Silk press" in rc,"shampoo":"Shampoo" in rc,"discount":"-KES 100" in rc,"total":"KES 4,350" in rc,"mpesa line":"mpesa (QWE123ABC)" in rc,"wallet line":"wallet" in rc,"cash line":"cash" in rc}
    bad=[k for k,v in parts.items() if not v]; ok(not bad,"pos: receipt shows number, items, discount, total and the three payment lines"+(f" -- MISSING {bad}; text was: {rc!r}" if bad else ""))
    pg.screenshot(path=SH+"b_receipt.png"); pg.get_by_role("button",name="New sale").click(); pg.wait_for_selector("text=Today's transactions"); ok(pg.get_by_text("Receipt",exact=True).count()>=1,"pos: sale listed in today's transactions with a receipt link")
    nav(pg,"Inventory"); pg.wait_for_timeout(700); ok(re.search(r"\b17\b",row(pg,"Shampoo 1L").inner_text()) is not None,"stock: the sale reduced Shampoo 1L from 18 to 17")
    nav(pg,"Clients"); pg.get_by_label("Search").fill("Test Client"); pg.wait_for_timeout(600); pg.get_by_role("link",name="Test Client").click(); pg.wait_for_selector("text=Wallet balance"); pg.wait_for_timeout(500)
    ok("3,700" in pg.locator("text=Wallet balance").locator("xpath=..").inner_text(),"wallet: balance fell by the 1,000 paid in the sale -> KES 3,700"); ok(pg.get_by_text("RC").count()>=1,"client profile: purchase history lists the receipt")

def money(pg):
    nav(pg,"Reports"); pg.wait_for_selector(".recharts-surface"); pg.wait_for_timeout(500)
    rev=pg.locator("div:has(> div:text-is('Revenue'))").first.inner_text(); ok("14,750" in rev,"reports: revenue = seeded 10,400 + this sale 4,350 = KES 14,750 ("+rev.replace("\n"," ")+")")
    ok("KES 560" in row(pg,"Brian").inner_text(),"commission: Brian earned 8% of 3,500 twice = KES 560 (on the price before discount)")
    nav(pg,"Dashboard"); pg.wait_for_timeout(900); ok("14,750" in pg.locator("div:has(> div:text-is('Revenue today'))").first.inner_text(),"dashboard: today's revenue matches")

def users_permissions(pg):
    nav(pg,"Users"); pg.get_by_label("Full name").fill("Esther Receptionist"); pg.get_by_label("Email (new users)").fill("esther@example.com"); pg.get_by_label("Password (min 10 chars)").fill(PW_ESTHER); pg.get_by_label("Role").select_option(label="Receptionist"); add(pg); pg.wait_for_selector("text=Saved"); ok(row(pg,"esther@example.com").is_visible(),"users: receptionist account created")
    logout(pg); login(pg,"esther@example.com",PW_ESTHER); pg.wait_for_selector("nav")
    links=[a.inner_text().strip() for a in pg.locator("nav a").all()]
    ok(all(x in links for x in ("Clients","Appointments","Point of sale","My account")) and not any(x in links for x in ("Reports","Expenses","Users","Roles","Audit logs","Settings")),"receptionist menu: can sell and book, cannot see finance or admin screens: "+", ".join(links))
    nav(pg,"Point of sale"); ok(pg.get_by_label("Discount (KES)").count()==0,"receptionist: no discount box in the till (needs permission)")
    pg.goto(BASE+"/reports"); pg.wait_for_timeout(1200); ok("/reports" not in pg.url,"receptionist typing /reports is sent back to an allowed page")
    nav(pg,"My account"); pg.get_by_label("Current password").fill(PW_ESTHER); pg.get_by_label("New password",exact=True).fill("short"); pg.get_by_label("Repeat new password").fill("short"); pg.get_by_role("button",name="Change password").click(); ok(pg.get_by_text("at least 10 characters").count()>0,"account: short password refused")
    pg.get_by_label("Current password").fill("wrong-current-pw"); pg.get_by_label("New password",exact=True).fill(PW_NEW); pg.get_by_label("Repeat new password").fill(PW_NEW); pg.get_by_role("button",name="Change password").click(); pg.wait_for_selector("text=incorrect"); ok(True,"account: wrong current password refused")
    pg.get_by_label("Current password").fill(PW_ESTHER); pg.get_by_label("New password",exact=True).fill(PW_NEW); pg.get_by_label("Repeat new password").fill(PW_NEW); pg.get_by_role("button",name="Change password").click(); pg.wait_for_selector("text=Password changed"); ok(True,"account: password changed")
    logout(pg); login(pg,"esther@example.com",PW_ESTHER); pg.wait_for_selector("text=Invalid credentials"); ok(True,"old password no longer works")
    login(pg,"esther@example.com",PW_NEW); pg.wait_for_selector("nav"); ok(True,"new password works")
    logout(pg); login(pg,"admin@example.com","Adm1nPassw0rd!"); pg.wait_for_selector("nav")
    nav(pg,"Roles"); card=pg.locator("h2:text-is('Receptionist')").locator("xpath=ancestor::div[contains(@class,'rounded-xl')][1]"); card.get_by_label("reports.read").check(); card.get_by_role("button",name="Save").click(); pg.wait_for_selector("text=Receptionist saved"); ok(True,"roles: reports.read granted to Receptionist")
    logout(pg); login(pg,"esther@example.com",PW_NEW); pg.wait_for_selector("nav"); ok(pg.locator("nav a",has_text="Reports").count()==1,"roles: receptionist now sees Reports after the change")
    logout(pg); login(pg,"admin@example.com","Adm1nPassw0rd!"); pg.wait_for_selector("nav")

def admin_misc(pg):
    nav(pg,"Audit logs"); pg.wait_for_timeout(800); t=pg.locator("table").first.inner_text()
    ok(all(w in t for w in ("sale","password_changed","login","create","update")),"audit log: sign-ins, the sale, the user creation, the password change and the role edit are all recorded")
    nav(pg,"Settings"); pg.get_by_label("Salon name").fill("Talehu Beauty Parlour"); pg.get_by_label("Phone").fill("0700123456"); pg.get_by_label("Receipt footer").fill("Thank you, come again!"); pg.get_by_role("button",name="Save settings").click(); pg.wait_for_selector("text=Saved")
    pg.reload(); pg.wait_for_selector("text=Salon settings"); pg.wait_for_timeout(600); ok(pg.get_by_label("Salon name").input_value()=="Talehu Beauty Parlour" and pg.get_by_label("Receipt footer").input_value()=="Thank you, come again!","settings: saved and still there after a reload")

def public_booking(b):
    ctx=b.new_context(viewport={"width":390,"height":844},is_mobile=True); pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto(BASE+"/book"); pg.wait_for_selector("button[aria-pressed]"); pg.screenshot(path=SH+"b_public.png",full_page=True)
    pg.locator("button[aria-pressed]",has_text="Silk press").click()   # Brian offers Silk press (90 min)
    pg.get_by_label("2. Stylist").select_option(label="Brian"); pg.get_by_label("3. Date").fill(tomorrow)
    pg.locator("option[value='09:00']").wait_for(state="attached",timeout=8000)
    vals=[o for o in pg.get_by_label("4. Start time (EAT)").locator("option").evaluate_all("els=>els.map(e=>e.value)") if o]
    ok(vals and vals[0]=="09:00" and vals[-1]=="15:30" and all("09:00"<=v<="15:30" for v in vals),f"public page: offers only Brian's real times for a 90-minute service ({vals[0]}..{vals[-1]}, {len(vals)} slots), not 08:30 or late afternoon")
    pg.get_by_label("Your name").fill("Online Customer"); pg.get_by_label("Phone number").fill("0766 111 222"); pg.get_by_role("button",name="Confirm appointment").click()
    pg.wait_for_selector("text=on our calendar",timeout=8000); ok(True,"public page: an anonymous visitor on a phone can book; confirmation shown"); pg.screenshot(path=SH+"b_public_done.png")
    ok(not errs,"public page: no browser errors"); ctx.close()
    adm=b.new_context(viewport={"width":1366,"height":900}); ap=adm.new_page(); login(ap,"admin@example.com","Adm1nPassw0rd!"); ap.wait_for_selector("nav"); nav(ap,"Appointments")
    ap.locator("input[aria-label='Day']").fill(tomorrow); ap.wait_for_timeout(1000); ok("Online Customer" in ap.locator("main").inner_text(),"the online booking appears in the salon's planner for tomorrow"); adm.close()

with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":1366,"height":900}); pg=ctx.new_page(); errs=[]
    pg.on("pageerror",lambda e:errs.append("pageerror: "+str(e))); pg.on("console",lambda m:errs.append("console: "+m.text) if m.type=="error" and not re.search(r"status of 4\d\d",m.text) else None)
    def on_dialog(d):
        m=d.message
        if "Units received" in m: d.accept("20")
        elif "Unit cost" in m: d.accept("600")
        elif "Supplier ID" in m: d.accept("")
        elif "Stock change" in m: d.accept("-2")
        elif "Reason" in m: d.accept("Damaged")
        else: d.dismiss()
    pg.on("dialog",on_dialog)
    login(pg,"admin@example.com","Adm1nPassw0rd!"); pg.wait_for_selector("nav")
    for name,fn in (("catalog",catalog),("clients_wallet",clients_wallet),("pos",pos),("money",money),("users",users_permissions),("admin",admin_misc)): sect(name,fn,pg)
    sect("public",public_booking,b)
    ok(not errs,"no browser errors during the whole day: "+" | ".join(errs)[:300]); b.close()
print(f"\n{sum(r.startswith('PASS') for r in R)} passed, {sum(r.startswith('FAIL') for r in R)} failed")
