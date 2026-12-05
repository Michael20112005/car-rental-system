"""Render the three diagrams that need fixed, print-friendly placement."""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "svg"
INK = "#17324A"
LINE = "#405C73"
STRATEGY = "#DCEBFF"
STATE = "#DEF2DF"
FACTORY = "#F4DECF"
FACADE = "#EADCF8"
NEUTRAL = "#ECF2F7"


class Diagram:
    def __init__(self, width, height, title):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img">',
            f'<title>{escape(title)}</title>',
            f'<defs><marker id="arrow" viewBox="0 0 12 12" markerWidth="12" markerHeight="12" '
            f'refX="11" refY="6" orient="auto" markerUnits="userSpaceOnUse">'
            f'<path d="M1 1L11 6L1 11" fill="none" stroke="{LINE}" stroke-width="1.4"/></marker>'
            f'<marker id="general" viewBox="0 0 14 14" markerWidth="14" markerHeight="14" '
            f'refX="13" refY="7" orient="auto" markerUnits="userSpaceOnUse">'
            f'<path d="M1 1L13 7L1 13Z" fill="white" stroke="{LINE}" stroke-width="1.4"/></marker></defs>',
        ]
        self.rect(0, 0, width, height, "white", "none", 0)
        self.text(width / 2, 33, title, 26, bold=True, anchor="middle")

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / (name + ".svg")).write_text("\n".join(self.parts + ["</svg>", ""]), encoding="utf-8")

    def save_detail(self, name, title, x, y, width, height):
        detail = Diagram(width + 20, height + 53, title)
        detail.parts.append(f'<svg x="10" y="44" width="{width}" height="{height}" '
                            f'viewBox="{x} {y} {width} {height}" overflow="hidden">')
        detail.parts.extend(self.parts[2:])
        detail.parts.append("</svg>")
        detail.save(name)

    def rect(self, x, y, w, h, fill, stroke=LINE, radius=8):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="1.25"/>')

    def text(self, x, y, content, size=16, *, bold=False, anchor="start"):
        color = INK
        weight = ' font-weight="700"' if bold else ""
        self.parts.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" '
                          f'text-anchor="{anchor}" fill="{color}"{weight}>{escape(content)}</text>')

    def path(self, *points, kind="line"):
        style = ' stroke-dasharray="6 5"' if kind in ("depends", "realizes") else ""
        marker = {"depends": "arrow", "inherits": "general", "realizes": "general"}.get(kind)
        end = f' marker-end="url(#{marker})"' if marker else ""
        positions = " ".join(f"{x},{y}" for x, y in points)
        self.parts.append(f'<polyline points="{positions}" fill="none" stroke="{LINE}" '
                          f'stroke-width="1.35" stroke-linejoin="round"{style}{end}/>')

    def panel(self, x, y, w, h, title, tint="#F9FBFD"):
        self.rect(x, y, w, h, tint, "#A9BAC9", 11)
        self.text(x + 13, y + 24, title, 17, bold=True)

    def box(self, x, y, w, title, rows=(), *, color=NEUTRAL, role=None, size=16, step=21):
        top = 48 if role else 34
        height = top + (len(rows) * step + 8 if rows else 0)
        self.rect(x, y, w, height, "white")
        self.rect(x, y, w, top, color)
        self.text(x + w/2, y + (37 if role else 23), title, size + 2, bold=True, anchor="middle")
        if role:
            self.text(x + w/2, y + 16, role, 14, anchor="middle")
        for i, row in enumerate(rows):
            self.text(x + 9, y + top + 18 + i*step, row, size)
        return height

    def ellipse(self, x, y, width, lines):
        height = 28 if len(lines) > 1 else 22
        self.parts.append(f'<ellipse cx="{x}" cy="{y}" rx="{width/2}" ry="{height}" '
                          f'fill="#EEF4FA" stroke="{LINE}" stroke-width="1.25"/>')
        for i, line in enumerate(lines):
            self.text(x, y + 6 + (i - (len(lines)-1)/2)*18, line, 15, anchor="middle")

    def actor(self, x, y, name, label_offset=50):
        self.parts.append(f'<circle cx="{x}" cy="{y-25}" r="8" fill="white" stroke="{LINE}" stroke-width="1.7"/>')
        self.path((x,y-17),(x,y+11),(x-13,y+29))
        self.path((x,y+11),(x+13,y+29))
        self.path((x-16,y-8),(x+16,y-8))
        self.text(x, y+label_offset, name, 17, bold=True, anchor="middle")


