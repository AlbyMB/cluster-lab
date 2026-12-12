import gymnasium as gym
import numpy as np

OBS, HIDDEN, ACTIONS = 4, 8, 2
DIM = OBS * HIDDEN + HIDDEN + HIDDEN * ACTIONS + ACTIONS


def unpack(weights):
    i = 0
    w1 = weights[i : i + OBS * HIDDEN].reshape(OBS, HIDDEN)
    i += OBS * HIDDEN
    b1 = weights[i : i + HIDDEN]
    i += HIDDEN
    w2 = weights[i : i + HIDDEN * ACTIONS].reshape(HIDDEN, ACTIONS)
    i += HIDDEN * ACTIONS
    b2 = weights[i : i + ACTIONS]
    return w1, b1, w2, b2


def act(weights, observation):
    w1, b1, w2, b2 = unpack(weights)
    hidden = np.tanh(observation @ w1 + b1)
    return int(np.argmax(hidden @ w2 + b2))


def play(weights, env, seed):
    observation, _ = env.reset(seed=seed)
    total = 0.0
    while True:
        observation, reward, terminated, truncated, _ = env.step(
            act(weights, observation)
        )
        total += reward
        if terminated or truncated:
            return total


def make_fitness(episodes=3, first_seed=0):
    env = gym.make("CartPole-v1")

    def fitness(weights):
        return float(
            np.mean([play(weights, env, first_seed + e) for e in range(episodes)])
        )

    return fitness