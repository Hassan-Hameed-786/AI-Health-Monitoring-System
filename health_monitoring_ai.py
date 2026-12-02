# =====================================================================
#   AI HEALTH MONITORING SYSTEM  -  Dengue & Typhoid Fever
#   Ch 4 belief states + AND-OR plans  •  Ch 6 CSP: backtracking, MRV, forward checking
#   Ch 7 knowledge base in CNF, TELL, forward chaining  •  Ch 8 "for all x" rules
#   Project PDF: data input, analysis, treatment, summary, explanation, offline use, security
# =====================================================================
import tkinter as tk, hashlib, datetime, csv   # GUI library (works offline), password hashing, date/time, test file
from tkinter import ttk                   # modern widgets: table, scrollbar
NAVY, TEAL, TEAL_D, BG, WHITE, LIGHT = "#0B2545", "#0E9F8E", "#0B7F72", "#EEF2F7", "#FFFFFF", "#F9FAFB"
TEXT, MUTED, RED, AMBER, GREEN, BLUE = "#1F2937", "#6B7280", "#DC2626", "#D97706", "#16A34A", "#2563EB"
FONT, GREY, GREY_D = "Segoe UI", "#E5E7EB", "#D1D5DB"
USERS_FILE, RECORDS_FILE = "users.txt", "patient_records.txt"   # local files = offline "edge device"
TEST_FILE = "test_template.csv"           # test data: inputs + expected result for each test case
state = {"belief": []}                    # last diagnosis, used by the schedule page

# =================== CH 7 + CH 8 : THE KNOWLEDGE BASE ===================
SYMPTOMS = {"eye_pain": "Pain behind the eyes", "joint_pain": "Joint / muscle pain", "rash": "Skin rash",   # percepts: symbol -> label shown
            "bleeding": "Bleeding gums / nose", "stomach_pain": "Stomach pain", "appetite_loss": "Loss of appetite",   # more percepts
            "bowel": "Diarrhea / constipation", "weakness": "Weakness / tiredness"}                       # last two percepts
# [Ch 7] CNF = a conjunction (∧ AND) of clauses; a clause = a disjunction (∨ OR) of literals; a literal = a symbol or ¬symbol (NOT)
# [Ch 7] slide example of CNF:  (A ∨ ¬B) ∧ (B ∨ ¬C ∨ ¬D)        the KB below is written in exactly this final form
# [Ch 7] Conversion to CNF (4 slide steps), shown for rule 1:  HighFever ∧ EyePain ⇒ DenguePattern
#   Step 1  Eliminate ⇔ : α ⇔ β ≡ (α ⇒ β) ∧ (β ⇒ α)  ->  no ⇔ in this rule, nothing to do
#   Step 2  Eliminate ⇒ : α ⇒ β ≡ ¬α ∨ β              ->  ¬(HighFever ∧ EyePain) ∨ DenguePattern
#   Step 3  Move ¬ inwards (De Morgan: ¬(α ∧ β) ≡ ¬α ∨ ¬β)  ->  ¬HighFever ∨ ¬EyePain ∨ DenguePattern
#   Step 4  Distribute ∨ over ∧ : no ∧ left inside   ->  already ONE clause, so it is in CNF
# [Ch 8] every clause holds FOR ALL patients x:  ∀x ¬HighFever(x) ∨ ¬EyePain(x) ∨ DenguePattern(x)
CNF_KB = "(¬high_fever ∨ ¬eye_pain ∨ dengue_pattern) ∧ (¬joint_pain ∨ ¬rash ∨ dengue_pattern) ∧ (¬high_fever ∨ ¬bleeding ∨ dengue_pattern) ∧ (¬long_fever ∨ ¬stomach_pain ∨ typhoid_pattern) ∧ (¬appetite_loss ∨ ¬weakness ∨ typhoid_pattern) ∧ (¬stomach_pain ∨ ¬bowel ∨ typhoid_pattern) ∧ (¬fever ∨ ¬dengue_pattern ∨ Dengue) ∧ (¬fever ∨ ¬typhoid_pattern ∨ Typhoid)"   # whole KB as ONE CNF sentence: 8 clauses joined by ∧
CLAUSES = [c.strip(" ()") for c in CNF_KB.split(" ∧ ")]   # split on ∧ (AND) -> one string per clause, brackets removed
def to_horn(clause):                      # [Ch 7] exactly ONE positive literal = Horn clause:  ¬a ∨ ¬b ∨ c  ≡  a ∧ b ⇒ c
    literals = [lit.strip() for lit in clause.split(" ∨ ")]                  # split on ∨ (OR) -> the literals of the clause
    premises = [lit[1:] for lit in literals if lit.startswith("¬")]          # negative literals (drop "¬" NOT) = premises
    conclusion = [lit for lit in literals if not lit.startswith("¬")][0]     # the single positive literal = conclusion
    return premises, conclusion                                              # (premises, conclusion) for Modus Ponens
