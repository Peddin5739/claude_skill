# what is heard, scene by scene. Only drones, wind, wood, ash, breath, one ankle bell and silence: nothing cheerful, no melody.
tick = lambda at, g=.05: b.put(N(.012, 1800, 7000) * np.exp(-U(.012) / .003), at, g)
def crackle(s, e, n, g=.05): [b.put(N(.02, 1500, 9000) * np.exp(-U(.02) / .005), q, g * rng.uniform(.3, 1), rng.uniform(-.5, .5)) for q in rng.uniform(s, e, n)]
def water(s, e, g=.05): b.air(s, e, g, 700, 5200, .25); b.air(s, e, g * .6, 250, 900, .25); [drip(q, .05) for q in np.arange(s + .3, e - .3, .55)]
def gasp(clip, at, g):   # the boys' own gasps out of the bedroom clips, a little deeper
    x = load(D / f"clips/landscape/{clip}.mp4")[:, int(.75 * R):int(2.0 * R)]; n = int(x.shape[1] / .84); x = np.stack([np.interp(np.linspace(0, x.shape[1] - 1, n), np.arange(x.shape[1]), c) for c in x]); u = np.arange(n) / R
    put2(x / (np.sqrt((x ** 2).mean()) + 1e-6) * .06 * np.clip(u / .05, 0, 1) * np.clip((u[-1] - u) / .3, 0, 1), at - .3, g)
