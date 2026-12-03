"""tally: aggregate `key,value` lines.

Line rules (see parse_line):
  * surrounding whitespace is ignored; empty lines and lines starting with '#' are ignored
  * the value is the text after the LAST comma; the key is everything before it, without surrounding whitespace
  * the value is parsed with int(), so '+7', '-0', ' 12 ' and '1_000' are valid while '1e3', '0x10' and '' are not
  * a line without a comma, with an empty key or with an invalid value is skipped (and counted as skipped)
"""


class Skip(Exception):
    pass


def parse_line(line):
    """None for an ignored line, (key, value) for a valid one; raises Skip for an invalid one."""
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    key, sep, value = s.rpartition(",")
    key = key.strip()
    if not sep or not key:
        raise Skip(line)
    try:
        return key, int(value)
    except ValueError:
        raise Skip(line) from None


def split_lines(text):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def group(lines):
    groups, skipped = {}, 0
    for line in lines:
        try:
            r = parse_line(line)
        except Skip:
            skipped += 1
            continue
        if r is not None:
            groups.setdefault(r[0], []).append(r[1])
    return groups, skipped


def key_order(keys):
    return sorted(keys, key=lambda k: (k.lower(), k))


def rank(values, p):
    """Nearest-rank percentile of sorted values."""
    return values[(p * len(values) + 99) // 100 - 1]


def summarize(text):
    lines = split_lines(text)
    groups, skipped = group(lines)
    out = []
    for key in key_order(groups):
        vals = sorted(groups[key])
        n, total = len(vals), sum(vals)
        out.append(f"{key}\tcount={n}\tsum={total}\tmin={vals[0]}\tmax={vals[-1]}\tmean={total // n}"
                   f"\tp50={rank(vals, 50)}\tp90={rank(vals, 90)}")
    valid = sum(len(v) for v in groups.values())
    out.append(f"TOTAL\tlines={len(lines)}\tvalid={valid}\tskipped={skipped}\tkeys={len(groups)}")
    return out


def levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def similar(text, max_dist):
    groups, _ = group(split_lines(text))
    keys = key_order(groups)
    pairs = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if abs(len(a) - len(b)) > max_dist:
                continue
            d = levenshtein(a, b)
            if d <= max_dist:
                pairs.append((d, a, b))
    pairs.sort(key=lambda t: t[0])
    out = [f"{a}\t{b}\t{d}" for d, a, b in pairs]
    out.append(f"TOTAL\tkeys={len(keys)}\tpairs={len(pairs)}")
    return out
