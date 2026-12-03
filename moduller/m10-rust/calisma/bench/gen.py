"""Sample data for benchmarking: python3 bench/gen.py LINES [SEED] > data.txt"""
import random
import sys

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
keys = ["".join(r.choice("abcdefghijklmnop") for _ in range(r.randint(6, 12))) for _ in range(500)]
w = sys.stdout.write
for _ in range(n):
    w(f"{r.choice(keys)},{r.randint(-10**6, 10**6)}\n")
