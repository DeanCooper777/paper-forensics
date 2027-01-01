import math
left = math.log(0.67) - math.log(0.03)
right = math.log(5.64) - math.log(0.67)
asym = abs(left - right) / (left + right)
assert asym > 0.15, f'symmetric: {asym}'
print(f'VERIFIED log-CI asymmetry: left={left:.4f}, right={right:.4f}, asym={asym:.3f}')
