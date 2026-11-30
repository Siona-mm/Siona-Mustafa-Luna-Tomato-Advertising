# Si funksionon zgjidhja?

Algoritmet në të cilat bazohet zgjidhja janë **Greedy + Local Search (Iterated Local Search)** dhe **Simulated Annealing**. 

Problemi kryesor është se këto janë algoritme heuristike që japin një **upper bound** (një zgjidhje valide, por jo domosdoshmërisht më të mirën e mundshme në botë). Për të vlerësuar se sa afër jemi me zgjidhjen optimale dhe për të gjetur një **lower bound** (minimumin teorik), përdoret **Linear Programming (LP)**.

---

## 1. Greedy + Pruning + Iterated Local Search (ILS)

Nuk është një algoritëm Greedy krejt i thjeshtë që veç shton satelitë pa u kthyer mbrapa; ai kalon në **3 faza**:

### Faza 1: Greedy me vetë-korrigjim dhe Pruning
1. **Shtimi me kontroll (Non-monotonic Greedy):** Pas çdo shtimi të një sateliti të ri, algoritmi bën një kontroll të menjëhershëm. Nëse shtimi i këtij sateliti të ri e bën një satelit të shtuar më herët **redundant** (të panevojshëm ose që shton më shumë gabime se dobi), ai e largon menjëherë satelitin e vjetër.
2. **Pruning (Krasitja):** Pasi arrihet pragu i lejuar i gabimit (`<= 134`), algoritmi kontrollon të gjithë satelitët e zgjedhur dhe i largon ata që mund të hiqen pa e kaluar kufirin e lejuar prej **134 gabimeve**.

### Faza 2: Local Search (Kërkimi Lokal)
Pas fazës Greedy, zgjidhja futet në `local_search`, i cili përsërit dy lëvizje derisa të mos ketë më përmirësime:
1. **1-for-1 Swap:** E heq një satelit `j` dhe e ndërron me një kandidat tjetër `k` që e ul gabimin total (duke krijuar hapësirë që `prune` të mund të heqë ndonjë satelit më vonë).
2. **2-for-1 Contraction (Pairs):** I heq **2 satelitë** (një çift) njëkohësisht dhe kërkon **1 kandidat të vetëm** që mund t'i zëvendësojë të dy pa e kaluar limitin prej 134 gabimeve — duke e ulur direkt numrin e satelitëve për `-1`.

### Faza 3: Iterated Local Search ("Kick" / Prishja e qëllimshme)
Kjo është arma kryesore për të dalë nga minimumet lokale:
* Ruhet zgjidhja më e mirë e gjetur deri në atë moment (`best`).
* Në vend se të fillohet nga zeroja, merret zgjidhja më e mirë dhe **"prishet" qëllimisht** duke ia hequr **2 deri në 5 satelitë** rastësisht.
* Për shkak se hapet kjo "gropë" në mbulim, algoritmi Greedy detyrohet të kërkojë kombinime të reja satelitësh për ta mbyllur atë, dhe më pas `local_search` gjen zëvendësime që më parë nuk mund t'i bënte.
* Nëse zgjidhja e re del më e mirë se `best`, ajo ruhet si `best` i ri; përndryshe hidhet poshtë dhe provohet një "prishje" tjetër derisa të skadojë koha (`TIME_LIMIT`).

---

## 2. Simulated Annealing (SA)

Simulated Annealing mund të nisë nga zeroja ose nga rezultati i ruajtur i Greedy-t (`best_x.npy`) dhe ekzekuton **3 milionë (ose 10 milionë) iterime** të shpejta.

### 1. Reverse Lookup (Indeksi i kthyeshëm — $O(1)$)
Meqë algoritmi bën miliona iterime, nuk mundet në çdo hap të kontrollojë të gjithë satelitët një nga një për të parë cili e mbulon një moment kohor. Për këtë arsye, në fillim ndërtohet një tabelë e kthyeshme (`covering(s)`): kur një pikë në kohë (p.sh. `time step 5`) mbetet e pambuluar, algoritmi shkon direkt te lista e satelitëve që e mbulojnë atë pikë dhe zgjedh **njërin rastësisht** në kohë $O(1)$.

### 2. Soft-Constraint Energy Function (Funksioni i Energjisë me Penallti)
Në vend se ta ndalojë rreptësisht kalimin mbi 134 gabime, SA përdor një funksion objektiv me penallti (`Energy`):
$$\text{Energy} = \text{nr\_spacecrafts} + 0.07 \times \max(0,\, \text{gabimet} - 134)$$
* Çdo gabim mbi `134` shton `0.07` në energji. 
* Kjo i lejon algoritmit të heqë një satelit (`-1.0` energji) edhe nëse gabimet rriten pak (p.sh. `+10` gabime = `+0.7` energji, prapë totali ulet për `-0.3`). Pra, e lejon të kalojë përkohësisht mbi 134 gabime për t'i rregulluar më vonë.

### 3. Përditësimet inkrementale dhe `Undo` i menjëhershëm
* **Incremental updates:** Algoritmi nuk e rillogarit gjithë sinjalin nga e para. P.sh., nëse një pikë në kohë mbulohet nga 2 satelitë dhe hiqet njëri, pika mbetet e mbuluar (`cnt` bie nga 2 në 1) dhe gabimi total nuk ndryshon. Gabimi përditësohet vetëm kur një pikë kalon nga `0 -> 1` ose `1 -> 0`.
* **Swap-and-Pop:** Kur fshihet një satelit nga lista (p.sh. sateliti në pozitën `3`), në vend se të zhvendoset gjithë lista, sateliti i fundit i listës vendoset në pozitën `3` dhe fundi fshihet me `pop()` në kohë $O(1)$.
* **Undo Stack:** Nëse një lëvizje refuzohet, ajo kthehet mbrapa menjëherë përmes veprimeve të kundërta (`undo`), pa kopjuar të gjithë vektorët në memorie.

