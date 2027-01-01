# Independent arithmetic checks of Klein et al. (JAMA 2021), separate from repository detectors.
import math, re
from pathlib import Path

lines = ['### Table 2. Vaccine Doses Administered to the Surveillance Population, December 14, 2020-June 26, 2021.', '| BNT162b2 (N) | mRNA-1273 (N) | Both mRNA vaccines (N) | Surveillance population ≥12 y, No.a |', 'Dose 1 | Dose 2 | Dose 1 | Dose 2 | Dose 1 | Dose 2 | Total doses |', 'Total | 3 539 611 | 3 214 737 | 2 636 202 | 2 454 578 | 6 175 813 | 5 669 315 | 11 845 128 | 10 162 227 |', 'Sex | | | | | | | | |', 'Female | 1 909 585 | 1 738 663 | 1 435 437 | 1 341 000 | 3 345 022 | 3 079 663 | 6 424 685 | 5 326 063 |', 'Male | 1 630 026 | 1 476 074 | 1 200 765 | 1 113 578 | 2 830 791 | 2 589 652 | 5 420 443 | 4 836 164 |', 'Age group, y | | | | | | | | |', '12-15 | 213 814 | 152 494 | 0 | 0 | 213 814 | 152 494 | 366 308 | 558 130 |', '16-17 | 139 660 | 120 488 | 0 | 0 | 139 660 | 120 488 | 260 148 | 280 784 |', '18-49 | 1 624 340 | 1 468 324 | 1 171 064 | 1 065 998 | 2 795 404 | 2 534 322 | 5 329 726 | 5 124 940 |', '50-64 | 816 597 | 760 201 | 719 892 | 676 251 | 1 536 489 | 1 436 452 | 2 972 941 | 2 329 719 |', '65-74 | 438 496 | 417 945 | 450 819 | 429 666 | 889 315 | 847 611 | 1 736 926 | 1 139 752 |', '≥75 | 306 704 | 295 285 | 293 929 | 282 290 | 600 633 | 577 575 | 1 178 208 | 728 902 |', 'Race and ethnicity | | | | | | | | |', 'American Indian/Alaska Native | 10 296 | 9295 | 8349 | 7675 | 18 645 | 16 970 | 35 615 | 31 430 |', 'Asian | 576 803 | 528 677 | 364 432 | 343 035 | 941 235 | 871 712 | 1 812 947 | 1 234 172 |', 'Black, non-Hispanic | 184 621 | 163 717 | 150 120 | 137 608 | 334 741 | 301 325 | 636 066 | 668 516 |', 'Hispanic/Latino | 767 978 | 679 008 | 616 513 | 567 361 | 1 384 491 | 1 246 369 | 2 630 860 | 2 509 139 |', 'Native Hawaiian/Pacific Islander | 22 858 | 20 562 | 16 053 | 14 856 | 38 911 | 35 418 | 74 329 | 61 880 |', 'White, non-Hispanic | 1 477 545 | 1 368 800 | 1 148 149 | 1 080 562 | 2 625 694 | 2 449 362 | 5 075 056 | 4 130 350 |', 'Multiple/otherb | 123 770 | 111 871 | 88 600 | 82 433 | 212 370 | 194 304 | 406 674 | 338 984 |', 'Unknown | 375 740 | 332 807 | 243 986 | 221 048 | 619 726 | 553 855 | 1 173 581 | 1 187 756 |', 'Open in a new tab', 'a', 'Total enrolled population that has Emergency Use Authorization for existing COVID-19 vaccines. All enrolled persons aged 12 years or older are included in the weekly COVID-19 vaccine surveillance.', 'b', 'Includes persons with more than 1 non-Hispanic race and ethnicity and all other non-Hispanic races and ethnicities.', 'The number of outcome events during the 21-day risk interval ranged from 0 for Kawasaki disease to 1059 (1612 per 1 000 000 person-years) for ischemic stroke (Table 3). In weekly analyses, none of the outcomes met the signaling criteria of 1-sided P < .0048 (Table 3). In analyses through June 26, 2021, the incidence per 1 000 000 person-years during the risk and comparison intervals and adjusted RR ranged from 45 vs 69 (RR, 0.70; 95% CI, 0.39-1.28) for disseminated intravascular coagulation to 9 vs 6 (RR, 2.60; 95% CI, 0.47-20.66) for thrombotic thrombocytopenic purpura. For the most frequent outcomes, the incidence per 1 000 000 person-years during the risk vs comparison intervals and adjusted RR for ischemic stroke were 1612 vs 1781 (RR, 0.97; 95% CI, 0.87-1.08); for appendicitis, 1179 vs 1345 (RR, 0.82; 95% CI, 0.73-0.93); for acute myocardial infarction, 935 vs 1030 (RR, 1.02; 95% CI, 0.89-1.18); for venous thromboembolism, 952 vs 896 (RR, 1.16; 95% CI, 1.00-1.34); and for Bell palsy, 822 vs 825 (RR, 1.00; 95% CI, 0.86-1.17). The highest estimates of excess cases per million doses were 7.5 (95% CI, –0.1 to 14.0) for venous thromboembolism and 1.2 (95% CI, –6.9 to 8.3) for acute myocardial infarction (Table 3).', '### Table 3. Outcome Events in the 21-Day Risk Interval After Either Vaccine Dose Compared, on the Same Calendar Day, With Outcome Events in Individuals 22-42 Days After Their Most Recent Dose, December 14, 2020-June 26, 2021.', 'Outcome | Events in risk interval', '(events/million person-years)a | Events in comparison interval', '(events/million person-years)a,b | Adjusted rate ratioc (95% CI)d | P value | Signal, 1-sided P < .0048e | Excess cases in risk interval per million doses (95% CI)f |', '2-Sidedd | 1-Sided |', 'Thrombotic thrombocytopenic purpura | 6 (9.1) | 2 (5.5) | 2.60 (0.47-20.66) | .29 | .23 | No | 0.3 (–0.6 to 0.5) |', 'Cerebral venous sinus thrombosisg | 7 (10.6) | 3 (8.2) | 1.55 (0.37-8.17) | .59 | .41 | No | 0.2 (–1.1 to 0.5) |', 'Transverse myelitisg | 2 (3.0) | 1 (2.7) | 1.45 (0.10-47.73) | .82 | .64 | No | 0.1 (–1.6 to 0.2) |', 'Encephalitis/myelitis/encephalomyelitis | 16 (25.7) | 5 (13.7) | 1.27 (0.45-4.10) | .69 | .44 | No | 0.3 (–1.8 to 1.1) |', 'Myocarditis/pericarditis | 87 (131.7) | 39 (106.9) | 1.18 (0.79-1.79) | .44 | .25 | No | 1.2 (–2.1 to 3.3) |', 'Venous thromboembolism | 626 (951.9) | 327 (895.9) | 1.16 (1.00-1.34) | .05 | .03 | No | 7.5 (–0.1 to 14.0) |', 'Immune thrombocytopenia | 48 (72.6) | 23 (63.0) | 1.12 (0.65-1.97) | .70 | .40 | No | 0.4 (–2.2 to 2.1) |', 'Convulsions/seizures | 285 (431.3) | 150 (411.0) | 1.04 (0.84-1.29) | .74 | .39 | No | 0.9 (–4.8 to 5.6) |', 'Acute myocardial infarction | 613 (935.3) | 375 (1030.2) | 1.02 (0.89-1.18) | .75 | .39 | No | 1.2 (–6.9 to 8.3) |', 'Pulmonary embolism | 503 (762.8) | 290 (794.6) | 1.01 (0.86-1.19) | .92 | .48 | No | 0.4 (–7.2 to 6.9) |', 'Bell palsy | 535 (821.8) | 301 (824.7) | 1.00 (0.86-1.17) | .99 | .52 | No | 0.0 (–7.9 to 6.7) |', 'Stroke, ischemic | 1059 (1611.8) | 650 (1780.9) | 0.97 (0.87-1.08) | .61 | .70 | No | –2.7 (–13.8 to 7.2) |', 'Stroke, hemorrhagic | 240 (364.7) | 149 (408.2) | 0.90 (0.72-1.13) | .37 | .83 | No | –2.3 (–8.3 to 2.5) |', 'Thrombosis with thrombocytopenia syndrome | 73 (112.0) | 53 (145) | 0.86 (0.58-1.27) | .45 | .81 | No | –1.0 (–4.6 to 1.4) |', 'Appendicitis | 762 (1178.9) | 491 (1345.2) | 0.82 (0.73-0.93) | .002 | >.99 | No | –14.8 (–25.5 to –5.3) |', 'Guillain-Barré syndromeg | 10 (15.1) | 6 (16.4) | 0.70 (0.22-2.31) | .53 | .83 | No | –0.4 (–3.0 to 0.5) |', 'Disseminated intravascular coagulation | 30 (45.4) | 25 (68.5) | 0.70 (0.39-1.28) | .25 | .91 | No | –1.1 (–4.1 to 0.6) |', 'Kawasaki disease | 0 | 2 (5.5) | 0.00 (0.00-2.52) | .16 | .16 | No | –0.3 (–0.3 to 0.0) |', 'Acute disseminated encephalomyelitisg | 2 (3.0) | 0 | NE (0.07-NE) | .66 | .66 | No | 0.2 (–2.5 to NE) |', 'Open in a new tab', 'Abbreviation: NE, not estimable.', 'a', 'There were 660 766 person-years of follow-up in the risk interval and 364 988 person-years in the comparison interval.', 'b', 'Comparison interval was 22 to 42 days after either dose 1 or 2. The smaller case counts were due to the reduced available person-time of follow-up in the comparison interval. Most comparator follow-up was 22 to 42 days after dose 2 but some was 22 to 42 days after dose 1 in individuals who had not received dose 2.', 'c', 'Overall estimate from Poisson regression stratified by site, 5-year age group, sex, race and ethnicity, and calendar date.', 'd', 'CIs and P values do not account for the multiple chances for a false-positive signal during surveillance.', 'e', 'One-sided P < .0048 required for a signal. This keeps the probability of a false-positive signal (owing to chance alone) below .05 in 2 years of surveillance.', 'f', 'CIs for the excess risk estimates were based on the CIs of the corresponding adjusted rate ratios.', 'g', 'Only medical record–confirmed cases are included in the analysis.', 'None of the 10 cerebral venous sinus thrombosis cases were associated with thrombocytopenia.', 'None of the dose 1, dose 2, and vaccine product analyses met the signaling criteria of a 1-sided P < .0048 (eTable 3 in the Supplement).', 'During days 0 to 21 postvaccination, there were a total of 34 cases of confirmed myocarditis/pericarditis among individuals aged 12 to 39 years, of whom 53% were aged 12 to 24 years, 85% were male, 82% were hospitalized (median length of stay, 1 day), and nearly all were recovered at record review (eTable 4 in the Supplement). Cases were significantly clustered within the 0 to 5 days after vaccination (P < .001) (eFigure 2 in the Supplement). In supplemental analyses using vaccinated concurrent comparators, incidence per 1 000 000 person-years during the risk vs comparison intervals and adjusted RR were 321 vs 35 (RR, 9.83; 95% CI, 3.35-35.77) during days 0 to 7 after vaccination, corresponding to 6.3 additional cases per million doses (95% CI, 4.9-6.8) (Table 4). After dose 2, RR estimates were higher for both BNT162b2 and mRNA-1273 vaccines (eTable 5 in the Supplement).', '### Table 4.']

