"""PMC13849962 (10.1186/s12879-026-14450-9): recompute what the printed tables allow.
Inputs typed from the JATS XML, Tables 1-5. Adjusted ORs need individual data and are not recomputed."""
from math import exp, log, sqrt
from scipy.stats import chi2_contingency, norm

Z = norm.ppf(0.975)


def crude(a, b, c, d):
    """OR of being a case: exposed (a cases, b controls) vs reference (c, d); Woolf 95% CI; Wald p."""
    o, se = a * d / (b * c), sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return o, o * exp(-Z * se), o * exp(Z * se), 2 * norm.sf(abs(log(o)) / se)


def near(x, y, tol):
    return abs(x - y) <= tol


def show(name, r, printed):
    print(f"{name:34s} OR {r[0]:6.3f} ({r[1]:.2f}-{r[2]:.2f})  inverse {1/r[0]:6.3f}  p={r[3]:.2g}  printed {printed}")


# Table 5, rows whose crude OR reproduces in the stated direction
ok = {
    "No formal education vs tertiary": ((26, 4, 7, 14), 13.0),
    "Secondary vs tertiary": ((64, 92, 7, 14), 1.39),
    "Primary vs tertiary": ((56, 43, 7, 14), 2.67),
    "Single vs divorced/widowed": ((83, 69, 10, 19), 2.29),
    "Good vs poor ART adherence": ((45, 123, 108, 30), 0.10),
    "TB drug resistance yes vs no": ((45, 16, 108, 137), 3.65),
    "CD4 201-499 vs >=500": ((60, 65, 39, 72), 1.70),
    "CD4 <200 vs >=500": ((54, 16, 39, 72), 6.23),
}
print("Reproduce (within 3%)")
for k, (t, pr) in ok.items():
    r = crude(*t)
    show(k, r, pr)
    assert near(r[0], pr, 0.03 * pr)

# Table 5, rows where the printed OR is on the other side of 1
print("Opposite direction to the printed counts")
inv = {
    "Male vs female": ((83, 107, 70, 46), 1.99),
    "Extra-pulmonary vs pulmonary": ((32, 22, 121, 131), 0.64),
    "Unemployed vs housewife": ((58, 63, 30, 12), 2.32),
    "Student vs housewife": ((49, 41, 30, 12), 2.09),
    "Daily labourer vs housewife": ((16, 37, 30, 12), 15.41),
}
for k, (t, pr) in inv.items():
    r = crude(*t)
    show(k, r, pr)
    assert (r[0] - 1) * (pr - 1) < 0
for k in ("Male vs female", "Extra-pulmonary vs pulmonary", "Student vs housewife"):
    t, pr = inv[k]
    assert near(1 / crude(*t)[0], pr, 0.03 * pr)
assert round(1 / crude(32, 22, 121, 131)[0], 2) == 0.64
assert near(1 / crude(16, 37, 30, 12)[0], 5.78, 0.01)      # not 15.41
assert near(1 / crude(58, 63, 30, 12)[0], 2.72, 0.01)      # not 2.32

# Inferred, not printed: counts of 6 and 68 in place of 16 and 58 give the printed inverse ORs and keep the column at 153
dl, un = crude(6, 37, 30, 12), crude(68, 63, 30, 12)
print(f"6/37:  inverse {1/dl[0]:.2f} ({1/dl[2]:.2f}-{1/dl[1]:.2f}), printed 15.41 (5.2-45.9)")
print(f"68/63: inverse {1/un[0]:.2f} ({1/un[2]:.2f}-{1/un[1]:.2f}), printed 2.32 (1.09-4.91)")
assert near(1/dl[0], 15.41, 0.011) and near(1/dl[2], 5.2, 0.051) and near(1/dl[1], 45.9, 0.051)
assert near(1/un[0], 2.32, 0.005) and near(1/un[2], 1.09, 0.006) and near(1/un[1], 4.91, 0.006)
assert 16 + 49 + 58 + 30 == 6 + 49 + 68 + 30 == 153 and 37 + 41 + 63 + 12 == 153

# Married: printed 1.30 (0.81-2.1)
m, s = crude(60, 65, 10, 19), crude(83, 69, 60, 65)
show("Married vs divorced/widowed", m, 1.30)
show("Single vs married", s, 1.30)
assert near(m[0], 1.75, 0.01) and near(s[0], 1.30, 0.005) and near(s[1], 0.81, 0.005) and near(s[2], 2.1, 0.05)

# Upper limits
e = crude(26, 4, 7, 14)
print(f"No education COR upper limit {e[2]:.1f}, printed 22.2")
assert near(e[1], 3.24, 0.005) and near(e[2], 52.2, 0.05)
lo, hi = 12.265**2 / 3.635, 12.275**2 / 3.625
print(f"Daily labourer AOR upper limit implied by 12.27 and 3.63: {lo:.1f}-{hi:.1f}, printed 21.06")
assert lo > 41 and hi < 42

# Table 2/3 variables that are absent from Table 5 (rule: p < 0.25 enters the model)
print("Crude p-values for variables absent from Table 5")
for k, t in {"Delay in TB treatment": (92, 125, 61, 28), "TB drug stock-out": (41, 30, 112, 123),
             "ART drug stock-out": (93, 80, 60, 73), "Substance use": (51, 61, 102, 92)}.items():
    r = crude(*t)
    show(k, r, "none")
    assert r[3] < 0.25
p = chi2_contingency([[76, 45, 25, 6], [49, 75, 22, 8]])[1]
print(f"TB diagnosis method chi-square p={p:.4f}")
assert p < 0.01

# Totals
assert round(100 * 48 / 153, 1) == 31.4 and round(100 * 48 / 124, 1) == 38.7   # stigma, controls
assert (42 + 56 + 39 + 7, 48 + 63 + 43 + 8) == (144, 162)          # follow-up visits
assert (76 + 45 + 25 + 6, 49 + 75 + 22 + 8) == (152, 154)          # diagnosis method
assert (13 + 30 + 53 + 56, 10 + 36 + 56 + 52) == (152, 154)        # ART timing
assert (32 + 41 + 28 + 20, 48 + 35 + 18 + 25) == (121, 126)        # barriers; reporting any: 120, 124
assert (121 + 131, 32 + 22) == (252, 54)                          # TB type; printed totals 257, 49
print("Stigma in controls: 48/153 = 31.4% (printed), 48/124 = 38.7%")
print("Column sums: visits 144/162, diagnosis 152/154, ART timing 152/154, barriers 121/126 (of 120/124), TB type 252 and 54")
print("ALL ASSERTIONS PASSED")
