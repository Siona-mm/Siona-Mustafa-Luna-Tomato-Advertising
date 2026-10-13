# Luna Tomato Advertising: problem notes

Written to understand the problem before designing anything. Facts taken from the challenge statement are marked **[stated]**. Things worked out from those facts are marked **[derived]**. Things that cannot be known without reading the UDP source or data are marked **[verify]**.

---

## 1. The problem in plain words

Spacecraft passing in front of the Moon (seen from Earth) dim it briefly. Each pass is one fixed-size blip. The goal is to arrange blips in time so the on/off pattern spells a Morse message ("Tomatoes for sale"), using as few spacecraft as possible while the pattern stays close to the target (MSE <= 0.05).

You do not control the blip shape. You control **which orbits are used, how many events each gives, and the phase of each event**.

## 2. What goes in and what comes out

**Input [stated]**
- A message, which becomes a target signal on a time grid of 2710 samples.
- Three orbit databases: DRO (188 rows), Lyapunov (291), Axial (300). Total N = 779 orbit slots.
- Limit: at most 5 events per orbit slot.

**Output [stated]**: one flat vector `x`.

| Part | Length | Meaning |
|---|---|---|
| `sel` | 779 | integer 0..5 per orbit slot: how many events that orbit is used for |
| `phs` | 779 x 5 = 3895 | one phase in [0, 2*pi) per possible event; only the first `sel[i]` of each orbit's 5 are used |

Total length = 779 + 3895 = **4674**. Orbit order is DRO, then Lyapunov, then Axial.

**Score [stated]**
1. Feasible (MSE <= 0.05) always beats infeasible.
2. Among feasible: fewer total events (`num_selected`) wins.
3. Among infeasible: lower MSE-based penalty wins.

## 3. The target signal

**Timing rules [stated]**, in units of one occultation width (0.1036 days):

| Element | Length (widths) |
|---|---|
| dot | 2 |
| dash | 5 |
| gap between symbols in a letter | 2 |
| gap between letters | 5 |
| gap between words | 7 |

Morse for the message [stated]: `- --- -- .- - --- . ... / ..-. --- .-. / ... .- .-.. .`

**Numbers worked out from this [derived]**

| Quantity | Value |
|---|---|
| dots | 18 |
| dashes | 18 |
| "on" length | 18 x 2 + 18 x 5 = 126 widths |
| word lengths ("Tomatoes", "for", "sale") | 116, 59, 53 widths |
| total message length (no padding spaces) | 242 widths = about 25.07 days |
| one synodic period | 27.8511 days = about 268.8 widths |
| time-grid spacing | 27.8511 / 2710 = about 0.01028 days, about 10 samples per width |

Consequences:
- The message fits inside one synodic period (with or without the leading and trailing space), so no wrap-around is needed.
- If every blip is one width wide and blips do not overlap, you need **at least about 126 events** just to cover the "on" time. That is a rough lower bound on `num_selected`, not a proven one **[verify]**.
- Each dot is 2 blips side by side and each dash is 5. So every symbol is a short run of adjacent blips.

## 4. What I'm unsure about, and one correction

**Correction to an earlier explanation.** I described each orbit as a fixed "metronome" where you only choose one starting offset. The solution format says something different: each *event* of an orbit gets its **own phase**. So an orbit used 3 times has 3 independent phases. How much an orbit's period constrains where its events can land is therefore unclear, and the metronome picture may be too restrictive. Treat it as a hypothesis, not a fact.

**Open questions [verify]**
1. **What does a phase actually do?** Does it shift the event's time directly, or pick a point on the orbit that then maps to a time through the period and occultation timing?
2. **What does an orbit's period and occultation frequency do** if every event already has its own phase? Do they limit where events land, or only matter in the full physics?
3. **Column order in the database rows.** The format line lists `occultation_frequency, occultation_amplitude`, but the example unpacks `occ_amp, occ_freq`. One of them is swapped.
4. **"First occultation at t=0, subsequent at t=pi."** Does this mean an orbit gives events at two fixed points per cycle, and how does that interact with `sel` up to 5?
5. **Do overlapping blips add up or saturate?** This decides whether stacking several events on one spot is useful or wasted.
6. **Leading and trailing spaces** in " Tomatoes for sale ": do they add silent word gaps at the ends of the signal?
7. **Is the amplitude really identical for every orbit?** The statement says so, but the database has an amplitude column.
8. **How is the reconstructed signal built from `x`?** (This is also what the demo's plot needs.)

Questions 1, 2, 5 and 8 decide what kind of algorithm is even sensible, so answer them first.

## 5. Exploration checklist (no solving yet)

Do these in a notebook with the real UDP:
- [ ] Print the 9 columns of a few rows from each family and settle question 3.
- [ ] Look at the range of periods in each family (in days) and compare with the 0.1036-day width.
- [ ] Plot the target signal and confirm the numbers in section 3.
- [ ] Read the source of `fitness` and find where the reconstructed signal is built (questions 1, 2, 5, 8).
- [ ] Evaluate a one-event solution (one orbit, `sel = 1`, a few different phases) and see where the blip appears in the signal. This answers question 1 empirically.
- [ ] Evaluate the same orbit with `sel = 2`, then 5, to see how multiple events behave.
- [ ] Check what an all-zeros solution scores (the baseline for MSE).

## 6. Glossary

- **Occultation**: one spacecraft passing between Earth and Moon, dimming it.
- **Width**: duration of one occultation window (0.1036 days). The base unit for all Morse timings.
- **Synodic period**: the Earth-Moon cycle length, 27.8511 days.
- **Phase**: the free parameter per event, in [0, 2*pi), that you tune.
- **MSE**: mean squared error between reconstructed and target signal; must be <= 0.05.
- **UDP**: the challenge's problem object (user-defined problem, pygmo terminology).