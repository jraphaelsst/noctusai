# Live scenarios, processos rev6 (owner request 2026-12-06: >= 30 insertions, start to finish, hard negotiations)

Rules: buyer "TESTE NN - <cenário>" (invented); no real CPF/phone; corretor = the owner's own user (no broker sees test cases); notices stay
dry_run; data is KEPT at the end (owner decision). One property per case unless the scenario says otherwise; record every property used,
because an accepted case can block real proposals on it.

Each case ends in an asserted state: stage shown, value, number of versions, history length, who it is with.

## A. Whole sale to closed (8)
01 financed, simple, accepted at first offer, every step to closed
02 cash, every step to closed
03 FGTS + financing
04 bank outside the list ("outro") + financing already approved elsewhere
05 down payment + 3 installments on different milestones (signature, certificates, date)
06 financed; credit REFUSED, new simulation, approved, closed
07 certificate with a problem, analysed, closed; registry demand (exigência) met
08 contract returned 3 times, 4 versions, then approved (needs the owner's phone code), signed, closed

## B. Hard, long negotiations (8)
09 2 rounds, accept
10 6 rounds alternating both sides, accept
11 14 rounds, small steps, accept at the seller's last price
12 20 rounds, buyer keeps changing the payment mix (financed -> cash -> financed), accept
13 seller RAISES the price mid-negotiation, buyer returns lower, meets in the middle
14 same side counters twice in a row
15 12 rounds and the buyer gives up
16 10 rounds and the seller refuses

## C. Competition and endings (6)
17-19 three proposals on ONE property; 18 accepted, 17 and 19 must leave by themselves
20 refused at once
21 accepted, then cancelled in the contract stage with a reason
22 accepted, cancelled late (registry), then reopened by the dono

## D. Limits and mistakes the system must handle (6)
23 offer far above list price
24 R$ 0 down payment
25 R$ 1 sale value; and R$ 99.999.999,99
26 buyer name with accents, apostrophe, 120 characters; long remarks
27 expired validity date in the past is refused with a clear message, then fixed and saved
28 sum that does not close cannot be saved

## E. Concurrency and daily use (4)
29 double click on "Registrar": one case only
30 same case in two tabs: the stale one is told, nothing is lost
31 files: PDF and JPG uploaded at 3 stages, opened again; wrong type and oversized refused
32 10 messages, deadline in the past shows late, deadline today, next responsible changed

Cross-checks after all: list counts = cases; search by property, code, buyer; filters; Financeiro totals equal the sum of the cases; history order.
