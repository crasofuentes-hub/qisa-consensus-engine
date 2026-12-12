# Decision rule

For a group of n numeric proposals, let d be the mean absolute distance over all unordered pairs. Coherence is 1 / (1 + d). A single proposal has coherence 1 in the library. The workbench requires at least two.

Each opinion receives its supplied confidence times the group coherence. This common factor preserves confidence ranking except for floating-point ties. Equal scores use the lexicographically smallest stable identifier, the first 16 hexadecimal digits of the SHA-256 hash of the name encoded as UTF-8. Renaming a perspective can change a tie.

For 12, 14 and 18 the three distances are 2, 6 and 4. Their mean is 4, hence coherence is 0.2. The range is 6. A large value range in a different unit can lower coherence even if the physical estimates are unchanged.

The workbench also calculates a confidence-weighted arithmetic mean and an unweighted median. Both are descriptive. Neither changes the selected proposal.
