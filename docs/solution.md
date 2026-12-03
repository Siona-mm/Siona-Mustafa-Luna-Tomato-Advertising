# Qysh funksionon zgjidhja?

Algoritmet në të cilat bazohet zgjidhja janë **Greedy + Pruning + Local Search** dhe **Simulated Annealing**. Për krahasim është provuar edhe një **Genetic Algorithm**.

Problemi është që këto janë algoritme heuristike që ma japin një **upper bound** (zgjidhje të vlefshme), jo domosdoshmërisht zgjidhjen më të mirë. Për me kqyr sa larg jemi prej minimumit teorik, e llogaris një **lower bound** me **Linear Programming**.

---

## 0. Modeli dhe kandidatët

**Si formohet sinjali:**
* Çdo spacecraft e bën një **tren kutish** (box). Një kuti është një width (0.1036 ditë, pra 10 prej 2710 samples), hapësira mes kutive është periudha e orbitës, dhe **faza** e zhvendos krejt trenin në kohë.
* Një spacecraft në orbitë DRO e bën 1 tren. Në Lyapunov ose Axial e bën 2 trena, por llogaritet si 1 spacecraft.
* Sinjali është shuma e krejt trenave, e prerë në maksimum 1 (kutitë që përputhen nuk shtojnë gjë).
* Target-i është 0/1, kështu që secili sample i gabuar kushton 1. **MSE ≤ 0.05** do me thënë **maksimumi 135 samples të gabuar prej 2710**. Në kod përdoret 134 si kufi i sigurt.

**Kandidatët (stamps):**
Një kandidat është një spacecraft në një orbitë me një fazë të caktuar. Në vend se me kërku faza në mënyrë të verbër, për secilën orbitë:
* provohet çdo pozicion i kutisë që bie **krejt brenda një "on" run** (një start çdo 4 samples),
* faza që e vendos kutinë pikërisht aty llogaritet drejtpërdrejt,
* për Lyapunov dhe Axial provohet edhe faza që e vendos **trenin e dytë** brenda një run-i,
* mbahet vetëm kandidati që e ndihmon edhe vetëm (black i mbuluar > white i lyer) dhe që lyen maksimumi 20 white samples.

Në fund dalin **670,880 kandidatë**, secili i ruajtur si lista e samples që i mbulon. Krejt algoritmet punojnë mbi këtë bashkësi.

---

## 1. Greedy + Pruning + Local Search

Ja nisim njëherë me Greedy. Nuk është Greedy krejt i thjeshtë, kalon në **3 faza**:

1. **Shtimi me kontroll dhe Pruning:**
   * Në secilin hap shtohet kandidati me **gain**-in më të madh: gain = black samples të reja që i mbulon − white samples të reja që i lyen. Maksimumi 5 spacecraft për orbitë.
   * Pas secilit shtim bëhet edhe një kontroll: nëse një spacecraft që u shtu më moti tash e dëmton më shumë se sa e ndihmon (white-i që e lyen vetëm ai është më shumë se black-u që e mbulon vetëm ai), ai **largohet**. Kjo e rregullon problemin që Greedy s'mundet me i zhbë zgjedhjet e vjetra.
   * Kur zgjidhja bëhet e vlefshme, me **pruning** i largon spacecraft-at një nga një, çdo herë atë që e rrit më pak error-in, për sa kohë gabimet mbeten **≤ 134**.

2. **Local Search:**
   Tash pas Greedy-t i hyn **Local Search**, i cili i bën 2 moves:
   * **1-for-1 Swap:** E heq një spacecraft `j` dhe e ndërron me një kandidat `k` që me ulë error-in total. Kjo krijon hapësirë për me bë më shumë pruning.
   * **2-for-1 Swap (Çiftet):** I heq **2 spacecraft-a** (një çift), edhe kqyr për **1 kandidat** që mundet me i zëvendësu. Pranohet vetëm nëse zgjidhja mbetet e vlefshme, kështu numri bie për 1.

3. **Iterated Local Search ("Prishja" e qëllimshme):**
   * E ruan zgjidhjen më të mirë (`best`), që realisht është *biggest weapon* që e kam.
   * Tash në vend se me ia nis prej fillimit, e merr zgjidhjen më të mirë edhe e **"prish" qëllimisht** duke ia hequr **2–5 spacecraft-a**.
   * Sherri që ia heq ato, Greedy tash duhet me lyp për spacecraft-a tjerë që me mbyll gropën, tani Local Search-i s'ka qare pa bë kombinime tjera që s'ka mujt me i bë më përpara.
   * Nëse del më e mirë, e ndërron `best`-in; nëse jo, vazhdon prapë.

---

## 2. Simulated Annealing

Ky e lexon cache-n e kandidatëve edhe, si zgjedhje standarde, **niset prej një zgjidhjeje boshe** (`START=empty`). Mundet me u nisë edhe prej zgjidhjes së ruajtur (`START=saved`). Bën **3 milionë iterime** (ose 10, ose 20 milionë).

1. **Reverse Lookup ($O(1)$):**
   Tash ky ka me bë miliona iterime. S'mundet në secilin iterim me kontrollu secilin kandidat me kqyr cili e mbulon një sample. Prandaj, njëherë në fillim, ndërtohet një **indeks i kundërt**: për secilin sample, lista e kandidatëve që e mbulojnë. Tash shkon e kqyr p.sh. te `sample 5` që s'është mbuluar, e merr **një kandidat rastësisht** prej listës, që ia ul kohën në **$O(1)$**.

