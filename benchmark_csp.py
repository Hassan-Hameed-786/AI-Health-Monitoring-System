# Performance test for the treatment-schedule CSP solver.          run:  python benchmark_csp.py
# Compares the app's solver (backtracking + MRV + forward checking) with forward checking alone and plain backtracking,
# on the real schedule, the same tasks in reverse order, and an impossible case (4 doses 6 h apart between 08:00 and 22:00).
import time, itertools, platform
src = open("health_monitoring_ai.py", encoding="utf-8").read()
exec(src[:src.index("# ============ PROJECT PDF : SECURITY")])   # load the KB + CSP functions only (no GUI window)

def plain_backtracking(assignment, domains, stats):       # no MRV, no forward checking
    if len(assignment) == len(domains): return assignment
    var = next(v for v in domains if v not in assignment)  # next variable in the listed order
    for value in domains[var]:
        stats["tried"] += 1
        if all(allowed(var, value, v, x) for v, x in assignment.items()):   # check only against tasks already placed
            result = plain_backtracking({**assignment, var: value}, domains, stats)
            if result: return result
    return None

def forward_checking_only(assignment, domains, stats):    # forward checking, but no MRV
    if len(assignment) == len(domains): return assignment
    unassigned = [v for v in domains if v not in assignment]
    var = unassigned[0]                                    # next variable in the listed order
    for value in domains[var]:
        stats["tried"] += 1
        pruned = {v: [y for y in domains[v] if allowed(var, value, v, y)] for v in unassigned if v != var}
        if all(pruned.values()):
            result = forward_checking_only({**assignment, var: value}, {**domains, **pruned}, stats)
            if result: return result
    return None

def is_valid(solution, domains):                          # every value in its domain + every pair of tasks allowed
    return solution is not None and all(solution[v] in domains[v] for v in domains) and \
        all(allowed(a, solution[a], b, solution[b]) for a, b in itertools.combinations(domains, 2))

def measure(solver, domains, runs):                       # values tried (search effort) + average time per solve
    stats = {"tried": 0, "order": []}
    solution = solver({}, domains, stats)
    start = time.perf_counter()
    for _ in range(runs): solver({}, domains, {"tried": 0, "order": []})
    return stats["tried"], (time.perf_counter() - start) / runs * 1000, solution

PROBLEMS = {"Real schedule": DOMAINS,
            "Real schedule, tasks in reverse order": dict(reversed(list(DOMAINS.items()))),
            "Impossible: 4 doses 6 h apart": {**DOMAINS, "Dose 4": SLOTS}}
SOLVERS = {"Backtracking + MRV + forward checking (app)": backtrack,
           "Backtracking + forward checking (no MRV)": forward_checking_only,
           "Plain backtracking": plain_backtracking}
print("Python", platform.python_version())
for name, domains in PROBLEMS.items():
    size = 1
    for d in domains.values(): size *= len(d)
    print(f"\n{name}: {len(domains)} tasks, {size:,} possible assignments")
    for solver_name, solver in SOLVERS.items():
        tried, ms, solution = measure(solver, domains, 500)
        result = "valid schedule" if is_valid(solution, domains) else "no solution (correct)" if solution is None else "INVALID"
        print(f"  {solver_name:44s} {tried:4d} values tried  {ms:6.2f} ms per solve  {result}")
