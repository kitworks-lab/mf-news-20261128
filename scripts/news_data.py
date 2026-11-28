"""Content, palette, typography and layout constants for THE SATURDAY DISPATCH.

All 14 dispatches are dated Saturday 28 November 2026 (UTC). Text is kept
ASCII-escaped so the source is encoding-proof.
"""
from __future__ import annotations

import os

DATE_LINE = "SATURDAY, 28 NOVEMBER 2026"
EYEBROW = "THE SATURDAY DISPATCH \u00b7 THE WORLD IN ONE DAY"
STAMP_LEFT = "6 CONTINENTS \u00b7 14 STORIES"
STAMP_RIGHT = "00:00\u201324:00 UTC"
FOOTER = ("SATURDAY 28 NOVEMBER 2026 (UTC) \u00b7 14 VERIFIED DISPATCHES \u00b7 6 CONTINENTS \u00b7 "
          "SOURCES: ITLOS, UN, BBC, REUTERS, AP, AL JAZEERA, NYT, FRANCE24, DW, NPR")

# ---------------------------------------------------------------- palette
BG = (248, 244, 236)          # alabaster newsprint
CARD = (255, 253, 249)        # cream-white card
MAST = (18, 26, 43)           # midnight slate
CRIMSON = (185, 28, 28)
CERULEAN = (15, 76, 129)
TEAL = (14, 107, 110)
OCHRE = (148, 88, 8)        # deepened from #B87414 for 4.5:1 contrast
FOREST = (31, 107, 72)
INK = (23, 29, 38)
INK_SOFT = (62, 70, 82)
RULE = (213, 204, 192)
OCEAN = (220, 232, 242)
LAND = (196, 186, 168)
WHITE = (255, 255, 255)
PLUM = (110, 46, 98)

TIER_COLOR = {"lead": CRIMSON, "brief": TEAL, "wire": CERULEAN}

# ---------------------------------------------------------------- fonts
FONT_DIR = os.environ.get("DISPATCH_FONT_DIR", r"C:\Windows\Fonts")
FONTS = {
    "serif_b": "georgiab.ttf",
    "serif": "georgia.ttf",
    "serif_i": "georgiai.ttf",
    "sans_b": "segoeuib.ttf",
    "sans": "segoeui.ttf",
    "sans_sb": "seguisb.ttf",
    "cond": "bahnschrift.ttf",
    "mono_b": "consolab.ttf",
}

# ---------------------------------------------------------------- geometry
SCALE = 2                       # draw at 2048, publish at 1024
W = H = 1024                    # logical canvas
X0, X1 = 17, 1007               # content column (990 wide)

MAST_BOX = (0, 0, 1024, 96)
TOP_Y = (104, 424)
MID_Y = (434, 668)
LOW_Y = (678, 864)
WIRE_Y = (874, 990)
FOOT_BOX = (0, 996, 1024, 1024)

HERO_BOX = (X0, 104, X0 + 576, 424)
RIGHT_BOXES = [(X0 + 588, 104, X1, 259), (X0 + 588, 269, X1, 424)]
MID_BOXES = [(X0 + i * 334, 434, X0 + i * 334 + 322, 668) for i in range(3)]
MAP_BOX = (X0, 678, X0 + 442, 864)
LOW_BOXES = [(X0 + 454, 678, X0 + 716, 864), (X0 + 728, 678, X1, 864)]
WIRE_BOXES = [(X0 + c * 334, 874 + r * 62, X0 + c * 334 + 322, 874 + r * 62 + 54)
              for r in range(2) for c in range(3)]

