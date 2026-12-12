import numpy as np

from lab.es.cartpole import DIM, act, make_fitness, unpack


def test_unpack_uses_every_weight():
    parts = unpack(np.arange(DIM, dtype=float))
    assert sum(part.size for part in parts) == DIM


def test_act_returns_a_valid_action():
    weights = np.random.default_rng(0).standard_normal(DIM)
    assert act(weights, np.array([0.0, 0.1, -0.05, 0.2])) in (0, 1)


def test_same_weights_same_score():
    weights = np.random.default_rng(0).standard_normal(DIM)
    fitness = make_fitness(episodes=2, first_seed=5)
    assert fitness(weights) == fitness(weights)