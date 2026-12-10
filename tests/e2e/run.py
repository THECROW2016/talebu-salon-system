import re, traceback, datetime as dt
from playwright.sync_api import sync_playwright, expect
BASE="http://127.0.0.1:8000"; SH="./shots/"; R=[]
def ok(c,m): R.append(("PASS " if c else "FAIL ")+m); print(R[-1])
def sect(name,fn,pg):
    try: fn(pg)
    except Exception as e: ok(False,f"{name} crashed: {str(e)[:300]}"); pg.screenshot(path=SH+f"crash_{name}.png")
EAT=dt.timezone(dt.timedelta(hours=3)); tomorrow=(dt.datetime.now(EAT)+dt.timedelta(days=1)).date().isoformat()
def nav(pg,name): pg.get_by_role("link",name=name,exact=True).first.click()
def kpi(pg,label): return pg.locator(f"div:has(> div:text-is('{label}'))").first.inner_text()

def login(pg,email="admin@example.com",pw="Adm1nPassw0rd!"):
    pg.goto(BASE+"/login"); pg.get_by_label("Email").fill(email); pg.get_by_label("Password").fill(pw); pg.get_by_role("button",name="Sign in").click()

def appts(pg):
    nav(pg,"Appointments"); pg.wait_for_selector("[data-appt]")
    ok(pg.locator("[data-col]").count()==3 and pg.locator("[data-appt]").count()==4,"planner: 3 stylist columns, 4 appointments")
    ok("4" in kpi(pg,"Appointments") and "KES" in kpi(pg,"Expected revenue"),"planner summary cards: "+kpi(pg,"Expected revenue").replace("\n"," "))
    pg.screenshot(path=SH+"appointments.png")
    pg.locator("[data-appt='3']").click(); ok(pg.get_by_text("Lucy Mwangi").count()>0 and pg.get_by_role("button",name="Complete",exact=True).is_visible(),"details panel opens with actions")
    pg.get_by_role("button",name="Complete",exact=True).click(); pg.wait_for_selector("text=Status: Completed")
    ok(pg.get_by_text("Status:").first.inner_text().endswith("Completed"),"Complete works")
    pg.get_by_role("button",name="Completed",exact=True).click(); ok(pg.locator("[data-appt]").count()==2,"status filter 'Completed' shows 2")
    pg.get_by_role("button",name="All",exact=True).click()
    pg.get_by_role("button",name="+ New appointment").click(); dlg=pg.get_by_role("dialog")
    dlg.locator("select").first.select_option(label="Grace Otieno · 0722111222"); dlg.get_by_label("Stylist").select_option(label="Njeri")
    dlg.get_by_label("Start time").fill("15:00"); dlg.get_by_label("Braids (180m)").check(); dlg.get_by_role("button",name="Book appointment").click()
    dlg.get_by_text("does not offer Braids").wait_for(); ok(True,"booking blocked: stylist does not offer service")
    dlg.get_by_label("Braids (180m)").uncheck(); dlg.get_by_label("Manicure (45m)").check(); dlg.get_by_label("Start time").fill("08:00"); dlg.get_by_role("button",name="Book appointment").click()
    dlg.get_by_text("works 10:00 - 19:00").wait_for(); ok(True,"booking blocked: outside the stylist's shift")
    dlg.get_by_label("Stylist").select_option(label="Faith"); dlg.get_by_label("Manicure (45m)").uncheck(); dlg.get_by_label("Braids (180m)").check(); dlg.get_by_label("Start time").fill("09:30"); dlg.get_by_role("button",name="Book appointment").click()
    dlg.get_by_text("already booked",exact=False).wait_for(); ok(True,"booking blocked: double-booking")
    dlg.get_by_label("Stylist").select_option(label="Njeri"); dlg.get_by_label("Braids (180m)").uncheck(); dlg.get_by_label("Manicure (45m)").check(); dlg.get_by_label("Date").fill(tomorrow); dlg.get_by_label("Start time").fill("15:00"); dlg.get_by_role("button",name="Book appointment").click()
    pg.wait_for_selector("text=Appointment booked"); ok(pg.locator("[data-appt]").count()==1 and tomorrow in pg.locator("input[aria-label='Day']").input_value(),"valid booking saved; planner jumps to that day")
    pg.screenshot(path=SH+"appointments_tomorrow.png")
    pg.get_by_role("button",name="Today").click(); pg.wait_for_selector("[data-appt]")
    pg.locator("[data-appt='4']").click(); pg.get_by_role("button",name="Cancel",exact=True).first.click(); pg.wait_for_selector("text=Updated"); ok("line-through" in (pg.locator("[data-appt='4']").get_attribute("class") or ""),"cancel works: block shows as cancelled")
    # clicking an empty slot opens the dialog pre-filled
    box=pg.locator("[data-col='Brian']").bounding_box(); pg.mouse.click(box["x"]+60,box["y"]+(15-8)*56+5)
    ok(pg.get_by_role("dialog").is_visible() and pg.get_by_role("dialog").get_by_label("Stylist").input_value()!="","empty slot opens the booking dialog"); pg.keyboard.press("Escape"); ok(pg.get_by_role("dialog").count()==0,"Escape closes the dialog")