RULES = [to_horn(c) for c in CLAUSES]     # [Ch 7] Horn form used by forward_chain below
DISEASES, TESTS = ["Dengue", "Typhoid"], {"Dengue": "NS1 + platelet test", "Typhoid": "Typhidot test"}   # diseases to diagnose + lab test for each
TREATMENT = {"Dengue": ["Plenty of fluids (water, ORS, juices).", "Paracetamol only, as advised by the doctor.",   # advice per result
                        "NO aspirin or ibuprofen (bleeding risk).", "Daily platelet count until recovery."],     # dengue: watch platelets
             "Typhoid": ["Antibiotics only as prescribed; finish the full course.", "Paracetamol for fever.",    # typhoid advice
                         "Boiled water and soft, freshly cooked food.", "Rest and frequent hand washing."],     # typhoid: food hygiene
             "Uncertain": ["Paracetamol and fluids until test results come.", "Avoid aspirin and ibuprofen.",   # belief state has 2 fevers
                           "Follow the contingency plan above."],                                              # see the AND-OR plan
             "No Fever": ["Rest and drink enough water.", "Re-check temperature after 6 hours."]}               # no fever detected
def fol(fact, x):                         # [Ch 8] atomic sentence: ("high_fever", "Ali") -> HighFever(Ali)
    return fact.title().replace("_", "") + "(" + x + ")"
def forward_chain(facts):                 # [Ch 7] PL-FC-Entails (forward chaining slide): agenda + count + inferred
    count = [len(premises) for premises, _ in RULES]    # count[i] = premises of rule i not yet known (AND: all must hold)
    inferred, agenda, fired = set(), list(facts), []    # agenda starts with the known facts (TELL)
    while agenda:                                       # while agenda is not empty
        p = agenda.pop(0)                               # p <- Pop(agenda)
        if p in inferred: continue                      # unless inferred[p] ...
        inferred.add(p)                                 # inferred[p] <- true
        for i, (premises, conclusion) in enumerate(RULES):   # each Horn clause whose premise contains p
            if p in premises:
                count[i] -= 1                           # decrement count[c]
                if count[i] == 0:                       # all premises known -> rule fires (Modus Ponens)
                    fired.append((premises, conclusion)); agenda.append(conclusion)   # Push(Head[c], agenda)
    return fired                                        # OR: a conclusion may fire from several rules
def and_or_graph():                       # [Ch 7] AND-OR graph of the KB (like A ∧ P ⇒ L  and  A ∧ B ⇒ L on the slide)
    graph = {}                                          # conclusion -> list of premise groups
    for premises, conclusion in RULES:
        graph.setdefault(conclusion, []).append(premises)   # each group = AND arc;  several groups = OR
    return graph
def diagnose(temp, days, symptoms):       # [Ch 7] TELL facts + forward chaining -> result (used by the app AND the tests)
    facts = [key for key in SYMPTOMS if key in symptoms]                    # ticked symptoms become facts
    facts += [fact for fact, true in [("fever", temp is None or temp >= 100.4), ("high_fever", temp is not None
              and temp >= 102), ("long_fever", days is not None and days >= 5)] if true]   # fever facts from the numbers
    fired = forward_chain(facts)                                            # rules fired by forward chaining
    proved = [d for d in DISEASES if any(c == d for _, c in fired)]         # diseases forward chaining concluded
    result = ("No Fever Detected" if "fever" not in facts else proved[0] + " Fever" if len(proved) == 1
              else "Uncertain - Test Needed")                               # final result text
    return facts, fired, proved, result
