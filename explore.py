import sys
import numpy as np
sys.path.insert(0, "data")

# file qe me kontrollu UDP


from lta_udp import udp

print(repr(udp.message)) #mesazhi i reklames
print(udp.width) #gjeresia e ni okulimi, ne dite
print(udp.synodic_period) #cilki Toke-Hene, ne dite
print(len(udp.db_dro), len(udp.db_lyap), len(udp.db_axial)) #numri i orbitave ne 3 datasetat qe i perdori



#Ti kontrolloj tash datasetat
for name in ["db_dro", "db_lyap", "db_axial"]:

    #e qeli secilin fajll edhe i printoj headerat
    with open(f"data/spoc4/cmc/{name}.txt") as f:
        print(name, "header: ", f.readline().strip())


    db = getattr(udp,name)

    print(name, "shape: ", db.shape)

    row = db[0]
    print("first row: ", row)

    period_days = row[6] / (2.0 * np.pi) * udp.synodic_period
    print("period (days):", period_days)
    print() 


for name in ["db_dro", "db_lyap", "db_axial"]:
    db = getattr(udp, name)
    p = db[:, 6] / (2.0 * np.pi) * udp.synodic_period
    print(name, "period min/max (days):", p.min(), p.max())


#po du me pa sa boxa i bon ni spacecraft per ni okulim
#dallojne nbaze te datasetave
#i tregon cilen orbite me perdor
def one_spacecraft(i, phase):
    N = udp.num_orbits
    x = np.zeros(N + N * udp.max_per_orbit) #pe krijoj ni vektor me krejt 0. I llogarit N orbita + N * numri max i spacecrafts qe munen me kan nta
    x[i] = 1 #dmth ne orbiten i o veq ni spacecraft
    x[N + i * udp.max_per_orbit] = phase #e gjen fazen e spacecrafit. I bjen me kan sloti 1 ne orbiten i

    sel, phs = udp._decode_chromosome(x) #funksion i UDP. E ndan x ne faza edhe counts
    A = udp._build_occultation_matrix(sel, phs) #funksion i UDP. I shfaq ne matrice qe mem mujt mi krahasu
    rec = np.clip(A.sum(axis=1), 0, 1)  #i kombinon kolonat qe me ta jep sinjalin e kombinum

    on = rec > 0.5 #kishe a o Hana dimmed per kushtin
    starts = np.where(np.diff(on.astype(int)) == 1)[0] + 1 #e gjen ku ja nis secili "box"
    print(f"orbit {i}, phase {phase}: {len(starts)} boxes at days",
        np.round(udp.t[starts], 2)[:12])

one_spacecraft(0, 1.0)                                  # first DRO (long period)
one_spacecraft(0, 2.0)                                  # same orbit, new phase: box should move
one_spacecraft(int(np.argmin(udp.db_dro[:, 6])), 1.0)   # shortest-period DRO
one_spacecraft(udp.num_dro, 1.0)                        # first Lyapunov
one_spacecraft(udp.num_dro + udp.num_lyap, 1.0)         # first Axial


#tash du me pa nese e levizi veq ni box (spacecraft), sa ndryshon

# pa spacecrafts
N = udp.num_orbits
x_empty = np.zeros(N + N * udp.max_per_orbit)
obj, num_selected, mse = udp.fitness(x_empty, postprocess=True)
print("empty solution:", num_selected, "spacecraft, MSE =", mse)
#me empty qishtu, MSE del gati sa gjysma, i bjen me kan gjysma e sinjalit gabim
#pse? se gjysa is ON. Ktu empty pi lyp krejt OFF.
#challengi ma ka lyp MSE me kan 0.05 o ma pak



# tu ja ndrru fazen ni spacecrafti, sa po ndryshon rez
best = None
worst = None
for phase in np.linspace(0, 2 * np.pi, 400, endpoint=False): #i caktova 400 faza
    x = np.zeros(N + N * udp.max_per_orbit) 
    x[0] = 1          
    x[N] = phase     
    _, _, mse = udp.fitness(x, postprocess=True)
    if best is None or mse < best[1]:
        best = (phase, mse)
    if worst is None or mse > worst[1]:
        worst = (phase, mse)
print("best phase", best[0], "MSE", best[1])
print("worst phase", worst[0], "MSE", worst[1])





target = udp.target_signal #target sinjali (mesazhi qe du me shfaq)      


