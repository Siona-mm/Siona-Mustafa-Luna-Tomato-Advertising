import sys
import numpy as np

sys.path.insert(0, "data")
from lta_udp import udp

x = np.load("best_x.npy")
obj, num_selected, mse = udp.fitness(x, postprocess=True)
print(num_selected, mse, mse <= 0.05)
udp.plot_signal(x)