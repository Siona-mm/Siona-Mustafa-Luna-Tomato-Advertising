import os
import sys
import time
import numpy as np

sys.path.insert(0, "data")
from lta_udp import udp

N = udp.num_orbits
MAXPER = udp.max_per_orbit
TARGET = udp.target_signal.astype(np.float32)
NS = len(TARGET)
LIMIT = 134
POP = int(os.environ.get("POP", 40))
TIME_LIMIT = int(os.environ.get("TIME_LIMIT", 600))
SEED = int(os.environ.get("SEED", 0))
CACHE = os.environ.get("CACHE", "candidates_step4_bad20_a1.npz")
w = 2 * TARGET - 1
BLACK = TARGET > 0.5

if not os.path.exists(CACHE):
    sys.exit("Cache file not found: " + CACHE + " (run greedy_solver.py first, or set CACHE=...)")

data = np.load(CACHE)
cand_orbit, cand_phase, idx, offs = data["o"], data["p"], data["i"], data["f"]
C = len(cand_orbit)
lengths = np.diff(offs)
idx = idx.astype(np.int64)
print("loaded", C, "candidates")

entry_cand = np.repeat(np.arange(C), lengths)
order = np.argsort(idx, kind="stable")
inv_cand = entry_cand[order].astype(np.int32)
inv_start = np.concatenate([[0], np.cumsum(np.bincount(idx, minlength=NS))])
del entry_cand, order


def cover(j):
    return idx[offs[j]:offs[j + 1]]


def covering(s):
    return inv_cand[inv_start[s]:inv_start[s + 1]]


def new_ind():
    return {
        "chosen": [],
        "cnt": np.zeros(NS, dtype=np.int32),
        "used": np.zeros(N, dtype=int),
        "wrong": float(BLACK.sum()),
    }


def copy_ind(ind):
    return {
        "chosen": list(ind["chosen"]),
        "cnt": ind["cnt"].copy(),
        "used": ind["used"].copy(),
        "wrong": ind["wrong"],
    }


def add(ind, k):
    c = cover(k)
    ind["wrong"] -= float(np.sum(w[c][ind["cnt"][c] == 0]))
    ind["cnt"][c] += 1
    ind["used"][cand_orbit[k]] += 1
    ind["chosen"].append(k)


def remove(ind, k):
    c = cover(k)
    ind["cnt"][c] -= 1
    ind["wrong"] += float(np.sum(w[c][ind["cnt"][c] == 0]))
    ind["used"][cand_orbit[k]] -= 1
    ind["chosen"].remove(k)


def removal_delta(ind, k):
    c = cover(k)
    return float(np.sum(w[c][ind["cnt"][c] == 1]))


def smart_add(ind, rng, m=8, tries=20):
    cnt = ind["cnt"]
    for _ in range(tries):
        missing = np.nonzero(BLACK & (cnt == 0))[0]
        if len(missing) == 0:
            return False
        s = int(missing[rng.integers(len(missing))])
        cs = covering(s)
        best, best_gain = -1, 0.0
        for k in cs[rng.integers(len(cs), size=m)]:
            k = int(k)
            if ind["used"][cand_orbit[k]] >= MAXPER:
                continue
            c = cover(k)
            g = float(np.sum(w[c][cnt[c] == 0]))
            if g > best_gain:
                best, best_gain = k, g
        if best >= 0:
            add(ind, best)
            return True
    return False


def repair(ind, rng):
    for _ in range(300):
        if ind["wrong"] <= LIMIT or not smart_add(ind, rng):
            break


def prune(ind, rng):
    changed = True
    while changed:
        changed = False
        order = list(ind["chosen"])
        rng.shuffle(order)
        for k in order:
            d = removal_delta(ind, k)
            if ind["wrong"] + d <= LIMIT or d < 0:
                remove(ind, k)
                changed = True


def improve(ind, rng, trials=8):
    for _ in range(trials):
        if not ind["chosen"]:
            return
        k = ind["chosen"][int(rng.integers(len(ind["chosen"])))]
        before = ind["wrong"]
        saved = copy_ind(ind)
        remove(ind, k)
        if smart_add(ind, rng, m=24) and ind["wrong"] < before:
            continue
        ind.update(saved)


def finish(ind, rng):
    repair(ind, rng)
    prune(ind, rng)
    improve(ind, rng)
    prune(ind, rng)


