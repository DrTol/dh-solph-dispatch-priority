# v0.2: User-facing priority ranks

- High (3), Medium (2), Low (1), Calculated (unranked).
- Rank values are ordinal category codes, **not objective-function penalties**.
- Optional aliases: 3, 2, 1, blank or null, accepted in configuration.
- Output JSON additionally includes `priority_ranks`.
- No change to physical or economic parameters, objective, economic tolerance, or solver sequence.
- Existing config remains backward-compatible.
- No DH Thermal GUI changes.
