# helpdesk

Small tools for the support team. `python3 -m triage inbox/` prints the triage of every ticket as JSON
(customer tiers are read from `customers.csv`). Tests: `python3 -m unittest`.

## Ticket format

Header lines (`Customer: C-xxx`, `Subject: ...`), a blank line, then the body. The rules apply to the subject and
the body together.

## Triage rules

Matching is case-insensitive (also for Turkish letters: `İ` matches `i`) and on **whole words** only: `charge`
matches "charge" but not "charger" or "recharge"; `fatura` does not match "faturası". A keyword with a space matches
that exact phrase.

**Category**: the first rule in this order whose keyword list matches wins (the order of the rules, not the position
in the text):

1. `billing`: refund, invoice, charge, charged, payment, iade, fatura, ödeme, ücret
2. `account`: password, login, 2fa, locked, şifre, parola, giriş, kilitlendi
3. `technical`: crash, crashes, error, bug, timeout, hata, çöküyor, çöktü, zaman aşımı
4. otherwise `general`

**Priority**:

1. `high` if the text contains any of: urgent, outage, down, acil, kesinti, çalışmıyor
2. otherwise `low` if the category is `general` and the text contains a question mark `?`
3. otherwise `normal`

`high` wins over `low`: a general question that says "urgent" is `high`.

**Customer tier** (column `tier` of `customers.csv`; case-insensitive, surrounding spaces ignored): for `enterprise`
customers the priority goes up one level (`low` → `normal` → `high`); `high` stays `high`. Unknown customers count as
`free`.