### 4. Tre lëvizjet e fqinjësisë (Neighborhood Moves)
Në çdo iterim zgjidhet rastësisht njëra nga 3 lëvizjet:
* **Remove (30%):** Heq një satelit të zgjedhur rastësisht (për të ulur numrin e satelitëve).
* **Targeted Add (30%):** Gjen një pikë kohore të pambuluar (`TARGET == 1` dhe `cnt == 0`) dhe shton rastësisht një satelit që e mbulon atë.
* **Targeted 1-for-1 Swap (40%):** Zgjedh një satelit aktiv, merr një pikë kohore që ai e mbulon, e heq atë satelit dhe e zëvendëson me një kandidat tjetër që e mbulon të njëjtën pikë.

### 5. Geometric Cooling dhe Vendimi për Pranim
* **Temperatura ($T$):** Nis me $T = 0.4$ dhe ulet gradualisht (në mënyrë gjeometrike) deri në $T = 0.05$.
* **Si vendos a ta mbajë një lëvizje?** Pas çdo ndryshimi, krahason energjinë e re me të vjetrën:
  1. Nëse rezultati është **më i mirë ose i barabartë**, e pranon **gjithmonë (100%)**.
  2. Nëse rezultati është **më i keq**, e pranon me një probabilitet $e^{-\Delta E / T}$ që varet nga **dy faktorë bashkë**: sa i madh është përkeqësimi (nëse është *pak* më i keq, pranohet më lehtë) dhe sa e lartë është temperatura $T$ (në fillim kur $T=0.4$ merr më shumë rreziqe; në fund kur $T=0.05$ bëhet shumë strikt).
* **Ruajtja e më të mirës (`best_chosen`):** Meqë algoritmi mund të endet në gjendje me `> 134` gabime, sa herë që has një zgjidhje **100% legale** (`<= 134` gabime) me më pak satelitë se rekordi i mëparshëm, e ruan atë veçmas dhe e kthen në fund.

---

## 3. Linear Programming (LP) — Lower Bound

Për të ditur se sa larg jemi nga minimumi teorik, zgjidhet një version i relaksuar (i lehtësuar) i problemit përmes **Linear Programming**.

* **Relaksimi fraksionar:** Në vend se satelitët të jenë numra të plotë (`0` ose `1`), LP lejon përdorimin e **fraksioneve të satelitëve** (p.sh. `0.5` e një sateliti, `1/3` e një tjetri). Logjikisht, duke qenë se ka më shumë liri, minimumi fraksionar gjithmonë do të kërkojë më pak (ose barabartë) satelitë sesa zgjidhja reale me numra të plotë — duke na dhënë një **lower bound** të garantuar.

### Variablat:
* **$C$ (Satellite switches):** Secili kandidat ka një variabël të vazhdueshme nga `0` deri në `1` që tregon se çfarë pjese e atij sateliti po përdoret.
* **$B$ (Target time steps):** Secila pikë e dëshiruar (`1`) në `TARGET` ka një variabël nga `0` deri në `1` që tregon shkallën e mbulimit të saj.

### 3 Rregullat (Constraints):
1. **Mbulimi:** Një hap kohor konsiderohet i mbuluar deri në nivelin $z_t \in [0, 1]$ vetëm nëse shuma e fraksioneve të satelitëve që e mbulojnë atë pikë është **të paktën** $z_t$.
2. **Gabimi maksimal:** Nga të gjitha $B$ pikat e dëshiruara, shuma e mbulimit duhet të jetë të paktën $B - 135$ (pra lejohen maksimalisht 135 pika të pambuluara).
3. **Kapaciteti i orbitës:** Në secilën orbitë, shuma e variablave të satelitëve nuk guxon ta kalojë maksimumin e lejuar (`MAXPER`).

---

## 4. Përmbledhja e Rezultateve

| Algoritmi | Nr. i Satelitëve | Shënime |
| :--- | :---: | :--- |
| **Greedy add / remove / prune** | **34** | Zgjidhje deterministe bazë |
| **Greedy + Local Search + Restarts (ILS)** | **34** | E ul gabimin brenda limitit 134, por ngec te 34 satelitë |
| **Simulated Annealing (3M iterime)** | **33** / `none` / `none` | Seeds `0, 1, 2`; penalltia lejon kalimin e barrierës së 34 satelitëve |
| **Simulated Annealing (10M iterime)** | **32** | Seed `0` (~9 minuta); ftohja më e ngadaltë gjen 32 satelitë |
| **LP Lower Bound (HiGHS)** | **25** | Llogaritur në bashkësinë më të vogël të kandidatëve; kufizon optimumin në **[25, 32]** |

### Përfundimi
* **Greedy + ILS** u bllokua në **34 satelitë** sepse nuk lejonte kalimin e përkohshëm mbi 134 gabime për të riorganizuar flotën.
* **Simulated Annealing** e zgjidhi këtë kufizim përmes funksionit të energjisë me penallti, duke zbritur në **33** dhe më pas në **32 satelitë**.
* **Linear Programming** vërtetoi se minimumi teorik (lower bound) është **25 satelitë**, duke e kufizuar zgjidhjen optimale globale ndërmjet **25 dhe 32 satelitëve**.