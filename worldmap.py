# -*- coding: utf-8 -*-
"""
World map for the free-roam story mode (Thung Lung Linh Thu).
Builds one big static surface plus collision rects and interaction zones.
Dynamic things (locked-gate dark fog, name plates, prompt) are drawn by main.py.
"""
import math
import random
import pygame

WORLD_W = 2560
WORLD_H = 1920

# Farm house (home base). Player spawns on the path in front of it.
FARM_POS = (300, 1540)
ELDER_POS = (462, 1596)  # Village Elder NPC standing east of the farm house
SPAWN = (300, 1745)

# Post-game: 8 Ancient Seal fragments hidden off the beaten path (index = fragment id)
FRAGMENT_POS = [
    (170, 260),    # 0: deep NW forest
    (760, 300),    # 1: northern woods
    (1420, 830),   # 2: thickets west of the river, mid-map
    (1150, 1780),  # 3: south of the pond
    (1850, 1080),  # 4: east bank, south of the bridge
    (2280, 700),   # 5: eastern highlands
    (420, 950),    # 6: western forest
    (2050, 1500),  # 7: south-east plains
]

# Stage gates in story order: (stage, x, y) — y is the arch's base line.
GATE_POS = [
    (1, 620, 1300),
    (2, 1080, 1470),
    (3, 1330, 1050),
    (4, 1010, 670),
    (5, 1470, 450),
    (6, 1930, 730),
    (7, 2180, 350),
    (8, 2360, 130),
]

PATH_POINTS = [
    SPAWN, (470, 1560), (620, 1390),
    (830, 1430), (1080, 1560),
    (1240, 1280), (1330, 1140),
    (1160, 900), (1010, 760),
    (1240, 560), (1470, 540),
    (1620, 660), (1760, 800), (1930, 820),
    (2080, 580), (2180, 440),
    (2290, 260), (2360, 220),
]

RIVER_X = 1660          # river band centre
RIVER_W = 120
RIVER_Y0, RIVER_Y1 = 0, 1240
BRIDGE_Y = (745, 855)   # walkable gap in the river

POND = (1150, 1620, 210, 110)  # cx, cy, rx, ry near gate 2


def dist_to_path(x, y):
    return _dist_to_path(x, y)


def _dist_to_path(x, y):
    best = 1e9
    for i in range(len(PATH_POINTS) - 1):
        x1, y1 = PATH_POINTS[i]
        x2, y2 = PATH_POINTS[i + 1]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
        px, py = x1 + t * dx, y1 + t * dy
        best = min(best, math.hypot(x - px, y - py))
    return best


