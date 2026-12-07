# Luna Tomato Advertising (SpOC 4)

Solvers for the ESA SpOC 4 challenge "Luna Tomato Advertising": greedy with local search, simulated annealing and a genetic algorithm, a linear programming lower bound, and a web viewer for the solution.

## Solution Result

<img width="1917" height="938" alt="image" src="https://github.com/user-attachments/assets/03426cf2-f87f-4d1f-9adb-ca3f1557a0f1" />


Best solution found: **32 spacecraft, MSE 0.0472 (feasible)**, checked with the official `udp.fitness`. For the candidate set used here, the true minimum lies between **25 and 32** spacecraft, so optimality is not proven.

## The problem

Each time a spacecraft passes between the Earth and the Moon, it dims the moonlight for a short moment. The task is to choose spacecraft orbits and phases so that the combined dimming pattern spells the Morse code of the message `" Tomatoes for sale "`.

- A solution is a vector of 779 selection counts (how many spacecraft on each orbit, 0 to 5) followed by 779 x 5 phases, in [0, 2*pi).
- Orbit order is 188 DRO, 291 Lyapunov, 300 Axial.
- A solution is feasible if the mean squared error (MSE) between the reconstructed signal and the target is at most 0.05.
- Among feasible solutions, fewer spacecraft is better.

## How the signal is built

This comes from reading `lta_udp.py`, not only from the challenge text.

- Every spacecraft produces a repeating **train of boxes**. A box is one width long (0.1036 days, 10 of the 2710 time samples). The spacing between boxes is the period of the orbit. The phase slides the whole train in time.
- A DRO spacecraft makes one train. A Lyapunov or Axial spacecraft makes two trains but counts as one spacecraft. The centre of the second train depends on `phase + pi`, so the two trains cannot be placed independently.
- The signal is the sum of all trains, clipped to [0, 1]. All amplitudes are forced to 1, so overlapping boxes add nothing.
- The score counts spacecraft (the sum of the selection counts), not boxes.

<img width="1500" height="812" alt="image" src="https://github.com/user-attachments/assets/7c3238c9-47e0-48f7-9fa7-7812a2de05e8" />

<img width="1501" height="815" alt="image" src="https://github.com/user-attachments/assets/dcece537-4c90-4b5a-a2d1-5cc19df5792d" />

<img width="1502" height="811" alt="image" src="https://github.com/user-attachments/assets/5a5e1e78-91e1-4c2d-9b7d-27d44be91b82" />

<img width="1502" height="922" alt="image" src="https://github.com/user-attachments/assets/1822b9be-6940-4c41-b0a1-276b2238bccc" />

##  The orbits in relation to Earth & Moon

<img width="1626" height="812" alt="image" src="https://github.com/user-attachments/assets/004dbbe9-8070-474c-b106-340879cef281" />

<img width="1625" height="813" alt="image" src="https://github.com/user-attachments/assets/7d52514c-7656-4dab-b4b5-c636bb087971" />

<img width="1630" height="817" alt="image" src="https://github.com/user-attachments/assets/27af413e-5b8d-4ba0-b008-230998b07ac4" />

<img width="1630" height="702" alt="image" src="https://github.com/user-attachments/assets/5670deef-6235-416b-ba72-aee5f6f6c981" />


## The target signal

- 2710 samples covering 28.07 days (a little longer than one synodic period of 27.85 days).
- 36 "on" runs: 18 dots (2 units long) and 18 dashes (5 units long), 126 units in total, which is 1260 samples (46.5% of the signal).
- The target is exactly 0/1 and so is the output, so every wrong sample costs 1. MSE <= 0.05 therefore means **at most 135 wrong samples out of 2710**, about 13 boxes of slack. The code uses 134 as a safe limit.

## Why it is hard

- Boxes can only be added, never partly removed. A box that lands in a gap paints a white sample wrongly, and that error is permanent unless the spacecraft is removed.
- No single train can fill a run: the shortest period is about 4.9 units, so a dash (5 units) needs boxes from at least 5 different trains.
- Short-period orbits tick regularly across the whole signal and mostly land in gaps. Long-period orbits give one freely placeable box.
- The error budget is small (135 samples), so almost every box must land inside a black run.

## Algorithm

The problem is treated as a covering problem: cover the black samples with as few "stamps" as possible. A stamp is one spacecraft on one orbit at one phase. The signal of a stamp is computed with the UDP's own box function, so it matches `udp.fitness` exactly.

### Candidate stamps

For every orbit, every box position that lies fully inside a black run is tried (a start every 4 samples, 241 positions). For each position the phase that puts a box exactly there is solved for directly, so phases are never searched blindly:

- for every orbit, the phase that aligns the **first train**;
- for Lyapunov and Axial orbits, also the phases that align the **second train** (several phases per position, because the second train's position wraps around as the phase changes).

A candidate is kept only if it helps when used alone (more black than white samples covered) and paints at most 20 white samples. This gives **670,880 candidates**, built in about 6 minutes. Each candidate is stored as the list of samples it covers, and all algorithms below work on this set.

### 1. Greedy + pruning + local search

1. **Greedy add.** Repeatedly add the candidate with the best gain, where gain = new black samples covered minus new white samples painted. At most 5 spacecraft per orbit are allowed.
2. **Remove.** Greedy cannot undo mistakes, so a chosen stamp is removed when the white samples only it paints outnumber the black samples only it covers. Adding and removing alternate until neither improves the error.
3. **Prune.** Once feasible, spacecraft are removed one at a time, always the one that increases the error least, while the error stays within 134 wrong samples.
4. **Local search.** A 1-for-1 swap replaces a chosen stamp by the best other candidate if that lowers the error, which creates room to prune more. A 2-for-1 swap removes two stamps and adds one if the result is still feasible, which lowers the spacecraft count by one.
5. **Iterated local search.** A few random stamps (2 to 5) are removed from the best solution, the solution is refilled, pruned and locally searched again, and the new solution is kept if it is better. This repeats until a time limit.

### 2. Simulated annealing

Starts from an empty solution (it can also start from the saved one) and runs 3 to 20 million iterations.

- **Reverse lookup.** An index built once maps every sample to the candidates that cover it, so a move can pick a random candidate for a missing black sample in constant time.
- **Soft-constraint energy.** `energy = spacecraft + 0.07 * (wrong samples above 134)`. Removing a spacecraft (-1) is allowed even if it adds a few errors, so the search can pass through slightly infeasible states.
- **Incremental updates and instant undo.** Only the samples a move touches are updated. Removing uses swap-and-pop (constant time), and a rejected move is undone immediately.
- **Three moves per iteration:** remove (30%), targeted add (30%), targeted 1-for-1 swap (40%).
- **Geometric cooling** from T = 0.4 to T = 0.05. A move that is better or equal is accepted; a worse move is accepted with probability exp(-increase / T).
- **Repair checkpoints.** Because the constraint is soft, a run can end slightly over the limit and never visit a feasible state. Every 250,000 iterations (and at the end), a copy of the current state is repaired by adding the best-gain stamps until it is feasible and then pruned. The best feasible result is kept; the search itself is not disturbed. Without repair, 2 of 3 seeds at 3 million iterations and 1 of 3 at 10 million produced no feasible solution. With repair, all 3 of 3 seeds at 3 million iterations did.

### 3. Genetic algorithm (comparison)

- Starts from 40 random solutions (no greedy), each built by repeatedly adding a good stamp for a missing black sample, then pruning.
- **Crossover** merges the stamps of two parents (tournament of 3) and prunes the union. **Mutation** removes 1 to 4 random stamps and repairs. Every child gets a swap-based local improvement.
- Duplicates are removed, the best 40 survive, and the population is refreshed after 120 generations without progress.

### 4. Linear programming lower bound

A relaxed version of the problem, where a spacecraft can be used fractionally, gives a lower bound on the number of spacecraft.

- **Variables:** a value from 0 to 1 for every candidate (how much of it is used) and for every black sample (whether it is covered).
- **Objective:** minimize the sum of the candidate values.
- **Constraints:** a sample counts as covered only up to the total value of the candidates covering it; at least (black samples - 135) are covered; per orbit, the sum of values is at most 5.
- Solved with HiGHS through `scipy`.

The bound ignores white errors, so it is an easier problem than the real one and is probably not tight. It also holds only for the candidate set, not for stamps outside it.

The final solution of every algorithm is scored with the official `udp.fitness` before it is saved.

## Results

| Solution | Spacecraft | MSE | Feasible |
|---|---|---|---|
| empty (no spacecraft) | 0 | 0.4649 | no |
| greedy + pruning (first candidate set, first train only) | 35 | 0.0494 | yes |
| greedy + pruning (final candidate set) | 34 | 0.0469 | yes |
| + local search and random restarts (15 min) | 34 | 0.0469 | yes (error lowered, count not) |
| genetic algorithm, 10 min (seeds 0 / 1) | 34 / 35 | 0.0476 / 0.0461 | yes |
| simulated annealing, no repair, 3M iterations (seeds 0 / 1 / 2) | 33 / none / none | 0.0494 | seeds 1, 2: no feasible solution |
| simulated annealing, no repair, 10M iterations (seeds 0 / 1 / 2) | 32 / 33 / none | 0.0494 | seed 2: no feasible solution |
| simulated annealing + repair, 3M iterations (seeds 0 / 1 / 2) | 33 / 33 / 34 | 0.0494 / 0.0483 / 0.0491 | yes |
| **simulated annealing + repair, 20M iterations (seed 3)** | **32** | **0.0472** | **yes** |
| LP lower bound (final candidate set) | at least 25 | | |

Notes from the experiments:
- One box fixes about 10 samples, so a single spacecraft barely changes the MSE.
- The first greedy version, which only added stamps and only used boxes aligned to black slots, got stuck at MSE 0.15 with 44 spacecraft. Allowing every box position inside a run, and allowing stamps to be removed, made the solution feasible.
- Local search and random restarts lowered the number of wrong samples (134 to about 127) but did not reduce the spacecraft count.
- A larger candidate set (a box start at every sample, up to 40 white samples per stamp, 483,836 candidates, first train only) gave a worse greedy start (43 spacecraft). Local search reached 38 after 5 minutes and 36 after 20 minutes.
- Adding the second-train alignment (and a start every 4 samples) improved the greedy result from 35 to 34. The two changes were made together, so their effects are not separated.
- Simulated annealing from an empty solution gave the best results (32), but without the repair step it was not reliable. The genetic algorithm matched greedy but did not beat it.
- The LP bound was 24.69 on the first candidate set (248,127 stamps) and **24.93 on the final one (670,880 stamps)**, so at least 25 spacecraft are needed for the candidate set. The minimum therefore lies between 25 and 32.

## Complexity

**Symbols.**

| Symbol | Meaning | Value in this project |
|---|---|---|
| o | orbits | 779 |
| p | box positions per orbit | 241 |
| m | time samples | 2,710 |
| n | candidate stamps | 670,880 |
| L | average samples covered by one candidate | 29.05 |
| k | spacecraft in a solution | 32 to 50 |
| I | annealing iterations | 3 million to 20 million |
| g, q | genetic algorithm generations, population size | about 2,500, 40 |

The candidate index stores n · L = 19,486,043 entries. L is small and does not grow with the problem, so n · L = O(n).

**Standard Big O.**

| Part | Time | Space |
|---|---|---|
| Candidate generation | O(o · p · m) | O(n · L) |
| Reverse index (sample → candidates) | O(n · L · log(n · L)) | O(n · L) |
| Greedy add / remove | O(k · n · L) = O(k · n) | O(n · L) |
| Pruning | O(k² · L) | O(m + o) |
| Local search, one pass (1-for-1 and 2-for-1 swaps) | O(k² · n · L) = O(k² · n) | O(n · L) |
| Iterated local search, one round | O(k² · n · L) = O(k² · n) | O(n · L) |
| Simulated annealing, per iteration | O(m) worst case (O(L) for remove and swap moves) | O(n · L + m + o) |
| Simulated annealing, total | O(I · m) | O(n · L + m + o) |
| Genetic algorithm, per child | O(k² · L + k · m + o) | O(n · L + q · (m + o)) |
| Genetic algorithm, total | O(g · q · (k² · L + k · m + o)) | O(n · L + q · (m + o)) |
| LP lower bound | polynomial (interior point) | O(n · L) |
| One `udp.fitness` call | O(m · o) | O(m · o) |

**How these were derived.**
- **Candidate generation:** for each orbit and each of p positions, the signal of one spacecraft is built over m samples. Lyapunov and Axial orbits try about 7 phases per position, which only changes the constant.
- **Greedy:** every step computes the gain of all candidates, a gather and sum over all n · L index entries. About k steps are needed.
- **Local search:** the 2-for-1 swap tries every pair of chosen stamps (about k² / 2) and scans all candidates for a replacement. This is the most expensive part of the project.
- **Annealing:** a remove or swap move only touches the samples of one candidate, so it costs O(L). The targeted add scans the m samples to find an uncovered black sample, so the worst case per iteration is O(m).
- **`udp.fitness`** builds a 2710 × 6850 matrix on every call. The solvers update the error incrementally at O(L) per move and call it only once at the end.

**Measured and estimated values.**
- Candidate generation evaluates about 1.08 million phases and keeps 670,880 (62%); it takes about 6 minutes.
- One greedy step touches about 2 × 10⁷ index entries, and one all-pairs local-search pass is about 561 pairs × 2 × 10⁷ ≈ 1.1 × 10¹⁰ operations.
- Annealing took 1,114 seconds for 20 million iterations, about 56 microseconds per iteration.
- The LP has 672,140 variables and 2,040 rows and was solved by HiGHS in about 8 minutes.
- The candidate index takes about 39 MB as stored and about 0.5 GB while it is built.
- These figures are derived from the code and from the timings reported above, not from a profiler.

**What this means.**
- All algorithms run in polynomial time and give no optimality guarantee. The LP relaxation gives a lower bound only.
- Given the candidate list, choosing the fewest stamps that cover enough black samples is a partial set cover with penalties and orbit limits, a problem type that is NP-hard in general. It was not proven here that this exact problem is NP-hard.
- In annealing, keeping a set of uncovered black samples up to date would make every move O(L) instead of O(m). This was not implemented.

## Running it

Environment: Python with `numpy`, `heyoka` and `matplotlib` (conda environment `luna`), plus `scipy` for the lower bound. Commands are run in the Miniforge Prompt with the environment active.

```
cd Siona-Mustafa-Luna-Tomato-Advertising
conda activate luna
set STEP=4
python greedy_solver.py
python sa_solver.py
python show_solution.py
```

- `greedy_solver.py` builds the candidate stamps (about 6 minutes at `STEP=4`) and caches them in `candidates_step4_bad20_a1.npz`. Later runs load the cache. The cache name includes the `STEP` and `ALIGN2` settings, so changing them builds a new cache. Then it runs greedy, local search and random restarts. `TIME_LIMIT` (seconds, default 600) sets the search time.
- `python sa_solver.py` runs simulated annealing with repair from an empty solution and saves `sa_result_seed<SEED>.npy`. `ITERS`, `SEED`, `CHECK`, `START` and `CACHE` can be set as environment variables. Starting at `START=saved` uses `best_x.npy` instead.
- `python ga_solver.py` runs the genetic algorithm and saves `ga_result_seed<SEED>.npy`. `TIME_LIMIT`, `POP` and `SEED` can be set.
- `python lp_bound.py candidates_step4_bad20_a1.npz` computes the lower bound (about 8 minutes, several GB of memory).
- The best solution is saved in `best_x.npy`. Every solver replaces it only if its solution is feasible and uses fewer spacecraft.
- `show_solution.py` loads `best_x.npy`, prints the official score and plots the reconstructed signal against the target.

## Web viewer

A static viewer (React + TypeScript) shows the saved solution: the target against the reconstructed signal, the list of spacecraft, a phase and period plot, and the error budget. Spacecraft can be removed or added back, and the error is recomputed in the browser. It does not run the solver.

```
python export_solution.py        (from the project root, creates web/public/solution.json)
cd web
npm install
npm run dev                      (local, usually http://localhost:5173)
npm run build                    (writes the site into ../docs for GitHub Pages)
```

Opening `docs/index.html` directly from disk does not work, because browsers block module scripts from local files. Use `npm run dev`, or enable GitHub Pages for the `/docs` folder.

## Files

| File | Purpose |
|---|---|
| `data/lta_udp.py` | the challenge problem (from ESA) |
| `data/spoc4/cmc/` | the three orbit databases |
| `explore.py` | scratch experiments used to understand the model |
| `greedy_solver.py` | builds the candidates; greedy, local search and random restarts |
| `sa_solver.py` | simulated annealing with repair |
| `ga_solver.py` | genetic algorithm |
| `lp_bound.py` | linear programming lower bound (needs `scipy`) |
| `show_solution.py` | prints and plots a saved solution |
| `export_solution.py` | exports the saved solution to JSON for the web viewer |
| `web/` | React + TypeScript viewer (source) |
| `docs/` | built viewer for GitHub Pages |
| `best_x.npy` | best solution found |
| `sa_result_seed*.npy`, `ga_result_seed*.npy` | solutions from individual runs |
| `candidates_*.npz` | cached candidate stamps (created by `greedy_solver.py`, not committed) |

## Limitations and ideas

- The solver is a heuristic. The linear programming bound (25) leaves a gap to the best solution found (32), so optimality is not proven. The bound ignores white errors and applies only to the candidate stamps.
- Annealing found the best solutions but its result varies from run to run (32 to 34 with repair). Only a few seeds were run.
- The first candidate set and the final one differ in more than one way, so their effects on the result are not separated.
- A tighter bound or a better solution could come from including the white-error constraints in the linear program, or from large neighborhood search with an exact solver. In a quick test on a smaller stand-in problem, the white-error version did not finish in a few minutes and the full integer program did not improve the bound, so both were left out.