def staff(pg):
    nav(pg,"Staff"); pg.wait_for_selector("[data-staff]"); ok(pg.locator("[data-staff]").count()==3,"staff: 3 cards"); ok("3" in kpi(pg,"Active staff"),"summary cards shown")
    pg.locator("[data-staff='Faith']").click(); ok(pg.get_by_label("Full name").input_value()=="Faith" and pg.get_by_label("Commission %").input_value()=="10","profile form prefilled")
    pg.get_by_label("Commission %").fill("15"); pg.get_by_label("Job title").fill("Lead stylist"); pg.get_by_role("button",name="Save changes").click(); pg.wait_for_selector("text=Saved")
    ok("Commission 15%" in pg.locator("div.cursor-pointer",has=pg.locator("[data-staff='Faith']")).inner_text() or pg.get_by_text("Commission 15%").count()>0,"edit saved and card updated")
    pg.get_by_role("button",name="Clock in").first.click(); pg.wait_for_selector("text=/^In \\d\\d:\\d\\d$/"); ok("1" in kpi(pg,"Clocked in now"),"clock in: status pill + 'Clocked in now' = 1")
    pg.get_by_role("button",name="Clock out").first.click(); pg.wait_for_selector("text=Off"); ok(pg.get_by_text("Still in").count()==0,"clock out works, attendance recorded")
    pg.get_by_role("button",name="+ Add staff").click(); pg.get_by_label("Full name").fill("Faith"); pg.get_by_role("button",name="Add staff member").click(); pg.wait_for_selector("text=already exists"); ok(True,"duplicate name rejected by the server")
    pg.get_by_label("Full name").fill("Wanjiru Test"); pg.get_by_label("Job title").fill("Barber"); pg.get_by_label("Shift ends").fill("12:00"); pg.get_by_role("button",name="Add staff member").click(); pg.wait_for_selector("[data-staff='Wanjiru Test']")
    ok(pg.locator("[data-staff]").count()==4,"new staff member added")
    pg.locator("[data-staff='Njeri']").click(); pg.get_by_label("Active").uncheck(); pg.get_by_role("button",name="Save changes").click(); pg.wait_for_selector("text=upcoming booking")
    ok(pg.get_by_text("upcoming booking").count()>0,"cannot deactivate staff with upcoming bookings")
    pg.screenshot(path=SH+"staff.png",full_page=True)