def spacecraft_signal(o, ph): #inputat orbita edhe faza
    nd, nl = udp.num_dro, udp.num_lyap
    if o < nd:    #me identifiku ne cilin orbite/databaze o                            
        f = udp.frequencies_dro[o]
        return udp._repeating_box_window(udp.t, (2*np.pi - ph)/(2*np.pi)/f, f)#i gatshem
    if o < nd + nl:                              
        i, F, n = o - nd, udp.frequencies_lyap, udp.num_lyap
    else:                                       
        i, F, n = o - nd - nl, udp.frequencies_axial, udp.num_axial
    train1 = udp._repeating_box_window(udp.t, (2*np.pi - ph)/(2*np.pi)/F[i], F[i])
    train2 = udp._repeating_box_window(udp.t, (ph + np.pi)/F[n + i], F[n + i])
    return np.clip(train1 + train2, 0, 1)        



x = np.zeros(N + N * udp.max_per_orbit)
x[479] = 1                                       
x[N + 479 * udp.max_per_orbit] = 1.0
_, _, mse_fitness = udp.fitness(x, postprocess=True)
mse_mine = np.mean((spacecraft_signal(479, 1.0) - target) ** 2)
print("check:", mse_fitness, mse_mine)




phases = np.linspace(0, 2*np.pi, 500, endpoint=False)   # 500 fazat qe munen mu bo
results = []
for o in range(udp.num_orbits):                         
    if o % 100 == 0:
        print("working on orbit", o, "of", udp.num_orbits)
    for ph in phases:                                    # itero ne secilen faze
        s = spacecraft_signal(o, ph)
        good = np.sum(s * target)                        # kur mbulohen si duhet
        bad = np.sum(s * (1 - target))                   # kur gabim
        results.append((good - bad, o, ph))

results.sort(reverse=True)                               # e para o ma e perafterta
print("top 10 single spacecraft (gain, orbit, phase):")
for g, o, ph in results[:10]:
    print(round(g), o, round(ph, 3))





# 1) What does the best stamp look like?
o, ph = 179, 4.386
period_days = udp.db_dro[o][6] / (2*np.pi) * udp.synodic_period
s = spacecraft_signal(o, ph)
on = s > 0.5
starts = np.where(np.diff(on.astype(int)) == 1)[0] + 1      
on_black = sum(target[min(k + 5, len(target) - 1)] for k in starts) 
print("orbit 179 period (days):", period_days)
print("boxes:", len(starts), "| boxes landing on black:", int(on_black))


best_per_orbit = {}
for g, o, ph in results:                   
    if o not in best_per_orbit:
        best_per_orbit[o] = (g, ph)
top = sorted(best_per_orbit.items(), key=lambda kv: kv[1][0], reverse=True)[:10]
print("top 10 different orbits (gain, orbit, phase):")
for o, (g, ph) in top:
    print(round(g), o, round(ph, 3))








# ---- Greedy loop ----
K = 12000                                   
cand = results[:K]                          
cand_orbit = np.array([o for g, o, ph in cand])
cand_phase = np.array([ph for g, o, ph in cand])


S = np.array([(spacecraft_signal(o, ph) > 0.5) for g, o, ph in cand], dtype=np.float32)
tgt = target.astype(np.float32)

cur = np.zeros_like(tgt)                     
used = np.zeros(udp.num_orbits, dtype=int)   
chosen = []                                  

for step in range(100):                      
    free = 1.0 - cur                        
    new_black = S @ (tgt * free)
    new_white = S @ ((1.0 - tgt) * free)   
    gain = new_black - new_white
    gain[used[cand_orbit] >= 5] = -1e9      
    k = int(np.argmax(gain))                 
    if gain[k] <= 0:
        print("no candidate helps any more")
        break

    cur = np.maximum(cur, S[k])             
    used[cand_orbit[k]] += 1
    chosen.append((int(cand_orbit[k]), float(cand_phase[k])))

    wrong = float(np.sum(np.abs(cur - tgt)))
    print(f"step {step+1}: orbit {cand_orbit[k]}, gain {gain[k]:.0f}, wrong {wrong:.0f}, MSE {wrong/len(tgt):.4f}")
    if wrong <= 125:                       
        break


x = np.zeros(N + N * udp.max_per_orbit)
count = np.zeros(N, dtype=int)
for o, ph in chosen:
    x[N + o * udp.max_per_orbit + count[o]] = ph   
    x[o] = count[o]                                
obj, num_selected, mse = udp.fitness(x, postprocess=True)
print("official score:", num_selected, "spacecraft, MSE", mse, "feasible:", mse <= 0.05)