def random_individual(rng):
    ind = new_ind()
    finish(ind, rng)
    return ind


def crossover(a, b, rng):
    child = new_ind()
    pool = list(set(a["chosen"]) | set(b["chosen"]))
    rng.shuffle(pool)
    for k in pool:
        if child["used"][cand_orbit[k]] < MAXPER:
            add(child, k)
    finish(child, rng)
    return child


def mutate(ind, rng, kmax=5):
    child = copy_ind(ind)
    r = int(rng.integers(1, kmax))
    if child["chosen"]:
        for k in rng.choice(child["chosen"], size=min(r, len(child["chosen"])), replace=False):
            remove(child, int(k))
    finish(child, rng)
    return child


def key(ind):
    if ind["wrong"] <= LIMIT:
        return (0, len(ind["chosen"]), ind["wrong"])
    return (1, ind["wrong"], len(ind["chosen"]))


def tournament(pop, rng, size=3):
    picks = [pop[int(i)] for i in rng.integers(len(pop), size=size)]
    return min(picks, key=key)


rng = np.random.default_rng(SEED)
t0 = time.time()
pop = [random_individual(rng) for _ in range(POP)]
pop.sort(key=key)
best = pop[0]
sizes = [len(p["chosen"]) for p in pop]
print(f"start: best {key(best)}, population sizes {min(sizes)}-{max(sizes)} ({round(time.time() - t0)}s)")

gen = 0
last_gain = 0
last_print = time.time()
while time.time() - t0 < TIME_LIMIT:
    gen += 1
    children = []
    for _ in range(POP):
        if rng.random() < 0.7:
            child = crossover(tournament(pop, rng), tournament(pop, rng), rng)
            if rng.random() < 0.3:
                child = mutate(child, rng)
        else:
            child = mutate(tournament(pop, rng), rng)
        children.append(child)
    for _ in range(2):
        children.append(random_individual(rng))

    seen = set()
    nxt = []
    for ind in sorted(pop + children, key=key):
        sig = tuple(sorted(ind["chosen"]))
        if sig in seen:
            continue
        seen.add(sig)
        nxt.append(ind)
        if len(nxt) == POP:
            break
    pop = nxt

    if gen - last_gain > 120:
        keep = pop[:POP // 4]
        fresh = [mutate(pop[int(rng.integers(len(pop)))], rng, kmax=12) for _ in range(POP - len(keep) - 4)]
        fresh += [random_individual(rng) for _ in range(4)]
        pop = sorted(keep + fresh, key=key)
        last_gain = gen
        print(f"  gen {gen}: stagnation, refreshed the population")

    if key(pop[0]) < key(best):
        best = pop[0]
        last_gain = gen
        print(f"gen {gen}: {len(best['chosen'])} spacecraft, wrong {int(best['wrong'])} ({round(time.time() - t0)}s)")
    if time.time() - last_print > 30:
        last_print = time.time()
        sizes = [len(p["chosen"]) for p in pop]
        print(f"  gen {gen}, best {len(best['chosen'])}, population {min(sizes)}-{max(sizes)} ({round(time.time() - t0)}s)")

print("finished", gen, "generations in", round(time.time() - t0), "seconds")

if best["wrong"] > LIMIT:
    sys.exit("no feasible solution found")

x = np.zeros(N + N * MAXPER)
count = np.zeros(N, dtype=int)
for k in best["chosen"]:
    o, ph = int(cand_orbit[k]), float(cand_phase[k])
    x[N + o * MAXPER + count[o]] = ph
    count[o] += 1
    x[o] = count[o]
obj, num_selected, mse = udp.fitness(x, postprocess=True)
print("official score:", num_selected, "spacecraft, MSE", mse, "feasible:", mse <= 0.05)

np.save(f"ga_result_seed{SEED}.npy", x)
print("saved", f"ga_result_seed{SEED}.npy")
if os.path.exists("best_x.npy"):
    _, n_old, mse_old = udp.fitness(np.load("best_x.npy"), postprocess=True)
    if mse <= 0.05 and (mse_old > 0.05 or num_selected < n_old):
        np.save("best_x.npy", x)
        print("better than best_x.npy: replaced it")
    else:
        print("best_x.npy stays:", n_old, "spacecraft")