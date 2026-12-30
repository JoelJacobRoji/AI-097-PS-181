# BR-08 allocation order

The allocator filters eligible certificates before sorting. Category I still
reserves RC tonnes first (BR-04). Category II still tries its own certificates
before substitution (BR-07). Each pass uses the same key in allocation.py.

Python compares the key from left to right. Earlier expiry wins, then
older generation date. For equal dates, RC recycling ranks 0, plain
recycling 1 and EOL 2. Equal ranks use ascending certificate ID strings.
Expiry falls on 1 April after the last usable FY.

## Illustrative Category III example

For a 100 t target in FY 2026-27, X from 31 March 2026 supplies 10 t.
Y (EOL, 1 April 2026) supplies 10 t before the newer May certificates.
All remaining certificates are dated 1 May 2026. Z (RC recycling) supplies
30 t, then plain B supplies 30 t and plain C supplies 20 of its 30 t.
A (EOL) stays unused even though its ID comes first alphabetically.

The Category III regression test repeats this scenario in three input orders.
For viva practice, predict what changes if C was generated on 30 April.
