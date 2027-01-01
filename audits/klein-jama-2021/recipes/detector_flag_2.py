import math
left = math.log(2.17) - math.log(0.06)
right = math.log(29.95) - math.log(2.17)
asym = abs(left - right) / (left + right)
assert asym > 0.15, f'symmetric: {asym}'
print(f'VERIFIED log-CI asymmetry: left={left:.4f}, right={right:.4f}, asym={asym:.3f}')
