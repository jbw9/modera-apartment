"""Modera Northgate unit 242, plan A08: measured from the floor plan and the walkthrough video, and furnished.
    blender -b --python u242.py -- <out-dir> [view,view,...] [bake] [samples=N] [shrink=N]
Plan inches: x east from the living room's west wall, y south from the window wall."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]

from kit import bake, bath, check, core, fixtures, kitchen, lights, oasis, view
from kit import furniture as f
from kit.core import box, mat, tag
from kit.openings import door, window
from kit.shell import Shell
import u242_pieces as p

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = ARGS[0]
core.reset()
# the unit's cabinets have flat fronts; the kit's are framed. A lip behind each front's edges backs the gaps between them:
# open to the dark inside, lines that thin would break up into dashes
kitchen.G = 0.11


def flat_front(name, u0, u1, z0, z1, F, m, glass=False):
    g = 2 * kitchen.G
    u0, u1, z0, z1 = u0 + g / 2, u1 - g / 2, z0 + g / 2, z1 - g / 2
    box(name, u0, u1, F - 0.75, F, z0, z1, m)
    box(name + "_lip", u1, u1 + g, F - 0.75, F - 0.10, z0, z1 + g, m)
    box(name + "_lip", u0, u1, F - 0.75, F - 0.10, z1, z1 + g, m)
    box(name + "_lip", u0 - g, u0, F - 0.75, F - 0.14, z0 - g, z1, m)
    box(name + "_lip", u0, u1, F - 0.75, F - 0.14, z0 - g, z0, m)


kitchen._front = flat_front

H, SOFFIT, BED_SOFFIT = 108.0, 96.0, 94.0
GREY, NI = (88, 87, 89), "nickel"

s = Shell(H, wall_rgb=(224, 221, 214), ceiling_rgb=(238, 237, 233), floor="floor_wood", floor_rgb=(160, 142, 124), plank="v")
s.wall("wall_N", -6, 281.5, -8, 0)
s.wall("wall_W", -6, 0, 0, 354)
s.wall("wall_E", 273.5, 281.5, 0, 349.5)
s.wall("wall_S", 98.5, 273.5, 341.5, 349.5)
s.wall("wall_S_kitchen", 0, 98.5, 347.75, 354)
s.wall("partition", 140, 145.5, 0, 162.75)
s.wall("bed_S", 145.5, 273.5, 157, 162.75)
s.wall("nook_E", 194.6, 200, 162.75, 233)
s.wall("hall_closet_front", 140, 194.6, 203, 208.5)
s.wall("hall_closet_W", 140, 145.5, 208.5, 238.5)
s.wall("closets_S", 145.5, 273.5, 233, 238.5)
s.wall("bath_W", 158.4, 164.1, 238.5, 341.5)
s.wall("laundry_stub", 207.5, 213.5, 238.5, 277)
s.wall("pony", 0, 99.5, 235.5, 241.5, z1=34.75)
s.wall("pony_end", 95, 99.5, 241.5, 266, z1=34.75)
s.wall("soffit_kitchen", 0, 98.5, 316, 347.75, z0=SOFFIT)
s.wall("soffit_entry", 98.5, 158.4, 316, 341.5, z0=SOFFIT)
s.wall("soffit_bedroom", 247.5, 273.5, 0, 157, z0=BED_SOFFIT)

s.room("Living", 0, 140, 0, 235.5)
s.room("Hall", 140, 194.6, 162.75, 203)
s.room("Kitchen", 0, 95, 241.5, 266)
s.room("Kitchen", 0, 98.5, 266, 347.75)
s.room("Entry", 98.5, 158.4, 266, 341.5)
s.room("Kitchen", 99.5, 158.4, 238.5, 266)
s.room("Kitchen", 99.5, 140, 235.5, 238.5)
s.room("Bedroom", 145.5, 273.5, 0, 157)
s.room("Walk-in closet", 200, 273.5, 162.75, 233)
s.room("Hall closet", 145.5, 194.6, 208.5, 233)
s.room("Bath", 164.1, 273.5, 277, 341.5)
s.room("Bath", 164.1, 207.5, 238.5, 277)
s.room("Bath", 213.5, 273.5, 238.5, 277)

slab = dict(panels=0, hardware=NI)
door(s, "door_bedroom", 168.55, 160, 34.5, swing="N", hinge="right", angle=92, room="Bedroom", **slab)
door(s, "door_walkin", 222.2, 160, 34.5, swing="S", hinge="left", room="Walk-in closet", **slab)
door(s, "door_hall_closet", 168.55, 205.7, 34.5, swing="N", hinge="left", room="Hall", **slab)
door(s, "door_bath", 161.2, 299.2, 33.5, swing="E", hinge="right", angle=88, room="Bath", **slab)
door(s, "door_entry", 135.5, 345, 34, swing="N", hinge="left", thick=1.75, deadbolt=True, peephole=True, threshold=True, room="Entry", **slab)

wl = window(s, "win_living", 67.5, -4, 85, 20, 80, style="fixed", blinds=False, room="Living")
wb = window(s, "win_bedroom", 211, -4, 49, 20, 78, style="fixed", blinds=False, room="Bedroom")
with tag(group="B", coll="windows"):   # the bars that split the two windows; the lower panes open
    v = mat("vinyl")
    with tag(room="Living"):
        box("win_living_mullion", 78.3, 81.7, -5.2, -2.2, 22, 98, v)
        box("win_living_rail", 81.7, 108, -5.0, -2.1, 46.2, 49.8, v)
        for a, b, c, d in ((81.7, 83.4, 22, 46.2), (106.3, 108, 22, 46.2), (83.4, 106.3, 22, 23.7), (83.4, 106.3, 44.5, 46.2)):
            box("win_living_sash", a, b, -3.9, -1.9, c, d, v)
        box("win_living_latch", 93.5, 96, -1.9, -1.0, 24.0, 24.8, v)
    with tag(room="Bedroom"):
        box("win_bedroom_rail", 188.5, 233.5, -5.0, -2.1, 46.2, 49.8, v)
        for a, b, c, d in ((188.5, 190.2, 22, 46.2), (231.8, 233.5, 22, 46.2), (190.2, 231.8, 22, 23.7), (190.2, 231.8, 44.5, 46.2)):
            box("win_bedroom_sash", a, b, -3.9, -1.9, c, d, v)
        box("win_bedroom_latch", 210, 212.5, -1.9, -1.0, 24.0, 24.8, v)

# ------------------------------------------------------------------ kitchen
R = "Kitchen"
kitchen.base_run("kitchen", 98, 347.75, "N", [("fridge", 33), ("doors", 8.5), ("range", 31), ("doors", 25.5)], rgb=GREY, counter_rgb=(243, 241, 235),
                 backsplash=0, hardware=NI, range_type="glass", room=R)
with tag(group="C", coll="kitchen", room=R):
    box("backsplash", 0, 64.6, 347.45, 347.75, 36, 56.5, mat("stone_tile"))
    box("fridge_side", 64.3, 65.0, 322.5, 347.75, 0, SOFFIT, mat("cabinet_paint", GREY))
    box("fridge_side", 97.7, 98.4, 322.5, 347.75, 0, SOFFIT, mat("cabinet_paint", GREY))
kitchen.upper_run("upper_fridge", 97.7, 347.75, "N", [("doors", 32.7, 27.5)], top=SOFFIT, depth=24.5, rgb=GREY, hardware=NI, room=R)
kitchen.upper_run("upper", 64.3, 347.75, "N", [("doors", 8, 40), ("microwave", 31, 23), ("doors", 25.3, 40)], top=SOFFIT, depth=12.5, rgb=(214, 206, 194), wood=True,
                  hardware=NI, room=R)
# the peninsula: fronts face the kitchen, its quartz top runs 12 inches past the pony wall for the stools
with tag(group="C", coll="kitchen", room=R):
    top = box("peninsula_top", 0, 100, 223.5, 266.9, 34.75, 36, mat("counter", (243, 241, 235)))
for n, x, w, kind in (("sink", 0.0, 48.3, "sink"), ("end", 72.7, 22.3, "doors")):
    kitchen.cabinet("pen_" + n, x, 241.5, "S", w, kind=kind, depth=24, rgb=GREY, hardware=NI, room=R)
kitchen.dishwasher("dishwasher", 48.4, 241.5, "S", room=R)
kitchen.sink("pen_bowl", 18.5, 240.8, "S", width=25, faucet="chrome", counter=top, depth=26, room=R)
for i, x in enumerate((32, 70)):
    p.glass_pendant("pendant_%d" % i, x, 243, H, 63, R)
for i, x in enumerate((28, 64, 100)):
    p.disc_light("disc_%d" % i, x, 293, H, R if x < 98 else "Entry", watts=15)
p.knife_bar("knife_bar", 12.5, 347.75, "N", 46.2, R)

# ------------------------------------------------------------------ bath and laundry
R = "Bath"
fixtures.washer_dryer("laundry", 185.8, 238.5, "S", room=R)
bath.tub("tub", 243.5, 238.5, "S", surround=80, surround_key="porcelain", shelves=1, valve="left", drawn=0.3, curtain_rgb=(226, 217, 200), room=R)
p.long_vanity("vanity", 198.9, 341.5, "N", 69.0, R, (92, 84, 78))
bath.mirror("bath_mirror", 198.9, 341.5, "N", width=66, height=44, z=39.5, kind="plain", lit=True, room=R)
bath.toilet("toilet", 254.5, 341.5, "N", room=R)
bath.towel_bar("towel_bar", 273.5, 306, "W", z=50, hardware="chrome", room=R)
bath.paper_holder("paper", 273.5, 322, "W", hardware="chrome", room=R)
fixtures.vent("bath_fan", 236, 300, H, width=11, height=11, room=R)
for i, (x, y) in enumerate(((192, 312), (243, 290))):
    fixtures.recessed_light("bath_can_%d" % i, x, y, H, watts=12, room=R)
f.rug("bath_mat", 243, 270.5, "S", width=31.5, depth=19.7, rgb=(216, 215, 211), room=R)

# ------------------------------------------------------------------ closets
fixtures.closet_shelf("walkin_S", 236.7, 233, "N", 73.5, z=68, room="Walk-in closet")
fixtures.closet_shelf("walkin_E", 273.5, 191.8, "W", 58.4, z=68, room="Walk-in closet")
p.disc_light("closet_light", 232, 196, H, "Walk-in closet", watts=12)
fixtures.closet_shelf("hall_shelf", 170, 233, "N", 49, z=68, room="Hall closet")
p.media_panels("media", 194.6, 221, "W", "Hall closet")

# ------------------------------------------------------------------ what is on the walls and ceilings
p.wall_heater("heater_living", 140, 17, "W", "Living")
p.wall_heater("heater_bedroom", 145.5, 17, "E", "Bedroom")
p.disc_light("bedroom_light", 205, 78, H, "Bedroom", r=4.6, watts=24)
for n, x, y, fc, z, gang, room in (("sw_entry", 110, 341.5, "N", 48, 2, "Entry"), ("sw_hall", 194.6, 184, "W", 48, 1, "Hall"), ("sw_living", 140, 152, "W", 48, 1, "Living"),
                                   ("sw_bed", 193.5, 157, "N", 48, 1, "Bedroom"), ("sw_bath", 164.1, 329, "E", 48, 3, "Bath")):
    fixtures.switch(n, x, y, fc, z=z, gang=gang, room=room)
for n, x, y, fc, z, room in (("out_W1", 0, 42, "E", 14, "Living"), ("out_W2", 0, 176, "E", 14, "Living"), ("out_E1", 140, 84, "W", 14, "Living"), ("out_N", 124, 0, "S", 14, "Living"),
                             ("out_end", 99.5, 254, "E", 24, "Kitchen"), ("out_sink", 0, 262, "E", 44, "Kitchen"), ("out_splash", 20, 347.45, "N", 41, "Kitchen"),
                             ("out_bed_E", 273.5, 30, "W", 14, "Bedroom"), ("out_bed_E2", 273.5, 128, "W", 14, "Bedroom"), ("out_bed_W", 145.5, 62, "E", 14, "Bedroom"), ("out_bath", 168, 341.5, "N", 44, "Bath")):
    fixtures.outlet(n, x, y, fc, z=z, room=room)
fixtures.thermostat("thermostat", 140, 226, "W", z=60, room="Living")
fixtures.smoke_detector("smoke_living", 128, 184, H, room="Living")
fixtures.smoke_detector("smoke_bedroom", 178, 132, H, room="Bedroom")
with tag(group="C", coll="fixtures"):
    for x, y, room in ((70, 60, "Living"), (70, 160, "Living"), (190, 60, "Bedroom"), (60, 280, "Kitchen")):
        core.cyl("sprinkler", (x, y), H - 1.6, H, 0.9, mat("plastic"), seg=16)
    with core.at(140, 212, "W"):
        core.cyl("door_chime", (0, 84), 0, 1.4, 3.4, mat("plastic"), axis="v", seg=32)
    with core.at(16, 0, "S"):
        box("window_cover", -2.6, 2.6, 0, 0.3, 24, 29.2, mat("plastic"))

# ------------------------------------------------------------------ living room furniture
R = "Living"
p.rug("rug", 73, 102, 94, 120, (228, 220, 206), R)
SOFA_Y = 104
seat = p.saltsjobaden("sofa", 0, SOFA_Y, "E", R)
p.poang("armchair", 94, 30, 335, R)
p.vittsjo("coffee_table", 64, 119, R)
p.kinnahult("floor_lamp", 11, 161, R)
p.blanket("throw", 57.9, SOFA_Y - 26, seat + 0.4, "E", 20, 27, 8.5, (220, 203, 166), R)
for i, x in enumerate((63, 88)):
    p.nordviken("stool_%d" % i, x, 215.5, "S", R)
TV_LIVING, TV_BEDROOM = (129.5, 102, 270), (157.5, 91, 90)   # x, y, and the way the screen faces
with p.relocating(*TV_LIVING, *TV_BEDROOM) as tv_move:
    p.rolling_tv("tv")
RECORDS_Y = 46
top = p.kallax("kallax", 140, RECORDS_Y, "W", R)
p.premiere_t1("record_player", 140, RECORDS_Y, "W", top, R)
p.wall_records("records", 140, RECORDS_Y, "W", 62, 3.0, p.SLEEVES[:2], R)   # two of the three: the third is on the player
p.sleeve("sleeve", 140, RECORDS_Y, "W", 6.95, 12.2, 15.5, p.SLEEVES[2], R)
p.fig("fig", 11.5, 13, 36, 5.3, 10.2, (236, 234, 228), R)
p.strelitzia("strelitzia", 15, 43, 42, 5.0, 9.5, (184, 176, 164), R)
p.zz("zz", 50, 229.5, 36, 17.5, 3.3, 5.4, (214, 206, 192), "Kitchen")
WHITE_ROD, LINEN = ("trim_paint", (240, 240, 238)), (240, 237, 230)
p.drape("sheer", 67.5, 0, "S", 55, 104, WHITE_ROD, -54, -38, 98, LINEN, 2.7, 1.0, R)
p.drape("sheer2", 67.5, 0, "S", 55, 104, None, 54, 38, 98, LINEN, 2.7, 1.0, R)

# ------------------------------------------------------------------ bedroom furniture
R = "Bedroom"
BED_Y = 91
p.vevelstad("bed", 273.5, BED_Y, "W", R)
ns = p.kronoren("nightstand", 273.5, BED_Y + 38, "W", R)
p.drape("curtain", 211, 0, "S", 36, 103, ("black_metal",), -35, -21, 98, (212, 201, 176), 3.3, 1.35, R)
p.drape("curtain2", 211, 0, "S", 36, 103, None, 35, 21, 98, (212, 201, 176), 3.3, 1.35, R)
p.snake("snake", 265.5, 148.5, 27, 5.2, 9.0, (150, 152, 150), R)
p.peace_lily("peace_lily", 190, 13, 27, 3.3, 6.0, (240, 238, 232), R)
f.wall_mirror("mirror", 249.5, 157, "N", width=11.75, height=59, z=30.6, frame="trim_paint", room=R)
DESK_Y = 28.5   # between the window and the bed, side on to the daylight and clear of the heater
top = p.sandsberg("desk", 273.5, DESK_Y, "W", R)
p.monitor_arm("monitor", 273, DESK_Y, "W", top, 12.6, (-4.4, 10.0), R)
p.macbook("macbook", 264, DESK_Y + 14.6, 264, top, R)
p.keychron("keyboard", 256, DESK_Y - 4.4, "W", top, R)
p.dragon_tree("dragon_tree", 267.5, DESK_Y - 17.6, top, 13.5, 2.6, 5.0, (240, 238, 232), R)
p.flintan("desk_chair", 230.5, DESK_Y - 1, 82, R)   # stands in for the office chair they have

# ------------------------------------------------------------------ Oasis Ambients, one pack of four
for n, x, y, toward, z, room in (("ambient_window", 24.5, 8.5, "N", 0, "Living"),       # floor, beside the fig, up the window wall
                                 ("ambient_tv", 132.5, 66, "E", 0, "Living"),           # floor, beside the television
                                 ("ambient_bed", 267.5, BED_Y + 40.5, "E", ns, "Bedroom"),     # on the nightstand
                                 ("ambient_kitchen", 7, 341, "W", 36, "Kitchen")):      # in the counter's corner
    oasis.ambient(n, x, y, toward, z=z, kit="A", room=room)

s.build()
lights.daylight(sun_from="N", elevation=40, sun=0.0)   # the windows face north: sky light, no sun
lights.portal(wl, s)
lights.portal(wb, s)
core.finish()
for line in check.report(s):
    print("[check]", line)

VIEWS = {   # eye, target
    "01_entry": ((134, 318, 63), (95, 60, 48)),
    "02_kitchen": ((112, 226, 63), (40, 345, 46)),
    "03_living": ((112, 205, 63), (48, 20, 36)),
    "04_living_back": ((118, 12, 63), (48, 250, 34)),
    "05_bedroom": ((172, 150, 63), (246, 40, 30)),
    "06_bedroom_back": ((240, 10, 63), (168, 130, 34)),
    "07_bath": ((168, 300, 63), (258, 330, 36)),
    "08_laundry": ((232, 330, 63), (196, 240, 38)),
    "09_sofa": ((122, 60, 56), (20, 118, 20)),
    "10_closet": ((206, 168, 63), (262, 226, 50)),
    "11_peninsula": ((120, 170, 63), (40, 240, 36)),
    "12_desk": ((186, 50, 60), (268, 27, 34)),
    "13_records": ((72, 78, 58), (140, 44, 44)),
    "15_bed": ((180, 138, 50), (205, 112, 10)),
    "14_window": ((92, 92, 60), (12, 26, 28)),
}
names = [a for a in ARGS[1:] if "=" not in a and a != "bake"]
for n in (names[0].split(",") if names else []):
    if n == "plan":
        view.plan_shot(s, OUT)
    else:
        view.shot(n, *VIEWS[n], OUT, exposure=1.2)
opt = dict(a.split("=") for a in ARGS[1:] if "=" in a)
if "bake" in ARGS:
    res = {k: v // int(opt.get("shrink", 1)) for k, v in {"A": 4096, "C": 2048, "D": 2048, "M": 2048}.items()}
    meta = dict(title="Unit 242", subtitle="Plan A08, 1 bed, 1 bath, 670 sq ft", ceiling=H, detail=True, start=[133, 322, 0.14],
                tune=dict(dayGain=7.419, lampGain=1.186),   # set by eye against the video
                tv=dict(move=tv_move, at=[TV_LIVING, TV_BEDROOM], size=[p.TV_W, *p.STAND["tv"]], base=p.STAND["base"],
                        doors=dict(open=0, shut=2)))   # the bedroom's and the hall closet's, in the order they are made
    bake.bake(OUT, s, meta=meta, samples=int(opt.get("samples", 256)), res=res)
