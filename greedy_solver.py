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
U = udp.width
DT = udp.dt
SPW = int(round(U / DT))
DAY_PER_ND = udp.TU / 86400.0
STEP = int(os.environ.get("STEP", 2))
MAX_BAD = 20
LIMIT = 134
TIME_LIMIT = int(os.environ.get("TIME_LIMIT", 600))
w = 2 * TARGET - 1
ALIGN2 = int(os.environ.get("ALIGN2", 1))
CACHE = f"candidates_step{STEP}_bad{MAX_BAD}_a{ALIGN2}.npz"


def window(centre, f):
    return udp._repeating_box_window(udp.t[None, :], centre[:, None], f)


if os.path.exists(CACHE):
    data = np.load(CACHE)
    cand_orbit, cand_phase, idx, offs = data["o"], data["p"], data["i"], data["f"]
    print("loaded", len(cand_orbit), "candidates from", CACHE)
else:
    csum = np.concatenate([[0], np.cumsum(TARGET)])
    starts = np.array([s for s in range(0, NS - SPW + 1, STEP)
                       if csum[s + SPW] - csum[s] == SPW])
    centre_nd = (starts + (SPW - 1) / 2.0) * DT / DAY_PER_ND
    print("box positions inside black runs:", len(starts))

    nd_, nl_ = udp.num_dro, udp.num_lyap
    cand_orbit, cand_phase, idx_parts, lengths = [], [], [], []
    t0 = time.time()
    for o in range(N):
        if o < nd_:
            f1, f2 = udp.frequencies_dro[o], None
        elif o < nd_ + nl_:
            i = o - nd_
            f1, f2 = udp.frequencies_lyap[i], udp.frequencies_lyap[udp.num_lyap + i]
        else:
            i = o - nd_ - nl_
            f1, f2 = udp.frequencies_axial[i], udp.frequencies_axial[udp.num_axial + i]

        P1 = 1.0 / f1
        ph1 = (2 * np.pi * (1.0 - (centre_nd / P1) % 1.0)) % (2 * np.pi)
        phase_sets = [ph1]
        if f2 is not None and ALIGN2:
            r = (centre_nd * f2) % 1.0
            ph2 = (r[:, None] + np.arange(3, 10)[None, :] - np.pi).ravel()
            phase_sets.append(ph2[(ph2 >= 0) & (ph2 < 2 * np.pi)])
        for ph_all in phase_sets:
            for a in range(0, len(ph_all), 600):
                ph = ph_all[a:a + 600]
                sig = window((2 * np.pi - ph) / (2 * np.pi) / f1, f1)
                if f2 is not None:
                    sig = np.clip(sig + window((ph + np.pi) / f2, f2), 0, 1)
                sig = sig > 0.5

                good = sig @ TARGET
                bad = sig @ (1 - TARGET)
                ok = (good - bad > 0) & (bad <= MAX_BAD)
                for r_ in np.nonzero(ok)[0]:
                    covered = np.nonzero(sig[r_])[0].astype(np.int16)
                    cand_orbit.append(o)
                    cand_phase.append(float(ph[r_]))
                    idx_parts.append(covered)
                    lengths.append(len(covered))

    cand_orbit = np.array(cand_orbit)
    cand_phase = np.array(cand_phase)
    idx = np.concatenate(idx_parts)
    offs = np.concatenate([[0], np.cumsum(lengths)]).astype(np.int64)
    np.savez(CACHE, o=cand_orbit, p=cand_phase, i=idx, f=offs)
    print("candidate stamps kept:", len(cand_orbit), "| built in", round(time.time() - t0), "seconds")


def gains(v):
    return np.add.reduceat(v[idx], offs[:-1])


def cover(j):
    return idx[offs[j]:offs[j + 1]].astype(np.int64)


def wrong_of(c):
    return float(np.sum(np.abs((c > 0).astype(np.float32) - TARGET)))


rng = np.random.default_rng(0)
t_start = time.time()


def out_of_time():
    return time.time() - t_start > TIME_LIMIT


def add_c(s, k):
    s["cnt"][cover(k)] += 1
    s["used"][cand_orbit[k]] += 1
    s["chosen"].append(k)


def del_c(s, j):
    s["cnt"][cover(j)] -= 1
    s["used"][cand_orbit[j]] -= 1
    s["chosen"].remove(j)


def removal_delta(s, j):
    c = cover(j)
    return float(np.sum(w[c][s["cnt"][c] == 1]))


def best_add(cnt, used):
    g = gains(w * (cnt == 0).astype(np.float32))
    g[used[cand_orbit] >= MAXPER] = -1e9
    k = int(np.argmax(g))
    return k, float(g[k])


