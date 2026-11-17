# Luna Tomato Advertising (SpOC 4)

Greedy and local-search solver for the ESA SpOC 4 challenge "Luna Tomato Advertising".

## Solution Result

<img width="1917" height="946" alt="image" src="https://github.com/user-attachments/assets/8d2abedb-0f7d-49c2-a221-5988eee0354f" />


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
- The target is exactly 0/1 and so is the output, so every wrong sample costs 1. MSE <= 0.05 therefore means **at most 135 wrong samples out of 2710**, about 13 boxes of slack.

## Why it is hard

- Boxes can only be added, never partly removed. A box that lands in a gap paints a white sample wrongly, and that error is permanent unless the spacecraft is removed.
- No single train can fill a run: the shortest period is about 4.9 units, so a dash (5 units) needs boxes from at least 5 different trains.
- Short-period orbits tick regularly across the whole signal and mostly land in gaps. Long-period orbits give one freely placeable box.
- The error budget is small (135 samples), so almost every box must land inside a black run.

## Algorithm

The problem is treated as a covering problem: cover the black samples with as few "stamps" as possible. A stamp is one spacecraft on one orbit at one phase. The signal of a stamp is computed with the UDP's own box function, so it matches `udp.fitness` exactly.

1. **Candidate stamps.** For every orbit, every box position that lies fully inside a black run is tried (a start every 2 samples, 486 positions). For each position the phase that puts the first train's box exactly there is solved for directly, so phases are never searched blindly. A candidate is kept only if it helps when used alone and paints at most 20 white samples. This gives about 250,000 candidates. Each candidate is stored as the list of samples it covers.
2. **Greedy add.** Repeatedly add the candidate with the best gain, where gain = new black samples covered minus new white samples painted. At most 5 spacecraft per orbit are allowed.
3. **Remove.** Greedy cannot undo mistakes, so a chosen stamp is removed when the white samples only it paints outnumber the black samples only it covers. Adding and removing alternate until neither improves the error.
4. **Prune.** Once feasible, spacecraft are removed one at a time, always the one that increases the error least, while the error stays within 134 wrong samples (the limit is 135).
5. **Local search.** A 1-for-1 swap replaces a chosen stamp by the best other candidate if that lowers the error, which creates room to prune more. A 2-for-1 swap removes two stamps and adds one if the result is still feasible, which lowers the spacecraft count by one.
6. **Iterated local search.** A few random stamps are removed, the solution is refilled, pruned and locally searched again, and the new solution is kept if it is better. This repeats until a time limit.
7. **Simulated annealing (tried, no improvement).** Starting from the best solution, random moves are made: remove a stamp, add a stamp that covers a missing black sample, or swap one stamp for another. A move is accepted if it improves the objective, or with a probability that falls as the temperature decreases. The objective is the spacecraft count plus a penalty for each wrong sample above the limit, and only solutions within the limit count as results. 3 million iterations took about 3 minutes and found nothing below 35.

The final solution is always scored with the official `udp.fitness` before it is saved.

## Results

Best solution: **35 spacecraft, MSE 0.04945 (feasible)**, checked with the official `udp.fitness`.

| Solution | Spacecraft | MSE | Feasible |
|---|---|---|---|
| empty (no spacecraft) | 0 | 0.4649 | no |
| greedy add / remove / prune | 35 | 0.0494 | yes |
| + swap moves and random restarts | 35 | 0.0494 | yes (no improvement) |
| + simulated annealing (3M iterations) | 35 | 0.0494 | yes (no improvement) |
| larger candidate set, 5 minutes of search | 38 | 0.0454 | yes (worse) |
| larger candidate set, 20 minutes of search | 36 | 0.0476 | yes (worse) |

Notes from the experiments:
- One box fixes about 10 samples, so a single spacecraft barely changes the MSE. The best single stamp (a short-period DRO) covers 22 of its 34 boxes on black runs.
- The first greedy version, which only added stamps and only used boxes aligned to black slots, got stuck at MSE 0.15 with 44 spacecraft. Allowing every box position inside a run, and allowing stamps to be removed, made the solution feasible.
- Local search and random restarts lowered the number of wrong samples (134 to about 127) but did not reduce the spacecraft count.
- The larger candidate set (a box start at every sample, up to 40 white samples per stamp, 483,836 candidates) gave a worse greedy start (43 spacecraft). Local search with random restarts reached 38 after 5 minutes and 36 after 20 minutes, still above 35.
- Overall, more search did not reduce the count below 35, which suggests 35 is a strong result for this candidate set. No lower bound was computed, so the true minimum is unknown.

## Running it

Environment: Python with `numpy`, `heyoka` and `matplotlib` (conda environment `luna`).

```
cd Siona-Mustafa-Luna-Tomato-Advertising
conda activate luna
python greedy_solver.py
python show_solution.py
```

- The first run builds the candidate stamps (about 2 minutes) and caches them in `candidates_step2_bad20.npz`. Later runs load the cache. The cache file name includes the `STEP` and `MAX_BAD` settings at the top of `greedy_solver.py`, so changing them builds a new cache.
- The search time is 600 seconds by default. Set the `TIME_LIMIT` environment variable (in seconds) to change it.
- The best solution is saved in `best_x.npy`. A new run only replaces it if the new solution is better.
- `python sa_solver.py` runs simulated annealing from the saved solution. It needs the cache file and `best_x.npy` from `greedy_solver.py`.
- `show_solution.py` loads `best_x.npy`, prints the official score and plots the reconstructed signal against the target.

## Files

| File | Purpose |
|---|---|
| `data/lta_udp.py` | the challenge problem (from ESA) |
| `data/spoc4/cmc/` | the three orbit databases |
| `explore.py` | scratch experiments used to understand the model |
| `greedy_solver.py` | the solver |
| `sa_solver.py` | simulated annealing, starting from the saved solution |
| `show_solution.py` | prints and plots a saved solution |
| `best_x.npy` | best solution found |
| `candidates_step2_bad20.npz` | cached candidate stamps (created by `greedy_solver.py`) |

## Limitations and ideas

- The solver is a heuristic. It gives no proof that the spacecraft count is the minimum, and no lower bound was computed.
- Candidates are built by placing the first train's box. Positions where only the second train of a Lyapunov or Axial spacecraft is aligned are not enumerated, because its position is tied to the phase in a non-obvious way. This is the most promising way to enlarge the search.
- A larger candidate set (`STEP = 1`, `MAX_BAD = 40`) was tried and did not beat 35 within 20 minutes.
- An exact method (integer programming on a reduced candidate set, or large neighborhood search) was not tried. It could also give a lower bound on the number of spacecraft.