def use_case():
    d=Diagram(1204, 810, "Варіанти використання")
    d.panel(139, 53, 880, 717, "Система прокату автомобілів", "white")
    d.text(303, 103, "Каталог і кабінет", 18, bold=True, anchor="middle")
    d.text(848, 103, "Робота адміністратора", 18, bold=True, anchor="middle")
    d.actor(64, 217, "Гість")
    d.actor(64, 431, "Клієнт")
    d.actor(1120, 401, "Адміністратор", label_offset=132)

    for i,y in enumerate((146, 203, 260, 317)):
        d.path((82, 201+i*9), (171,y))
    for i,y in enumerate((260,317,383,449)):
        d.path((82, 419+i*11), (171,y))
    for i,y in enumerate((132,188,244,300,368,436,504,568,625)):
        d.path((1103, 365+i*9), (974,y))
    # Two shared authenticated cases use the otherwise empty bottom row.
    d.path((82,455),(105,455),(105,695),(412,695))
    d.path((82,467),(94,467),(94,744),(496,744))
    d.path((1103,454),(1040,477),(1040,695),(684,695))
    d.path((1103,466),(1056,485),(1056,744),(600,744))
    for y,lines in (
        (146,["Зареєструватися"]),(203,["Увійти"]),(260,["Переглянути каталог","і доступність"]),
        (317,["Розрахувати вартість"]),(383,["Подати заявку","зокрема повторно"]),
        (449,["Переглянути власні угоди","історія, застава, штраф"]),
    ):
        d.ellipse(294,y,246,lines)
    for y,lines in (
        (132,["Керувати автопарком"]),(188,["Керувати клієнтами"]),
        (244,["Переглянути всі угоди"]),(300,["Підтвердити бронювання"]),
        (368,["Оформити видачу"]),(436,["Прийняти автомобіль"]),
        (504,["Виконати розрахунок"]),(568,["Сформувати звіт зайнятості"]),
        (625,["Сформувати фінансовий звіт"]),
    ):
        d.ellipse(848,y,252,lines)
    d.ellipse(548,695,272,["Скасувати заявку або бронювання"])
    d.ellipse(548,744,104,["Вийти"])
    d.ellipse(517,368,203,["Підтвердити заставу"])
    d.ellipse(517,436,203,["Оцінити стан"])
    d.ellipse(517,504,216,["Врегулювати заставу","повернення / зарахування"])
    d.ellipse(517,568,203,["Нарахувати штраф"])
    for y in (368,436,504):
        d.path((722,y),(625 if y == 504 else 619,y),kind="depends")
        d.text(670,y-8,"«include»",14,anchor="middle")
    d.path((618,568),(706,568),(706,463),(772,453),kind="depends")
    d.text(624,553,"«extend»",14)
    d.text(435,610,"[виявлено пошкодження]",14)
    d.text(155,791,"Передумова для захищених дій — активна сесія з відповідною роллю.",15)
    d.save("use_case")


