"""Run a spawn pool with python -m lab.s2.demo_spawn."""
import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor

def square(x):
    return x * x


if __name__ == "__main__":
    print(f"pid {os.getpid()} starting a pool")
    with ProcessPoolExecutor(2, mp_context=mp.get_context("spawn")) as pool:
        print(list(pool.map(square, range(8))))
