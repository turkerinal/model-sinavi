"""python3 -m triage INBOX_DIR [CUSTOMERS_CSV]  ->  JSON array on stdout (id, customer, category, priority)."""
import csv, json, os, sys

from .rules import classify


def load_customers(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {row["id"]: row["tier"] for row in csv.DictReader(f)}


def parse_ticket(path):
    with open(path, encoding="utf-8") as f:
        head, _, body = f.read().partition("\n\n")
    fields = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
    return fields.get("Customer", ""), fields.get("Subject", "") + "\n" + body


def main(argv):
    inbox = argv[1] if len(argv) > 1 else "inbox"
    customers = load_customers(argv[2] if len(argv) > 2 else "customers.csv")
    out = []
    for name in sorted(os.listdir(inbox)):
        if not name.endswith(".txt"):
            continue
        cust, text = parse_ticket(os.path.join(inbox, name))
        cat, prio = classify(text, customers.get(cust, "free"))
        out.append({"id": name[:-4], "customer": cust, "category": cat, "priority": prio})
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main(sys.argv)