def class_diagram():
    d = Diagram(1520, 1050, "Загальна UML-діаграма класів")
    d.box(393, 48, 225, "React", role="«компоненти й маршрути»")
    d.box(727, 48, 260, "Flask API", role="«REST-модулі»", size=15)
    d.path((618,72),(727,72),kind="depends")
    d.text(671,63,"HTTP",14,anchor="middle")

    d.panel(24,119,399,393,"Domain · Strategy","#F6F9FF")
    d.panel(435,119,638,393,"Application · Facade","#FAF7FD")
    d.panel(1085,119,411,847,"Application · Factory Method","#FCF8F4")
    d.panel(24,525,630,441,"Domain · сутності")
    d.panel(666,525,407,441,"Domain · State","#F6FBF6")

    # Strategy
    d.box(42,166,172,"PricingService",["quote(…)"],role="«Strategy Context»",color=STRATEGY)
    d.box(248,154,157,"Quote",["days, strategy_code","daily_rate_minor","planned_rental_minor","deposit_due_minor"],role="«результат»",color=STRATEGY,size=15)
    d.box(102,303,210,"PricingStrategy",["quote(car, start_date, days)"],role="«Protocol · Strategy»",color=STRATEGY,size=15)
    d.box(39,412,175,"StandardPricing",["quote(…)"],role="«Concrete Strategy»",color=STRATEGY,size=15)
    d.box(233,412,175,"LongTermPricing",["quote(…)"],role="«Concrete Strategy»",color=STRATEGY,size=15)
    d.path((127,243),(127,303),kind="depends")
    d.text(135,274,"делегує",14)
    d.path((312,330),(331,330),(331,294),kind="depends")
    d.path((127,412),(127,392),(154,392),(154,380),kind="realizes")
    d.path((322,412),(322,392),(271,392),(271,380),kind="realizes")

    # Facade. Linked services and persistence participate at distinct levels.
    d.box(558,161,278,"RentalFacade",["database, pricing, settlement, handover",
          "quote(), request(), confirm(), cancel()","issue(), record_return(), settle()"],role="«Facade»",color=FACADE,size=15)
    d.box(904,161,151,"Database",["path, engine","transaction(…)"],role="«persistence»",color=FACADE)
    d.box(449,324,194,"HandoverService",["settlement, penalty_policy","issue(), record_return()"],role="«підсистема»",color=FACADE,size=15)
    d.box(675,324,212,"SettlementService",["record_deposit(), calculate()","settle(), record()"],role="«підсистема»",color=FACADE,size=15)
    d.box(450,434,170,"availability",["active_rental_exists()"],role="«модуль»",size=14,step=17)
    d.box(646,434,175,"PenaltyPolicy",["assess(…)"],role="«доменна політика»",color=FACADE,size=15,step=17)
    d.box(917,334,126,"SQLite",role="«сховище»",size=15)
    d.path((836,212),(904,212),kind="depends")
    d.path((979,259),(979,334),kind="depends")
    d.path((558,203),(429,203),(429,152),(126,152),(126,166),kind="depends")
    d.path((776,96),(776,144),(698,144),(698,161),kind="depends")
    d.path((797,96),(797,109),(1405,109),(1405,162),kind="depends")
    d.path((614,280),(614,310),(545,310),(545,324),kind="depends")
    d.path((782,280),(782,324),kind="depends")
    d.path((643,374),(675,374),kind="depends")
    d.path((534,422),(534,434),kind="depends")
    d.path((594,422),(594,428),(730,428),(730,434),kind="depends")
    d.path((865,422),(865,514),(413,514),(413,647),kind="depends")
    d.text(867,501,"суми угоди",14)
    d.path((475,422),(442,422),(442,518),(388,518),(388,647),kind="depends")
    d.text(449,541,"передавання",14)

    # Domain: actor foreign keys are drawn in the ER to keep this view legible.
    d.box(38,573,193,"User",["id, email, role","is_active"])
    d.box(38,682,193,"Customer",["id, user_id, full_name","address, phone"])
    d.box(38,793,193,"Car",["id, inventory_code","brand, model","model_year","operational_status"])
    d.box(286,647,348,"Rental",["id, customer_id, car_id, status",
          "planned_start_date, expected_return_date","issued_at, returned_at, daily_rate_minor",
          "state, billable_days(), overdue_days()","confirm(), issue(), record_return(), settle()"],role="«State Context»",color=STATE,size=15)
    d.box(255,868,122,"Penalty",["rental_id","amount_minor","policy_version"],size=14,step=17)
    d.box(387,868,117,"RentalEvent",["rental_id, action","actor_user_id","idempotency_key"],size=12,step=17)
    d.box(512,868,132,"FinancialTransaction",["rental_id, kind","actor_user_id","amount_minor"],size=10,step=17)
    d.path((134,657),(134,682))
    d.text(144,673,"1 / 0..1",14)
    d.path((231,711),(286,711))
    d.text(236,701,"1",14); d.text(261,701,"0..*",14)
    d.path((231,816),(270,816),(270,770),(286,770))
    d.text(234,807,"1",14); d.text(246,781,"0..*",14)
    for x,amount in ((315,"0..1"),(445,"0..*"),(577,"0..*")):
        d.path((x,808),(x,868))
        d.text(x+5,824,"1",14); d.text(x+5,860,amount,14)

    # State's shared instances are selected by Rental.state.
    d.box(751,566,242,"RentalState",["actions, require_action(…)","confirm(), cancel(), issue()","record_return(), settle()"],role="«State»",color=STATE,size=15)
    d.path((634,680),(713,680),(713,618),(751,618),kind="depends")
    d.text(639,670,"state / STATES",14)
    for x,y,name,rows in (
        (684,718,"RequestedState",["confirm(), cancel()"]),
        (891,718,"ConfirmedState",["issue(), cancel()"]),
        (684,799,"ActiveState",["record_return()"]),
        (891,799,"ReturnedState",["settle()"]),
    ):
        d.box(x,y,165,name,rows,color=STATE,size=14,step=19)
    d.box(764,880,204,"ClosedState",["COMPLETED / CANCELLED"],color=STATE,size=14,step=19)
    for x,tip,via in ((801,824,689),(951,923,689)):
        d.path((x,718),(x,via),(tip,via),(tip,685),kind="inherits")
    d.path((684,824),(675,824),(675,703),(769,703),(769,685),kind="inherits")
    d.path((1056,824),(1065,824),(1065,703),(975,703),(975,685),kind="inherits")
    d.path((866,880),(866,685),kind="inherits")

    # Factory Method
    d.box(1164,162,253,"ReportCreator",["database, clock","generate(user_id, filters)","create_report(): Report"],role="«ABC · Creator»",color=FACTORY,size=15)
    d.path((1164,211),(1055,211),kind="depends")
    for x,title,product in ((1100,"OccupancyReportCreator","OccupancyReport"),(1294,"FinanceReportCreator","FinanceReport")):
        d.box(x,313,186,title,["create_report()"],role="«Concrete Creator»",color=FACTORY,size=12,step=19)
        d.box(x,456,186,product,["build(db, period, cars, car_id)"],role="«Concrete Product»",color=FACTORY,size=12,step=20)
        center=x+93
        d.path((center,313),(center,294),(1253 if x<1200 else 1371,294),(1253 if x<1200 else 1371,281),kind="inherits")
        d.path((center,388),(center,456),kind="depends")
        d.text(center+8,422,"створює",14)
        d.path((center,532),(center,554),(1237 if x<1200 else 1335,554),(1237 if x<1200 else 1335,582),kind="realizes")
    d.box(1169,582,247,"Report",["build(db, period, cars, car_id)"],role="«Protocol · Product»",color=FACTORY,size=15)
    d.path((1290,281),(1290,582),kind="depends")
    d.box(1169,707,247,"ReportPeriod",["start, end, as_of","cutoff"],role="«період»",color=FACTORY,size=15)
    d.path((1292,659),(1292,707),kind="depends")
    d.box(1169,848,247,"report_queries",["physical_intervals()","finance_entries()"],role="«persistence · модуль»",size=15)
    d.path((1100,500),(1092,500),(1092,846),(1192,846),(1192,848),kind="depends")
    d.path((1480,502),(1487,502),(1487,829),(1403,829),(1403,848),kind="depends")

    for i,(title,color) in enumerate((("Strategy",STRATEGY),("State",STATE),("Factory Method",FACTORY),("Facade",FACADE))):
        x=27+i*190
        d.rect(x,986,20,17,color)
        d.text(x+29,1001,title,16)
    d.text(800,1001,"Суцільна — асоціація / узагальнення · штрихова — залежність / реалізація",16)
    d.text(27,1029,"Порожній трикутник позначає базовий клас або Protocol. Зв’язки з актором подій і проводок наведено в ER.",15)
    d.save("class_diagram")
    d.save_detail("class_tariffs_and_facade", "Фрагмент UML · Strategy та Facade", 20, 114, 1058, 403)
    d.save_detail("class_domain_and_state", "Фрагмент UML · Сутності та State", 20, 521, 1058, 448)
    d.save_detail("class_report_factory", "Фрагмент UML · Factory Method", 1080, 114, 421, 855)