def fill(s):
    for _ in range(3000):
        changed = False
        k, g = best_add(s["cnt"], s["used"])
        if g > 0:
            add_c(s, k)
            changed = True
        if s["chosen"]:
            deltas = [removal_delta(s, j) for j in s["chosen"]]
            m = int(np.argmin(deltas))
            if deltas[m] < 0:
                del_c(s, s["chosen"][m])
                changed = True
        if not changed:
            break


def prune(s):
    while s["chosen"] and wrong_of(s["cnt"]) <= LIMIT:
        deltas = [removal_delta(s, j) for j in s["chosen"]]
        m = int(np.argmin(deltas))
        if wrong_of(s["cnt"]) + deltas[m] > LIMIT:
            break
        del_c(s, s["chosen"][m])


def swaps(s):
    improved = False
    for pos in range(len(s["chosen"])):
        if out_of_time():
            break
        j = s["chosen"][pos]
        tmp = s["cnt"].copy()
        tmp[cover(j)] -= 1
        u = s["used"].copy()
        u[cand_orbit[j]] -= 1
        k, g = best_add(tmp, u)
        if k != j and wrong_of(tmp) - g < wrong_of(s["cnt"]) - 0.5:
            del_c(s, j)
            add_c(s, k)
            s["chosen"].insert(pos, s["chosen"].pop())
            improved = True
    return improved


def pairs(s):
    ch = list(s["chosen"])
    for a in range(len(ch)):
        for b in range(a + 1, len(ch)):
            if out_of_time():
                return False
            tmp = s["cnt"].copy()
            tmp[cover(ch[a])] -= 1
            tmp[cover(ch[b])] -= 1
            u = s["used"].copy()
            u[cand_orbit[ch[a]]] -= 1
            u[cand_orbit[ch[b]]] -= 1
            k, g = best_add(tmp, u)
            if wrong_of(tmp) - g <= LIMIT:
                del_c(s, ch[a])
                del_c(s, ch[b])
                add_c(s, k)
                return True
    return False


def local_search(s):
    while not out_of_time():
        improved = swaps(s)
        prune(s)
        if improved:
            continue
        if pairs(s):
            continue
        break


def score(s):
    wr = wrong_of(s["cnt"])
    return (0 if wr <= LIMIT else 1, len(s["chosen"]) if wr <= LIMIT else wr, wr)


def copy_state(s):
    return {"cnt": s["cnt"].copy(), "used": s["used"].copy(), "chosen": list(s["chosen"])}


cur = {"cnt": np.zeros(NS, dtype=np.int32), "used": np.zeros(N, dtype=int), "chosen": []}
fill(cur)
prune(cur)
print("greedy + prune:", len(cur["chosen"]), "spacecraft, wrong", int(wrong_of(cur["cnt"])))
local_search(cur)
best = copy_state(cur)
print("local search:", len(best["chosen"]), "spacecraft, wrong", int(wrong_of(best["cnt"])), f"({round(time.time() - t_start)}s)")

rounds = 0
while not out_of_time():
    rounds += 1
    trial = copy_state(best)
    kick = int(rng.integers(2, 6))
    for j in rng.choice(trial["chosen"], size=min(kick, len(trial["chosen"])), replace=False):
        del_c(trial, int(j))
    fill(trial)
    prune(trial)
    local_search(trial)
    if score(trial) < score(best):
        best = trial
        print(f"round {rounds}: {len(best['chosen'])} spacecraft, wrong {int(wrong_of(best['cnt']))} ({round(time.time() - t_start)}s)")

chosen = best["chosen"]
x = np.zeros(N + N * MAXPER)
count = np.zeros(N, dtype=int)
for j in chosen:
    o, ph = int(cand_orbit[j]), float(cand_phase[j])
    x[N + o * MAXPER + count[o]] = ph
    count[o] += 1
    x[o] = count[o]
obj, num_selected, mse = udp.fitness(x, postprocess=True)
print("official score:", num_selected, "spacecraft, MSE", mse, "feasible:", mse <= 0.05)

keep_new = True
if os.path.exists("best_x.npy"):
    old = np.load("best_x.npy")
    _, n_old, mse_old = udp.fitness(old, postprocess=True)
    if mse_old <= 0.05 and (mse > 0.05 or n_old <= num_selected):
        keep_new = False
        print("kept the existing best_x.npy:", n_old, "spacecraft")
if keep_new:
    np.save("best_x.npy", x)
    print("saved best_x.npy")