# Qysh funksionon zgjidhja?

Algoritmet në të cilat bazohet zgjidhja janë **Greedy + Pruning + Local Search** bashkë me **Simulated Annealing**.

Problemi është që këto janë algoritme heuristike që ma japin një **upper bound**, jo domosdoshmërisht zgjidhjen më të mirë. Për me kqyr **lower bound**-in (minimumin teorik), e provoj me **Linear Programming**.

---

## 1. Greedy + Pruning + Local Search

Ja nisim njëherë me Greedy. Nuk është Greedy krejt i thjeshtë, kalon në **3 faza**:

1. **Shtimi me kontroll dhe Pruning:**
   * Pas secilit shtim të spacecraft-it që ia bën, e bën edhe një kontroll: nëse shtimi i këtij spacecraft-i të ri e bën një spacecraft që u shtu më moti **redundant** (të panevojshëm), ky e largon atë spacecraft-in e vjetër.
   * Tani me **pruning** i largon spacecraft-at që kanë mbetur e që nuk e kalojnë gabimin e lejuar prej **134**.

2. **Local Search:**
   Tash pas Greedy-t i hyn **Local Search**, i cili i bën 2 moves:
   * **2.1. 1-for-1 Swap:** E heq një spacecraft `j` dhe e ndërron me një kandidat `k` që me ulë error-in total.
   * **2.2. 2-for-1 Swap (Çiftet):** I heq **2 spacecraft-a** (një çift), edhe kqyr për **1 kandidat** që mundet me i zëvendësu.

3. **Iterated Local Search ("Prishja" e qëllimshme):**
   * E ruan zgjidhjen më të mirë (`best`), që realisht është *biggest weapon* që e kam.
   * Tash në vend se me ia nis prej fillimit, e merr zgjidhjen më të mirë edhe e **"prish" qëllimisht** duke ia hequr **2–5 spacecraft-a**.
   * Sherri që ia heq ato, Greedy tash duhet me lyp për spacecraft-a tjerë që me mbyll gropën, tani Local Search-i s'ka qare pa bë kombinime tjera që s'ka mujt me i bë më përpara.
   * Nëse del më e mirë, e ndërron `best`-in; nëse jo, vazhdon prapë.

---

## 2. Simulated Annealing

Ky ia nis prej cache-s (ose rezultatit të ruajtur prej Greedy-t), niset prej `best`-it edhe i bën **3 milionë iterime** (ose 10 milionë).

1. **Reverse Lookup ($O(1)$):**
   Tash ky ka me bë 3 milionë iterime. S'mundet në secilin iterim me kontrollu secilin spacecraft me kqyr cili është në atë time step. Tash shkon e kqyr p.sh. në `time step 5` cilt spacecraft-a janë dhe e merr **njërin rastësisht**, që ia ul kohën në **$O(1)$**.

2. **Soft-Constraint Energy Function:**
   Në vend se me thënë *"ky po i ka më shumë gabime se 134, s'bën"*, ky funksionon me një **penalty-based objective** (`Energy`). Secilit error mbi 134 ia shton `0.07` energjisë (`nr_spacecrafts + 0.07 * gabimet_mbi_134`). Kjo i lejon me heq një satelit (`-1.0`) edhe nëse gabimet rriten pak (p.sh. `+10` gabime = `+0.7`), duke e lejuar me kalu përkohësisht mbi 134 gabime për me i rregullu më vonë.

3. **Updates Incrementally & Instant Undos:**
   * Kqyr çka ka ndryshu: p.sh. në një time step i kam 2 satelitë; nëse hiqet njëri dmth një mbetet — s'ka gajle, vazhdo; ama nëse s'ka asnjë, ia bën update total error-it.
   * **Swap-and-Pop:** P.sh. du me heq spacecraft-in `3` — në vend se me shku rend me i zhvendos krejt, e qoj të fundit te vendi i tij edhe ia bëj `pop` në $O(1)$.
   * Nëse lëvizja refuzohet, e kthen mbrapa menjëherë me `undo`.

4. **3 Neighborhood Moves:**
   Në secilin iterim e bën njërën prej 3 lëvizjeve:
   * **Remove:** 30%
   * **Targeted Add:** 30%
   * **Targeted 1-for-1 Swap:** 40%

5. **Geometric Cooling & Vendimi për pranim:**
   * Nis në fillim me temperaturë `T = 0.4` e shkon duke u ulur deri në `T = 0.05` ku bëhet shumë strikt.
   * **Qysh vendos a me mbajt një move?** Secilën herë që bën ndryshim e krahason me të vjetrin:
     * Nëse rezultati është **më i mirë ose i barabartë**, e merr direkt (100%).
     * Nëse rezultati është **më i keq**, varet prej **dy gjërave bashkë**: sa i madh është gabimi (nëse është *pak* më i keq, pranohet më lehtë) dhe sa është temperatura `T` në atë moment (sa më e madhe `T`, pranon më shumë gabime).
   * Në fund e kthen zgjidhjen më të mirë legale (`<= 134` gabime) që e ka gjetur gjatë rrugës.

---

## 3. Linear Programming (Lower Bound)

Këtu e marr një version të relaksuar të problemit për me gjet një **lower bound**. Ky më lejon me marrë një **fraksion të spacecraft-it**, p.sh. gjysmën (`0.5`), `1/3` e kështu me radhë. Logjikisht, gjithmonë kanë me i vy më pak spacecraft-a se me numra të plotë.

### Variablat:
* **$C$ (Satellite switches):** Secili kandidat e ka një dial prej `0` deri te `1` që kallëzon sa % e satelitit po përdoret.
* **$B$ (Target time steps):** Secili `1` i dëshiruar në `TARGET` e ka një dial prej `0` deri te `1` që kallëzon a mbulohet ajo pikë në kohë.

### 3 Rregullat:
1. Një hap në kohë konsiderohet i mbuluar deri në nivelin e dial-it të tij vetëm nëse shuma e dials të satelitave që e mbulojnë është **të paktën aq**.
2. Nga të gjithë $B$ targetat, të paktën $B - 135$ duhet me qenë të mbuluar.
3. Në secilën orbitë, shuma e satelitave s'bën me kalu maksimumin (`MAXPER`).

---

## Rezultatet

| Algoritmi | Spacecraft | Shënime |
| :--- | :---: | :--- |
| **Greedy add / remove / prune** | **34** | deterministe |
| **Greedy + local search + restarts** | **34** | e ul error-in, jo numrin e satelitëve |
| **Simulated annealing (3M iterime)** | **33** / `none` / `none` | seeds 0, 1, 2 |
| **Simulated annealing (10M iterime)** | **32** | seed 0, 9 minuta |
| **LP lower bound** | **25** | llogaritur në bashkësinë më të vogël të kandidatëve |