# 1 warning -------------------------------------------------------------------------------------
boom(.12, .4, 32); chhan(.35, .2, .8, .92); music("warning", .2, z["c05"] - .3, .08, .03, i=1.0, o=.08); low(0, z["c05"] - .3, .035, i=.3, o=.08); b.air(a["c02"], z["c05"] - .3, .018, 150, 700, .8)
boom(a["c02"], .22, 40); whisper(a["c02"] + .5, z["c02"], .012, 3)
boom(a["c05"], .18, 40); creak(E("c05") - .5, 1.3, .1, 170); bones(E("c05") - .1, .7, .2, 16); boom(E("c05") + .1, .4, 34); whisper(a["c05"] + 2, z["c05"] - .3, .012, 4)
# 2 the ground: thin nervous birds and wind over an uneasy hum, dead silence when the ball lands -------
L_ = E("h05_2"); boom(a["h01"] + .5, .4, 31); low(a["h01"], L_, .038, 34.6, .8, .03); b.pad([51.9, 55.0], a["h01"], L_, .03, 2.0, .03); music("unease", a["h01"] + 1.2, L_, .03, .016, i=2.0, o=.03); b.air(a["h01"], L_, .02, 160, 700, .5); birds(a["h02"], a["h05_2"], .006)
def bat(at, g): whoosh(at - .22, .26, g * .35, 300, 2500); b.put(N(.05, 500, 4200) * np.exp(-U(.05) / .009), at, g); b.drum(at, g * .7, 150)
bat(E("h01"), .1); [step(a["h02"] + q, .035) for q in (.5, 1.3, 2.4, 3.1, 4.2)]; pat(E("h03"), .06); bat(E("h04"), .42); boom(E("h04"), .15, 60); b.slide(95, 48, z["h05_1"] - a["h05_1"], a["h05_1"], .07)
crackle(L_, L_ + .35, 16, .3); b.put(N(.3, 250, 5000) * np.exp(-U(.3) / .08), L_, .16); boom(L_ + .02, .42, 48); ring(L_ + .3, a["h06"] + .4, .005)
# the light dies; from here on the wind is cold
drop(E("h06") - .3, .34); boom(E("h06") + 1.0, .4, 33); W0 = a["h06"] + 1.2; b.air(W0, z["h11"], .035, 130, 620, 1.2); low(W0, z["h08"], .045, 36.7, 1.5); whoosh(E("h06") - .2, 2.2, .14, 70, 700)
birds(a["h07"] - .2, E("h07"), .008); ring(E("h07") + .1, z["h07"], .007); boom(E("h07"), .22, 30)
whoosh(a["h08"] + .2, 2.4, .26, 80, 1500); whoosh(a["h08"] + .9, 1.6, .08, 1200, 5000); crackle(a["h08_2"], z["h08_2"], 22, .05); whisper(a["h08_2"] + .3, z["h08_2"], .014, 3)
music("creep", a["h09"], a["h11"] + .4, .07, .027, i=1.2, o=1.0); [step(a["h09"] + q, .1) for q in (.3, .85, 1.4, 1.95, 2.6, 3.3)]; crackle(a["h09"] + .5, z["h09"], 16, .09)
low(a["h10"], z["h11"], .045); boom(a["h10"] + .1, .25, 36); ring(E("h10") - .2, z["h10"] + .8, .008); sting(E("h10"), .05)
music("creep", a["h11"] + .4, z["h11"] - .1, .06, .024, off=3, i=1.0, o=.1); creak(E("h11"), 1.1, .06, 260); bones(E("h11"), 1.0, .08, 10); whisper(E("h11") - 1.2, z["h11"] - .1, .022, 4)
# the bell gives no sound: near silence
ring(a["h12"], z["h13"], .0045); heart(a["h12"] + .3, E("h13") - .3, .1, 1.3); low(a["h13"], z["h13"], .025); creak(E("h13") - .3, 1.0, .1, 150); boom(E("h13"), .35, 33)
b.air(a["h14"], z["u02"], .03, 130, 620, .8); low(a["h14"], z["u02"], .04); boom(E("h14"), .3, 40); b.put(N(.25, 400, 2500) * np.sin(np.pi * U(.25) / .25), E("h14") - .15, .04); whisper(E("h14"), z["h14"], .02, 4)
[step(a["h15"] + .5 + k * .3, .09 * .8 ** k) for k in range(7)]; creak(E("h15"), 1.2, .11, 140); bones(E("h15"), .9, .14, 14); boom(E("h15") + .35, .35, 35)
# 3 something follows ----------------------------------------------------------------------------
b.drum(E("u01"), .09, 120); b.put(N(.03, 400, 2200) * np.exp(-U(.03) / .008), E("u01"), .06); breath(a["u02"] + .5, min(z["u02"] - .3, a["u02"] + 2.6), .2); whisper(a["u02"] + 1.5, z["u02"], .018, 3)
music("follow", a["u03"], z["u06"] - .1, .075, .028, i=1.0, o=.15); low(a["u03"], z["u06"], .035); b.air(a["u03"], z["u05"], .02, 130, 600, .8); [step(a["u03"] + .2 + k * .52, .045) for k in range(int((z["u03"] - a["u03"]) / .52))]
crackle(E("u03") - .15, E("u03") + .35, 10, .06); b.pad([100, 200.5], E("u03") - .2, E("u03") + .3, .02, .02, .02)
[(pat(a["u04"] + q, .22), boom(a["u04"] + q, .1, 50)) for q in (.5, 2.38, 3.4, 4.38) if a["u04"] + q < z["u04"] - .1]
[boom(a["u05"] + .3 + k * 1.05, .12, 42) for k in range(int((z["u05"] - a["u05"] - .3) / 1.05) + 1)]; whisper(a["u05"] + 1.5, z["u05"], .015, 4)
creak(E("u06") - 1.4, 1.2, .1, 180); b.lock(E("u06"), .22); boom(E("u06"), .4, 45)
low(a["u07"], z["u10"], .04); [(pat(a["u07"] + q, .2, .5), b.drum(a["u07"] + q, .1, 75)) for q in (.45, 1.1)]; creak(a["u07_2"] + .2, .9, .06, 230); b.air(a["u07"], z["u08"], .012, 130, 500)
[drip(a["u08"] + q, .13) for q in (.4, 1.7)]; [(pat(E(k, "u08"), g, .5), boom(E(k, "u08"), g * .8, 48)) for k, g in (("u08a", .28), ("u08b", .34))]
music("follow", a["u09"], z["u10"], .07, .026, off=9, i=.8, o=.3); creak(a["u09"] + .3, 1.3, .08, 120); b.air(E("u09"), E("u09flee", "u09") + .2, .06, 1500, 7000, .15); whoosh(E("u09fire", "u09") - .1, 1.0, .22, 200, 2600); crackle(E("u09"), E("u09flee", "u09"), 26, .1)
b.slide(330, 70, .9, E("u09flee", "u09") - .1, .13); whoosh(E("u09flee", "u09"), .7, .18, 90, 1500); boom(E("u09fire", "u09"), .35, 40)
[(pat(a["u10"] + q, .17 + .04 * k), boom(a["u10"] + q, .08 + .03 * k, 46)) for k, q in enumerate((.75, 1.4, 2.38, 3.25, 4.2, 4.9)) if a["u10"] + q < z["u10"] - .1]; whisper(a["u10"] + 1, z["u10"], .02, 5)
# 4 quarter past two -------------------------------------------------------------------------------
boom(a["n01"] + .2, .3, 31); F1 = E("n03"); t_ = a["n01"] + .1   # ceiling fan: swishes that get slower and stop dead
while t_ < F1 - .1:
    k_ = np.clip((t_ - a["n03"] - .5) / (F1 - a["n03"] - .5), 0, 1); b.put(N(.22, 150, 900) * np.sin(np.pi * U(.22) / .22) ** 2, t_, .05 * (1 - .4 * k_), rng.uniform(-.3, .3)); t_ += .27 + .5 * k_ ** 2
