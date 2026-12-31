"""Reconciliation for 10.14293/aci.2025.0003 (LeCompte et al. 2025, Expanded). Inputs are typed from the paper, its SI and IntCal20."""
import numpy as np
from scipy.stats import chi2
# IntCal20 (Reimer et al. 2020), every calendar year 3350-3850 cal BP: 14C age, then sigma
mu=np.array('3102 3103 3104 3105 3107 3108 3110 3112 3114 3116 3118 3121 3123 3126 3128 3131 3133 3136 3139 3141 3143 3146 3148 3150 3152 3154 3155 3157 3159 3160 3162 3164 3165 3167 3168 3169 3171 3172 3174 3176 3177 3179 3181 3182 3184 3186 3188 3190 3192 3193 3195 3197 3199 3201 3202 3204 3205 3207 3208 3210 3211 3212 3213 3214 3214 3215 3215 3215 3215 3214 3214 3213 3212 3210 3209 3207 3204 3202 3200 3197 3195 3193 3191 3189 3188 3187 3187 3187 3188 3189 3191 3194 3197 3200 3203 3207 3211 3215 3219 3223 3227 3231 3236 3240 3244 3249 3253 3257 3261 3263 3264 3264 3264 3263 3264 3266 3268 3271 3275 3279 3281 3282 3282 3279 3275 3270 3267 3266 3267 3271 3276 3282 3287 3291 3294 3296 3297 3299 3301 3303 3305 3307 3309 3311 3314 3316 3318 3321 3322 3323 3322 3321 3319 3317 3314 3311 3310 3310 3311 3314 3316 3318 3320 3321 3322 3322 3323 3324 3325 3325 3325 3324 3323 3321 3318 3316 3314 3313 3313 3313 3312 3312 3312 3311 3310 3309 3308 3308 3309 3309 3308 3307 3305 3302 3301 3301 3303 3305 3308 3310 3311 3312 3313 3312 3311 3311 3311 3312 3314 3317 3320 3323 3326 3329 3333 3336 3339 3342 3344 3347 3350 3354 3357 3361 3364 3367 3370 3372 3373 3374 3375 3376 3377 3377 3378 3379 3380 3380 3381 3381 3381 3382 3384 3386 3389 3391 3393 3393 3392 3390 3388 3385 3382 3380 3378 3377 3376 3376 3375 3374 3373 3373 3373 3373 3374 3375 3377 3378 3379 3380 3381 3381 3381 3381 3382 3382 3382 3382 3382 3383 3383 3383 3384 3385 3386 3388 3390 3393 3397 3401 3405 3409 3413 3417 3420 3422 3425 3428 3431 3433 3436 3438 3439 3439 3439 3438 3437 3435 3433 3430 3428 3425 3421 3418 3415 3411 3408 3405 3402 3400 3398 3396 3395 3394 3393 3393 3393 3393 3394 3395 3397 3399 3401 3404 3407 3410 3414 3418 3422 3427 3431 3435 3440 3444 3448 3452 3456 3459 3461 3464 3465 3466 3467 3467 3467 3466 3465 3465 3464 3463 3462 3462 3462 3462 3463 3464 3465 3468 3470 3473 3476 3479 3483 3486 3490 3493 3496 3500 3503 3505 3508 3509 3511 3512 3512 3513 3512 3512 3511 3510 3509 3508 3506 3504 3503 3501 3499 3497 3495 3494 3492 3491 3489 3488 3487 3486 3486 3485 3485 3485 3485 3485 3486 3487 3488 3489 3490 3492 3494 3496 3499 3502 3504 3507 3510 3513 3515 3517 3519 3521 3523 3524 3524 3524 3523 3522 3520 3517 3514 3511 3508 3504 3500 3496 3492 3489 3485 3481 3478 3475 3472 3470 3468 3466 3465 3464 3463 3463 3463 3463 3463 3464 3465 3467 3469 3471 3473 3475 3478 3481 3484 3488 3491 3495 3498 3502 3506 3509 3513 3517 3521 3524 3528 3531 3534 3538 3541 3544 3547 3549 3552 3554 3557 3559 3561 3562 3564 3566 3567 3568 3569'.split(),float)
sg=np.array('17 17 17 18 18 18 18 18 18 18 17 17 17 17 17 17 17 18 18 19 19 19 19 19 19 19 18 18 17 17 16 16 16 16 16 16 17 17 17 17 17 17 17 17 16 16 15 15 15 15 15 15 15 16 16 16 17 17 17 17 17 17 17 17 17 16 17 17 17 17 18 18 18 18 17 17 16 16 16 16 16 16 16 16 15 15 15 15 15 15 15 15 14 14 14 14 13 13 13 12 12 12 12 12 12 12 12 12 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 11 12 12 12 12 12 12 12 12 12 12 12 12 12 12 12 12 13 13 13 13 13 13 13 13 13 13 13 13 13 13 14 14 14 15 15 16 16 16 16 17 17 17 17 17 17 18 18 19 19 20 20 20 20 19 19 19 18 18 17 17 17 17 18 18 18 19 19 19 19 18 18 18 18 17 17 17 18 18 18 18 19 19 19 18 18 18 17 17 17 17 17 17 17 17 18 18 18 18 18 18 17 17 17 16 16 16 16 16 16 17 17 17 18 18 18 18 17 17 17 17 16 16 16 16 16 16 17 17 18 18 18 18 18 18 18 18 17 17 17 16 16 16 16 17 17 17 18 18 18 19 19 19 18 18 18 18 18 18 18 18 19 19 19 20 20 20 20 20 19 19 19 18 18 18 18 18 18 19 19 19 19 19 19 19 18 18 18 18 18 18 18 18 19 19 19 19 19 19 19 18 18 17 17 17 16 16 16 17 17 18 18 18 19 19 19 19 18 18 18 17 17 17 17 17 17 17 18 18 19 19 19 20 20'.split(),float)
bce=np.arange(3350,3851)-1949
def cal(a,s):
    v=s*s+sg**2; p=np.exp(-.5*(a-mu)**2/v)/np.sqrt(v); return p/p.sum()
