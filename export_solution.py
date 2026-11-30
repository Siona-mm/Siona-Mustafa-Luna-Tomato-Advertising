import json
import os
import sys
import numpy as np

sys.path.insert(0, "data")
from lta_udp import udp

SRC = sys.argv[1] if len(sys.argv) > 1 else "best_x.npy"
OUT = os.path.join("web", "public", "solution.json")

N = udp.num_orbits
MAXPER = udp.max_per_orbit
ND, NL = udp.num_dro, udp.num_lyap
TARGET = udp.target_signal
x = np.load(SRC)


def spacecraft_signal(o, ph):
    if o < ND:
        f = udp.frequencies_dro[o]
        return udp._repeating_box_window(udp.t, (2 * np.pi - ph) / (2 * np.pi) / f, f)
    if o < ND + NL:
        i, F, n = o - ND, udp.frequencies_lyap, udp.num_lyap
    else:
        i, F, n = o - ND - NL, udp.frequencies_axial, udp.num_axial
    train1 = udp._repeating_box_window(udp.t, (2 * np.pi - ph) / (2 * np.pi) / F[i], F[i])
    train2 = udp._repeating_box_window(udp.t, (ph + np.pi) / F[n + i], F[n + i])
    return np.clip(train1 + train2, 0, 1)


def runs(on):
    padded = np.concatenate([[0], on.astype(int), [0]])
    d = np.diff(padded)
    return [[int(a), int(b)] for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])]


def family_of(o):
    if o < ND:
        return "DRO", o, udp.db_dro[o][6]
    if o < ND + NL:
        return "Lyapunov", o - ND, udp.db_lyap[o - ND][6]
    return "Axial", o - ND - NL, udp.db_axial[o - ND - NL][6]


black = TARGET > 0.5
craft = []
total = np.zeros(len(TARGET))
for o in range(N):
    for j in range(int(round(x[o]))):
        ph = float(x[N + o * MAXPER + j])
        sig = spacecraft_signal(o, ph)
        on = sig > 0.5
        total += sig
        fam, local, period_rad = family_of(o)
        craft.append({
            "family": fam,
            "orbit": int(local),
            "global_orbit": int(o),
            "phase": round(ph, 4),
            "period_days": round(float(period_rad / (2 * np.pi) * udp.synodic_period), 3),
            "runs": runs(on),
            "boxes": len(runs(on)),
            "black": int(np.sum(on & black)),
            "white": int(np.sum(on & ~black)),
        })

rec = np.clip(total, 0, 1)
mse_mine = float(np.mean((rec - TARGET) ** 2))
_, num_selected, mse_official = udp.fitness(x, postprocess=True)
print("spacecraft:", len(craft), "| official:", num_selected)
print("MSE rebuilt:", mse_mine, "| official:", mse_official)
if abs(mse_mine - mse_official) > 1e-9:
    print("WARNING: the rebuilt signal does not match udp.fitness")

data = {
    "message": udp.message.strip(),
    "morse": udp.message_to_morse_string(udp.message),
    "n": int(len(TARGET)),
    "dt": float(udp.dt),
    "days": float(len(TARGET) * udp.dt),
    "synodic": float(udp.synodic_period),
    "limit": 0.05,
    "official": {"spacecraft": int(num_selected), "mse": float(mse_official)},
    "target_runs": runs(black),
    "craft": craft,
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    json.dump(data, f)
print("wrote", OUT, "|", round(os.path.getsize(OUT) / 1024), "KB")