def section(start, end):
    i = next(i for i,l in enumerate(lines) if l.startswith(start))
    j = next(j for j in range(i+1,len(lines)) if lines[j].startswith(end))
    return lines[i:j]

# Table 2 dose totals
rows = {}
for l in section("### Table 2.", "### Table 3."):
    c=[x.strip() for x in l.split("|")]
    if len(c)>=9 and all(re.fullmatch(r"[\d ]+",x or "x") for x in c[1:9]):
        rows[c[0]]=[int(x.replace(" ","")) for x in c[1:9]]
bad=[]
for name,v in rows.items():
    expected=[v[0]+v[2],v[1]+v[3]]
    if v[4:6]!=expected or v[6]!=v[4]+v[5]:
        bad.append((name,v))
print("Table 2 rows checked:",len(rows),"row mismatches:",bad)
groups={}
current=None
for l in section("### Table 2.", "### Table 3."):
    c=[x.strip() for x in l.split("|")]
    if c[0] in ("Sex","Age group, y","Race and ethnicity"):
        current=c[0]; groups[current]=[]
    elif c[0] in rows and c[0]!="Total":
        groups[current].append(rows[c[0]])
for g,vals in groups.items():
    sums=[sum(v[k] for v in vals) for k in range(8)]
    print("Table 2 column totals",g,"match" if sums==rows["Total"] else f"MISMATCH {sums} vs {rows['Total']}")