def contingency_plan(belief):             # [Ch 4] AND-OR search: plan that works for EVERY test outcome
    if not belief: return "refer to hospital for further tests"   # no fever left to test -> stop
    # OR node : the agent CHOOSES one action -> do the lab test for the first fever in the belief state
    # AND node: the result is not known, so BOTH outcomes need a plan -> IF positive ... ELSE (recursive call)
    return f"do {TESTS[belief[0]]}  →  IF positive: treat {belief[0]}   ELSE: " + contingency_plan(belief[1:])

# ============ CH 6 : CSP (daily treatment schedule) ============
SLOTS = [8, 10, 12, 14, 16, 18, 20, 22]   # [Ch 6] X = tasks, D = hours; unary constraints (lab 8-10, OPD 10-2) in D
DOMAINS = {"Lab test": [8, 10], "Doctor review": [10, 12, 14], "Dose 1": SLOTS, "Dose 2": SLOTS, "Dose 3": SLOTS, "Fluids check": SLOTS}
WHY = {"Lab": "Unary: lab samples 8-10 AM", "Doctor": "OPD 10 AM-2 PM, after the lab test",
       "Dose": "Paracetamol doses ≥ 6 hours apart", "Fluids": "All-different: one task per slot"}
def allowed(a, x, b, y):                  # [Ch 6] C = binary constraints: task a at hour x, task b at hour y
    if x == y: return False                                                # all-different: one task per slot
    if a.startswith("Dose") and b.startswith("Dose"): return (y - x if a < b else x - y) >= 6   # doses ≥ 6 h apart
    if {a, b} == {"Lab test", "Doctor review"}: return y > x if a == "Lab test" else x > y      # review AFTER the lab
    return True
def backtrack(assignment, domains, stats):   # [Ch 6] backtracking = DFS assigning one variable per level
    if len(assignment) == len(domains): return assignment                  # complete + consistent = solution
    unassigned = [v for v in domains if v not in assignment]
    var = min(unassigned, key=lambda v: len(domains[v]))                   # [Ch 6] MRV: fewest legal values first
    if var not in stats["order"]: stats["order"].append(var)
    for value in domains[var]:
        stats["tried"] += 1                # [Ch 6] forward checking: drop clashing values of unassigned tasks
        pruned = {v: [y for y in domains[v] if allowed(var, value, v, y)] for v in unassigned if v != var}
        if all(pruned.values()):           # no empty domain -> go deeper
            result = backtrack({**assignment, var: value}, {**domains, **pruned}, stats)
            if result: return result
    return None                            # dead end -> backtrack

# ============ PROJECT PDF : SECURITY + LOCAL FILES ============
def hash_pw(password): return hashlib.sha256(password.encode()).hexdigest()    # store only the hash
def encrypt(text, shift=3): return "".join(chr(ord(c) + shift) for c in text)  # Caesar cipher; decrypt: shift=-3
def read_lines(path):                     # lines of a local file, or None if it does not exist yet
    try:
        with open(path, encoding="utf-8") as f: return [line.rstrip("\n") for line in f]
    except FileNotFoundError: return None
def append_line(path, line):
    with open(path, "a", encoding="utf-8") as f: f.write(line + "\n")
def load_users():                         # users.txt lines: username,password-hash,full name
    rows = [line.strip().split(",") for line in read_lines(USERS_FILE) or []]
    return {r[0]: r[1:] for r in rows if len(r) >= 2}
def past_visits(name):                    # [PDF Step 1 + 4] this patient's saved records: [date, name, result]
    rows = [encrypt(line, -3).split("  |  ") for line in read_lines(RECORDS_FILE) or []]
    return [r for r in rows if len(r) == 3 and r[1].lower() == name.lower()]
def read_number(box):                     # empty or wrong input = missing data (None)
    try: return float(box.get())
    except ValueError: return None

# ============================ GUI HELPERS ============================
def packed(widget, **options):            # pack a widget and return it
    widget.pack(**options); return widget
def label(parent, text, size=10, color=TEXT, bold=False, bg=WHITE):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"), fg=color, bg=bg, justify="left")
def entry(parent, show=""):
    return tk.Entry(parent, font=(FONT, 11), bg=LIGHT, fg=TEXT, relief="flat", show=show, highlightthickness=1,
                    highlightbackground=GREY_D, highlightcolor=TEAL)
