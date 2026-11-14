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
STEP = 2
MAX_BAD = 20
LIMIT = 134
w = 2 * TARGET - 1

def window(centre, f):
    return udp._repeating_box_window(udp.t[None, :], centre[:, None], f)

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
    ph = (2 * np.pi * (1.0 - (centre_nd / P1) % 1.0)) % (2 * np.pi)
    sig = window((2 * np.pi - ph) / (2 * np.pi) / f1, f1)
    if f2 is not None:
        sig = np.clip(sig + window((ph + np.pi) / f2, f2), 0, 1)
    sig = sig > 0.5

    good = sig @ TARGET
    bad = sig @ (1 - TARGET)
    ok = (good - bad > 0) & (bad <= MAX_BAD)
    for r in np.nonzero(ok)[0]:
        covered = np.nonzero(sig[r])[0].astype(np.int16)
        cand_orbit.append(o)
        cand_phase.append(float(ph[r]))
        idx_parts.append(covered)
        lengths.append(len(covered))

cand_orbit = np.array(cand_orbit)
cand_phase = np.array(cand_phase)
idx = np.concatenate(idx_parts)
offs = np.concatenate([[0], np.cumsum(lengths)]).astype(np.int64)
C = len(cand_orbit)
print("candidate stamps kept:", C, "| built in", round(time.time() - t0), "seconds")

def gains(v):
    return np.add.reduceat(v[idx], offs[:-1])

def cover(j):
    return idx[offs[j]:offs[j + 1]].astype(np.int64)

cnt = np.zeros(NS, dtype=np.int32)
used = np.zeros(N, dtype=int)
chosen = []

def wrong_now():
    return float(np.sum(np.abs((cnt > 0).astype(np.float32) - TARGET)))

def removal_delta(j):
    c = cover(j)
    return float(np.sum(w[c][cnt[c] == 1]))

for rnd in range(3000):
    changed = False

    free = (cnt == 0).astype(np.float32)
    g = gains(w * free)
    g[used[cand_orbit] >= MAXPER] = -1e9
    k = int(np.argmax(g))
    if g[k] > 0:
        cnt[cover(k)] += 1
        used[cand_orbit[k]] += 1
        chosen.append(k)
        changed = True
        print(f"add    orbit {cand_orbit[k]:3d}  -> {len(chosen)} spacecraft, wrong {wrong_now():.0f}")

    if chosen:
        deltas = [removal_delta(j) for j in chosen]
        m = int(np.argmin(deltas))
        if deltas[m] < 0:
            j = chosen.pop(m)
            cnt[cover(j)] -= 1
            used[cand_orbit[j]] -= 1
            changed = True
            print(f"remove orbit {cand_orbit[j]:3d}  -> {len(chosen)} spacecraft, wrong {wrong_now():.0f}")

    if not changed:
        break

covered_now = cnt > 0
print("after add/remove:", len(chosen), "spacecraft, wrong", int(wrong_now()),
      "MSE", round(wrong_now() / NS, 4))
print("  black still missing:", int(np.sum(TARGET * ~covered_now)),
      "| white painted by mistake:", int(np.sum((1 - TARGET) * covered_now)))

while wrong_now() <= LIMIT and chosen:
    deltas = [removal_delta(j) for j in chosen]
    m = int(np.argmin(deltas))
    if wrong_now() + deltas[m] > LIMIT:
        break
    j = chosen.pop(m)
    cnt[cover(j)] -= 1
    used[cand_orbit[j]] -= 1
    print(f"prune  orbit {cand_orbit[j]:3d}  -> {len(chosen)} spacecraft, wrong {wrong_now():.0f}")

x = np.zeros(N + N * MAXPER)
count = np.zeros(N, dtype=int)
for j in chosen:
    o, ph = int(cand_orbit[j]), float(cand_phase[j])
    x[N + o * MAXPER + count[o]] = ph
    count[o] += 1
    x[o] = count[o]
obj, num_selected, mse = udp.fitness(x, postprocess=True)
print("official score:", num_selected, "spacecraft, MSE", mse, "feasible:", mse <= 0.05)
np.save("best_x.npy", x)