import numpy as np

from lab.es.core import es_step, make_noise, rank_shape


def test_same_seed_same_noise():
    assert np.array_equal(make_noise(7, 5), make_noise(7, 5))
    assert not np.array_equal(make_noise(7, 5), make_noise(8, 5))


def test_rank_shape_orders_and_centers():
    assert np.allclose(rank_shape([3.0, 1.0, 2.0]), [0.5, -0.5, 0.0])


def test_rank_shape_ties_share_a_rank():
    assert np.allclose(rank_shape([5.0, 5.0, 5.0, 5.0]), 0.0)
    shaped = rank_shape([1.0, 2.0, 2.0, 3.0])
    assert shaped[1] == shaped[2]
    assert np.isclose(shaped.sum(), 0.0)


def test_weights_move_toward_the_optimum():
    solution = np.array([0.5, 0.1, -0.3])

    def fitness(w):
        return -np.sum((w - solution) ** 2)

    weights = np.zeros(3)
    start_distance = np.linalg.norm(weights - solution)
    for generation in range(100):
        weights, _ = es_step(
            weights, fitness, generation, npop=20, sigma=0.1, alpha=0.1
        )
    assert np.linalg.norm(weights - solution) < 0.2 * start_distance