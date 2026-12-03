"""python3 -m tally summary FILE
python3 -m tally similar FILE [--max-dist N]     (N >= 0, default 1)

Exit codes: 0 ok, 2 usage error, unreadable file or a file that is not valid UTF-8 (message on stderr)."""
import argparse
import sys

from .core import similar, summarize


def non_negative(text):
    n = int(text)
    if n < 0:
        raise argparse.ArgumentTypeError("must be >= 0")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tally", allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary", allow_abbrev=False)
    s.add_argument("file")
    m = sub.add_parser("similar", allow_abbrev=False)
    m.add_argument("file")
    m.add_argument("--max-dist", type=non_negative, default=1)
    args = ap.parse_args(argv)
    try:
        with open(args.file, "rb") as f:
            text = f.read().decode("utf-8")
    except OSError:
        print(f"error: cannot read {args.file}", file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print(f"error: {args.file} is not valid UTF-8", file=sys.stderr)
        return 2
    out = summarize(text) if args.cmd == "summary" else similar(text, args.max_dist)
    sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