def combine(d):   # OxCal 'Combine': product of the individual calibrated likelihoods
    q=np.sum([np.log(cal(a,s)+1e-300) for a,s in d],0); q=np.exp(q-q.max()); q/=q.sum()
    m=(q*bce).sum(); return q,m,np.sqrt((q*(bce-m)**2).sum())
def agree(a,s,q): p=cal(a,s); return 100*(p*q).sum()/(p*p).sum()
def pooled(d):    # weighted mean 14C age, chi-square T, 5% critical value
    a=np.array(d,float); w=a[:,1]**-2; m=(a[:,0]*w).sum()/w.sum(); return m,(((a[:,0]-m)/a[:,1])**2).sum(),chi2.ppf(.95,len(a)-1)
def gap(p,q):    # P older than Q: median, 2.5% and 97.5% points, in years
    k=np.arange(-(len(p)-1),len(p)); c=np.convolve(p,q[::-1]).cumsum(); return tuple(int(k[c.searchsorted(x)]) for x in (.5,.025,.975))
def single(d):   # calibrate the pooled mean 14C age instead
    s=np.array(d,float)[:,1]; q=cal(pooled(d)[0],(s**-2).sum()**-.5); return q,(q*bce).sum()

print('--- teh')
# SI Table S2 (p. 9), every date +-30
acc=[3420]*2+[3410]+[3400]*3+[3390]*4+[3380]*2+[3370]*5+[3350]*2+[3330]; old=[3480,3460,3430]; young=[3280,3080,3010]
t=lambda x:[(a,30) for a in x]
q,m,s=combine(t(acc)); print('published 20: %.0f +- %.0f BCE (paper 1661 +- 21)'%(m,s)); assert abs(m-1661)<4 and abs(s-21)<4
w=pooled(t(acc))[0]; off=[round(w-y) for y in young]; print('too young by',off,'14C yr; too old by',[round(o-w) for o in old]); assert off==[102,302,372] or max(abs(np.array(off)-[102,302,372]))<=1
for n,d in (('all 26',acc+old+young),('drop 3 young only',acc+old),('published 20',acc)): print(n,'T=%.1f, 5%% critical %.1f'%pooled(t(d))[1:])
print('keeping the 3 old dates: %.0f +- %.0f BCE'%combine(t(acc+old))[1:])
assert pooled(t(acc+old))[1]<pooled(t(acc+old))[2] and pooled(t(acc+old+young))[1]>250

