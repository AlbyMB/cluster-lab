import sys

import numpy as np

solution = np.array([0.5, 0.1, -0.3])


def f(w):
    return -np.sum((w - solution) ** 2)


npop = int(sys.argv[1]) if len(sys.argv) > 1 else 50
sigma = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1
alpha = float(sys.argv[3]) if len(sys.argv) > 3 else 0.001

rng = np.random.default_rng(0)
w = rng.standard_normal(3)
for i in range(300):
    noise = rng.standard_normal((npop, 3))
    scores = np.array([f(w + sigma * n) for n in noise])
    advantage = (scores - scores.mean()) / scores.std()
    w = w + alpha / (npop * sigma) * noise.T @ advantage
    if i % 50 == 0 or i == 299:
        print(i, "distance to solution:", round(float(np.linalg.norm(w - solution)), 4))