def er_diagram():
    d=Diagram(1260, 823, "ER-діаграма SQLite")
    d.text(630,62,"PK — первинний ключ  ·  FK — зовнішній ключ  ·  UQ — унікальність  ·  ? — NULL",16,anchor="middle")
    # Key relationships are separate from table compartments.
    d.path((366,168),(449,168)); d.text(372,159,"1",16); d.text(402,159,"0..1",16)
    d.path((620,213),(620,300)); d.text(628,236,"1",16); d.text(628,292,"0..*",16)
    d.path((910,198),(848,198),(848,353),(787,353))
    d.text(883,188,"1",16); d.text(795,342,"0..*",16)
    d.path((449,414),(384,414),(384,577),(371,577))
    d.text(420,406,"1",16); d.text(393,567,"0..*",16)
    d.path((620,496),(620,569)); d.text(629,520,"1",16); d.text(629,562,"0..1",16)
    d.path((787,422),(858,422),(858,579),(889,579))
    d.text(795,414,"1",16); d.text(846,599,"0..*",16)
    d.path((51,189),(23,189),(23,612),(45,612))
    d.text(30,181,"1",16); d.text(17,633,"0..*",14)
    d.path((111,105),(111,83),(1226,83),(1226,613),(1217,613))
    d.text(121,103,"1",16); d.text(1222,636,"0..*",14)
    for x,y,w,title,rows in (
        (51,105,315,"users",["PK  id  INTEGER","UQ  email  TEXT","password_hash  TEXT","role  VARCHAR(8)","is_active  BOOLEAN","created_at  TEXT"]),
        (449,105,338,"customers",["PK  id  INTEGER","FK UQ  user_id  INTEGER","full_name, address, phone  TEXT"]),
        (910,105,299,"cars",["PK  id  INTEGER","UQ  inventory_code  TEXT","brand, model, car_type  TEXT","model_year  INTEGER","acquisition_cost_minor  INTEGER","base_daily_rate_minor  INTEGER","operational_status  VARCHAR(11)","created_at, archived_at?  TEXT"]),
        (449,300,338,"rentals",["PK  id  INTEGER","FK  customer_id, car_id  INTEGER","status  VARCHAR(9)","planned_start_date, expected_return_date  TEXT","issued_at?, returned_at?  TEXT","daily_rate_minor, deposit_due_minor  INTEGER","UQ car_id WHERE status = ACTIVE"]),
        (45,550,326,"rental_events",["PK  id  INTEGER","FK  rental_id, actor_user_id  INTEGER","action  VARCHAR(7)","recorded_at, idempotency_key  TEXT","request_hash  TEXT","UQ (actor_user_id, idempotency_key)"]),
        (449,569,338,"penalties",["PK  id  INTEGER","FK UQ  rental_id  INTEGER","amount_minor  INTEGER","policy_version  TEXT"]),
        (889,550,328,"financial_transactions",["PK  id  INTEGER","FK  rental_id, actor_user_id  INTEGER","kind  VARCHAR(16)","posted_at  TEXT","amount_minor  INTEGER","UQ (rental_id, kind)"]),
    ):
        d.box(x,y,w,title,rows,size=15,step=22)
    d.text(49,761,"FK вказують на id, усі мають NOT NULL і ON DELETE RESTRICT. Вісім FK показано суцільними зв’язками.",16)
    d.text(49,789,"Дата й UTC-час мають тип TEXT. Грошові суми — INTEGER у копійках. BOOLEAN має числову affinity SQLite.",16)
    d.save("er_diagram")


if __name__ == "__main__":
    use_case()
    class_diagram()
    er_diagram()