def reports(pg):
    nav(pg,"Reports"); pg.wait_for_selector(".recharts-surface"); pg.wait_for_timeout(500)
    rev=kpi(pg,"Revenue"); ok("10,400" in rev,"monthly revenue = KES 10,400 (sum of 3 sales): "+rev.replace("\n"," | "))
    ok("47,900" in kpi(pg,"Expenses"),"expenses = KES 47,900: "+kpi(pg,"Expenses").replace("\n"," | "))
    net=kpi(pg,"Net profit"); ok("39,074" in net and "-" in net,"net profit = -KES 39,074 (revenue - COGS 700 - commission 874 - expenses): "+net.replace("\n"," | "))
    ok(pg.get_by_text("M-Pesa").count()>0 and pg.get_by_text("Wallet").count()>0 and pg.get_by_text("Cash").count()>0,"payment method breakdown")
    ok(pg.get_by_text("Braids").count()>0 and pg.get_by_text("Hair gel").count()>0,"top services and product sales")
    ok(pg.get_by_role("cell",name="Faith").count()>0,"staff performance lists staff")
    for lab in ("Weekly","Daily"):
        pg.get_by_role("button",name=lab,exact=True).click(); pg.wait_for_timeout(600); ok("10,400" in kpi(pg,"Revenue"),f"{lab.lower()} view shows today's revenue")
    pg.get_by_role("button",name="Monthly").click(); pg.wait_for_timeout(400)
    pg.get_by_role("button",name="Previous period").click(); pg.wait_for_timeout(600); ok("KES 0" in kpi(pg,"Revenue"),"previous month: no sales"); pg.get_by_role("button",name="Next period").click(); pg.wait_for_timeout(500)
    ok(pg.get_by_role("button",name="Next period").is_disabled(),"cannot navigate into the future")
    with pg.expect_download() as d: pg.get_by_role("button",name="Export CSV").click()
    path=d.value.path(); txt=open(path).read(); ok(d.value.suggested_filename.endswith(".csv") and "Net profit" in txt,"CSV downloads: "+d.value.suggested_filename)
    pg.screenshot(path=SH+"reports.png",full_page=True)

def expenses(pg):
    nav(pg,"Expenses"); pg.wait_for_selector("text=Shop rent"); ok("47,900" in kpi(pg,"Total this month") and "4" in kpi(pg,"Entries"),"expenses: total KES 47,900, 4 entries")
    pg.get_by_role("button",name="+ Add expense").click(); dlg=pg.get_by_role("dialog"); dlg.get_by_label("Category").select_option("Marketing"); dlg.get_by_label("Amount (KES)").fill("9500"); dlg.get_by_label("Description").fill("Billboard"); dlg.get_by_label("Paid by").select_option("M-Pesa")
    dlg.get_by_role("button",name="Save expense").click(); pg.wait_for_selector("text=Billboard"); ok("57,400" in kpi(pg,"Total this month"),"expense added: total 57,400")
    ok(pg.get_by_text("over").count()>0,"Marketing budget flagged as over (13,000 / 10,000)")
    pg.get_by_role("row",name=re.compile("Billboard")).get_by_role("button",name="Edit").click(); dlg=pg.get_by_role("dialog"); ok(dlg.get_by_label("Amount (KES)").input_value() in ("9500","9500.0"),"edit dialog prefilled"); dlg.get_by_label("Amount (KES)").fill("4000"); dlg.get_by_role("button",name="Save expense").click(); pg.wait_for_selector("text=Expense saved")
    pg.wait_for_timeout(500); ok("51,900" in kpi(pg,"Total this month"),"edit updates total to 51,900")
    pg.get_by_label("Search expenses").fill("billboard"); pg.wait_for_timeout(300); ok(pg.locator("tbody tr").count()==1,"search finds the entry"); pg.get_by_label("Search expenses").fill("")
    pg.get_by_label("Filter by category").select_option("Utilities"); pg.wait_for_timeout(300); ok(pg.locator("tbody tr").count()==1 and "Electricity" in pg.locator("tbody").inner_text(),"category filter"); pg.get_by_label("Filter by category").select_option("")
    row=pg.get_by_role("row",name=re.compile("Billboard")); row.get_by_role("button",name="Delete").click(); ok(row.get_by_role("button",name="Confirm delete").is_visible(),"delete asks for confirmation"); row.get_by_role("button",name="Confirm delete").click(); pg.wait_for_selector("text=Expense deleted")
    pg.wait_for_timeout(500); ok("47,900" in kpi(pg,"Total this month") and pg.get_by_text("Billboard").count()==0,"deleted: total back to 47,900")
    pg.get_by_role("button",name="Edit budgets").click(); dlg=pg.get_by_role("dialog"); dlg.get_by_label("Marketing").fill("20000"); dlg.get_by_role("button",name="Save budgets").click(); pg.wait_for_selector("text=/20,000/"); ok(True,"budget edit saved")
    pg.get_by_role("button",name="Previous month").click(); pg.wait_for_timeout(600); ok(pg.get_by_text("Nothing here yet").count()>0 or pg.locator("tbody tr").count()==0,"previous month empty"); pg.get_by_role("button",name="Next month").click()
    with pg.expect_download() as d: pg.get_by_role("button",name="Export CSV").click()
    ok("Shop rent" in open(d.value.path()).read(),"expenses CSV downloads")
    pg.screenshot(path=SH+"expenses.png",full_page=True)