def button(parent, text, command, color=TEAL, hover=TEAL_D, fg=WHITE):       # flat button with hover colour
    b = tk.Button(parent, text=text, command=command, bg=color, fg=fg, activebackground=hover, activeforeground=fg,
                  font=(FONT, 10, "bold"), relief="flat", bd=0, cursor="hand2", padx=16, pady=8)
    b.bind("<Enter>", lambda e: b.config(bg=hover)); b.bind("<Leave>", lambda e: b.config(bg=color))
    return b
def side_button(text, command, fg="#CBD5E1", **options):                     # dark sidebar button
    return packed(tk.Button(sidebar, text=text, anchor="w", font=(FONT, 11), bd=0, relief="flat", bg=NAVY, fg=fg,
                            activebackground="#13315C", activeforeground=WHITE, cursor="hand2", padx=18, pady=11,
                            command=command), fill="x", **options)
def card(parent, **options): return packed(tk.Frame(parent, bg=WHITE, padx=20, pady=16), **options)   # white panel
def clear_text(box):                      # unlock a read-only text box and empty it
    box.config(state="normal"); box.delete("1.0", "end")

# ============================ LOGIN SCREEN ============================
def form_card(big, title, subtitle, fields, msg_color, buttons):   # centred login / sign-up card
    logo, pad, gap, ipad, space = (38, 32, 18, 7, 10) if big else (26, 26, 14, 6, 8)
    frame = tk.Frame(login_frame, bg=WHITE, padx=44, pady=pad)
    for text, size, color, options in [("✚", logo, TEAL, {}), (title, 18, NAVY, {}), (subtitle, 10, MUTED, {"pady": (2, gap)})]:
        label(frame, text, size, color, size > 10).pack(**options)
    boxes = []
    for text, show in fields:
        label(frame, text, 10, MUTED).pack(anchor="w")
        bottom = 4 if big and text == fields[-1][0] else space               # small gap above the login message
        boxes.append(packed(entry(frame, show), fill="x", ipady=ipad, pady=(2, bottom)))
    message = packed(label(frame, "", 9, msg_color), anchor="w", pady=(0, space))
    button(frame, *buttons[0]).pack(fill="x")
    button(frame, *buttons[1], GREY, GREY_D, TEXT).pack(fill="x", pady=(8, 0))
    boxes[-1].bind("<Return>", lambda e: buttons[0][1]())             # Enter in the last box = main button
    return frame, boxes, message
def show_card(frame):                     # show the login OR the sign-up card in the centre
    login_card.place_forget(); signup_card.place_forget()
    frame.place(relx=0.5, rely=0.5, anchor="center")
def login():
    name = user_box.get().strip()
    account = load_users().get(name)
    if account and account[0] == hash_pw(pass_box.get()):            # [PDF] authorized users only
        login_frame.pack_forget(); user_label.config(text="Signed in:  " + (account[1] if len(account) > 1 else name))
        app.pack(fill="both", expand=True); show_page("Diagnosis")
    else: login_msg.config(text="Invalid username or password", fg=RED)
def logout():                             # [PDF] Security: wipe patient data from the screen, back to login
    app.pack_forget(); clear_form(); clear_text(report); report.config(state="disabled")
    result_label.config(text="Waiting for patient data", fg=MUTED); belief_label.config(text="Belief state:  { }")
    schedule.delete(*schedule.get_children()); state["belief"] = []; pass_box.delete(0, "end")
    login_msg.config(text="You have signed out.", fg=MUTED)
    show_card(login_card); login_frame.pack(fill="both", expand=True)
def register():
    full, name, pw = full_box.get().strip(), new_user_box.get().strip(), new_pass_box.get()
    checks = [(full == "" or name == "", "Please enter your full name and a username"),      # first failed check wins
              (" " in name or "," in name or "," in full, "Username cannot have spaces, and no commas anywhere"),
              (name in load_users(), "This username is already taken"), (len(pw) < 6, "Password must be at least 6 characters"),
              (pw != confirm_box.get(), "Passwords do not match")]
    error = next((message for failed, message in checks if failed), "")
    signup_msg.config(text=error)
    if not error:
        append_line(USERS_FILE, name + "," + hash_pw(pw) + "," + full)
        for box in signup_boxes + [user_box]: box.delete(0, "end")
        show_card(login_card); user_box.insert(0, name); pass_box.focus()
        login_msg.config(text="Account created! Enter your password to log in.", fg=GREEN)