print('--- jer')
teh=[(a,30) for a in [3420]*2+[3410]+[3400]*3+[3390]*4+[3380]*2+[3370]*5+[3350]*2+[3330]]   # SI Table S2, accepted
# SI Table S9 (p. 13), read from the page image: material, 14C, sigma, kept in Table S8
J=[('charcoal',3614,20,0),('wood',3510,110,1),('charcoal',3393,17,1),('charcoal',3388,16,1),('charcoal',3385,20,1),('charcoal',3384,15,1),('charcoal',3380,25,1),('grain',3375,25,1),('human',3370,115,1),('charcoal',3368,17,1),('charcoal',3365,25,1),('charcoal',3360,25,1),('human',3360,150,1),('charcoal',3350,20,1),('charcoal',3350,16,1),('human',3330,90,1),('charcoal',3330,60,1),('charcoal',3342,17,0),('grain',3331,18,0),('grain',3312,14,0),('grain',3312,15,0),('grain',3288,20,0),('wood',3270,110,0),('grain',3240,18,0),('human',3220,50,0),('charcoal',3110,60,0),('charcoal',3080,40,0)]
keep=[x for x in J if x[3]]; g=[x for x in J if x[0]=='grain']; d=lambda L:[x[1:3] for x in L]
assert (len(J),len(keep),len(g),sum(x[3] for x in g))==(27,16,6,1); print('kept 16 of 27 (caption says 15); grain dates kept 1 of 6')
P=combine(teh); K=combine(d(keep)); G=combine(d(g)); assert abs(P[1]-1661)<3 and abs(K[1]-1653)<3
print('Tall el-Hammam %.0f +- %.0f BCE (paper 1661 +- 21); Jericho kept dates %.0f +- %.0f (paper 1653 +- 18); six grain dates %.0f +- %.0f'%(P[1:]+K[1:]+G[1:]))
a=gap(P[0],G[0]); b=gap(single(teh)[0],single(d(g))[0]); k=gap(P[0],K[0])
print('gap to grain dates, median and 95%% range: combined %d (%d to %d), pooled mean %d (%d to %d)'%(a+b)); print('gap to kept dates: %d (%d to %d)'%k)
T=pooled(d(g))[1]; print('grain dates against each other: T=%.1f, P=%.4f'%(T,chi2.sf(T,5)))
assert 78<a[0]<95 and 78<b[0]<95 and a[1]>25 and b[2]<190 and k[1]<0<k[2] and T>11.1
h=d([x for x in g if x[1]!=3240]); print('without the youngest grain date: T=%.1f, gap %d (%d to %d)'%((pooled(h)[1],)+gap(P[0],combine(h)[0])))

print('--- temp')
# Table 1 (p. 15), listed melting points
T1=[770,801,825,961,1064,1085,1100,1194,1250,1250,1400,1414,1420,1455,1538,1540,1550,1565,1590,1590,1590,1600,1630,1670,1676,1687,1713,1768,1780,1907,1945,2130,2190,2315,2334,2400,2466,2572]
n=[sum(x>=t for x in T1) for t in (1300,1600,2000)]; print(len(T1),n,[round(100*k/38) for k in n]); assert (len(T1),n)==(38,[28,17,7])
casio3=(1540,2130); print('CaSiO3 is listed twice, at',casio3)
own={'zircon (p. 47)':(1400,1500),'chromite (p. 47)':(1600,1700),'quartz >50 um (p. 35)':(1700,1850)}   # ranges the paper takes from heating tests
print('highest bound from heating tests:',max(b for a,b in own.values()),'C, against ">2000"'); assert max(b for a,b in own.values())<2000

