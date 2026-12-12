import numpy as np


def make_noise(seed: int, dim: int) -> np.ndarray:
    """The same seed always gives the same noise vector."""
    return np.random.default_rng(seed).standard_normal(dim)


def rank_shape(scores) -> np.ndarray:
    """Replace scores by ranks centered on 0 (range -0.5 to 0.5); ties share a rank."""
    scores = np.asarray(scores, dtype=float)
    _, inverse, counts = np.unique(scores, return_inverse=True, return_counts=True)
    ends = np.cumsum(counts)
    starts = ends - counts
    average_rank = (starts + ends - 1) / 2
    ranks = average_rank[inverse.reshape(-1)]
    return ranks / (len(scores) - 1) - 0.5


def es_update(weights, seeds, scores_plus, scores_minus, sigma, alpha) -> np.ndarray:
    """One ES step with mirrored sampling and rank-based fitness shaping."""
    n = len(seeds)
    shaped = rank_shape(np.concatenate([scores_plus, scores_minus]))
    u_plus, u_minus = shaped[:n], shaped[n:]
    gradient = np.zeros_like(weights)
    for seed, up, um in zip(seeds, u_plus, u_minus, strict=True):
        gradient += (up - um) * make_noise(seed, len(weights))
    return weights + alpha / (2 * n * sigma) * gradient


def es_step(weights, fitness, generation, npop, sigma, alpha, base_seed=0):
    """Run one whole generation in one process. Returns (new_weights, all_scores)."""
    seeds = [base_seed + generation * npop + i for i in range(npop)]
    plus, minus = [], []
    for seed in seeds:
        noise = make_noise(seed, len(weights))
        plus.append(fitness(weights + sigma * noise))
        minus.append(fitness(weights - sigma * noise))
    plus, minus = np.array(plus), np.array(minus)
    new_weights = es_update(weights, seeds, plus, minus, sigma, alpha)
    return new_weights, np.concatenate([plus, minus])