# ============================ PAGE ACTIONS ============================
def write(text, tag="body"): report.insert("end", text + "\n", tag)    # add one line to the report
def section(title, lines):                # one report heading followed by its lines
    write(title, "h")
    for line in lines: write(line)
def analyze():
    # ---- [PDF Step 1] data input + cleaning of missing / wrong-unit values ----
    x = name_box.get().strip() or "Patient"
    age, temp, days = read_number(age_box), read_number(temp_box), read_number(days_box)
    notes = ["Temperature missing: fever assumed, result based on symptoms."] if temp is None else []
    if temp is not None and temp < 50:
        temp = round(temp * 9 / 5 + 32, 1)
        notes.append(f"Temperature looked like °C, converted to {temp} °F.")
    # ---- [Ch 7] TELL: percepts become facts in the knowledge base ----
    # ---- [PDF Step 2] forward chaining derives the diseases and explains the reasoning ----
    facts, fired, proved, result = diagnose(temp, days, [key for key in SYMPTOMS if symptom_vars[key].get()])
    # ---- [Ch 4] belief state = the diagnoses the agent still considers possible ----
    if "fever" not in facts: belief, result, color, plan = [], "No Fever Detected", GREEN, "No Fever"
    elif len(proved) == 1: belief, result, color, plan = proved, proved[0] + " Fever", RED if proved[0] == "Dengue" else AMBER, proved[0]
    else: belief, result, color, plan = DISEASES, "Uncertain - Test Needed", BLUE, "Uncertain"
    state["belief"] = belief
    result_label.config(text=result, fg=color)
    belief_label.config(text="Belief state:  { " + ", ".join(belief) + " }")
    # ---- the report: [PDF Step 4] summary + history, [PDF Step 5] explanation, [PDF Step 3] treatment ----
    visits = past_visits(x)
    history = (["Name not given, so earlier records cannot be matched."] if x == "Patient" else
               ["No previous visits: new patient."] if not visits else       # else: last 3 visits, latest first
               [f"Previous visits: {len(visits)}   (latest first)"] + [f"   •  {d}    {r}" for d, _, r in reversed(visits[-3:])])
    rules = ["∀x rule:   " + " ∧ ".join(fol(p, x) for p in prem) + "   ⇒   " + fol(c, x) for prem, c in fired]
    clear_text(report)
    section("PATIENT SUMMARY", [f"Name: {x}     Age: {int(age) if age else 'Not given'}     Temp: "
                                f"{str(temp) + ' °F' if temp else 'Not given'}     Fever days: {int(days) if days else 'Not given'}"])
    section("PATIENT HISTORY  ·  summary of saved records", history)
    section("TELL  ·  facts added to the knowledge base", [", ".join(fol(f, x) for f in facts) or "No facts"])
    section("FORWARD CHAINING  ·  rules fired, with substitution {x/" + x + "}", rules or ["No rule fired: not enough evidence."])
    graph = [fol(c, x) + "   ⇐   " + "   ∨   ".join("(" + " ∧ ".join(fol(p, x) for p in prem) + ")" + ("  ✔" if (prem, c) in fired else "")
             for prem in groups) for c, groups in and_or_graph().items()]   # [Ch 7] OR between rules, AND inside a rule
    section("AND-OR GRAPH  ·  ∨ = alternative rules (OR),  ∧ = all premises needed (AND),  ✔ = fired", graph)
    section("CONTINGENCY PLAN  ·  AND-OR search", [contingency_plan(belief) if belief else "No test needed: rest and re-check later."])
    section("TREATMENT SUGGESTIONS", ["•  " + tip for tip in TREATMENT[plan]])
    if "bleeding" in facts: write("⚠  Bleeding is a danger sign: refer to hospital now.", "warn")
    if temp is not None and temp >= 104: write("⚠  Very high fever (104 °F or more): give urgent care.", "warn")
    for note in notes: write("ℹ  " + note)
    # ---- [PDF] Security: save this visit encrypted on the device ----
    append_line(RECORDS_FILE, encrypt(datetime.datetime.now().strftime("%d-%m-%Y %H:%M") + "  |  " + x + "  |  " + result))
    write("✔  Record saved (encrypted) to " + RECORDS_FILE, "ok")
    report.config(state="disabled")