print('--- s3')
# SI Table S3 (p. 10), top to bottom; index = position of the destruction-layer sample
ir=[0.05,.5,.7,1.0]; dest=2   # wadi WAR02 (<0.1), WAR03, WAR04 (destruction), WAR05 (20 cm below)
assert ir.index(max(ir))==3!=dest; print('wadi Ir peaks at 1.0 ppb in the sample below the destruction layer, which has 0.7')
pal=[0,64,49,55]; print('palace CaCO3 spherules outside the layer (thousand/kg):',pal,'against 240'); assert min(pal[1:])==49
pd={'palace':(10,[1,1,1,1]),'temple':(5.3,[2.7,.7,.8,1.8]),'ring road':(13.5,[2.6,2.6,2.6,4.0,3.0]),'wadi':(3.8,[3.3,1.7,.5,.4])}
r={k:round(a/(sum(b)/len(b)),1) for k,(a,b) in pd.items()}; print('Pt/Pd, layer over mean background:',r); assert r=={'palace':10.0,'temple':3.5,'ring road':4.6,'wadi':2.6}
rr=[.5,2.7,2.6,2.8,2.9,2.9]; print('ring-road salinity, top to bottom (first <1):',rr); assert min(rr[1:])>2.5

print('--- model')
import math
def mt(d,v,rho): return math.pi/6*d**3*rho*v*v/2/4.184e15
a=mt(55,11e3,2920); b=mt(60,17e3,3000); c=mt(75,17e3,3000); print('Autodyn %.2f Mt; EIEP %.1f and %.1f Mt'%(a,b,c)); assert abs(a-3.68)<.02 and round(b)==12 and round(c)==23
print('Autodyn / the ~5 Mt the paper uses for Tunguska: %.2f'%(a/5)); assert a<5
lo,hi=mt(55,4e3,2920),mt(75,6e3,3000); print('"Best-fit 55-75 m, 4-6 km/s" would be %.1f to %.1f Mt'%(lo,hi)); assert hi<a
print('surface winds 255 and 330 m/s against the paper\'s sound speed of 343 m/s'); assert max(255,330)<343

print('--- t3')
# Table 3 (p. 66): rows 0-4 displaced debris, 5-7 burning, 8-9 melted pottery/brick and spherules, 10 melted chromite/zircon/quartz, 11 shock-fractured quartz
S={'tornado':set(range(5)),'earthquake':{5,6,7},'city fire':set(range(5,10)),'warfare':set(range(5,10)),'lightning':set(range(5,12)),'airburst':set(range(12))}
print({k:len(v) for k,v in S.items()}); assert [len(S[k]) for k in S]==[5,3,5,5,7,12]
u=S['tornado']|S['city fire']; print('tornado + city fire:',len(u),'of 12; rows left:',S['airburst']-u); assert len(u)==10
print('tornado + lightning:',len(S['tornado']|S['lightning'])); assert len(S['tornado']|S['lightning'])==12

print('--- dirn')
s=187/191; print('potsherds %.1f%%; charred grain/charcoal streaks: an estimated 80%%'%(100*s)); assert round(100*s)==98
photos=[32,8,16,7,4,12]; print('photo/drawing count',sum(photos)); assert sum(photos)==79

print('--- slips')
print('917 km/h = %.0f m/s, 1200 km/h = %.0f m/s'%(917/3.6,1200/3.6)); assert round(917/3.6)==255 and round(1200/3.6)==333
print('16 km/s over 0.16 km/s =',round(16/.16)); assert round(16/.16)==100
print('1 per mm2 over 1 per 10 mm2 =',1/.1); assert 1/.1==10
bg=(21.6+25.0+24.6+22.6)/4; print('palace LOI: SI 42.7, text 43.7; background %.1f'%bg)
teh=['7']*16+['no']; tec=['no']*3+['Y','Y']+['no']*10+['Y','Y']; shared=sum(a=='7' and b=='Y' for a,b in zip(teh,tec)); print('Table 2: tectonic column shares',shared,'features with TeH; caption says 2'); assert shared==3
print('all assertions passed')