class WorldMap:
    def __init__(self):
        self.surface = pygame.Surface((WORLD_W, WORLD_H))
        self.colliders = []          # list[pygame.Rect]
        self.gates = []              # list[dict(stage, x, y, zone)]
        self.farm_zone = pygame.Rect(FARM_POS[0] - 85, FARM_POS[1] + 55, 170, 80)
        self.colliders.append(pygame.Rect(ELDER_POS[0] - 17, ELDER_POS[1] - 6, 34, 18))
        self._build()

    # ---------------- drawing helpers ----------------
    def _tree(self, x, y, rng):
        s = self.surface
        pygame.draw.rect(s, (96, 64, 36), (x - 5, y - 16, 10, 18))
        for r, col, oy in ((33, (34, 96, 44), -42), (26, (44, 122, 56), -56), (17, (58, 148, 70), -68)):
            pygame.draw.circle(s, col, (x, y + oy + 30), r)
            pygame.draw.circle(s, (74, 160, 84), (x - r // 3, y + oy + 30 - r // 3), max(3, r // 4))
        self.colliders.append(pygame.Rect(x - 13, y - 8, 26, 16))

    def _rock(self, x, y, r):
        s = self.surface
        pygame.draw.ellipse(s, (105, 110, 122), (x - r, y - r // 2, r * 2, r))
        pygame.draw.ellipse(s, (140, 146, 160), (x - r // 2, y - r // 2 - 3, r, r // 2))
        self.colliders.append(pygame.Rect(x - r + 4, y - 8, r * 2 - 8, 14))

    def _house(self):
        s = self.surface
        hx, hy = FARM_POS
        # ground patch + fence
        pygame.draw.ellipse(s, (196, 164, 106), (hx - 150, hy + 40, 300, 90))
        for fx in range(hx - 150, hx + 150, 30):
            if abs(fx - hx) > 40:
                pygame.draw.rect(s, (140, 100, 58), (fx, hy + 62, 6, 26))
        pygame.draw.rect(s, (140, 100, 58), (hx - 152, hy + 70, 304, 5))
        # walls + roof
        pygame.draw.rect(s, (238, 222, 188), (hx - 78, hy - 60, 156, 105), border_radius=6)
        pygame.draw.rect(s, (120, 78, 44), (hx - 16, hy - 6, 32, 51), border_radius=4)
        pygame.draw.circle(s, (240, 200, 80), (hx + 9, hy + 20), 3)
        pygame.draw.rect(s, (200, 190, 90), (hx - 58, hy - 38, 26, 26), border_radius=3)
        pygame.draw.rect(s, (200, 190, 90), (hx + 32, hy - 38, 26, 26), border_radius=3)
        roof = [(hx - 96, hy - 58), (hx + 96, hy - 58), (hx, hy - 128)]
        pygame.draw.polygon(s, (168, 74, 52), roof)
        pygame.draw.polygon(s, (196, 96, 66), [(hx - 96, hy - 58), (hx + 96, hy - 58), (hx, hy - 118)])
        self.colliders.append(pygame.Rect(hx - 80, hy - 62, 160, 108))

    def _gate(self, stage, x, y, element_color):
        s = self.surface
        # stone platform + steps
        pygame.draw.ellipse(s, (120, 116, 108), (x - 95, y + 18, 190, 44))
        pygame.draw.rect(s, (132, 128, 120), (x - 80, y + 16, 160, 12), border_radius=5)
        # pillars
        for px in (x - 68, x + 54):
            pygame.draw.rect(s, (110, 108, 118), (px, y - 92, 15, 108), border_radius=4)
            pygame.draw.rect(s, (140, 138, 148), (px - 3, y - 100, 21, 12), border_radius=3)
            pygame.draw.rect(s, (140, 138, 148), (px - 3, y + 8, 21, 10), border_radius=3)
        # beam + crystal
        pygame.draw.rect(s, (96, 94, 106), (x - 82, y - 112, 164, 18), border_radius=6)
        pygame.draw.circle(s, (30, 30, 40), (x, y - 103), 13)
        pygame.draw.circle(s, element_color, (x, y - 103), 10)
        pygame.draw.circle(s, (255, 255, 255), (x - 3, y - 106), 3)
        self.colliders.append(pygame.Rect(x - 84, y - 100, 168, 112))
        zone = pygame.Rect(x - 70, y + 26, 140, 74)
        self.gates.append({"stage": stage, "x": x, "y": y, "zone": zone})

    # ---------------- build ----------------
    def _build(self):
        from models import DUNGEON_STAGES, ELEMENT_COLORS
        s = self.surface
        rng = random.Random(20261128)

        # grass base with soft patches
        s.fill((86, 148, 74))
        for _ in range(900):
            x, y = rng.uniform(0, WORLD_W), rng.uniform(0, WORLD_H)
            r = rng.uniform(18, 70)
            col = rng.choice([(78, 138, 66), (94, 158, 82), (100, 166, 88), (72, 130, 62)])
            pygame.draw.circle(s, col, (int(x), int(y)), int(r))
        # biome tints
        def tint(cx, cy, r, col):
            t = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(t, col, (r, r), r)
            s.blit(t, (cx - r, cy - r))
        tint(1470, 430, 240, (30, 70, 60, 90))      # swamp gloom (stage 5)
        tint(1010, 640, 210, (150, 70, 30, 70))     # lava heat (stage 4)
        tint(2180, 330, 230, (160, 60, 25, 80))     # volcano (stage 7)
        tint(1930, 720, 200, (90, 95, 120, 70))     # thunder peak rock
        tint(2380, 160, 300, (24, 10, 44, 150))     # dark abyss (stage 8)

        # river (with bridge gap)
        for yy in range(RIVER_Y0, RIVER_Y1, 8):
            if BRIDGE_Y[0] - 6 <= yy <= BRIDGE_Y[1]:
                continue
            wob = int(14 * math.sin(yy / 130.0))
            pygame.draw.rect(s, (64, 140, 205), (RIVER_X - RIVER_W // 2 + wob, yy, RIVER_W, 9))
            pygame.draw.rect(s, (110, 180, 235), (RIVER_X - RIVER_W // 2 + wob + 10, yy, 26, 3))
        self.colliders.append(pygame.Rect(RIVER_X - RIVER_W // 2 - 16, RIVER_Y0, RIVER_W + 32, BRIDGE_Y[0] - RIVER_Y0))
        self.colliders.append(pygame.Rect(RIVER_X - RIVER_W // 2 - 16, BRIDGE_Y[1], RIVER_W + 32, RIVER_Y1 - BRIDGE_Y[1]))
        # bridge planks
        pygame.draw.rect(s, (150, 108, 62), (RIVER_X - RIVER_W // 2 - 22, BRIDGE_Y[0], RIVER_W + 44, BRIDGE_Y[1] - BRIDGE_Y[0]), border_radius=6)
        for yy in range(BRIDGE_Y[0] + 8, BRIDGE_Y[1], 16):
            pygame.draw.line(s, (120, 84, 46), (RIVER_X - RIVER_W // 2 - 18, yy), (RIVER_X + RIVER_W // 2 + 18, yy), 3)

        # pond near gate 2
        pcx, pcy, prx, pry = POND
        pygame.draw.ellipse(s, (64, 140, 205), (pcx - prx, pcy - pry, prx * 2, pry * 2))
        pygame.draw.ellipse(s, (110, 180, 235), (pcx - prx + 26, pcy - pry + 16, prx * 2 - 90, pry * 2 - 52))
        self.colliders.append(pygame.Rect(pcx - prx + 16, pcy - pry + 12, prx * 2 - 32, pry * 2 - 24))

        # dirt path
        for i in range(len(PATH_POINTS) - 1):
            pygame.draw.line(s, (198, 168, 110), PATH_POINTS[i], PATH_POINTS[i + 1], 52)
            pygame.draw.line(s, (214, 184, 126), PATH_POINTS[i], PATH_POINTS[i + 1], 38)
        for _ in range(500):
            x, y = rng.uniform(0, WORLD_W), rng.uniform(0, WORLD_H)
            if _dist_to_path(x, y) < 20:
                pygame.draw.circle(s, (188, 158, 102), (int(x), int(y)), rng.randint(2, 5))

        # lava cracks near gates 4 & 7
        for cx, cy in ((1010, 640), (2180, 330)):
            for _ in range(16):
                x = cx + rng.uniform(-170, 170)
                y = cy + rng.uniform(-130, 130)
                pts = [(x, y)]
                for k in range(3):
                    x += rng.uniform(-26, 26); y += rng.uniform(-8, 20)
                    pts.append((x, y))
                pygame.draw.lines(s, (255, 110, 40), False, pts, 3)
                pygame.draw.lines(s, (255, 190, 80), False, pts, 1)

        # farm + gates
        self._house()
        for stage, x, y in GATE_POS:
            elem = DUNGEON_STAGES[stage - 1]["enemy"]().element
            self._gate(stage, x, y, ELEMENT_COLORS.get(elem, (200, 200, 200)))

        # scattered nature (kept off the path / water / structures)
        placed = 0
        tries = 0
        while placed < 150 and tries < 3000:
            tries += 1
            x, y = rng.uniform(40, WORLD_W - 40), rng.uniform(90, WORLD_H - 30)
            if _dist_to_path(x, y) < 78:
                continue
            if abs(x - RIVER_X) < 110 and y < RIVER_Y1 + 30:
                continue
            if math.hypot(x - pcx, y - pcy) < 240:
                continue
            if math.hypot(x - FARM_POS[0], y - FARM_POS[1]) < 190:
                continue
            if any(math.hypot(x - gx, y - gy) < 150 for _, gx, gy in GATE_POS):
                continue
            if rng.random() < 0.78:
                self._tree(int(x), int(y), rng)
            else:
                self._rock(int(x), int(y), rng.randint(16, 30))
            placed += 1
        # flowers & grass tufts (decor only)
        for _ in range(420):
            x, y = rng.uniform(10, WORLD_W - 10), rng.uniform(10, WORLD_H - 10)
            col = rng.choice([(255, 150, 190), (255, 220, 110), (190, 160, 255), (255, 255, 255)])
            pygame.draw.circle(s, col, (int(x), int(y)), 3)
            pygame.draw.line(s, (60, 120, 55), (int(x), int(y) + 3), (int(x), int(y) + 8), 2)