2. **Soft-Constraint Energy Function:**
   Në vend se me thënë *"ky po i ka më shumë gabime se 134, s'bon"*, ky funksionon me një **penalty-based objective** (`Energy`). Secilit error mbi 134 ia shton `0.07` energjisë (`nr_spacecrafts + 0.07 * gabimet_mbi_134`). Kjo i lejon me heq një satelit (`-1.0`) edhe nëse gabimet rriten pak (p.sh. `+10` gabime = `+0.7`), duke e lejuar me kalu përkohësisht mbi 134 gabime për me i rregullu më vonë.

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

6. **Repair (checkpoint-et):**
   Meqenëse penalty-ja është "soft", një run mundet me përfundu pak mbi 134 gabime e kurrë me mos e prekë një zgjidhje të vlefshme. Pa repair, 2 prej 3 seeds me 3M iterime dhe 1 prej 3 me 10M **s'dhanë asnjë zgjidhje të vlefshme**. Prandaj, çdo **250,000 iterime** (edhe në fund), merret një **kopje** e gjendjes aktuale:
   * nëse është mbi 134, shtohen kandidatët me gain më të mirë derisa të bëhet e vlefshme, pastaj bëhet pruning;
   * nëse rezultati është më i mirë se `best`-i, e ruan.
   Kërkimi vetë vazhdon pa u prekur. Në fund e kthen zgjidhjen më të mirë legale (`<= 134` gabime) që e ka gjetur gjatë rrugës. Me repair, **3 prej 3 seeds** me 3M iterime dhanë zgjidhje të vlefshme (33, 33, 34).

---

## 3. Genetic Algorithm (krahasim)

Ky nis prej **40 zgjidhjeve të rastësishme** (pa Greedy). Secila ndërtohet duke shtu vazhdimisht një kandidat të mirë që e mbulon një black sample të pambuluar, pastaj pruning.
* **Crossover:** i bashkon spacecraft-at e dy prindërve (zgjedhur me tournament prej 3), pastaj repair dhe pruning për me dalë një zgjidhje e vogël.
* **Mutation:** heq 1–4 spacecraft-a rastësisht, pastaj repair.
* **Local improvement:** swap-e që e ulin error-in, pastaj pruning prapë.
* Pa duplikate, mbahen 40 më të mirat, dhe populli rifreskohet pas 120 gjeneratave pa përmirësim.

Në 10 minuta dha **34** dhe **35** (seeds 0 dhe 1), pra krejt të vlefshme por jo më mirë se Greedy.

---

## 4. Linear Programming (Lower Bound)

Këtu e marr një version të relaksuar të problemit për me gjet një **lower bound**. Ky më lejon me marrë një **fraksion të spacecraft-it**, p.sh. gjysmën (`0.5`), `1/3` e kështu me radhë. Logjikisht, gjithmonë kanë me i vy më pak spacecraft-a se me numra të plotë.

### Variablat:
* **$C$ (Satellite switches):** Secili kandidat e ka një dial prej `0` deri te `1` që kallëzon sa % e satelitit po përdoret.
* **$B$ (Target time steps):** Secili `1` i dëshiruar në `TARGET` e ka një dial prej `0` deri te `1` që kallëzon a mbulohet ajo pikë në kohë.

### Qëllimi:
Me **minimizu shumën e dials $C$** (numrin e spacecraft-ave).

### 3 Rregullat:
1. Një hap në kohë konsiderohet i mbuluar deri në nivelin e dial-it të tij vetëm nëse shuma e dials të satelitave që e mbulojnë është **të paktën aq**.
2. Nga të gjithë $B$ targetat, të paktën $B - 135$ duhet me qenë të mbuluar.
3. Në secilën orbitë, shuma e satelitave s'bën me kalu maksimumin (`MAXPER`).

### Kufizimet e bound-it:
* **I injoron white errors**, pra është problem më i lehtë se ai real. Prandaj ka gjasa që nuk është i ngushtë.
* Vlen vetëm për **bashkësinë e kandidatëve** (670,880), jo për stamps jashtë saj.

---

## Rezultatet

| Algoritmi | Spacecraft | Shënime |
| :--- | :---: | :--- |
| **Greedy add / remove / prune** | **34** | deterministe |
| **Greedy + local search + restarts** | **34** | e ul error-in, jo numrin e satelitëve |
| **Genetic algorithm (600 s)** | **34** / **35** | seeds 0, 1, krejt të vlefshme |
| **Simulated annealing pa repair (3M iterime)** | **33** / `none` / `none` | seeds 0, 1, 2 |
| **Simulated annealing pa repair (10M iterime)** | **32** / **33** / `none` | seeds 0, 1, 2, rreth 9 minuta secili |
| **Simulated annealing me repair (3M iterime)** | **33** / **33** / **34** | seeds 0, 1, 2, krejt të vlefshme, rreth 3 minuta secili |
| **Simulated annealing me repair (20M iterime)** | **32** | seed 3, MSE 0.0472, rreth 19 minuta |
| **LP lower bound** | **25** | 24.93 në bashkësinë finale (670,880 kandidatë); 24.69 në atë të parë (248,127) |

**Zgjidhja më e mirë:** 32 spacecraft, MSE 0.0472. Minimumi për këtë bashkësi kandidatësh është diku mes **25 dhe 32**, kështu që optimaliteti nuk është i provuar.

## Përfundimi

* **Greedy** është i shpejtë dhe deterministe, por ndalon te 34.
* **Simulated Annealing** e jep rezultatin më të mirë (32), por pa repair nuk është i besueshëm. Me repair, 3 prej 3 seeds dolën të vlefshme.
* **Genetic Algorithm** e barazoi Greedy-n, por nuk e theu.
* **LP** tregon se për këtë bashkësi duhen të paktën 25 spacecraft.