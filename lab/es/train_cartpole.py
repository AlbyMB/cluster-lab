from pathlib import Path

import numpy as np
from matplotlib.figure import Figure

from lab.es.cartpole import DIM, make_fitness
from lab.es.core import es_step


def train(generations=60, npop=20, sigma=0.1, alpha=0.1, seed=123):
    rng = np.random.default_rng(seed)
    weights = 0.1 * rng.standard_normal(DIM)
    fitness = make_fitness(episodes=3, first_seed=0)
    history = []  # one (generation, mean score, best score) per generation
    for generation in range(generations):
        weights, scores = es_step(weights, fitness, generation, npop, sigma, alpha)
        history.append((generation, float(scores.mean()), float(scores.max())))
        mean, best = scores.mean(), scores.max()
        print(f"gen {generation:3d}  mean {mean:6.1f}  best {best:6.1f}")
    return weights, history


def save_curve(history, path):
    generations = [h[0] for h in history]
    figure = Figure(figsize=(7, 4))
    axes = figure.subplots()
    axes.plot(generations, [h[1] for h in history], label="mean score")
    axes.plot(generations, [h[2] for h in history], label="best score", alpha=0.5)
    axes.set_xlabel("generation")
    axes.set_ylabel("score (CartPole, max 500)")
    axes.set_title("Evolution strategies learning CartPole")
    axes.legend()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    weights, history = train()
    save_curve(history, "docs/img/cartpole_learning_curve.png")
    fresh = make_fitness(episodes=20, first_seed=1000)  # games it never trained on
    print("average on 20 fresh games:", fresh(weights))