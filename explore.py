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