# ---------------------------------------------------------------- stories
# lonlat = true location for the map pin.
STORIES = [
    dict(n=1, tier="lead", region="SOUTH ATLANTIC", beat="INT'L LAW & ENERGY", accent=CERULEAN,
         head="UN Court Rejects Argentina Bid on Falklands Oil",
         deck=("ITLOS tribunal votes 18\u20133 in Hamburg, refusing to halt Sea Lion offshore "
               "drilling north of the Falkland Islands (Malvinas)."),
         tags="ITLOS \u00b7 UN \u00b7 BBC", lonlat=(-59.5, -50.0), place="Falklands"),
    dict(n=2, tier="lead", region="EAST ASIA", beat="ELECTIONS", accent=TEAL,
         head="Taiwan Votes: Chiang Holds Taipei",
         deck="KMT mayor beats DPP's Puma Shen in tight race as DPP gains across island.",
         tags="France24 \u00b7 NYT", lonlat=(121.5, 25.0), place="Taipei"),
    dict(n=3, tier="lead", region="SE ASIA", beat="CONFLICT", accent=CRIMSON,
         head="Myanmar Strikes Kill Dozens",
         deck="Junta airstrikes hit Magway school (~30 dead) & Moe Bye wedding (~20).",
         tags="BBC \u00b7 Al Jazeera", lonlat=(95.0, 20.5), place="Myanmar"),
    dict(n=4, tier="lead", region="NORTH AMERICA", beat="TECH & AI LAW", accent=PLUM,
         head="OpenAI Counter-Sues Apple",
         deck="Alleges trade-secret theft, talent-trapping & supplier pressure in San Jose court.",
         tags="BBC \u00b7 Reuters", lonlat=(-121.9, 37.3), place="San Jose"),
    dict(n=5, tier="lead", region="MIDDLE EAST", beat="GAZA & ISRAEL", accent=CRIMSON,
         head="Gaza Clinic Strike; Israel PM Bid",
         deck="Strike kills 2 MSF staff (WHO condemns); Netanyahu offers Eisenkot first PM turn.",
         tags="MSF \u00b7 WHO \u00b7 France24", lonlat=(34.4, 31.4), place="Gaza"),
    dict(n=6, tier="lead", region="EUROPE & RUSSIA", beat="WAR & DEFENSE", accent=CERULEAN,
         head="Grid Strikes & New Russian Sub",
         deck="Ukraine\u2013Russia energy strikes kill 10; Putin commissions Zircon-armed sub Perm.",
         tags="Al Jazeera \u00b7 NYT", lonlat=(31.0, 49.5), place="Ukraine"),
    dict(n=7, tier="brief", region="SOUTH ASIA & UK", beat="SECURITY & CYBER", accent=OCHRE,
         items=[
             dict(head="Afghan School Blast Kills 10", deck="Kunar depot blast wounds 110 students.",
                  tags="NPR \u00b7 BBC"),
             dict(head="UK DWP Cyber Incident", deck="Pension & benefit portals offline; pay safe.",
                  tags="BBC"),
         ], lonlat=(71.1, 34.9), place="Kunar"),
    dict(n=8, tier="brief", region="GLOBAL SPORT", beat="SAT 28 NOV", accent=FOREST,
         items=[
             dict(head="All Blacks 26\u20138 England", deck="NZ wins in Twickenham rain (3rd place).",
                  tags="BBC"),
             dict(head="Davis Cup & EPL Shock",
                  deck="Alcaraz sends Spain to final (2\u20130 GB); Brentford rout Man Utd 4\u20130.",
                  tags="ATP \u00b7 AJ"),
         ], lonlat=(-0.3, 51.4), place="London"),
    dict(n=9, tier="wire", region="EUROPE (SPAIN \u00b7 FRANCE \u00b7 ALBANIA)", accent=CERULEAN,
         body=("Spain set for Sunday vote testing PM S\u00e1nchez; Paris marches decry "
               "149 femicides; Albania protests."), lonlat=(-3.7, 40.4)),
    dict(n=10, tier="wire", region="AMERICAS (US \u00b7 PERU)", accent=CERULEAN,
         body="100k+ lack power after US storm; Amazon strikes hit 20+ nations; Peru heli crash kills 8.",
         lonlat=(-76.0, -10.0)),
    dict(n=11, tier="wire", region="AFRICA (GABON \u00b7 DRC \u00b7 MALAWI)", accent=CERULEAN,
         body="Child diarrhea surge strains Gabon clinics; DRC Ebola & Ituri strife; Malawi creative forum.",
         lonlat=(11.6, -0.8)),
    dict(n=12, tier="wire", region="DIPLOMACY & TRADE", accent=CERULEAN,
         body=("T\u00fcrkiye\u2013Pakistan\u2013Saudi defense pact talks in Islamabad; "
               "CPTPP opens talks with Indonesia & PH."), lonlat=(73.0, 33.7)),
    dict(n=13, tier="wire", region="SPACE & SCIENCE", accent=CERULEAN,
         body=("Astronomers warn on SpaceX 1M-satellite orbital AI bid; Griffith allergy "
               "& Kobe paint studies."), lonlat=(153.0, -27.5)),
    dict(n=14, tier="wire", region="RIGHTS & MEDIA", accent=CERULEAN,
         body="ACLU challenges US ICE speech subpoenas; USWNT rout El Salvador 8\u20130; Turkey Halk TV raid.",
         lonlat=(-77.0, 38.9)),
]

assert [s["n"] for s in STORIES] == list(range(1, 15))
LEGEND = "1\u20136 Lead \u00b7 7\u20138 Briefs \u00b7 9\u201314 Wire"