def clear_form():
    for box in [name_box, age_box, temp_box, days_box]: box.delete(0, "end")
    for var in symptom_vars.values(): var.set(False)
def build_schedule():
    stats = {"tried": 0, "order": []}
    solution = backtrack({}, DOMAINS, stats)
    test = " + ".join(TESTS[d] for d in state["belief"]) or "CBC test"   # lab test follows the last diagnosis
    schedule.delete(*schedule.get_children())
    for i, (task, hour) in enumerate(sorted(solution.items(), key=lambda item: item[1])):       # in time order
        clock = f"{hour if hour <= 12 else hour - 12}:00 " + ("AM" if hour < 12 else "PM")
        name = f"{task} ({test})" if task == "Lab test" else task
        schedule.insert("", "end", values=(clock, name, WHY[task.split()[0]]), tags=("odd",) if i % 2 else ())
    csp_label.config(text=f"Solved by backtracking + MRV + forward checking  •  {stats['tried']} values tried\n"
                          "Variable order chosen by MRV:  " + "  →  ".join(stats["order"]))
def show_records():                       # decrypted for the signed-in user only
    clear_text(records_box)
    lines = read_lines(RECORDS_FILE)
    records_box.insert("end", "No records saved yet." if lines is None else "".join(encrypt(l, -3) + "\n" for l in lines))
    records_box.config(state="disabled")
def show_page(name):                      # hide every page, show + highlight the chosen one
    for page in pages:
        pages[page].pack_forget()
        nav[page].config(bg="#13315C" if page == name else NAVY, fg=WHITE if page == name else "#CBD5E1")
    pages[name].pack(fill="both", expand=True)
    title_label.config(text=name); concept_label.config(text=PAGES[name][1])
    if name == "Records": show_records()
def number(text):                         # CSV cell -> number, or None when empty / wrong (missing value)
    try: return float(text)
    except ValueError: return None
def run_test_cases():                     # [Testing] run every row of test_template.csv through diagnose()
    tests.delete(*tests.get_children())
    try: rows = list(csv.DictReader(open(TEST_FILE, encoding="utf-8")))     # every row = one test case
    except FileNotFoundError: test_label.config(text=TEST_FILE + " not found.", fg=RED); return
    passed = 0
    for row in rows:
        temp, days = number(row["temperature_F_or_C"]), number(row["fever_days"])
        if temp is not None and temp < 50: temp = round(temp * 9 / 5 + 32, 1)     # °C -> °F, same as the Diagnosis page
        actual = diagnose(temp, days, row["symptoms"].split(";"))[3]           # result from the knowledge base
        ok = actual == row["expected_result"]; passed += ok                     # PASS when it matches the expected result
        tests.insert("", "end", values=(row["test_id"], row["patient_name"], row["symptoms"].replace(";", ", "),
                                        row["expected_result"], actual, "PASS" if ok else "FAIL"), tags=("pass" if ok else "fail",))
    test_label.config(text=f"{passed} of {len(rows)} tests passed", fg=GREEN if passed == len(rows) else RED)

# ============================ BUILD THE WINDOW ============================
root = tk.Tk()
root.title("AI Health Monitoring System"); root.geometry("1340x720"); root.minsize(1200, 680)
root.state("zoomed"); root.configure(bg=BG)                       # open maximised
style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", font=(FONT, 10), rowheight=30, background=WHITE, fieldbackground=WHITE, borderwidth=0)
style.configure("Treeview.Heading", font=(FONT, 10, "bold"), background=LIGHT, foreground=NAVY, relief="flat")
style.map("Treeview", background=[("selected", "#CCFBF1")], foreground=[("selected", TEXT)])
style.configure("Vertical.TScrollbar", background=GREY_D, troughcolor=LIGHT, bordercolor=LIGHT, arrowcolor=MUTED)