print("Text says ages 18-49 received 5,124,940 doses; Table 2 population =",rows["18-49"][7],"and total doses =",rows["18-49"][6])
assert rows["18-49"][7]==5124940 and rows["18-49"][6]==5329726

# Table 3 rates and excess cases
def num(s):
    return float(s.replace("–","-").replace(" ",""))
print("\nTable 3 recalculation")
checked_rows=[]
rate_issues=[]
excess_outside=[]
for l in section("### Table 3.","### Table 4."):
    c=[x.strip() for x in l.split("|")]
    if len(c)<8 or c[6] not in ("No","Yes"): continue
    out=[c[0]]
    counts=[]
    for col,pt in [(1,660766),(2,364988)]:
        m=re.fullmatch(r"(\d+)(?: \(([\d.]+)\))?",c[col])
        assert m,(c[0],c[col])
        n=int(m.group(1)); rate=n/pt*1e6
        rep=float(m.group(2)) if m.group(2) else 0.0
        counts.append((n,rate,rep))
        tol=0.05
        if m.group(2) and "." not in m.group(2): tol=0.5
        if abs(rate-rep)>tol+1e-9:
            rate_issues.append(f"{c[0]} col {col}: reported {rep}, overall-denominator rate {rate:.2f}")
    out.append(f"events {counts[0][0]} vs {counts[1][0]}")
    m=re.fullmatch(r"([\d.]+) \((.+)\)",c[3])
    if m and float(m.group(1))>0:
        rr=float(m.group(1))
        lo,hi=map(float,m.group(2).split("-"))
        crude=counts[0][1]
        def excess(x): return (crude-crude/x)*21/365.25
        out.append(f"RR {c[3]}; excess reported {c[7]}; approx excess from reported RR {[round(excess(x),2) for x in (rr,lo,hi)] if lo>0 else round(excess(rr),2)}")
    em=re.fullmatch(r"(.+?) \((.+) to (.+)\)",c[7])
    if em:
        try:
            e,lo,hi=map(num,em.groups())
            if not lo<=e<=hi: excess_outside.append((c[0],c[6]))
        except ValueError: pass
    print(" | ".join(out))
    checked_rows.append(" | ".join(out))
assert any("RR " in x for x in checked_rows)
print("Table 3 rows checked:",len(checked_rows))
print("Rate differences beyond rounding:",rate_issues)
print("Excess-case estimates outside reported intervals:",excess_outside)

print("\nFlagged interval: eTable 5, BNT162b2, days 0-7, dose 1, 1 vs 3 events")
est,lo,hi=2.17,0.06,29.95
left,right=math.log(est/lo),math.log(hi/est)
print(f"log distances {left:.4f}, {right:.4f}; asymmetry {abs(left-right)/(left+right):.4f}")

print("\nAnaphylaxis percentages, 52/55 female:",round(52/55*100,1),"; first dose",round(45/55*100,1))
ratios=[(30,4.8),(25,5.1)]
print("Approximate anaphylaxis denominators (millions of doses):",[round(n/r,2) for n,r in ratios])
print("Outcomes: comparative 19 + descriptive 4 =",19+4)
