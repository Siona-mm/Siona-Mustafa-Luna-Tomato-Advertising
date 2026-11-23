import os
import sys
import time
import numpy as np
import scipy.sparse as sp
from scipy.optimize import linprog

sys.path.insert(0, "data")
from lta_udp import udp

CACHE = sys.argv[1] if len(sys.argv) > 1 else "candidates_step2_bad20.npz"
TARGET = udp.target_signal.astype(np.float32)
NS = len(TARGET)
N = udp.num_orbits
MAXPER = udp.max_per_orbit
MAX_MISSING = 135

data = np.load(CACHE)
cand_orbit, idx, offs = data["o"], data["i"].astype(np.int64), data["f"]
C = len(cand_orbit)
cand_of = np.repeat(np.arange(C), np.diff(offs))
print("candidates:", C)

black = np.nonzero(TARGET > 0.5)[0]
B = len(black)
black_pos = -np.ones(NS, dtype=np.int64)
black_pos[black] = np.arange(B)
is_black = TARGET[idx] > 0.5
rows = black_pos[idx[is_black]]
cols = cand_of[is_black]

nvar = C + B
cover_rows = sp.coo_matrix((-np.ones(len(rows)), (rows, cols)), shape=(B, nvar)) \
    + sp.coo_matrix((np.ones(B), (np.arange(B), C + np.arange(B))), shape=(B, nvar))
total_row = sp.coo_matrix((-np.ones(B), (np.zeros(B, dtype=int), C + np.arange(B))), shape=(1, nvar))
orbit_rows = sp.coo_matrix((np.ones(C), (cand_orbit, np.arange(C))), shape=(N, nvar))

A = sp.vstack([cover_rows, total_row, orbit_rows]).tocsr()
b = np.concatenate([np.zeros(B), [-(B - MAX_MISSING)], MAXPER * np.ones(N)])
cost = np.concatenate([np.ones(C), np.zeros(B)])
print("building done, solving (a few minutes)")

t0 = time.time()
res = linprog(cost, A_ub=A, b_ub=b, bounds=(0, 1), method="highs", options={"time_limit": 900})
print("solver:", res.message, "| time", round(time.time() - t0), "seconds")
if res.fun is None:
    sys.exit("no result")
bound = int(np.ceil(res.fun - 1e-6))
print("LP value:", round(res.fun, 2), "-> lower bound on spacecraft:", bound)

if os.path.exists("best_x.npy"):
    x = np.load("best_x.npy")
    best = int(np.round(x[:N]).sum())
    print("best solution found:", best, "spacecraft")
    print(f"for this candidate set the true minimum is between {bound} and {best}")