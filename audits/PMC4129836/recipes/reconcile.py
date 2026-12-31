"""Reconcile published aggregates in Walker et al. (PMC4129836), pp. 107-111."""


def pct(count, total):
    return f"{100 * count / total:.1f}%"


n = 27130
# Results and Table 4. Patients febrile at either reading (Table 2)
# partition into initially febrile and newly febrile, assuming complete pairs.
later_only = 5093
assert sum([4714, 160, 219]) == later_only
initially_afebrile = n - (6668 - later_only)
assert initially_afebrile == 25555
assert pct(later_only, n) == "18.8%"
assert pct(later_only, initially_afebrile) == "19.9%"
print("Later fever only, full and initially afebrile denominators:",
      pct(later_only, n), pct(later_only, initially_afebrile))

# Results vs Table 2, before rectal measurement.
assert pct(2829, n) == "10.4%"
assert pct(2070, n) == "7.6%"
print("Antipyretics, prose and table:", pct(2829, n), pct(2070, n))

# Oral, axillary, temporal, in that order (Results vs Table 3).
assert sum([25513, 634, 983]) == n
table_total = sum([25558, 638, 988])
assert table_total == 27184 and table_total - n == 54
print("Route totals, prose and table:", n, table_total)

# Table 1 and Results. No exact subgroup ICU/OR count is supplied.
assert pct(1575, n) == "5.8%"
assert pct(636, later_only) == "12.5%"
print("Full ICU/OR and subgroup early antipyretic rates:",
      pct(1575, n), pct(636, later_only))

# Table 2 means and Results threshold counts.
assert round(99.5 - 98.2, 1) == 1.3
assert [pct(k, n) for k in (7025, 1344, 243)] == ["25.9%", "5.0%", "0.9%"]