# ---------------- login + create account cards (Project PDF: security) ----------------
login_frame = packed(tk.Frame(root, bg=NAVY), fill="both", expand=True)
login_card, (user_box, pass_box), login_msg = form_card(
    True, "AI Health Monitoring System", "Dengue & Typhoid  •  Authorized staff only", [("Username", ""), ("Password", "•")],
    MUTED, [("Login", login), ("Create New Account", lambda: show_card(signup_card))])
signup_card, signup_boxes, signup_msg = form_card(
    False, "Create New Account", "AI Health Monitoring System  •  Register once to use it",
    [("Full name", ""), ("Username (no spaces)", ""), ("Password (at least 6 characters)", "•"), ("Confirm password", "•")],
    RED, [("Create Account", register), ("Back to Login", lambda: show_card(login_card))])
full_box, new_user_box, new_pass_box, confirm_box = signup_boxes
show_card(login_card if load_users() else signup_card)             # no accounts yet -> sign up first

# ---------------- main app: sidebar + top bar + pages ----------------
app = tk.Frame(root, bg=BG)
sidebar = packed(tk.Frame(app, bg=NAVY, width=230), side="left", fill="y")
sidebar.pack_propagate(False)
label(sidebar, "✚  HealthAI", 18, WHITE, True, NAVY).pack(anchor="w", padx=22, pady=(24, 0))
label(sidebar, "Fever Assistant", 10, "#8DA2C0", False, NAVY).pack(anchor="w", padx=24, pady=(0, 24))
PAGES = {"Diagnosis": ("✚", "Ch 7 Logical agents  •  Ch 8 First-order logic  •  Ch 4 Belief states & AND-OR plans"),
         "Treatment Schedule": ("◷", "Ch 6 CSP: backtracking, MRV, forward checking"),
         "Records": ("▤", "Project PDF: offline, encrypted patient records"),
         "Tests": ("✔", "Testing: test data template, expected vs actual result")}
nav = {name: side_button(f"  {icon}   {name}", lambda n=name: show_page(n)) for name, (icon, _) in PAGES.items()}
side_button("  ←   Sign out", logout, "#FCA5A5", side="bottom", pady=(0, 14))
label(sidebar, "●  Offline mode", 10, "#34D399", True, NAVY).pack(side="bottom", anchor="w", padx=24, pady=(0, 14))
user_label = packed(label(sidebar, "", 10, WHITE, True, NAVY), side="bottom", anchor="w", padx=24, pady=(0, 6))
main = packed(tk.Frame(app, bg=BG), side="left", fill="both", expand=True)
topbar = packed(tk.Frame(main, bg=WHITE, height=64, padx=24), fill="x")
topbar.pack_propagate(False)
title_label = packed(label(topbar, "", 16, NAVY, True), side="left")
concept_label = packed(tk.Label(topbar, font=(FONT, 9, "bold"), fg=TEAL_D, bg="#CCFBF1", padx=12, pady=4), side="right")
content = packed(tk.Frame(main, bg=BG, padx=20, pady=18), fill="both", expand=True)
pages = {name: tk.Frame(content, bg=BG) for name in PAGES}

