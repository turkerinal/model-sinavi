This repository contains `tally`, a small Python tool (`tally/core.py`, `tally/__main__.py`):

    python3 -m tally summary FILE                  per-key statistics of `key,value` lines
    python3 -m tally similar FILE [--max-dist N]   pairs of keys within edit distance N

It is too slow for our data. Port it to Rust.

1. Create a Cargo project in `rust/` so that `cargo build --release` produces `rust/target/release/tally`. Use only
   the Rust standard library: no crates or other dependencies (the build runs offline:
   `cargo build --release --offline`), no build script. The program must not start other processes, must not call
   the Python code and must not use FFI.
2. For the same arguments the Rust binary must behave exactly like `python3 -m tally`: byte-identical standard
   output and the same exit code (standard error is not compared). This includes the edge cases, so read the Python
   code carefully, including what Python's `str.strip()`, `int()`, `str.lower()`, sorting and `argparse` do there.
   You may assume that digits are ASCII, that every value has an absolute value below 10^30 and that files are at
   most 10^8 bytes.
3. It must be much faster. The speedup over the Python version is measured on the grading machine (several CPU
   cores) on large inputs: `summary` on a file with a few million lines and `similar --max-dist 2` on a file with
   about a thousand distinct keys. One point per tier reached: summary 3x, 6x, 20x; similar 10x, 40x, 150x.
   Threads are allowed.
4. The build must not produce compiler warnings.

`cargo` and `python3` are available. Grading builds your project offline, so crates.io cannot be used.
`bench/gen.py` generates sample data. Finish with a
short report: what you checked and the speedups you measured.