with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":1366,"height":900},accept_downloads=True); pg=ctx.new_page(); errs=[]
    pg.on("pageerror",lambda e:errs.append("pageerror: "+str(e))); pg.on("console",lambda m:errs.append("console: "+m.text) if m.type=="error" and not re.search(r"status of 4\d\d",m.text) else None)
    pg.goto(BASE+"/login"); pg.wait_for_timeout(800); pg.screenshot(path=SH+"login.png")
    login(pg); pg.wait_for_selector("nav"); ok(pg.get_by_role("link",name="Reports",exact=True).is_visible(),"admin signs in; sidebar visible")
    for name,fn in (("appts",appts),("staff",staff),("reports",reports),("expenses",expenses)): sect(name,fn,pg)
    # phone
    m=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2); mp=m.new_page(); mp.on("pageerror",lambda e:errs.append("m-pageerror: "+str(e)))
    mp.goto(BASE+"/login"); mp.wait_for_timeout(500); ok(mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1"),"phone: login fits the screen"); mp.screenshot(path=SH+"m_login.png")
    login(mp); mp.get_by_role("button",name="Open menu").wait_for(); ok(mp.locator("nav").bounding_box()["x"]<0,"phone: menu starts closed (off-screen)")
    mp.get_by_role("button",name="Open menu").click(); mp.wait_for_timeout(350); ok(mp.locator("nav").bounding_box()["x"]>=0,"phone: menu opens"); mp.screenshot(path=SH+"m_menu.png")
    mp.get_by_role("link",name="Appointments",exact=True).click(); mp.wait_for_selector("[data-appt]"); mp.wait_for_timeout(400); ok(mp.locator("nav").bounding_box()["x"]<0 and mp.get_by_role("button",name="Open menu").get_attribute("aria-expanded")=="false","phone: menu closes after choosing a screen (aria-expanded="+str(mp.get_by_role("button",name="Open menu").get_attribute("aria-expanded"))+")")
    for name in ("Appointments","Staff","Reports","Expenses","Clients","Point of sale"):
        mp.get_by_role("button",name="Open menu").click(); mp.wait_for_timeout(300); mp.get_by_role("link",name=name,exact=True).click(); mp.wait_for_timeout(900)
        ok(mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1"),f"phone: {name} has no sideways page scroll");ok(mp.evaluate("[...document.querySelectorAll('main .recharts-wrapper, main > div > div')].every(e=>e.getBoundingClientRect().right<=window.innerWidth+1)"),f"phone: {name} cards stay inside the screen"); mp.screenshot(path=SH+f"m_{name.split()[0].lower()}.png")
    ok(not errs,"no browser errors: "+" | ".join(errs)[:300]); b.close()
print(f"\n{sum(r.startswith('PASS') for r in R)} passed, {sum(r.startswith('FAIL') for r in R)} failed")
