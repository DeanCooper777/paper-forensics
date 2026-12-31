# Recomputes the numeric points in audit PMC13350843. No files or network.
from math import exp
# Fig. 3 / Dataset S1C: 14C ages and 95.4% ranges. IntCal20 (Reimer et al. 2020): curve and sigma at the repair years
S={'R58-1':dict(age=382,sd=18,ranges=[(1451,1518),(1588,1622)],year=1534,curve=298,csd=10),'R58-2':dict(age=230,sd=17,ranges=[(1642,1673),(1777,1800)],year=1694,curve=129,csd=9)}
# IntCal20 14C age for every year AD 1400-1950 (curve sigma taken as 10 throughout)
C=dict(zip(range(1400,1951),map(int,'568 566 564 561 558 555 551 546 542 538 534 531 529 527 526 526 526 526 525 524 522 518 514 509 504 500 496 493 491 490 489 488 486 484 482 478 475 471 468 465 463 460 457 454 450 446 443 439 435 432 429 427 425 423 420 416 411 406 401 397 393 392 391 392 393 394 395 394 393 392 391 391 390 388 386 383 380 377 375 373 371 370 369 368 368 368 368 368 367 366 365 364 363 361 360 358 357 356 356 355 355 355 354 353 352 351 350 349 348 346 345 343 342 341 341 341 341 341 340 339 336 334 331 328 325 321 317 313 309 306 303 301 299 298 298 299 300 302 304 306 308 309 310 311 310 309 308 307 307 307 309 311 313 315 316 317 318 320 321 323 325 326 327 326 325 323 322 321 321 321 323 324 326 327 329 330 332 333 334 334 335 335 335 335 335 334 334 335 336 338 340 343 345 347 349 351 351 352 353 354 355 357 360 363 365 366 366 364 362 360 358 357 357 357 357 356 355 352 348 345 341 337 333 331 330 329 329 330 330 328 326 324 320 315 311 306 302 298 295 291 287 282 278 274 270 267 264 261 257 254 252 250 248 247 245 244 242 239 236 233 229 225 221 217 214 210 206 201 196 192 187 183 179 177 176 176 176 176 175 173 171 168 166 163 159 156 153 150 147 144 141 138 135 132 129 125 122 118 115 112 110 108 107 107 108 108 108 108 107 105 103 101 99 98 97 96 96 97 100 103 107 111 115 119 123 127 131 135 140 145 149 154 157 159 160 161 162 163 165 167 170 173 176 178 180 180 180 180 179 178 177 175 172 169 166 163 161 159 158 159 161 165 168 171 174 177 179 182 184 185 185 183 181 178 175 174 174 176 179 184 189 195 200 205 209 214 218 221 224 227 228 227 225 221 215 207 198 189 180 173 167 163 161 159 157 156 153 150 145 139 133 127 121 117 113 110 107 106 105 104 104 105 104 104 102 100 98 96 96 96 98 100 104 108 112 117 121 124 127 128 129 129 128 127 126 125 124 124 123 124 124 125 126 127 127 127 126 125 125 124 125 126 127 128 129 128 127 125 124 123 124 125 127 129 130 130 130 128 125 121 118 116 114 114 115 116 117 116 115 113 110 107 103 101 99 99 98 99 98 97 96 95 95 96 99 102 106 110 113 116 118 119 119 120 121 123 126 129 132 135 137 140 141 143 146 149 153 156 160 162 163 164 163 162 161 160 160 161 163 166 170 174 178 181 185 188 190 193 195 197 199'.split())))
for n,s in S.items():
    assert not any(a<=s['year']<=b for a,b in s['ranges']); z=(s['age']-s['curve'])/(s['sd']**2+s['csd']**2)**.5
    w={y:exp(-(s['age']-C[y])**2/2/(s['sd']**2+100)) for y in range(1400,1951)}
    s['p']=sum(v for y,v in w.items() if y<=s['year'])/sum(w.values())
    print(n,s['year'],'is outside both printed ranges; flax grown that exact year would be %.1f sigma off; P(flax grown by then) = %.2f'%(z,s['p'])); assert z>4
assert abs(S['R58-1']['p']-.73)<.02 and abs(S['R58-2']['p']-.53)<.02

# Dataset S8 (MOESM9). Order: AB1, C/D12, R58, C3_ha, C10_gl, C12_fe, B12
coral=[11,1,0,12025,26,0,0]; cat=[141,2,16,6,7,1,7684]; hen=[181,12,3130,45,11,10,44]; carrot=[4,1,3,0,3769,0,1]
animals=[8538,297,4295,12214,163,48,9504]   # sums of the 39 listed animal taxa per sample
plants=[2782,737,269,134,4361,32,1736]      # sums of the 60 listed plant taxa per sample
print('coral pooled %.1f%%'%(100*sum(coral)/36187)); assert round(100*sum(coral)/36187,1)==33.3
for n,v in (('coral',coral),('cat',cat),('chicken',hen),('carrot',carrot)): print(n,'largest single-sample share %.1f%%'%(100*max(v)/sum(v)))
print('coral % by sample',[round(100*a/b,1) for a,b in zip(coral,animals)]); print('carrot % by sample',[round(100*a/b,1) for a,b in zip(carrot,plants)])
c=sum(coral)-coral[3]; d=sum(animals)-animals[3]; print('coral without C3_ha: %d of %d = %.1f%%'%(c,d,100*c/d)); assert (c,round(100*c/d,1))==(38,0.2)
assert round(100*max(coral)/sum(coral),1)==99.7 and round(100*max(hen)/sum(hen),1)==91.2

# Barcaccia et al. 2015 (PMC4593049), Table 2: locus of every sequence placed in the four Indian lineages
t=[('M39','D-loop'),('M56','ND5'),('M56','ND5'),('R7','ND5'),('R8','ND5'),('R8','ND5'),('R8','ND5'),('R8','ND5')]
n=sum(l=='ND5' for _,l in t); print(n,'of',len(t),'come from the ND5 gene, not hypervariable segment I'); assert (n,len(t))==(7,8)

print('all checks passed')
