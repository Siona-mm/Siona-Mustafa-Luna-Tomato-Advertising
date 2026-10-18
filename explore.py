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