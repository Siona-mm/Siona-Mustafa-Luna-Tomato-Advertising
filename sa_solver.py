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
LAMBDA = float(os.environ.get("LAMBDA", 0.07))
T_START, T_END = float(os.environ.get("T0", 0.4)), float(os.environ.get("T1", 0.05))
ITERS = int(os.environ.get("ITERS", 3000000))
CHECK = int(os.environ.get("CHECK", 250000))
SEED = int(os.environ.get("SEED", 0))
CACHE = os.environ.get("CACHE", "candidates_step4_bad20_a1.npz")
START = os.environ.get("START", "empty")
w = 2 * TARGET - 1

if not os.path.exists(CACHE):
    sys.exit("Cache file not found: " + CACHE + " (run greedy_solver.py first, or set CACHE=...)")
if START == "saved" and not os.path.exists("best_x.npy"):
    sys.exit("START=saved needs best_x.npy")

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


lookup = {(int(o), float(p)): k for k, (o, p) in enumerate(zip(cand_orbit, cand_phase))}
chosen = []
if START == "saved":
    x0 = np.load("best_x.npy")
    for o in range(N):
        for j in range(int(round(x0[o]))):
            chosen.append(lookup[(o, float(x0[N + o * MAXPER + j]))])

cnt = np.zeros(NS, dtype=np.int32)
used = np.zeros(N, dtype=int)
for k in chosen:
    cnt[cover(k)] += 1
    used[cand_orbit[k]] += 1
wrong = float(np.sum(np.abs((cnt > 0) - TARGET)))
print("start:", len(chosen), "spacecraft, wrong", int(wrong))


def energy(n, wr):
    return n + LAMBDA * max(0.0, wr - LIMIT)


def add(k):
    global wrong
    c = cover(k)
    wrong += float(-np.sum(w[c][cnt[c] == 0]))
    cnt[c] += 1
    used[cand_orbit[k]] += 1
    chosen.append(k)


def remove(pos):
    global wrong
    k = chosen[pos]
    chosen[pos] = chosen[-1]
    chosen.pop()
    c = cover(k)
    cnt[c] -= 1
    wrong += float(np.sum(w[c][cnt[c] == 0]))
    used[cand_orbit[k]] -= 1
    return k


def removal_delta(pos):
    c = cover(chosen[pos])
    return float(np.sum(w[c][cnt[c] == 1]))


def repaired_copy():
    global wrong
    saved = (cnt.copy(), used.copy(), list(chosen), wrong)
    result = None
    for _ in range(60):
        if wrong <= LIMIT:
            break
        v = w * (cnt == 0).astype(np.float32)
        g = np.add.reduceat(v[idx], offs[:-1])
        g[used[cand_orbit] >= MAXPER] = -1e9
        k = int(np.argmax(g))
        if g[k] <= 0:
            break
        add(k)
    if wrong <= LIMIT:
        while chosen:
            deltas = [removal_delta(p) for p in range(len(chosen))]
            m = int(np.argmin(deltas))
            if wrong + deltas[m] > LIMIT:
                break
            remove(m)
        result = list(chosen)
    cnt[:] = saved[0]
    used[:] = saved[1]
    chosen[:] = saved[2]
    wrong = saved[3]
    return result


rng = np.random.default_rng(SEED)
best_chosen = list(chosen) if wrong <= LIMIT else None
best_n = len(chosen) if wrong <= LIMIT else 10**9
t0 = time.time()
accepted = 0


def checkpoint(it, T):
    global best_n, best_chosen
    if wrong <= LIMIT:
        cand = list(chosen)
    else:
        cand = repaired_copy()
    if cand is not None and len(cand) < best_n:
        best_n, best_chosen = len(cand), cand
        print(f"iter {it}: {best_n} spacecraft  ({round(time.time() - t0)}s, T={T:.2f})")


for it in range(ITERS):
    T = T_START * (T_END / T_START) ** (it / ITERS)
    e_old = energy(len(chosen), wrong)
    r = rng.random()
    undo = []

    if r < 0.30 and chosen:
        pos = int(rng.integers(len(chosen)))
        k = remove(pos)
        undo = [("add", k)]
    elif r < 0.60:
        missing = np.nonzero((TARGET > 0.5) & (cnt == 0))[0]
        if len(missing) == 0:
            continue
        s = int(rng.choice(missing))
        cs = covering(s)
        k = int(cs[rng.integers(len(cs))])
        if used[cand_orbit[k]] >= MAXPER:
            continue
        add(k)
        undo = [("remove", len(chosen) - 1)]
    elif chosen:
        pos = int(rng.integers(len(chosen)))
        j = chosen[pos]
        c = cover(j)
        black = c[TARGET[c] > 0.5]
        if len(black) == 0:
            continue
        s = int(black[rng.integers(len(black))])
        cs = covering(s)
        k = int(cs[rng.integers(len(cs))])
        if k == j:
            continue
        remove(pos)
        if used[cand_orbit[k]] >= MAXPER:
            add(j)
            continue
        add(k)
        undo = [("remove", len(chosen) - 1), ("add", j)]
    else:
        continue

    e_new = energy(len(chosen), wrong)
    if e_new <= e_old or rng.random() < np.exp((e_old - e_new) / T):
        accepted += 1
        if wrong <= LIMIT and len(chosen) < best_n:
            best_n, best_chosen = len(chosen), list(chosen)
            print(f"iter {it}: {best_n} spacecraft, wrong {int(wrong)}  ({round(time.time() - t0)}s, T={T:.2f})")
    else:
        for op, v in undo:
            if op == "add":
                add(v)
            else:
                remove(v)

    if it > 0 and it % CHECK == 0:
        checkpoint(it, T)

checkpoint(ITERS, T_END)
print("finished", ITERS, "iterations in", round(time.time() - t0), "seconds, accepted", accepted)

if best_chosen is None:
    sys.exit("no feasible solution found")

x = np.zeros(N + N * MAXPER)
count = np.zeros(N, dtype=int)
for k in best_chosen:
    o, ph = int(cand_orbit[k]), float(cand_phase[k])
    x[N + o * MAXPER + count[o]] = ph
    count[o] += 1
    x[o] = count[o]
obj, num_selected, mse = udp.fitness(x, postprocess=True)
print("official score:", num_selected, "spacecraft, MSE", mse, "feasible:", mse <= 0.05)

np.save(f"sa_result_seed{SEED}.npy", x)
print("saved", f"sa_result_seed{SEED}.npy")
if os.path.exists("best_x.npy"):
    _, n_old, mse_old = udp.fitness(np.load("best_x.npy"), postprocess=True)
    if mse <= 0.05 and (mse_old > 0.05 or num_selected < n_old):
        np.save("best_x.npy", x)
        print("better than best_x.npy: replaced it")
    else:
        print("best_x.npy stays:", n_old, "spacecraft")