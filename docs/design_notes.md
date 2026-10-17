# Luna Tomato Advertising: problem notes (v2, checked against the UDP source)

Tags: **[code]** = read directly in `lta_udp.py`. **[derived]** = worked out from the code or data. **[verify]** = still to be tested.

---

## 1. The model in plain words

Each spacecraft is a **metronome**, not a single blip. It produces a **repeating train of boxes**:
- every box is 1 "unit" wide (one width = 0.1036 days = about 10 samples) [code]
- the spacing between boxes is the orbit's period (period = 1 / occultation frequency) [code]
- the **phase** slides the whole train sideways, so its boxes can start at any offset [code]

The signal is the sum of all trains, **clipped to [0, 1]** [code]. Two boxes on the same spot add nothing. Every amplitude is forced to 1 [code]. Score: `num_selected = sum(sel)`, which counts **spacecraft**, not boxes [code].

## 2. What the solution vector means

- `x` has 4674 entries: 779 counts `sel` (each rounded, 0..5), then 3895 phases [code].
- A spacecraft on a **DRO** orbit gives **1 train**. A spacecraft on a **Lyapunov or Axial** orbit gives **2 trains** (frequency 1 and frequency 2) but still counts as **1** spacecraft [code].
- Spacecraft on the same orbit each get their own phase, so one orbit can supply up to 5 differently shifted trains.

## 3. The target signal (numbers confirmed by replaying the UDP's own logic)

| Quantity | Value |
|---|---|
| samples | 2710 (one sample = 0.1 unit) |
| length | 271 units = **28.07 days**, a little longer than one synodic period (27.85 days = 268.9 units) |
| "on" runs | 36: 18 dots (2 units) and 18 dashes (5 units) |
| "on" total | 126 units = 46.5% of the signal |
| gaps between runs | 21 of 2 units, 12 of 5 units, 2 of 12 units (word gaps) |
| silence at start / end | 7 units / 12 units |

Why the word gap is 12, not 7: the code adds the 5-unit letter gap after every letter and then adds the 7-unit word gap for each space, so they stack. The leading and trailing spaces of the message become the 7 units of silence at the start and the 12 at the end. The 28-day length comes from the same effect.

**Error budget [derived]:** the target is exactly 0/1 and so is the output, so every wrong sample costs 1. MSE <= 0.05 allows about **135 wrong samples, about 13.5 units** out of 271. A box that straddles the edge of a run costs a partial unit, so ticks should land on whole-unit boundaries.

## 4. How phase and period decide where boxes land

- Train 1 [code]: box centres are at `(1 - phase/2pi) * period` plus multiples of the period. Sweeping the phase from 0 to 2pi moves the train through one full period, so any offset can be reached.
- Train 2 (Lyapunov/Axial only) [code]: the centre is `(phase + pi) * period2`. Only the fractional part of `phase + pi` matters, so train 2 wraps around about 6 times while the phase sweeps once. Reading: the second train is not simply "half a period after the first". **[verify]**
- Both trains of a Lyapunov/Axial spacecraft come from the **same single phase**, so you cannot place them independently. Choosing train 1 fixes train 2. **[derived, verify]**

Time scale: the signal runs 0..28.07 days, which is 0..6.33 in the UDP's time units; the synodic period is 2pi = 6.28 units. For the first row of each family, `1/frequency` equals the orbit period in radians (DRO 6.273, Lyapunov 7.418, Axial 3.902) [derived].

## 5. What the periods mean for the design

| Family | Period range (days) | Ticks inside the 28-day signal |
|---|---|---|
| DRO | 0.51 .. 27.88 | from about 55 (shortest) down to 1 (longest) |
| Lyapunov | 11.8 .. 32.9 | 1 to 3 per train, 2 trains per spacecraft |
| Axial | 17.3 .. 18.2 | 1 to 2 per train, 2 trains per spacecraft |

Consequences [derived]:
- The shortest period (0.51 days, about 4.9 units) is longer than 1 unit, so **no single train can fill a run on its own**. A dash (5 units) needs boxes from at least 5 different trains, and a dot at least 2.
- Short-period trains tick regularly everywhere, so most ticks land in gaps and cost error. Long-period trains give one box that can be placed freely.
- The old "at least 126 spacecraft" bound is **wrong**. One spacecraft can supply several useful boxes (for example an Axial spacecraft has 2 trains with up to 2 ticks each). The real minimum depends on how many ticks per spacecraft can be made to land inside "on" runs and not in gaps.

## 6. The problem in algorithm terms

Choose trains (orbit + phase) so their ticks cover the 126 "on" units while at most about 13.5 units of the signal are wrong, using as few spacecraft as possible. Each candidate train is a periodic set of boxes, so this is a covering problem where every candidate covers a pattern of slots set by its period and phase, and wrongly covered gap slots are penalised up to a budget.

## 7. Questions from v1: status

| # | Question | Answer |
|---|---|---|
| 1 | What does phase do? | Slides the train sideways (section 4) |
| 2 | What does the period do? | Sets the spacing between ticks |
| 3 | Column order | Frequency columns first, then amplitude columns (header and code). DRO has 9 columns, Lyapunov and Axial have 11 |
| 4 | "Second occultation at pi" | Implemented as above; the exact offset is odd [verify] |
| 5 | Do overlaps add up? | They add, then clip to 1, so overlap is wasted |
| 6 | Leading and trailing spaces | Become 7 and 12 units of silence |
| 7 | Amplitude identical? | Yes, forced to 1 in code |
| 8 | How is the reconstruction built? | `clip(A_matrix @ ones, 0, 1)`; `udp._build_occultation_matrix` builds `A_matrix` |

## 8. Next experiments

- [ ] One spacecraft on a long-period DRO: expect 1 box. Change the phase and watch it move.
- [ ] One spacecraft on the shortest-period DRO: expect a regular train of boxes.
- [ ] One spacecraft on a Lyapunov and on an Axial orbit: count the boxes and check that the two trains move together when the phase changes.
- [ ] Measure MSE of the empty solution (baseline).

## 9. Glossary

- **Unit / width**: 0.1036 days, one box.
- **Train**: the repeating boxes made by one spacecraft (or half of a Lyapunov/Axial spacecraft).
- **Tick**: one box of a train.
- **Phase**: slides a train in time; one value per spacecraft.
- **Synodic period**: 27.85 days = 2pi in the UDP's time units.