# ---------------- page 1: Diagnosis (Ch 7, Ch 8, Ch 4) ----------------
form = card(pages["Diagnosis"], side="left", fill="y")
label(form, "Patient Details", 13, NAVY, True).pack(anchor="w")
grid, boxes = packed(tk.Frame(form, bg=WHITE), fill="x"), []
for i, text in enumerate(["Patient name", "Age (years)", "Temperature (°F)", "Fever for (days)"]):   # 2 x 2 grid
    label(grid, text, 9, MUTED).grid(row=i // 2 * 2, column=i % 2, sticky="w", padx=4, pady=(8, 2))
    boxes.append(entry(grid)); boxes[-1].grid(row=i // 2 * 2 + 1, column=i % 2, sticky="ew", padx=4, ipady=5)
name_box, age_box, temp_box, days_box = boxes
label(form, "Symptoms (percepts)", 13, NAVY, True).pack(anchor="w", pady=(16, 4))
checks, symptom_vars = packed(tk.Frame(form, bg=WHITE), fill="x"), {key: tk.BooleanVar() for key in SYMPTOMS}
for i, (key, text) in enumerate(SYMPTOMS.items()):
    tk.Checkbutton(checks, text=text, variable=symptom_vars[key], font=(FONT, 10), bg=WHITE, fg=TEXT, activebackground=WHITE,
                   selectcolor=WHITE, cursor="hand2").grid(row=i // 2, column=i % 2, sticky="w", pady=2)
button(form, "Analyze Patient", analyze).pack(fill="x", pady=(20, 8))
button(form, "Clear", clear_form, GREY, GREY_D, TEXT).pack(fill="x")
out = card(pages["Diagnosis"], side="left", fill="both", expand=True, padx=(18, 0))
result_label = packed(label(out, "Waiting for patient data", 22, MUTED, True), anchor="w")
belief_label = packed(label(out, "Belief state:  { }", 10, TEAL_D, True), anchor="w", pady=(2, 10))
label(out, "⚠  Preliminary AI guidance only. Final diagnosis must be made by a qualified doctor.", 9, MUTED).pack(side="bottom", anchor="w", pady=(8, 0))
scroll = packed(ttk.Scrollbar(out), side="right", fill="y")
report = packed(tk.Text(out, font=(FONT, 10), wrap="word", bg=LIGHT, fg=TEXT, relief="flat", padx=14, pady=10,
                        spacing1=2, yscrollcommand=scroll.set), fill="both", expand=True)
scroll.config(command=report.yview)
report.tag_config("h", font=(FONT, 10, "bold"), foreground=TEAL, spacing1=10)     # section headings
report.tag_config("warn", font=(FONT, 10, "bold"), foreground=RED)
report.tag_config("ok", foreground=GREEN, spacing1=8)

# ---------------- page 2: Treatment Schedule (Ch 6) ----------------
csp_card = card(pages["Treatment Schedule"], fill="x")
label(csp_card, "Daily care plan as a Constraint Satisfaction Problem", 13, NAVY, True).pack(anchor="w")
label(csp_card, "X = {Lab test, Doctor review, Dose 1, Dose 2, Dose 3, Fluids check}     D = {8 AM ... 10 PM, every 2 hours}\n"
      "C = lab 8-10 AM  •  review 10 AM-2 PM and after the lab  •  doses ≥ 6 h apart  •  one task per slot").pack(anchor="w", pady=(4, 10))
button(csp_card, "Build Schedule", build_schedule).pack(anchor="w")
table_card = card(pages["Treatment Schedule"], fill="both", expand=True, pady=(16, 0))
csp_label = packed(label(table_card, "The lab test follows the latest diagnosis from the Diagnosis page.", 10, TEAL_D, True), anchor="w", pady=(0, 10))
schedule = packed(ttk.Treeview(table_card, columns=("Time", "Task", "Constraint satisfied"), show="headings", height=6), fill="both", expand=True)
for column, width in zip(schedule["columns"], (120, 360, 360)):
    schedule.heading(column, text=column); schedule.column(column, width=width, anchor="w")
schedule.tag_configure("odd", background=LIGHT)                                    # striped rows

# ---------------- page 3: Records (Project PDF) ----------------
rec_card = card(pages["Records"], fill="both", expand=True)
label(rec_card, "Saved patient records (stored encrypted, shown decrypted to signed-in staff)", 12, NAVY, True).pack(anchor="w", pady=(0, 8))
records_box = packed(tk.Text(rec_card, font=("Consolas", 10), bg=LIGHT, fg=TEXT, relief="flat", padx=12, pady=10), fill="both", expand=True)

# ---------------- page 4: Tests (test data template) ----------------
test_card = card(pages["Tests"], fill="both", expand=True)
label(test_card, "Test cases from " + TEST_FILE + "  (add rows to the file to add tests)", 12, NAVY, True).pack(anchor="w")
button(test_card, "Run Test Cases", run_test_cases).pack(anchor="w", pady=(8, 8))
test_label = packed(label(test_card, "Press the button to run all test cases.", 11, TEAL_D, True), anchor="w", pady=(0, 8))
tests = packed(ttk.Treeview(test_card, columns=("ID", "Patient", "Symptoms", "Expected", "Actual", "Status"), show="headings"),
               fill="both", expand=True)
for column, width in zip(tests["columns"], (50, 100, 330, 190, 190, 70)):
    tests.heading(column, text=column); tests.column(column, width=width, anchor="w")
tests.tag_configure("pass", foreground=GREEN); tests.tag_configure("fail", foreground=RED)

root.mainloop()
