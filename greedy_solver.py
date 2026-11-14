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



def spacecraft_signal(o, ph):
    nd, nl = udp.num_dro, udp.num_lyap
    if o < nd:
        f = udp.frequencies_dro[o]
        return udp._repeating_box_window(udp.t, (2*np.pi - ph)/(2*np.pi)/f, f)
    if o < nd + nl:
        i, F, n = o - nd, udp.frequencies_lyap, udp.num_lyap
    else:
        i, F, n = o - nd - nl, udp.frequencies_axial, udp.num_axial
    train1 = udp._repeating_box_window(udp.t, (2*np.pi - ph)/(2*np.pi)/F[i], F[i])
    train2 = udp._repeating_box_window(udp.t, (ph + np.pi)/F[n + i], F[n + i])
    return np.clip(train1 + train2, 0, 1)



def first_train_period(o):
    nd, nl = udp.num_dro, udp.num_lyap
    if o < nd:
        f = udp.frequencies_dro[o]
    elif o < nd + nl:
        f = udp.frequencies_lyap[o - nd]
    else:
        f = udp.frequencies_axial[o - nd - nl]
    return 1.0 / f



black_slots = [k for k in range(NS // SPW) if TARGET[k * SPW] > 0.5]
slot_centre_days = np.array([k * U + (SPW - 1) / 2 * DT for k in black_slots])
slot_centre_nd = slot_centre_days / DAY_PER_ND

t0 = time.time()
cand_orbit, cand_phase = [], []
for o in range(N):
    P = first_train_period(o)
    frac = (slot_centre_nd / P) % 1.0                    
    phases = (2 * np.pi * (1.0 - frac)) % (2 * np.pi)    
    for ph in phases:
        cand_orbit.append(o)
        cand_phase.append(float(ph))
cand_orbit = np.array(cand_orbit)
cand_phase = np.array(cand_phase)
print("black slots:", len(black_slots), "| candidates:", len(cand_orbit))

S = np.zeros((len(cand_orbit), NS), dtype=np.uint8)     
for c in range(len(cand_orbit)):
    S[c] = spacecraft_signal(cand_orbit[c], cand_phase[c]) > 0.5
print("built candidate signals in", round(time.time() - t0), "seconds")



def matvec(S, v, chunk=4000):
    out = np.empty(S.shape[0], dtype=np.float32)
    for a in range(0, S.shape[0], chunk):
        out[a:a + chunk] = S[a:a + chunk].astype(np.float32) @ v
    return out



w = 2 * TARGET - 1                               
alone = matvec(S, w)
keep = alone > 0
S, cand_orbit, cand_phase = S[keep], cand_orbit[keep], cand_phase[keep]
print("candidates that help alone:", len(cand_orbit))



cnt = np.zeros(NS, dtype=np.float32)      
used = np.zeros(N, dtype=int)            
chosen = []                               


def wrong_now():
    return float(np.sum(np.abs((cnt > 0).astype(np.float32) - TARGET)))


def removal_delta(j):
   
    only_j = (S[j] > 0) & (cnt == 1)
    return float(np.sum(w[only_j]))


for rnd in range(2000):
    changed = False

    free = (cnt == 0).astype(np.float32)
    gain = matvec(S, w * free)
    gain[used[cand_orbit] >= MAXPER] = -1e9
    k = int(np.argmax(gain))
    if gain[k] > 0:
        cnt += S[k]
        used[cand_orbit[k]] += 1
        chosen.append(k)
        changed = True
        print(f"add    orbit {cand_orbit[k]:3d}  -> {len(chosen)} spacecraft, wrong {wrong_now():.0f}")

    if chosen:
        deltas = [removal_delta(j) for j in chosen]
        m = int(np.argmin(deltas))
        if deltas[m] < 0:
            j = chosen.pop(m)
            cnt -= S[j]
            used[cand_orbit[j]] -= 1
            changed = True
            print(f"remove orbit {cand_orbit[j]:3d}  -> {len(chosen)} spacecraft, wrong {wrong_now():.0f}")

    if not changed:
        break

print("after add/remove:", len(chosen), "spacecraft, wrong", int(wrong_now()),
      "MSE", round(wrong_now() / NS, 4))



LIMIT = 134                              
while wrong_now() <= LIMIT and chosen:
    deltas = [removal_delta(j) for j in chosen]
    m = int(np.argmin(deltas))
    if wrong_now() + deltas[m] > LIMIT:
        break
    j = chosen.pop(m)
    cnt -= S[j]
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