b.pad([48, 96.5], a["n01"], F1 - .6, .022, .5, 1.0); [tick(q, .05) for q in np.arange(a["n01"] + .4, E("n02a", "n02") - .3, 1.0)]
[(chhan(E(k, "n02"), g, .1, d), boom(E(k, "n02"), .12, 45)) for k, g, d in (("n02a", .3, 1.0), ("n02b", .36, .97), ("n02c", .42, .94))]; low(E("n02a", "n02"), F1, .03)
creak(F1 - .7, .8, .1, 160); boom(F1, .38, 42); b.lock(F1, .1); ring(F1 + .15, E("n04_1"), .006)
O1 = E("n04_1"); [gasp(f"g{k}", O1, .5) for k in (2, 3, 4)]; boom(O1, .6, 36); sting(O1, .11); heart(O1 + .5, z["n04"], .17, .82); low(O1, z["n04"], .035); ring(O1 + .6, a["n04_2"], .006)
music("terror", a["n05"], a["n07"], .1, .034, i=.5, o=.04); low(a["n05"], a["n07"], .05, 34.6); b.slide(38, 66, 1.9, a["n05"], .14); boom(a["n05"] + 1.7, .5, 32); whisper(a["n05"] + .4, z["n05"], .03, 6)
creak(E("n06") - .1, 1.0, .11, 140); bones(E("n06"), 1.4, .17, 18); boom(E("n06down", "n06"), .5, 38); pat(E("n06down", "n06"), .25)
# the scream without a sound
boom(a["n07"] + .02, .4, 30); ring(a["n07"] + .1, z["n07"], .012); heart(a["n07"] + 1.0, z["n07"], .08, 1.1)
[tick(a["n08"] + q, .11) for q in np.sort(rng.uniform(.1, max(.3, E("n08") - a["n08"] - .1), 9))]; whoosh(E("n08") - .1, .35, .2); chhan(E("n08") + .05, .26, 0, .86); boom(E("n08") + .05, .4, 42); low(a["n08"], z["n10"], .045)
b.air(a["n09"] + .8, z["n09"], .045, 250, 1500, 1.0); breath(a["n09"] + .3, a["n09"] + 2.4, .16); whisper(a["n09"] + 1.0, z["n10"] - .1, .04, 6); b.slide(44, 30, z["n09"] - a["n09"] - .5, a["n09"] + .4, .1)
b.rise(a["n10"], z["n10"] - .12, .04); [b.drum(q, .2, 42) for q in z["n10"] - .15 - np.cumsum([.2, .22, .24, .27, .3, .34, .38, .42])]; boom(z["n10"] - .06, .7, 30)
# 5 half past three ---------------------------------------------------------------------------------
[creak(a["n11"] + .5 + .13 * k, 1.1, .035, 130 + 17 * k) for k in range(6)]; low(a["n11"] + .4, z["n15"], .042); b.air(a["n11"] + .5, z["n14"], .025, 130, 600, 1); music("possessed", a["n11"] + .6, z["n15"] - .1, .075, .027, i=1.2, o=.3)
def march(at, g=.16): b.drum(at, g, 58); [step(at + rng.uniform(0, .02), g * .3) for _ in range(3)]
march(E("n11"), .3); boom(E("n11"), .25, 40); boom(a["n12"] + 1.4, .25, 33); bones(E("n12_2"), .8, .22, 18); creak(E("n12_2") - .2, 1.2, .12, 160); boom(E("n12_2") + .1, .4, 33); whisper(a["n12_2"], z["n12"], .025, 6)
[march(q, .15) for q in np.arange(a["n13"] + .15, z["n13"] - .1, .62)]; boom(E("n13"), .35, 32); b.slide(40, 58, 1.2, E("n13") - .3, .08)
[(chhan(E(k, "n14") + .02, g, .15, .92), boom(E(k, "n14"), .5, 38), pat(E(k, "n14"), .25)) for k, g in (("n14a", .3), ("n14b", .36))]
boom(a["n15"] + .1, .35, 31); whoosh(a["n15"], 2.5, .12, 60, 500); whisper(a["n15"] + 2.5, z["n15"] - .1, .03, 6); boom(z["n15"] - 1.0, .5, 30)
# by day they seem normal: only a hollow hum, then the eyes
B1 = E("n16"); b.pad([46.2, 49.0], a["n16"], B1, .04, .5, .03); music("unease", a["n16"], B1, .035, .018, off=4, i=.8, o=.03); b.air(a["n16"], B1, .012, 130, 500); boom(B1 + .02, .7, 30); sting(B1, .09); ring(B1 + .2, z["n16"], .009)
b.air(a["n17"], z["n18"], .035, 130, 700, .8); low(a["n17"], z["n18"], .045, 34.6); whisper(E("n17") - .6, z["n18"], .03, 6); sting(E("n17"), .05); boom(E("n17"), .35, 33)
boom(a["n18"] + .1, .5, 32); b.slide(46, 28, 2.4, a["n18"] + .1, .14); chhan(a["n18"] + 2.4, .12, .5, .9)
# 6 closing caution --------------------------------------------------------------------------------
boom(a["e01"] + .1, .45, 32); music("warning", a["e01"] + .2, z["e03"] - .1, .07, .027, i=1.0, o=.4); low(a["e01"], z["e03"], .035); chhan(z["e02"] - 1.1, .13, .8, .92); b.air(a["e02"], z["e02"], .02, 130, 600, .8)
water(a["e03"], E("e03"), .035); [drip(E("e03") + q, .12) for q in (.25, .6) if E("e03") + q < z["e03"]]
low(a["e04"], z["e04"], .03, 34.6); [(pat(a["e04"] + q, .14 + .07 * k), boom(a["e04"] + q, .12 + .09 * k, 44)) for k, q in enumerate((1.42, 2.4, 3.42, 4.3, 5.6)) if a["e04"] + q < z["e04"]]; breath(z["e04"] - 1.3, z["e04"] - .02, .22)
chhan(a["e05"] + .45, .3, .7, .9)
