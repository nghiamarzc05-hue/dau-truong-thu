import pygame
import pygame.gfxdraw
import math
import random
import os
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from models import ELEMENT_COLORS
from model_3d import Beast3DBuilder, Renderer3D

# ==================== AAA FANTASY RPG COLOR PALETTE ====================
COLOR_BG_DARK = (10, 14, 24)
COLOR_BG_LIGHT = (20, 27, 44)
COLOR_PANEL = (20, 26, 42)
COLOR_PANEL_HOVER = (32, 42, 66)
COLOR_PANEL_LIGHT = (40, 52, 78)
COLOR_BORDER = (58, 76, 112)
COLOR_BORDER_GLOW = (110, 175, 255)

COLOR_TEXT_WHITE = (246, 250, 255)
COLOR_TEXT_MUTED = (158, 176, 206)
COLOR_GOLD = (255, 215, 70)
COLOR_GOLD_DARK = (195, 140, 20)

COLOR_HP_GREEN = (46, 220, 120)
COLOR_HP_GREEN_DARK = (22, 130, 68)
COLOR_HP_RED = (255, 75, 92)
COLOR_HP_RED_DARK = (175, 32, 48)
COLOR_MP_BLUE = (45, 156, 255)
COLOR_MP_BLUE_DARK = (18, 82, 185)
COLOR_EXP_PURPLE = (175, 105, 245)

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets", "images")
TURNTABLES_DIR = os.path.join(os.path.dirname(__file__), "assets", "turntables")
SPRITES2D_DIR = os.path.join(os.path.dirname(__file__), "assets", "sprites2d")


class ImageLoader:
    """Nạp, tiền xử lý và lưu trữ bộ đệm hình ảnh nghệ thuật cho game"""
    def __init__(self):
        self.images = {}
        self.feathered_cache = {}
        self.avatar_cache = {}
        self.load_all()

    def load_all(self):
        self._load("bg_farm", "bg_farm.jpg", (1140, 740))
        self._load("bg_arena", "bg_arena.jpg", (1140, 440))
        self._load("bg_sanctuary", "bg_sanctuary.jpg", (1140, 740))

        beast_files = {
            "beast_fire": "beast_fire.png",
            "beast_water": "beast_water.png",
            "beast_wood": "beast_wood.png",
            "beast_thunder": "beast_thunder.png",
            "beast_dark": "beast_dark.png",
            "beast_fire_evo1": "beast_fire_evo1.png",
            "beast_fire_evo2": "beast_fire_evo2.png",
            "beast_fire_evo3": "beast_fire_evo3.png",
            "beast_water_evo1": "beast_water.png",
            "beast_water_evo2": "beast_water_evo2.png",
            "beast_water_evo3": "beast_water_evo3.png",
            "beast_wood_evo1": "beast_wood.png",
            "beast_wood_evo2": "beast_wood_evo2.png",
            "beast_wood_evo3": "beast_wood_evo3.png",
            "beast_thunder_evo1": "beast_thunder.png",
            "beast_thunder_evo2": "beast_thunder_evo2.png",
            "beast_thunder_evo3": "beast_thunder_evo3.png",
            "beast_dark_evo1": "beast_dark.png",
            "beast_dark_evo2": "beast_dark_evo2.png",
            "beast_dark_evo3": "beast_dark_evo3.png",
            "beast_light": "beast_light.png",
            "beast_light_evo1": "beast_light.png",
            "beast_light_evo2": "beast_light_evo2.png",
            "beast_light_evo3": "beast_light_evo3.png",
        }
        for key, fname in beast_files.items():
            png_path = os.path.join(ASSETS_DIR, fname)
            jpg_path = os.path.join(ASSETS_DIR, fname.replace(".png", ".jpg"))
            if os.path.exists(png_path):
                self._load(key, fname, (360, 360))
            elif os.path.exists(jpg_path):
                self._load(key, fname.replace(".png", ".jpg"), (360, 360))

    def _load(self, key, filename, scale_size=None):
        path = os.path.join(ASSETS_DIR, filename)
        if os.path.exists(path):
            try:
                img = pygame.image.load(path).convert_alpha() if filename.endswith(".png") else pygame.image.load(path)
                if scale_size:
                    img = pygame.transform.smoothscale(img, scale_size)
                self.images[key] = img
            except Exception:
                try:
                    img = pygame.image.load(path)
                    if scale_size:
                        img = pygame.transform.smoothscale(img, scale_size)
                    self.images[key] = img
                except Exception as e2:
                    print(f"Error loading image {filename}: {e2}")

    def get(self, key):
        return self.images.get(key)

    def get_transparent_sprite(self, key, size):
        """Lấy sprite quái thú 3D tách nền hoàn toàn trong suốt (Alpha Cutout)"""
        cache_key = (key, size)
        if cache_key in self.feathered_cache:
            return self.feathered_cache[cache_key]

        raw_img = self.images.get(key)
        if not raw_img:
            fallback_key = key.split("_evo")[0]
            raw_img = self.images.get(fallback_key)
            if not raw_img:
                return None

        scaled = pygame.transform.smoothscale(raw_img, (size, size))
        self.feathered_cache[cache_key] = scaled
        return scaled


class FontCache:
    def __init__(self):
        self.fonts = {}
        self.regular_font_path = None
        self.bold_font_path = None

        candidates_reg = [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\tahoma.ttf"
        ]
        candidates_bold = [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\tahomabd.ttf"
        ]

        for p in candidates_reg:
            if os.path.exists(p):
                self.regular_font_path = p
                break

        for p in candidates_bold:
            if os.path.exists(p):
                self.bold_font_path = p
                break

    def get(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            font_obj = None
            try:
                target_path = self.bold_font_path if bold else self.regular_font_path
                if target_path and os.path.exists(target_path):
                    font_obj = pygame.font.Font(target_path, size)
                else:
                    font_obj = pygame.font.SysFont("Segoe UI", size, bold=bold)
            except Exception:
                font_obj = pygame.font.SysFont("Arial", size, bold=bold)

            if not font_obj:
                font_obj = pygame.font.Font(None, size)
            self.fonts[key] = font_obj
        return self.fonts[key]


class AmbientSpore:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.x = random.uniform(0, w)
        self.y = random.uniform(0, h)
        self.vx = random.uniform(-0.35, 0.35)
        self.vy = random.uniform(-0.65, -0.18)
        self.size = random.uniform(1.8, 4.2)
        self.color = random.choice([
            (110, 215, 255), (150, 255, 195), (255, 230, 130), (215, 155, 255)
        ])
        self.alpha_seed = random.uniform(0, 100)

    def update(self, dt):
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        if self.y < -10:
            self.y = self.h + 10
            self.x = random.uniform(0, self.w)
        if self.x < -10:
            self.x = self.w + 10
        elif self.x > self.w + 10:
            self.x = -10

    def draw(self, surface, anim_time):
        alpha = int(110 + 90 * math.sin(anim_time * 2.2 + self.alpha_seed))
        sz = int(self.size * 4)
        sp_surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
        c_outer = (self.color[0], self.color[1], self.color[2], max(10, min(90, alpha // 2)))
        c_inner = (min(255, self.color[0] + 40), min(255, self.color[1] + 40), min(255, self.color[2] + 40), max(30, min(235, alpha)))
        pygame.draw.circle(sp_surf, c_outer, (sz // 2, sz // 2), int(self.size * 1.8))
        pygame.draw.circle(sp_surf, c_inner, (sz // 2, sz // 2), int(self.size * 0.9))
        surface.blit(sp_surf, (int(self.x - sz // 2), int(self.y - sz // 2)))


class Particle:
    def __init__(self, x, y, vx, vy, color, size, lifespan, shape="circle"):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.lifespan = lifespan
        self.max_lifespan = lifespan
        self.shape = shape

    def update(self, dt):
        # Sparks fall under light gravity, soft particles drift upward;
        # both slow down a little so bursts settle instead of flying linearly.
        if self.shape == "spark":
            self.vy += 3.2 * dt
        else:
            self.vy -= 0.6 * dt
        drag = max(0.0, 1.0 - 1.4 * dt)
        self.vx *= drag
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.lifespan -= dt
        return self.lifespan > 0

    def draw(self, surface):
        alpha_factor = max(0.0, self.lifespan / self.max_lifespan)
        curr_size = max(1, int(self.size * alpha_factor))
        r, g, b = self.color
        alpha = int(255 * alpha_factor)
        if alpha <= 0:
            return
        pad = int(curr_size * 2.6) + 2
        surf = pygame.Surface((pad * 2, pad * 2), pygame.SRCALPHA)
        cx = cy = pad
        if self.shape == "circle":
            pygame.draw.circle(surf, (r, g, b, int(alpha * 0.35)), (cx, cy), int(curr_size * 1.9))
            pygame.draw.circle(surf, (r, g, b, alpha), (cx, cy), curr_size)
        elif self.shape == "spark":
            points = [
                (cx, cy - curr_size * 2.2),
                (cx + curr_size * 1.1, cy),
                (cx, cy + curr_size * 2.2),
                (cx - curr_size * 1.1, cy)
            ]
            pygame.draw.polygon(surf, (r, g, b, alpha), points)
            pygame.draw.circle(surf, (255, 255, 255, alpha), (cx, cy), max(1, curr_size // 2))
        else:
            pygame.draw.circle(surf, (r, g, b, alpha), (cx, cy), curr_size)
        surface.blit(surf, (int(self.x - pad), int(self.y - pad)))


class ShockwaveRing:
    """Expanding elemental impact ring for combat hits and evolutions."""
    def __init__(self, x, y, color, max_radius=72, duration=0.35):
        self.x = x
        self.y = y
        self.color = color
        self.max_radius = max_radius
        self.duration = duration
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += dt
        return self.elapsed < self.duration

    def draw(self, surface):
        progress = min(1.0, max(0.0, self.elapsed / max(0.01, self.duration)))
        ease = 1.0 - (1.0 - progress) ** 2
        radius = max(6, int(10 + (self.max_radius - 10) * ease))
        alpha = max(0, int(215 * (1.0 - progress)))
        if alpha <= 0:
            return
        ring_surf = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
        mid = radius + 4
        pygame.draw.circle(
            ring_surf, (self.color[0], self.color[1], self.color[2], alpha),
            (mid, mid), radius, max(2, int(5 * (1.0 - progress) + 1))
        )
        inner_r = max(4, int(radius * 0.72))
        pygame.draw.circle(
            ring_surf, (255, 255, 255, int(alpha * 0.65)),
            (mid, mid), inner_r, 1
        )
        surface.blit(ring_surf, (int(self.x - mid), int(self.y - mid)))


class FloatingText:
    def __init__(self, text, x, y, color=(255, 255, 255), size=24, is_crit=False):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.size = size
        self.is_crit = is_crit
        self.lifespan = 1.3
        self.max_lifespan = 1.3
        self.vy = -48
        self.age = 0.0

    def update(self, dt):
        self.age += dt
        self.y += self.vy * dt
        self.vy += 22 * dt
        self.lifespan -= dt
        return self.lifespan > 0

    def draw(self, surface, font_cache):
        # Pop-in: starts oversized and settles in ~0.18s so crits feel punchy
        pop_t = min(1.0, self.age / 0.18)
        pop_extra = int((1.0 - pop_t) * (12 if self.is_crit else 5))
        font = font_cache.get(self.size + (3 if self.is_crit else 0) + pop_extra, bold=True)
        # Smooth alpha fade out without popping abruptly
        alpha = int(255 * min(1.0, max(0.0, self.lifespan / 0.45)))
        outline_col = (6, 8, 14)
        sh_surf = font.render(self.text, True, outline_col)
        tx_surf = font.render(self.text, True, self.color)
        sh_surf.set_alpha(alpha)
        tx_surf.set_alpha(alpha)
        cx = int(self.x - tx_surf.get_width() // 2)
        cy = int(self.y)
        for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)]:
            surface.blit(sh_surf, (cx + ox, cy + oy))
        surface.blit(tx_surf, (cx, cy))


class CombatProjectile:
    """Đạn ma pháp và vệt chiêu thức đa tầng theo từng nguyên tố bay qua chiến trường"""
    def __init__(self, start_pos, target_pos, element, skill_name, on_impact=None):
        self.start_x, self.start_y = start_pos
        self.target_x, self.target_y = target_pos
        self.element = element
        self.skill_name = skill_name
        self.on_impact = on_impact
        self.t = 0.0
        self.speed = 3.1
        self.is_done = False
        self.trail = []
        self.spin_seed = random.uniform(0.0, math.tau)

    def update(self, dt):
        self.t += self.speed * dt
        if self.t >= 1.0:
            self.t = 1.0
            self.is_done = True
            if self.on_impact:
                self.on_impact()
            return False

        cur_x = self.start_x + (self.target_x - self.start_x) * self.t
        arc_y = -math.sin(self.t * math.pi) * 68
        cur_y = self.start_y + (self.target_y - self.start_y) * self.t + arc_y
        self.trail.append((cur_x, cur_y))
        if len(self.trail) > 18:
            self.trail.pop(0)
        return True

    def draw(self, surface):
        if not self.trail:
            return
        elem_col = ELEMENT_COLORS.get(self.element, (255, 220, 80))
        cur_x, cur_y = self.trail[-1]
        phase = self.t * 18.0 + self.spin_seed

        # Glowing elemental comet trail
        n_tr = len(self.trail)
        for i, (tx, ty) in enumerate(self.trail[:-1]):
            ratio = (i + 1) / max(1, n_tr)
            sz = max(2, int(14 * ratio))
            tr_surf = pygame.Surface((sz * 2 + 4, sz * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(tr_surf, (elem_col[0], elem_col[1], elem_col[2], int(170 * ratio)), (sz + 2, sz + 2), sz)
            if self.element == "Lôi" and i % 3 == 0:
                ang = phase + i * 1.4
                zx, zy = tx + math.cos(ang) * 14, ty + math.sin(ang) * 14
                pygame.draw.line(surface, (190, 245, 255), (int(tx), int(ty)), (int(zx), int(zy)), 2)
            surface.blit(tr_surf, (int(tx - sz - 2), int(ty - sz - 2)))

        # Element-specific multi-layered spell core
        head_sz = 20
        glow_surf = pygame.Surface((head_sz * 4, head_sz * 4), pygame.SRCALPHA)
        mid = head_sz * 2
        pygame.draw.circle(glow_surf, (elem_col[0], elem_col[1], elem_col[2], 70), (mid, mid), head_sz * 2 - 2)
        pygame.draw.circle(glow_surf, (elem_col[0], elem_col[1], elem_col[2], 145), (mid, mid), int(head_sz * 1.25))

        if self.element == "Hỏa":
            # Spinning flame petals around scorching core
            for k in range(4):
                a = phase + k * (math.pi / 2.0)
                px = mid + math.cos(a) * 18
                py = mid + math.sin(a) * 18
                pygame.draw.circle(glow_surf, (255, 165, 55, 220), (int(px), int(py)), 7)
        elif self.element == "Thủy":
            # Rotating 4-point ice crystal star
            pts = []
            for k in range(8):
                a = phase * 0.7 + k * (math.pi / 4.0)
                r_pt = 23 if k % 2 == 0 else 9
                pts.append((mid + math.cos(a) * r_pt, mid + math.sin(a) * r_pt))
            pygame.draw.polygon(glow_surf, (150, 235, 255, 220), pts)
        elif self.element == "Mộc":
            # Orbiting emerald leaves
            for k in range(3):
                a = phase + k * (math.tau / 3.0)
                lx = mid + math.cos(a) * 17
                ly = mid + math.sin(a) * 17
                pygame.draw.ellipse(glow_surf, (95, 245, 125, 230), (int(lx - 7), int(ly - 4), 14, 8))
        elif self.element == "Lôi":
            # Crackling lightning arcs
            for k in range(3):
                a = phase * 1.4 + k * (math.tau / 3.0)
                p1 = (mid + math.cos(a) * 10, mid + math.sin(a) * 10)
                p2 = (mid + math.cos(a + 0.35) * 20, mid + math.sin(a + 0.35) * 20)
                p3 = (mid + math.cos(a - 0.25) * 30, mid + math.sin(a - 0.25) * 30)
                pygame.draw.lines(glow_surf, (230, 250, 255, 240), False, [p1, p2, p3], 2)
        elif self.element == "Bóng Tối":
            # Swirling void vortex arms + dark core
            for k in range(3):
                a = -phase + k * (math.tau / 3.0)
                p1 = (mid + math.cos(a) * 24, mid + math.sin(a) * 24)
                pygame.draw.circle(glow_surf, (195, 95, 255, 200), (int(p1[0]), int(p1[1])), 6)
            pygame.draw.circle(glow_surf, (30, 12, 52, 230), (mid, mid), 11)

        pygame.draw.circle(glow_surf, elem_col, (mid, mid), int(head_sz * 0.85))
        pygame.draw.circle(glow_surf, (255, 255, 255), (mid, mid), int(head_sz * 0.45))
        surface.blit(glow_surf, (int(cur_x - mid), int(cur_y - mid)))


class IconRenderer:
    """Vẽ biểu tượng Vector 2D/3D sắc nét cho Nông sản, Hạt giống, Vật phẩm & Công cụ"""
    @staticmethod
    def draw_item_icon(surface, item_id, cx, cy, radius=18, anim_time=0.0):
        cx, cy, r = int(cx), int(cy), int(radius)

        # Soft ambient glow behind icon
        glow_s = pygame.Surface((r * 3, r * 3), pygame.SRCALPHA)
        pygame.draw.circle(glow_s, (255, 255, 255, 24), (int(r * 1.5), int(r * 1.5)), int(r * 1.25))
        surface.blit(glow_s, (cx - int(r * 1.5), cy - int(r * 1.5)))

        if "fire" in item_id:
            # Crimson Flame Pepper / Fire Scroll
            col_main = (255, 75, 45)
            col_hi = (255, 195, 70)
            if item_id.startswith("scroll_"):
                IconRenderer._draw_scroll(surface, cx, cy, r, col_main, col_hi)
            else:
                # Flame berry/pepper shape
                pygame.draw.circle(surface, (180, 30, 20), (cx, cy + 3), r)
                pygame.draw.circle(surface, col_main, (cx, cy + 2), r - 1)
                pygame.draw.circle(surface, col_hi, (cx - r // 3, cy - 1), max(3, r // 2))
                pygame.draw.circle(surface, (255, 255, 220), (cx - r // 3, cy - 2), max(2, r // 4))
                # Green stem crown
                pygame.draw.polygon(surface, (60, 200, 75), [
                    (cx, cy - r - 4), (cx - 6, cy - r + 4), (cx + 6, cy - r + 4)
                ])
        elif "water" in item_id and item_id != "water":
            col_main = (45, 185, 255)
            col_hi = (180, 245, 255)
            if item_id.startswith("scroll_"):
                IconRenderer._draw_scroll(surface, cx, cy, r, col_main, col_hi)
            else:
                # Frost Crystal Melon
                pygame.draw.circle(surface, (20, 105, 175), (cx, cy + 2), r)
                pygame.draw.circle(surface, col_main, (cx, cy + 1), r - 1)
                # Stripes / facets
                pygame.draw.arc(surface, (110, 225, 255), (cx - r + 3, cy - r + 3, (r - 3) * 2, (r - 3) * 2), 0.5, 2.6, 2)
                pygame.draw.circle(surface, col_hi, (cx - r // 3, cy - r // 4), max(2, r // 3))
                pygame.draw.line(surface, (80, 220, 120), (cx, cy - r + 2), (cx + 4, cy - r - 4), 3)
        elif "wood" in item_id:
            col_main = (55, 215, 100)
            col_hi = (175, 255, 190)
            if item_id.startswith("scroll_"):
                IconRenderer._draw_scroll(surface, cx, cy, r, col_main, col_hi)
            else:
                # Spirit Emerald Fruit
                pygame.draw.circle(surface, (25, 135, 60), (cx, cy + 2), r)
                pygame.draw.circle(surface, col_main, (cx, cy + 1), r - 1)
                pygame.draw.circle(surface, col_hi, (cx - r // 3, cy - r // 4), max(2, r // 3))
                # Leaf on top
                pygame.draw.ellipse(surface, (120, 245, 95), (cx - 2, cy - r - 5, 12, 7))
        elif "thunder" in item_id:
            col_main = (255, 215, 45)
            col_hi = (255, 250, 190)
            if item_id.startswith("scroll_"):
                IconRenderer._draw_scroll(surface, cx, cy, r, col_main, col_hi)
            elif item_id.startswith("egg_"):
                IconRenderer._draw_egg(surface, cx, cy, r, col_main, (100, 200, 255))
            else:
                # Thunder Golden Corn
                pygame.draw.ellipse(surface, (45, 165, 70), (cx - r, cy - r // 2, r * 2, r + 4))
                pygame.draw.ellipse(surface, col_main, (cx - int(r * 0.7), cy - r, int(r * 1.4), int(r * 1.9)))
                pygame.draw.ellipse(surface, col_hi, (cx - int(r * 0.35), cy - int(r * 0.7), int(r * 0.6), int(r * 1.1)))
        elif "golden" in item_id:
            col_main = (255, 200, 35)
            col_hi = (255, 250, 200)
            if item_id.startswith("egg_"):
                IconRenderer._draw_egg(surface, cx, cy, r, col_main, (185, 90, 255))
            else:
                # Royal Golden Apple
                pygame.draw.circle(surface, (255, 235, 110), (cx, cy), r + 2, 1)
                pygame.draw.circle(surface, (195, 125, 10), (cx, cy + 2), r)
                pygame.draw.circle(surface, col_main, (cx, cy + 1), r - 1)
                pygame.draw.circle(surface, col_hi, (cx - r // 3, cy - r // 3), max(3, r // 3))
                pygame.draw.ellipse(surface, (90, 235, 115), (cx, cy - r - 4, 11, 6))
        elif item_id == "water":
            # Watering Can & Droplet
            pygame.draw.circle(surface, (30, 130, 220), (cx, cy + 2), r)
            pygame.draw.polygon(surface, (90, 200, 255), [
                (cx, cy - r + 2),
                (cx - int(r * 0.75), cy + int(r * 0.35)),
                (cx + int(r * 0.75), cy + int(r * 0.35))
            ])
            pygame.draw.circle(surface, (90, 200, 255), (cx, cy + int(r * 0.3)), int(r * 0.75))
            pygame.draw.circle(surface, (220, 250, 255), (cx - r // 4, cy + r // 5), max(2, r // 4))
        elif item_id == "harvest":
            # Golden Crescent Sickle
            pygame.draw.circle(surface, (165, 110, 25), (cx, cy), r)
            pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), r - 2)
            pygame.draw.circle(surface, (35, 45, 68), (cx + 4, cy - 2), int(r * 0.7))
            pygame.draw.line(surface, (160, 95, 45), (cx - 2, cy + 3), (cx - r // 2 - 2, cy + r // 2 + 2), 4)
        elif item_id == "potion_heal":
            IconRenderer._draw_potion(surface, cx, cy, r, (255, 65, 85), (255, 175, 190))
        elif item_id == "potion_mana":
            IconRenderer._draw_potion(surface, cx, cy, r, (45, 150, 255), (175, 225, 255))
        elif "egg" in item_id:
            IconRenderer._draw_egg(surface, cx, cy, r, (245, 195, 115), (255, 130, 190))

    @staticmethod
    def _draw_potion(surface, cx, cy, r, col_main, col_hi):
        # Neck & Cork
        pygame.draw.rect(surface, (180, 130, 75), (cx - 4, cy - r - 3, 8, 5), border_radius=2)
        pygame.draw.rect(surface, (190, 220, 250), (cx - 5, cy - r + 1, 10, 6), border_radius=2)
        # Glass bulb
        pygame.draw.circle(surface, (200, 225, 255), (cx, cy + 3), r)
        pygame.draw.circle(surface, col_main, (cx, cy + 3), r - 2)
        pygame.draw.circle(surface, col_hi, (cx - r // 3, cy), max(2, r // 3))

    @staticmethod
    def _draw_egg(surface, cx, cy, r, col_main, col_spots):
        ew, eh = int(r * 1.65), int(r * 2.1)
        ex, ey = cx - ew // 2, cy - eh // 2
        pygame.draw.ellipse(surface, (40, 30, 20), (ex - 1, ey - 1, ew + 2, eh + 2))
        pygame.draw.ellipse(surface, col_main, (ex, ey, ew, eh))
        pygame.draw.circle(surface, col_spots, (cx - 4, cy - 2), max(2, r // 4))
        pygame.draw.circle(surface, col_spots, (cx + 5, cy + 4), max(2, r // 5))
        pygame.draw.circle(surface, (255, 255, 255), (cx - 4, cy - eh // 4), max(2, r // 5))

    @staticmethod
    def _draw_scroll(surface, cx, cy, r, col_main, col_hi):
        w, h = int(r * 1.6), int(r * 1.8)
        x, y = cx - w // 2, cy - h // 2
        pygame.draw.rect(surface, (235, 215, 175), (x, y, w, h), border_radius=4)
        pygame.draw.rect(surface, (185, 145, 85), (x - 2, y, w + 4, 5), border_radius=2)
        pygame.draw.rect(surface, (185, 145, 85), (x - 2, y + h - 5, w + 4, 5), border_radius=2)
        pygame.draw.circle(surface, col_main, (cx, cy), max(4, r // 2))
        pygame.draw.circle(surface, col_hi, (cx, cy), max(2, r // 4))

    @staticmethod
    def draw_badge_icon(surface, kind, cx, cy, size=14, color=None):
        """Vẽ mini vector UI icon sắc nét thay thế cho ký tự emoji thiếu font."""
        cx, cy = int(cx), int(cy)
        r = max(4, int(size // 2))

        if kind in ("farm", "wood"):
            col = color or (95, 225, 115)
            pygame.draw.line(surface, (70, 175, 75), (cx, cy + r), (cx, cy - 1), 2)
            pygame.draw.ellipse(surface, col, (cx - r, cy - r + 1, r, max(4, r - 1)))
            pygame.draw.ellipse(surface, (145, 245, 130), (cx, cy - r, r, max(4, r - 1)))
        elif kind == "pet":
            col = color or (255, 195, 110)
            pygame.draw.ellipse(surface, col, (cx - r + 2, cy - 1, r * 2 - 4, r + 1))
            for ox, oy in [(-r + 2, -r + 2), (0, -r), (r - 2, -r + 2)]:
                pygame.draw.circle(surface, col, (cx + ox, cy + oy), max(2, r // 3))
        elif kind in ("arena", "sword", "atk"):
            col = color or (235, 245, 255)
            pygame.draw.line(surface, col, (cx - r + 1, cy + r - 1), (cx + r - 1, cy - r + 1), 3)
            pygame.draw.line(surface, (255, 200, 75), (cx - r + 1, cy), (cx, cy + r - 1), 2)
            pygame.draw.circle(surface, (255, 120, 95), (cx - r + 2, cy + r - 2), 2)
        elif kind == "shop":
            col = color or (255, 210, 75)
            pygame.draw.rect(surface, col, (cx - r + 1, cy - r // 2, r * 2 - 2, r + r // 2), border_radius=3)
            pygame.draw.arc(surface, (255, 240, 170), (cx - r // 2 - 1, cy - r, r + 2, r), 0, math.pi, 2)
        elif kind == "music_on":
            col = color or (125, 220, 255)
            pygame.draw.line(surface, col, (cx - 1, cy + r - 2), (cx - 1, cy - r + 1), 2)
            pygame.draw.line(surface, col, (cx - 1, cy - r + 1), (cx + r - 1, cy - r + 3), 2)
            pygame.draw.circle(surface, col, (cx - 3, cy + r - 2), 3)
        elif kind == "music_off":
            col = color or (155, 165, 185)
            pygame.draw.line(surface, col, (cx - 1, cy + r - 2), (cx - 1, cy - r + 1), 2)
            pygame.draw.circle(surface, col, (cx - 3, cy + r - 2), 3)
            pygame.draw.line(surface, (240, 95, 95), (cx - r, cy - r), (cx + r, cy + r), 2)
        elif kind == "save":
            col = color or (135, 245, 175)
            pygame.draw.rect(surface, col, (cx - r + 1, cy - r + 1, r * 2 - 2, r * 2 - 2), border_radius=3)
            pygame.draw.rect(surface, (22, 48, 36), (cx - r + 3, cy - r + 2, r * 2 - 6, r - 2))
            pygame.draw.rect(surface, (245, 255, 245), (cx - r + 3, cy + 1, r * 2 - 6, r - 2))
        elif kind == "gold":
            col = color or COLOR_GOLD
            pygame.draw.circle(surface, (195, 130, 15), (cx, cy + 1), r)
            pygame.draw.circle(surface, col, (cx, cy), r - 1)
            pygame.draw.circle(surface, (255, 248, 195), (cx - 2, cy - 2), max(2, r // 3))
        elif kind in ("shield", "def"):
            col = color or (105, 205, 255)
            pts = [(cx, cy - r), (cx + r - 1, cy - r // 2), (cx + r - 2, cy + 2), (cx, cy + r), (cx - r + 2, cy + 2), (cx - r + 1, cy - r // 2)]
            pygame.draw.polygon(surface, col, pts)
            pygame.draw.polygon(surface, (215, 245, 255), pts, 1)
        elif kind in ("lightning", "spd", "turn"):
            col = color or COLOR_GOLD
            pts = [(cx + 2, cy - r), (cx - r // 2 - 1, cy + 1), (cx + 1, cy + 1), (cx - 2, cy + r), (cx + r // 2 + 1, cy - 1), (cx - 1, cy - 1)]
            pygame.draw.polygon(surface, col, pts)
        elif kind == "fire":
            col = color or (255, 115, 45)
            pts = [(cx, cy - r), (cx + r - 1, cy + 2), (cx, cy + r), (cx - r + 1, cy + 2)]
            pygame.draw.polygon(surface, col, pts)
            pygame.draw.circle(surface, (255, 225, 120), (cx, cy + 1), max(2, r // 2))
        elif kind == "heart":
            col = color or (255, 115, 165)
            pygame.draw.circle(surface, col, (cx - r // 2 + 1, cy - r // 4), max(2, r // 2))
            pygame.draw.circle(surface, col, (cx + r // 2 - 1, cy - r // 4), max(2, r // 2))
            pygame.draw.polygon(surface, col, [(cx - r + 1, cy - 1), (cx + r - 1, cy - 1), (cx, cy + r - 1)])
        elif kind == "evo":
            col = color or (255, 220, 85)
            pts = [(cx, cy - r), (cx + r - 1, cy), (cx, cy + r), (cx - r + 1, cy)]
            pygame.draw.polygon(surface, col, pts)
            pygame.draw.polygon(surface, (255, 255, 235), [(cx, cy - r // 2), (cx + r // 2, cy), (cx, cy + r // 2), (cx - r // 2, cy)])
        elif kind == "scroll":
            IconRenderer._draw_scroll(surface, cx, cy, max(4, r - 1), (120, 195, 255), (225, 245, 255))
        elif kind == "rest":
            col = color or (145, 255, 175)
            pygame.draw.rect(surface, col, (cx - r + 2, cy - 2, r * 2 - 4, 4), border_radius=1)
            pygame.draw.rect(surface, col, (cx - 2, cy - r + 2, 4, r * 2 - 4), border_radius=1)
        elif kind == "egg":
            IconRenderer._draw_egg(surface, cx, cy, max(4, r - 1), (245, 200, 125), (255, 130, 190))
        elif kind == "potion_hp":
            IconRenderer._draw_potion(surface, cx, cy, max(4, r - 1), (255, 70, 95), (255, 185, 200))
        elif kind == "potion_mp":
            IconRenderer._draw_potion(surface, cx, cy, max(4, r - 1), (55, 155, 255), (185, 230, 255))
        elif kind == "flag":
            col = color or (255, 145, 145)
            pygame.draw.line(surface, (235, 240, 250), (cx - r // 2, cy - r + 1), (cx - r // 2, cy + r - 1), 2)
            pygame.draw.polygon(surface, col, [(cx - r // 2, cy - r + 2), (cx + r - 1, cy - r // 2 + 1), (cx - r // 2, cy + 1)])
        elif kind == "spin":
            col = color or (255, 230, 120)
            pygame.draw.arc(surface, col, (cx - r + 1, cy - r + 1, r * 2 - 2, r * 2 - 2), 0.4, 5.2, 2)
            pygame.draw.circle(surface, (255, 255, 255), (cx + r - 2, cy - 2), 2)
        elif kind == "pause":
            col = color or (195, 215, 245)
            pygame.draw.rect(surface, col, (cx - r + 2, cy - r + 2, 3, r * 2 - 4), border_radius=1)
            pygame.draw.rect(surface, col, (cx + 1, cy - r + 2, 3, r * 2 - 4), border_radius=1)
        elif kind == "home":
            col = color or (135, 225, 255)
            pygame.draw.polygon(surface, col, [(cx, cy - r), (cx + r, cy), (cx - r, cy)])
            pygame.draw.rect(surface, col, (cx - r + 2, cy, r * 2 - 4, r - 1))


class UIRenderer:
    """Renderer giao diện RPG Siêu Cấp: Glassmorphism, Viền Phát Quang, Nút 3D & Chi Tiết Hoàng Gia"""
    _card_cache = {}

    @staticmethod
    def draw_card(surface, rect, is_hover=False, is_active=False, active_border_color=COLOR_GOLD, radius=14):
        x, y, w, h = int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3])
        if w <= 0 or h <= 0:
            return

        # 1. Soft Outer Drop Shadow + Hover/Active Glow
        sh_surf = pygame.Surface((w + 12, h + 12), pygame.SRCALPHA)
        if is_active:
            glow_c = (active_border_color[0], active_border_color[1], active_border_color[2], 55)
            pygame.draw.rect(sh_surf, glow_c, (2, 2, w + 8, h + 8), border_radius=radius + 3)
        elif is_hover:
            pygame.draw.rect(sh_surf, (90, 165, 255, 45), (2, 2, w + 8, h + 8), border_radius=radius + 3)
        pygame.draw.rect(sh_surf, (0, 0, 0, 115), (6, 7, w, h), border_radius=radius)
        surface.blit(sh_surf, (x - 6, y - 4))

        # 2. Translucent Glass Body with Top-to-Bottom Depth
        card_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        if is_active:
            bg_top = (42, 54, 84, 240)
            bg_bot = (26, 35, 58, 245)
            border_color = active_border_color
            border_w = 2
        elif is_hover:
            bg_top = (36, 48, 76, 238)
            bg_bot = (24, 32, 52, 242)
            border_color = COLOR_BORDER_GLOW
            border_w = 2
        else:
            bg_top = (25, 33, 52, 230)
            bg_bot = (16, 22, 36, 238)
            border_color = COLOR_BORDER
            border_w = 1

        pygame.draw.rect(card_surf, bg_bot, (0, 0, w, h), border_radius=radius)
        pygame.draw.rect(card_surf, bg_top, (0, 0, w, max(4, h // 2)), border_top_left_radius=radius, border_top_right_radius=radius)

        # Subtle inner glass sheen
        pygame.draw.rect(card_surf, (255, 255, 255, 18), (2, 2, w - 4, max(2, h // 3)), border_top_left_radius=max(2, radius - 2), border_top_right_radius=max(2, radius - 2))
        surface.blit(card_surf, (x, y))

        # 3. Crisp Outer Border & Inner Bevel
        pygame.draw.rect(surface, border_color, (x, y, w, h), border_w, border_radius=radius)

        # 4. Ornamental RPG Corner Diamonds for active or large cards
        if is_active and w >= 120 and h >= 44:
            c_col = active_border_color
            for cx_c, cy_c in [(x + 6, y + 6), (x + w - 7, y + 6), (x + 6, y + h - 7), (x + w - 7, y + h - 7)]:
                pygame.draw.circle(surface, c_col, (cx_c, cy_c), 2)

    @staticmethod
    def draw_button(surface, rect, label, font, is_hover=False, bg_color=(40, 125, 75), border_color=COLOR_HP_GREEN, text_color=(255, 255, 255), sub_label=None, sub_font=None, sub_color=None, radius=10, enabled=True, icon_kind=None):
        x, y, w, h = int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3])
        if not enabled:
            bg_color = (42, 48, 62)
            border_color = (75, 84, 105)
            text_color = (135, 145, 165)
            is_hover = False

        # Drop shadow & 3D bottom lip
        pygame.draw.rect(surface, (8, 12, 20), (x, y + 3, w, h), border_radius=radius)

        # Main button body brightened on hover
        r, g, b = bg_color
        if is_hover:
            r, g, b = min(255, r + 28), min(255, g + 28), min(255, b + 28)

        btn_y = y - 1 if is_hover else y
        pygame.draw.rect(surface, (max(0, r - 22), max(0, g - 22), max(0, b - 22)), (x, btn_y, w, h), border_radius=radius)
        pygame.draw.rect(surface, (r, g, b), (x, btn_y, w, max(4, int(h * 0.58))), border_top_left_radius=radius, border_top_right_radius=radius)

        # Top glossy highlight bar
        hi_surf = pygame.Surface((max(4, w - 16), 2), pygame.SRCALPHA)
        hi_surf.fill((255, 255, 255, 70 if enabled else 20))
        surface.blit(hi_surf, (x + 8, btn_y + 3))

        # Outer border
        bw = 2 if (is_hover or enabled) else 1
        b_col = (255, 240, 150) if is_hover else border_color
        pygame.draw.rect(surface, b_col, (x, btn_y, w, h), bw, border_radius=radius)

        # Text & optional vector icon + sub-label
        icon_pad = 18 if icon_kind else 0
        if sub_label and sub_font:
            sh = font.render(label, True, (10, 14, 22))
            tx = font.render(label, True, text_color)
            ty = btn_y + int(h * 0.16)
            tot_w = tx.get_width() + icon_pad
            tx_x = x + (w - tot_w) // 2 + icon_pad
            if icon_kind:
                IconRenderer.draw_badge_icon(surface, icon_kind, tx_x - 11, ty + tx.get_height() // 2, size=14)
            surface.blit(sh, (tx_x + 1, ty + 1))
            surface.blit(tx, (tx_x, ty))

            stx = sub_font.render(sub_label, True, sub_color or COLOR_TEXT_MUTED)
            surface.blit(stx, (x + (w - stx.get_width()) // 2, btn_y + int(h * 0.56)))
        else:
            sh = font.render(label, True, (10, 14, 22))
            tx = font.render(label, True, text_color)
            tot_w = tx.get_width() + icon_pad
            tx_x = x + (w - tot_w) // 2 + icon_pad
            tx_y = btn_y + (h - tx.get_height()) // 2
            if icon_kind:
                IconRenderer.draw_badge_icon(surface, icon_kind, tx_x - 11, tx_y + tx.get_height() // 2, size=13)
            surface.blit(sh, (tx_x + 1, tx_y + 1))
            surface.blit(tx, (tx_x, tx_y))

    _vignette_cache = {}

    @staticmethod
    def draw_vignette(surface, w, h, strength=52, color=(0, 0, 0)):
        """Soft dark edges that focus the eye on the centre of the scene."""
        # Quantize strength so animated pulses do not flood the cache
        strength = int(int(strength) / 16) * 16
        key = (int(w), int(h), strength, tuple(color))
        vig = UIRenderer._vignette_cache.get(key)
        if vig is None:
            if len(UIRenderer._vignette_cache) > 10:
                UIRenderer._vignette_cache.clear()
            vig = pygame.Surface((int(w), int(h)), pygame.SRCALPHA)
            steps = 18
            band = max(24, int(min(w, h) * 0.16))
            for i in range(steps):
                a = int(strength * (1.0 - i / steps) ** 2)
                inset = int(band * i / steps)
                pygame.draw.rect(vig, (color[0], color[1], color[2], a), (0, inset, int(w), 2))
                pygame.draw.rect(vig, (color[0], color[1], color[2], a), (0, int(h) - inset - 2, int(w), 2))
                pygame.draw.rect(vig, (color[0], color[1], color[2], a), (inset, 0, 2, int(h)))
                pygame.draw.rect(vig, (color[0], color[1], color[2], a), (int(w) - inset - 2, 0, 2, int(h)))
            UIRenderer._vignette_cache[key] = vig
        surface.blit(vig, (0, 0))

    @staticmethod
    def draw_gradient_bar(surface, x, y, w, h, pct, color_bright, color_dark, text, font_cache, anim_time=0.0):
        x, y, w, h = int(x), int(y), int(w), int(h)
        pct = max(0.0, min(1.0, pct))
        radius = max(4, h // 2)
        # Deep recessed trough
        pygame.draw.rect(surface, (10, 14, 22), (x, y, w, h), border_radius=radius)

        fill_w = int(w * pct)
        if fill_w > 0:
            fill_w = max(radius * 2, fill_w) if pct > 0.04 else fill_w
            pygame.draw.rect(surface, color_dark, (x, y, fill_w, h), border_radius=radius)
            top_h = max(2, h // 2)
            pygame.draw.rect(surface, color_bright, (x, y, fill_w, top_h), border_top_left_radius=radius, border_top_right_radius=radius)
            # Specular streak
            if fill_w > 16:
                pygame.draw.line(surface, (255, 255, 255), (x + 6, y + 2), (x + fill_w - 6, y + 2), 1)
            # Travelling shine sweep across the filled part
            if fill_w > 30:
                sweep = (anim_time * 55.0) % (fill_w + 70) - 35
                shine = pygame.Surface((18, h), pygame.SRCALPHA)
                pygame.draw.rect(shine, (255, 255, 255, 42), (6, 0, 5, h))
                pygame.draw.rect(shine, (255, 255, 255, 20), (12, 0, 3, h))
                surface.blit(shine, (int(x + sweep), y))
            # Low-HP warning pulse
            if 0.0 < pct <= 0.3:
                pulse = int(46 + 38 * math.sin(anim_time * 7.0))
                low = pygame.Surface((fill_w, h), pygame.SRCALPHA)
                pygame.draw.rect(low, (255, 45, 45, max(0, pulse)), (0, 0, fill_w, h), border_radius=radius)
                surface.blit(low, (x, y))

        # Segment tick marks for RPG polish
        for seg in (0.25, 0.5, 0.75):
            sx = x + int(w * seg)
            pygame.draw.line(surface, (20, 28, 44), (sx, y + 2), (sx, y + h - 3), 1)

        # Crisp metallic border
        pygame.draw.rect(surface, (68, 88, 126), (x, y, w, h), 1, border_radius=radius)

        # Centered shadowed text
        if text:
            f = font_cache.get(max(11, min(13, h - 3)), bold=True)
            sh = f.render(text, True, (5, 8, 14))
            tx = f.render(text, True, (255, 255, 255))
            tx_x = x + (w - tx.get_width()) // 2
            tx_y = y + (h - tx.get_height()) // 2
            surface.blit(sh, (tx_x + 1, tx_y + 1))
            surface.blit(tx, (tx_x, tx_y))

    @staticmethod
    def draw_section_header(surface, x, y, title_text, subtitle_text, font_cache):
        """Vẽ dải tiêu đề trang trí chuẩn RPG hiện đại"""
        f_title = font_cache.get(25, bold=True)
        f_sub = font_cache.get(15)

        # Left vertical golden accent bar
        pygame.draw.rect(surface, COLOR_GOLD, (x, y + 4, 5, 48), border_radius=3)
        pygame.draw.rect(surface, (255, 245, 180), (x + 1, y + 6, 2, 20), border_radius=1)

        # Title with subtle drop shadow
        t_sh = f_title.render(title_text, True, (6, 10, 18))
        t_fg = f_title.render(title_text, True, COLOR_TEXT_WHITE)
        surface.blit(t_sh, (x + 16, y + 2))
        surface.blit(t_fg, (x + 14, y))

        if subtitle_text:
            s_sh = f_sub.render(subtitle_text, True, (6, 10, 18))
            s_fg = f_sub.render(subtitle_text, True, COLOR_GOLD)
            surface.blit(s_sh, (x + 16, y + 33))
            surface.blit(s_fg, (x + 14, y + 32))


class BeastRenderer:
    """
    Cinema-Grade Stylized 3D Anatomical PBR Engine:
    - Continuous Smooth Vertex-Normal Lighting (Parallel-Transport Bishop-framed lofting) with
      half-Lambert diffuse, warm Subsurface Scattering (SSS), sky/ground bounce, & controlled grazing Fresnel.
    - Deep Socketed Seamless Anatomy (limbless cork-caps eliminated via deep hip/shoulder roots,
      sleek forward S-curve necks, sculpted angular dragon/wolf/stag skulls, no intersecting blocks).
    - Expressive Slanted Almond & Predator Slit Eyes clipped to sculpted 3D orbital lids.
    - Delicate organic micro-grain modulated lightly over Smooth-Phong color gradients (zero plastic vinyl, zero grid mud!).
    """
    _avatar_cache = {}
    _eye_pil_cache = {}
    _orb_pil_cache = {}
    _pose_cache = {}
    _tex_cache = {}
    _turntable_cache = {}
    _sprite2d_cache = {}
    _sprite2d_scaled_cache = {}
    # Natural facing of each 2D sprite: +1 faces right, -1 faces left, 0 front.
    # In battle the player must face right and the enemy left, so profile
    # sprites are flipped per side; front-facing sprites are never flipped.
    _SPRITE2D_FACING = {
        ("Thủy", 1): 1, ("Thủy", 2): 1, ("Thủy", 3): -1,
        ("Mộc", 2): 1, ("Mộc", 3): -1,
        ("Lôi", 2): 1,
        ("Quang", 1): 1, ("Quang", 2): 1, ("Quang", 3): -1,
    }
    _turntable_scaled_cache = {}
    _ELEMENT_FILE_KEYS = {
        "Hỏa": "fire",
        "Thủy": "water",
        "Mộc": "wood",
        "Lôi": "thunder",
        "Bóng Tối": "dark",
        "Quang": "light",
    }
    _global_yaw_offset = 0.0
    _auto_rotate = True
    _roar_timer = 0.0

    PALETTES = {
        "Hỏa": {
            "body": (222, 68, 28),
            "body_dark": (82, 14, 14),
            "body_sss": (252, 114, 38),
            "rim_light": (242, 118, 56),
            "spec": (255, 204, 148),
            "belly": (238, 204, 144),
            "belly_dark": (134, 86, 46),
            "armor": (196, 144, 52),
            "armor_dark": (96, 62, 22),
            "horn": (222, 206, 174),
            "horn_dark": (98, 74, 52),
            "wing": (22, 124, 112),
            "wing_dark": (8, 44, 50),
            "glow": (255, 192, 58),
            "rim": (46, 12, 12),
            "eye": (32, 154, 136),
            "tex": "scales",
        },
        "Thủy": {
            "body": (54, 152, 212),
            "body_dark": (18, 56, 114),
            "body_sss": (64, 156, 224),
            "rim_light": (124, 206, 246),
            "spec": (198, 232, 252),
            "belly": (232, 214, 168),
            "belly_dark": (136, 112, 74),
            "armor": (128, 70, 42),
            "armor_dark": (54, 26, 14),
            "horn": (212, 226, 238),
            "horn_dark": (98, 126, 152),
            "wing": (48, 142, 196),
            "wing_dark": (18, 66, 112),
            "glow": (104, 232, 255),
            "rim": (16, 36, 68),
            "eye": (196, 62, 102),
            "tex": "carapace",
        },
        "Mộc": {
            "body": (76, 162, 82),
            "body_dark": (24, 72, 34),
            "body_sss": (128, 194, 68),
            "rim_light": (162, 224, 134),
            "spec": (196, 232, 164),
            "belly": (218, 230, 178),
            "belly_dark": (122, 148, 86),
            "armor": (118, 76, 46),
            "armor_dark": (56, 32, 18),
            "horn": (244, 138, 182),
            "horn_dark": (152, 56, 102),
            "wing": (48, 136, 68),
            "wing_dark": (18, 64, 32),
            "glow": (248, 216, 102),
            "rim": (18, 44, 24),
            "eye": (204, 76, 86),
            "tex": "fur",
        },
        "Lôi": {
            "body": (232, 176, 40),
            "body_dark": (136, 76, 16),
            "body_sss": (250, 142, 28),
            "rim_light": (248, 206, 98),
            "spec": (255, 232, 142),
            "belly": (244, 230, 186),
            "belly_dark": (158, 132, 88),
            "armor": (32, 42, 82),
            "armor_dark": (14, 18, 42),
            "horn": (212, 198, 168),
            "horn_dark": (94, 82, 62),
            "wing": (64, 196, 242),
            "wing_dark": (22, 92, 142),
            "glow": (122, 240, 255),
            "rim": (46, 28, 10),
            "eye": (38, 172, 232),
            "tex": "fur",
        },
        "Bóng Tối": {
            "body": (74, 52, 114),
            "body_dark": (22, 14, 42),
            "body_sss": (138, 52, 168),
            "rim_light": (162, 118, 224),
            "spec": (206, 176, 240),
            "belly": (126, 90, 166),
            "belly_dark": (56, 36, 88),
            "armor": (106, 88, 136),
            "armor_dark": (44, 32, 66),
            "horn": (176, 162, 204),
            "horn_dark": (66, 52, 90),
            "wing": (108, 30, 96),
            "wing_dark": (42, 10, 44),
            "glow": (244, 78, 158),
            "rim": (20, 12, 36),
            "eye": (238, 58, 110),
            "tex": "scales",
        },
        "Quang": {
            "body": (246, 243, 236),
            "body_dark": (178, 164, 128),
            "body_sss": (255, 250, 235),
            "rim_light": (255, 226, 140),
            "spec": (255, 244, 200),
            "belly": (250, 240, 214),
            "belly_dark": (196, 176, 128),
            "armor": (255, 196, 64),
            "armor_dark": (160, 112, 26),
            "horn": (255, 234, 160),
            "horn_dark": (190, 142, 44),
            "wing": (250, 246, 235),
            "wing_dark": (206, 188, 140),
            "glow": (255, 226, 120),
            "rim": (84, 66, 20),
            "eye": (255, 176, 32),
            "tex": "fur",
        },
    }

    @staticmethod
    def get_beast_sprite_key(beast, img_loader=None):
        stage = getattr(beast, "stage", 1)
        elem_key_map = {
            "Hỏa": "beast_fire",
            "Thủy": "beast_water",
            "Mộc": "beast_wood",
            "Lôi": "beast_thunder",
            "Bóng Tối": "beast_dark"
        }
        base_key = elem_key_map.get(beast.element, "beast_fire")
        return f"{base_key}_evo{stage}"

    @classmethod
    def _get_material_tex(cls, mat_name):
        """Pre-cached subtle high-frequency 640x640 organic relief (ZERO coarse grid dots!)."""
        tex = cls._tex_cache.get(mat_name)
        if tex is not None:
            return tex

        T = 192
        im = Image.new("L", (T, T), 128)
        dr = ImageDraw.Draw(im)
        rng = random.Random(319 + sum(ord(c) for c in mat_name))

        if mat_name == "fur":
            for _ in range(1800):
                px, py = rng.randint(0, T - 1), rng.randint(0, T - 1)
                dr.line([(px, py), (px + rng.randint(-1, 1), py + rng.randint(4, 9))], fill=rng.randint(114, 144), width=1)
            im = im.filter(ImageFilter.GaussianBlur(0.55))
        elif mat_name == "scales":
            for _ in range(2400):
                px, py = rng.randint(0, T - 1), rng.randint(0, T - 1)
                rr = rng.choice((1, 2))
                dr.ellipse([px - rr, py - rr, px + rr, py + rr], fill=rng.randint(116, 142))
            im = im.filter(ImageFilter.GaussianBlur(0.55))
        else:
            for _ in range(1600):
                dr.point((rng.randint(0, T - 1), rng.randint(0, T - 1)), fill=rng.randint(114, 142))
            im = im.filter(ImageFilter.GaussianBlur(0.5))

        S = 640
        tiled_l = Image.new("L", (S, S), 128)
        for ty in range(0, S, T):
            for tx in range(0, S, T):
                tiled_l.paste(im, (tx, ty))
        tiled_rgb = Image.merge("RGB", (tiled_l, tiled_l, tiled_l))
        cls._tex_cache[mat_name] = tiled_rgb
        return tiled_rgb

    @staticmethod
    def _catmull_spline(pts, sub=3):
        n = len(pts)
        if n < 2:
            return list(pts)
        out = []
        for i in range(n - 1):
            p0 = pts[max(0, i - 1)]
            p1 = pts[i]
            p2 = pts[i + 1]
            p3 = pts[min(n - 1, i + 2)]
            steps = sub if i < n - 2 else sub + 1
            for s in range(steps):
                t = s / float(sub)
                t2, t3 = t * t, t * t * t
                b0 = -0.5 * t3 + t2 - 0.5 * t
                b1 =  1.5 * t3 - 2.5 * t2 + 1.0
                b2 = -1.5 * t3 + 2.0 * t2 + 0.5 * t
                b3 =  0.5 * t3 - 0.5 * t2
                out.append(tuple(b0 * p0[k] + b1 * p1[k] + b2 * p2[k] + b3 * p3[k] for k in range(len(p1))))
        return out

    @staticmethod
    def _build_loft_tube(rings_spec, radial_n=16, cross_fn=None, mat_tag="skin", ao_ends=(1.0, 1.0), cap_start=True, cap_end=True, rib_freq=0.0):
        """
        High-precision Parallel-Transport-framed 3D mesh lofting returning smooth radial
        vertex normals per face (`(verts, smooth_normal, mat_tag, ao)`).
        """
        n_rings = len(rings_spec)
        if n_rings < 2:
            return []
        rings_3d = []
        rx_v, ry_v, rz_v = 1.0, 0.0, 0.0
        prev_t = None

        for idx, spec in enumerate(rings_spec):
            cx, cy, cz, rx, ry_scale = spec[0], spec[1], spec[2], spec[3], spec[4]
            rz = spec[5] if len(spec) > 5 else rx
            t_along = idx / max(1.0, n_rings - 1)
            rib_ao = (0.94 + 0.06 * math.cos(t_along * rib_freq)) if rib_freq > 0.1 else 1.0
            ao_v = (ao_ends[0] * (1.0 - t_along) + ao_ends[1] * t_along) * rib_ao

            p_prev = rings_spec[max(0, idx - 1)]
            p_next = rings_spec[min(n_rings - 1, idx + 1)]
            tx, ty, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1], p_next[2] - p_prev[2]
            tl = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-6
            tx, ty, tz = tx / tl, ty / tl, tz / tl

            if prev_t is None:
                rx_v, ry_v, rz_v = 1.0 - tx * tx, -ty * tx, -tz * tx
                rl = math.sqrt(rx_v * rx_v + ry_v * ry_v + rz_v * rz_v)
                if rl < 0.25:
                    rx_v, ry_v, rz_v = -tx * tz, -ty * tz, 1.0 - tz * tz
                    rl = math.sqrt(rx_v * rx_v + ry_v * ry_v + rz_v * rz_v) + 1e-6
                rx_v, ry_v, rz_v = rx_v / rl, ry_v / rl, rz_v / rl
            else:
                dot_r = rx_v * tx + ry_v * ty + rz_v * tz
                rx_v -= tx * dot_r
                ry_v -= ty * dot_r
                rz_v -= tz * dot_r
                rl = math.sqrt(rx_v * rx_v + ry_v * ry_v + rz_v * rz_v) + 1e-6
                rx_v, ry_v, rz_v = rx_v / rl, ry_v / rl, rz_v / rl

            fx_v = ry_v * tz - rz_v * ty
            fy_v = rz_v * tx - rx_v * tz
            fz_v = rx_v * ty - ry_v * tx
            fl = math.sqrt(fx_v * fx_v + fy_v * fy_v + fz_v * fz_v) + 1e-6
            fx_v, fy_v, fz_v = fx_v / fl, fy_v / fl, fz_v / fl
            prev_t = (tx, ty, tz)

            ring_pts, ring_nrm = [], []
            for j in range(radial_n):
                ang = j * (2.0 * math.pi / radial_n)
                ca, sa = math.cos(ang), math.sin(ang)
                if cross_fn is not None:
                    ca, sa = cross_fn(ang, ca, sa, t_along)
                ox = rx_v * ca * rx + fx_v * sa * rz
                oy = (ry_v * ca * rx + fy_v * sa * rz) * ry_scale
                oz = rz_v * ca * rx + fz_v * sa * rz
                ring_pts.append((cx + ox, cy + oy, cz + oz))
                nl = math.sqrt(ox * ox + oy * oy + oz * oz) + 1e-6
                ring_nrm.append((ox / nl, oy / nl, oz / nl))
            rings_3d.append((ring_pts, ring_nrm, ao_v, (cx, cy, cz)))

        faces = []
        for i in range(n_rings - 1):
            r0, n0, ao0, _ = rings_3d[i]
            r1, n1, ao1, _ = rings_3d[i + 1]
            ao_f = 0.5 * (ao0 + ao1)
            for j in range(radial_n):
                jn = (j + 1) % radial_n
                avx = n0[j][0] + n0[jn][0] + n1[jn][0] + n1[j][0]
                avy = n0[j][1] + n0[jn][1] + n1[jn][1] + n1[j][1]
                avz = n0[j][2] + n0[jn][2] + n1[jn][2] + n1[j][2]
                al = math.sqrt(avx * avx + avy * avy + avz * avz) + 1e-6
                faces.append(([r0[j], r0[jn], r1[jn], r1[j]], (avx / al, avy / al, avz / al), mat_tag, ao_f))

        if cap_start:
            r0, _, ao0, c0 = rings_3d[0]
            pt = (rings_spec[0][0] - rings_spec[1][0], rings_spec[0][1] - rings_spec[1][1], rings_spec[0][2] - rings_spec[1][2])
            pl = math.sqrt(pt[0]**2 + pt[1]**2 + pt[2]**2) + 1e-6
            cn = (pt[0]/pl, pt[1]/pl, pt[2]/pl)
            for j in range(radial_n):
                jn = (j + 1) % radial_n
                faces.append(([c0, r0[jn], r0[j]], cn, mat_tag, ao0))
        if cap_end:
            rn, _, aon, cnp = rings_3d[-1]
            pt = (rings_spec[-1][0] - rings_spec[-2][0], rings_spec[-1][1] - rings_spec[-2][1], rings_spec[-1][2] - rings_spec[-2][2])
            pl = math.sqrt(pt[0]**2 + pt[1]**2 + pt[2]**2) + 1e-6
            cn = (pt[0]/pl, pt[1]/pl, pt[2]/pl)
            for j in range(radial_n):
                jn = (j + 1) % radial_n
                faces.append(([cnp, rn[j], rn[jn]], cn, mat_tag, aon))
        return faces

    @staticmethod
    def _build_crystal(center, axis_up, rx, rz, mat_tag="wing_2s"):
        cx, cy, cz = center
        ux, uy, uz = axis_up
        top = (cx + ux, cy + uy, cz + uz)
        bot = (cx - ux * 0.45, cy - uy * 0.45, cz - uz * 0.45)
        n_s = 6
        ring = [(cx + math.cos(j * 2.0 * math.pi / n_s) * rx, cy + math.sin(j * 2.0 * math.pi / n_s) * rx * 0.4, cz + math.sin(j * 2.0 * math.pi / n_s) * rz) for j in range(n_s)]
        faces = []
        for j in range(n_s):
            jn = (j + 1) % n_s
            for tri, ao_c in (([top, ring[j], ring[jn]], 1.0), ([bot, ring[jn], ring[j]], 0.86)):
                ax, ay, az = tri[1][0]-tri[0][0], tri[1][1]-tri[0][1], tri[1][2]-tri[0][2]
                bx, by, bz = tri[2][0]-tri[0][0], tri[2][1]-tri[0][1], tri[2][2]-tri[0][2]
                nx, ny, nz = ay*bz - az*by, az*bx - ax*bz, ax*by - ay*bx
                nl = math.sqrt(nx*nx + ny*ny + nz*nz) + 1e-6
                faces.append((tri, (nx/nl, ny/nl, nz/nl), mat_tag, ao_c))
        return faces

    @staticmethod
    def _build_shell_dome(center_y, center_z, rx, ry, depth_z, rows=7, cols=20):
        faces = []
        grid, nrms = [], []
        for i in range(rows + 1):
            phi = (i / float(rows)) * (math.pi * 0.5)
            sp, cp = math.sin(phi), math.cos(phi)
            ring, nr = [], []
            for j in range(cols):
                theta = j * (2.0 * math.pi / cols)
                st, ct = math.sin(theta), math.cos(theta)
                vx = ct * sp * rx
                vy = center_y + st * sp * ry
                vz = center_z + cp * depth_z
                ring.append((vx, vy, vz))
                nx, ny, nz = ct * sp, st * sp, cp
                nl = math.sqrt(nx*nx + ny*ny + nz*nz) + 1e-6
                nr.append((nx/nl, ny/nl, nz/nl))
            grid.append(ring)
            nrms.append(nr)

        for i in range(rows):
            mat_s = "belly" if i >= rows - 1 else "armor"
            ao_s = 0.90 + 0.08 * math.cos(i * 2.4)
            for j in range(cols):
                jn = (j + 1) % cols
                if i == 0:
                    faces.append(([grid[0][0], grid[1][j], grid[1][jn]], nrms[0][0], mat_s, ao_s))
                else:
                    nx = nrms[i][j][0] + nrms[i][jn][0] + nrms[i+1][jn][0] + nrms[i+1][j][0]
                    ny = nrms[i][j][1] + nrms[i][jn][1] + nrms[i+1][jn][1] + nrms[i+1][j][1]
                    nz = nrms[i][j][2] + nrms[i][jn][2] + nrms[i+1][jn][2] + nrms[i+1][j][2]
                    nl = math.sqrt(nx*nx + ny*ny + nz*nz) + 1e-6
                    faces.append(([grid[i][j], grid[i][jn], grid[i + 1][jn], grid[i + 1][j]], (nx/nl, ny/nl, nz/nl), mat_s, ao_s))

        for j in range(cols):
            jn = (j + 1) % cols
            p0, p1 = grid[-1][j], grid[-1][jn]
            p2 = (p1[0] * 0.86, p1[1] * 0.92 + center_y * 0.08, p1[2] - 2.5)
            p3 = (p0[0] * 0.86, p0[1] * 0.92 + center_y * 0.08, p0[2] - 2.5)
            faces.append(([p0, p1, p2, p3], (nrms[-1][j][0], nrms[-1][j][1], -0.4), "belly", 0.90))
        return faces

    @staticmethod
    def _shade_pbr(
        nx, ny, nz, vn_world, mat,
        base_col, dark_col, sss_col, rim_col, spec_col,
        roughness=0.74, metalness=0.0, sss_amt=0.30,
        ao=1.0, light_dir=(-0.48, -0.68, -0.55)
    ):
        """Smooth Vertex-Normal PBR Shading with dorsal pigmentation & controlled grazing Fresnel."""
        lx, ly, lz = light_dir
        dors_tint = 1.0 - max(0.0, vn_world[2] * 0.12 - vn_world[1] * 0.08) if mat == "skin" else 1.0

        ndotl = nx * lx + ny * ly + nz * lz
        diff = max(0.0, min(1.0, (ndotl + 0.36) / 1.36)) ** 1.04
        sss = max(0.0, 1.0 - abs(ndotl + 0.05) * 2.0) * sss_amt
        bounce = max(0.0, ny) * 0.18
        sky_amb = max(0.0, -ny) * 0.10

        ndotv = max(0.0, -nz)
        fresnel = ((1.0 - ndotv) ** 3.2) * (0.20 + 0.28 * max(0.0, -ny + 0.35))

        hx, hy, hz = lx, ly, lz - 1.0
        hl = math.sqrt(hx * hx + hy * hy + hz * hz) + 1e-6
        ndoth = max(0.0, (nx * hx + ny * hy + nz * hz) / hl)
        spec_power = (1.0 - roughness) * (0.08 if metalness < 0.2 else 0.72)
        spec = (ndoth ** (6.0 + (1.0 - roughness) * 48.0)) * spec_power

        r = (dark_col[0] * (1.0 - diff) + base_col[0] * diff) * dors_tint
        g = (dark_col[1] * (1.0 - diff) + base_col[1] * diff) * dors_tint
        b = (dark_col[2] * (1.0 - diff) + base_col[2] * diff) * dors_tint
        if sss > 0.01:
            r += (sss_col[0] - r) * sss
            g += (sss_col[1] - g) * sss
            b += (sss_col[2] - b) * sss

        r = r * (0.88 + 0.12 * ao) + bounce * 32 + sky_amb * 12 + rim_col[0] * fresnel + spec_col[0] * spec
        g = g * (0.88 + 0.12 * ao) + bounce * 20 + sky_amb * 16 + rim_col[1] * fresnel + spec_col[1] * spec
        b = b * (0.88 + 0.12 * ao) + bounce * 14 + sky_amb * 22 + rim_col[2] * fresnel + spec_col[2] * spec

        ao_f = 0.50 + 0.50 * ao
        return (
            max(0, min(255, int(r * ao_f))),
            max(0, min(255, int(g * ao_f))),
            max(0, min(255, int(b * ao_f))),
            255,
        )

    @classmethod
    def _get_pil_eye(cls, rx_px, ry_px, col_iris, is_fierce=True, is_slit=False, side_sign=1, gaze_dir=0):
        """Sleek Slanted Almond & Predator Slit Eyes — eliminates round googly toy eyes!"""
        rw = max(4, min(48, int(round(rx_px))))
        rh = max(4, min(52, int(round(ry_px))))
        key = (rw, rh, col_iris, bool(is_fierce), bool(is_slit), int(side_sign), int(gaze_dir))
        cached = cls._eye_pil_cache.get(key)
        if cached is not None:
            return cached

        w = rw * 2 + 8
        h = rh * 2 + 8
        im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
        W, H = im.size
        cx, cy = W // 2, H // 2
        look_x = int(gaze_dir * max(1, rw * 0.16))

        if is_fierce:
            if side_sign < 0:
                poly = [
                    (4, int(H * 0.24)),
                    (int(W * 0.48), int(H * 0.22)),
                    (W - 4, int(H * 0.56)),
                    (int(W * 0.62), H - 5),
                    (int(W * 0.14), int(H * 0.72)),
                ]
            else:
                poly = [
                    (4, int(H * 0.56)),
                    (int(W * 0.52), int(H * 0.22)),
                    (W - 4, int(H * 0.24)),
                    (int(W * 0.86), int(H * 0.72)),
                    (int(W * 0.38), H - 5),
                ]
        else:
            poly = [
                (4, int(H * 0.46)),
                (int(W * 0.28), 6),
                (int(W * 0.72), 6),
                (W - 4, int(H * 0.46)),
                (int(W * 0.72), H - 6),
                (int(W * 0.28), H - 6),
            ]

        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).polygon(poly, fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(0.8))

        fill_im = Image.new("RGBA", (W, H), (234, 238, 244, 255))
        df = ImageDraw.Draw(fill_im)
        df.rectangle([0, 0, W, int(H * 0.45)], fill=(192, 204, 222, 255))
        df.ellipse([4, int(H * 0.28), W - 4, H - 2], fill=(238, 242, 248, 255))

        ir_w = max(8, int(W * (0.64 if is_fierce else 0.74)))
        ir_h = max(8, int(H * 0.92))
        ix0, iy0 = cx - ir_w // 2 + look_x, cy - ir_h // 2 + 2
        dark_ir = (max(0, int(col_iris[0] * 0.32)), max(0, int(col_iris[1] * 0.32)), max(0, int(col_iris[2] * 0.32)), 255)
        lit_ir = (min(255, col_iris[0] + 68), min(255, col_iris[1] + 68), min(255, col_iris[2] + 68), 255)
        df.ellipse([ix0, iy0, ix0 + ir_w, iy0 + ir_h], fill=dark_ir)
        df.ellipse([ix0 + 2, iy0 + 3, ix0 + ir_w - 2, iy0 + ir_h - 1], fill=(*col_iris, 255))
        df.ellipse([ix0 + 4, iy0 + int(ir_h * 0.56), ix0 + ir_w - 4, iy0 + ir_h - 2], fill=lit_ir)

        icx, icy = ix0 + ir_w // 2, iy0 + ir_h // 2
        pw = max(3, int(ir_w * (0.24 if is_slit else 0.44)))
        ph = max(5, int(ir_h * (0.68 if is_slit else 0.50)))
        df.ellipse([icx - pw // 2, icy - ph // 2, icx + pw // 2, icy + ph // 2], fill=(12, 10, 18, 255))

        c1 = max(2, int(rw * 0.36))
        df.ellipse([icx - int(ir_w * 0.22) - c1, icy - int(ir_h * 0.24) - c1, icx - int(ir_w * 0.22) + c1, icy - int(ir_h * 0.24) + c1], fill=(255, 255, 255, 245))

        fill_im.putalpha(mask)
        rim_m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(rim_m).polygon(poly, fill=255)
        rim_m = rim_m.filter(ImageFilter.GaussianBlur(1.4)).point(lambda a: min(255, int(a * 1.9)) if a > 25 else 0)
        rim_l = Image.new("RGBA", (W, H), (22, 14, 24, 255))
        rim_l.putalpha(rim_m)
        im.alpha_composite(rim_l)
        im.alpha_composite(fill_im)
        if is_fierce:
            ImageDraw.Draw(im).line(poly[:3], fill=(22, 14, 24, 255), width=max(3, int(rw * 0.24)), joint="curve")

        out = im.resize((w, h), Image.Resampling.LANCZOS)
        cls._eye_pil_cache[key] = out
        return out

    @classmethod
    def draw_avatar(cls, surface, beast, cx, cy, size=56, img_loader=None, anim_time=0.0):
        cx, cy, r = int(cx), int(cy), int(size // 2)
        elem_col = ELEMENT_COLORS.get(beast.element, COLOR_GOLD)

        pygame.draw.circle(surface, (14, 20, 34), (cx, cy), r)
        pygame.draw.circle(surface, (28, 40, 66), (cx, cy), r - 3)

        glow_s = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(glow_s, (elem_col[0], elem_col[1], elem_col[2], 70), (r, r), r - 3)
        surface.blit(glow_s, (cx - r, cy - r))

        stage = getattr(beast, "stage", 1)
        av_key = (beast.element, stage, size)
        cached_av = cls._avatar_cache.get(av_key)
        if cached_av is None:
            cached_av = pygame.Surface((size, size), pygame.SRCALPHA)
            cls.draw_beast(
                cached_av, beast, r, r + int(size * 0.08),
                scale=(size / 152.0), anim_time=0.45,
                is_hit=False, img_loader=None, hop_offset=0.0, is_player=True,
                yaw_override=0.44, draw_shadow=False
            )
            cls._avatar_cache[av_key] = cached_av
        surface.blit(cached_av, (cx - r, cy - r))

        pygame.draw.circle(surface, elem_col, (cx, cy), r, 2)
        pygame.draw.circle(surface, (255, 255, 255), (cx - r // 3, cy - r // 3), 2)

    @classmethod
    def _load_turntable_frames(cls, element, stage):
        """Load 8 studio CGI turntable RGBA frames for (element, stage) if available."""
        key = (element, int(stage))
        if key in cls._turntable_cache:
            return cls._turntable_cache[key]

        elem_slug = cls._ELEMENT_FILE_KEYS.get(element)
        if not elem_slug or not os.path.isdir(TURNTABLES_DIR):
            cls._turntable_cache[key] = None
            return None

        frames = []
        has_display = pygame.display.get_surface() is not None
        for idx in range(8):
            fpath = os.path.join(TURNTABLES_DIR, f"beast_{elem_slug}_evo{int(stage)}_{idx}.png")
            if not os.path.isfile(fpath):
                cls._turntable_cache[key] = None
                return None
            surf = pygame.image.load(fpath)
            if has_display:
                surf = surf.convert_alpha()
            frames.append(surf)

        cls._turntable_cache[key] = tuple(frames)
        return cls._turntable_cache[key]

    @classmethod
    def _get_scaled_turntable_sprite(cls, frames, element, stage, angle_idx, target_w, target_h, is_hit=False):
        """Return smoothly scaled (and optionally hit-flashed) turntable sprite from bounded cache."""
        cache_key = (element, int(stage), angle_idx, target_w, target_h, bool(is_hit))
        cached = cls._turntable_scaled_cache.get(cache_key)
        if cached is not None:
            return cached

        if len(cls._turntable_scaled_cache) >= 720:
            for k in list(cls._turntable_scaled_cache.keys())[:360]:
                del cls._turntable_scaled_cache[k]

        src = frames[angle_idx]
        scaled = pygame.transform.smoothscale(src, (max(4, target_w), max(4, target_h)))
        if pygame.display.get_surface() is not None:
            scaled = scaled.convert_alpha()

        if is_hit:
            flashed = scaled.copy()
            flashed.fill((255, 168, 168, 255), special_flags=pygame.BLEND_RGBA_MULT)
            mask = pygame.mask.from_surface(scaled)
            overlay = mask.to_surface(setcolor=(255, 100, 100, 75), unsetcolor=(0, 0, 0, 0))
            flashed.blit(overlay, (0, 0))
            scaled = flashed

        cls._turntable_scaled_cache[cache_key] = scaled
        return scaled

    _MESH_BUILDERS = {
        "Hỏa": Beast3DBuilder.build_fire_dragon,
        "Thủy": Beast3DBuilder.build_water_serpent,
        "Mộc": Beast3DBuilder.build_wood_golem,
        "Lôi": Beast3DBuilder.build_thunder_drake,
        "Bóng Tối": Beast3DBuilder.build_dark_fiend,
        "Quang": Beast3DBuilder.build_light_griffin,
    }
    _mesh_cache = {}
    _mesh_extent_cache = {}

    @classmethod
    def _draw_mesh_beast(
        cls, surface, beast, element, stage, pal, cx, cy, scale, stage_scale,
        anim_time, yaw, is_hit, hop_offset, is_player, draw_shadow
    ):
        """Render TRUE 3D low-poly mesh (model_3d engine) — renderer chính của game."""
        builder = cls._MESH_BUILDERS.get(element)
        if builder is None:
            return False

        breath = math.sin(anim_time * 3.0)
        hop = max(0.0, float(hop_offset))
        shake_x = random.randint(-6, 6) if is_hit else 0
        shake_y = random.randint(-4, 4) if is_hit else 0
        center_x = cx + shake_x
        center_y = cy + breath * 3.0 * scale - hop + shake_y
        pitch = 0.14 + math.sin(anim_time * 1.5) * 0.03 + (0.14 if is_hit else 0.0)

        if draw_shadow:
            shadow_w = int(134 * stage_scale)
            shadow_h = int(38 * stage_scale)
            shadow_y = int(cy + 60 * stage_scale)
            sh_surf = pygame.Surface((max(4, shadow_w), max(4, shadow_h)), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, 56), (0, 0, shadow_w, shadow_h))
            cw, ch = int(shadow_w * 0.68), int(shadow_h * 0.62)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, 110), ((shadow_w - cw) // 2, (shadow_h - ch) // 2, cw, ch))
            if stage >= 2:
                glow_c = pal["glow"]
                pygame.draw.ellipse(sh_surf, (glow_c[0], glow_c[1], glow_c[2], 125), (2, 2, shadow_w - 4, shadow_h - 4), 2)
            surface.blit(sh_surf, (int(center_x - shadow_w // 2), int(shadow_y - shadow_h // 2)))

        box_half = int(max(72, 150 * stage_scale))
        bw = bh = box_half * 2
        ss = 1.75 if scale >= 0.55 else 1.30
        ss_w, ss_h = int(bw * ss), int(bh * ss)
        phase_q = int(anim_time * 10) % 100
        pose_key = ("M3D", element, stage, round(stage_scale, 2), round(yaw, 2), round(pitch, 2), phase_q, bool(is_hit))
        cached = None if is_hit else cls._pose_cache.get(pose_key)
        if cached is not None:
            surface.blit(cached, (int(round(center_x - box_half)), int(round(center_y - box_half))))
            return True

        mesh_key = (element, stage, phase_q)
        mesh = cls._mesh_cache.get(mesh_key)
        if mesh is None:
            if len(cls._mesh_cache) > 900:
                cls._mesh_cache.clear()
            mesh = builder(stage, phase_q / 10.0)
            cls._mesh_cache[mesh_key] = mesh

        # Chuẩn hoá kích thước theo bounding box của mesh (mỗi builder dùng
        # đơn vị khác nhau) để mọi thú đều vừa khung hiển thị như nhau.
        ext_key = (element, stage)
        max_ext = cls._mesh_extent_cache.get(ext_key)
        if max_ext is None:
            xs = [v[0] for v in mesh.vertices]
            ys = [v[1] for v in mesh.vertices]
            zs = [v[2] for v in mesh.vertices]
            max_ext = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2.0
            max_ext = max(20.0, max_ext)
            cls._mesh_extent_cache[ext_key] = max_ext
        render_scale = ss * (box_half * 0.94) / (max_ext * 0.9)

        surf = pygame.Surface((ss_w, ss_h), pygame.SRCALPHA)
        Renderer3D.render_mesh(
            surf, mesh, ss_w // 2, ss_h // 2,
            rot_x=pitch, rot_y=yaw,
            scale=render_scale, fov=430 * ss, cam_dist=480,
        )
        if is_hit:
            tint = pygame.Surface((ss_w, ss_h), pygame.SRCALPHA)
            tint.fill((255, 70, 50, 85))
            surf.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        final = pygame.transform.smoothscale(surf, (bw, bh)) if ss != 1.0 else surf
        if not is_hit:
            if len(cls._pose_cache) > 700:
                cls._pose_cache.clear()
            cls._pose_cache[pose_key] = final
        surface.blit(final, (int(round(center_x - box_half)), int(round(center_y - box_half))))
        return True

    @classmethod
    def _load_sprite2d(cls, element, stage):
        """Load the flat 2D illustrated sprite for (element, stage) if available."""
        key = (element, int(stage))
        if key in cls._sprite2d_cache:
            return cls._sprite2d_cache[key]
        elem_slug = cls._ELEMENT_FILE_KEYS.get(element)
        surf = None
        if elem_slug:
            fpath = os.path.join(SPRITES2D_DIR, f"{elem_slug}_{int(stage)}.png")
            if os.path.isfile(fpath):
                try:
                    surf = pygame.image.load(fpath)
                    if pygame.display.get_surface() is not None:
                        surf = surf.convert_alpha()
                except Exception:
                    surf = None
        cls._sprite2d_cache[key] = surf
        return surf

    @classmethod
    def _get_scaled_sprite2d(cls, element, stage, target_w, target_h, is_hit=False, flip=False):
        cache_key = (element, int(stage), target_w, target_h, bool(is_hit), bool(flip))
        cached = cls._sprite2d_scaled_cache.get(cache_key)
        if cached is not None:
            return cached
        src = cls._load_sprite2d(element, stage)
        if src is None:
            return None
        sprite = pygame.transform.smoothscale(src, (target_w, target_h))
        if flip:
            sprite = pygame.transform.flip(sprite, True, False)
        if is_hit:
            sprite = sprite.copy()
            sprite.fill((255, 255, 255, 255), special_flags=pygame.BLEND_RGB_ADD)
        if len(cls._sprite2d_scaled_cache) > 400:
            cls._sprite2d_scaled_cache.clear()
        cls._sprite2d_scaled_cache[cache_key] = sprite
        return sprite

    @classmethod
    def _draw_sprite2d_beast(
        cls, surface, beast, element, stage, pal, cx, cy, scale, stage_scale,
        anim_time, yaw, is_hit, hop_offset, is_player, draw_shadow
    ):
        """Render the flat 2D illustrated sprite with breathing, shadow & aura.

        Same geometry contract as the turntable renderer: feet anchored at
        cy + 63*stage_scale, sprite height ~154*stage_scale, enemy flipped.
        """
        src = cls._load_sprite2d(element, stage)
        if src is None:
            return False

        breath_raw = math.sin(anim_time * 3.0 + (0.0 if is_player else 1.4))
        hop = max(0.0, float(hop_offset))
        shake_x = random.randint(-6, 6) if is_hit else 0
        shake_y = random.randint(-4, 4) if is_hit else 0

        foot_anchor = 63 if draw_shadow else 80
        foot_x = int(round(cx + shake_x))
        foot_y = int(round(cy + foot_anchor * stage_scale - hop + shake_y))

        if draw_shadow:
            shadow_scale_h = max(0.70, 1.0 - hop * 0.004)
            shadow_w = int(134 * stage_scale * shadow_scale_h)
            shadow_h = int(38 * stage_scale * shadow_scale_h)
            shadow_y = int(cy + 60 * stage_scale)
            shadow_alpha = max(35, min(145, int(125 - hop * 1.6)))
            sh_surf = pygame.Surface((max(4, shadow_w), max(4, shadow_h)), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, int(shadow_alpha * 0.45)), (0, 0, shadow_w, shadow_h))
            cw, ch = int(shadow_w * 0.68), int(shadow_h * 0.62)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, shadow_alpha), ((shadow_w - cw) // 2, (shadow_h - ch) // 2, cw, ch))
            if stage >= 2:
                glow_c = pal["glow"]
                pygame.draw.ellipse(sh_surf, (glow_c[0], glow_c[1], glow_c[2], 125), (2, 2, shadow_w - 4, shadow_h - 4), 2)
                if stage == 3:
                    pygame.draw.ellipse(sh_surf, (255, 255, 255, 110), (10, 5, max(2, shadow_w - 20), max(2, shadow_h - 10)), 1)
            surface.blit(sh_surf, (foot_x - shadow_w // 2, shadow_y - shadow_h // 2))

        roar_active = (hop > 3.0) or (getattr(cls, "_roar_timer", 0.0) > 0.0 and is_player)
        base_h = 154.0 * stage_scale
        src_w, src_h = src.get_size()
        aspect = (src_w / src_h) if src_h else 1.0

        phase_q = int(round((breath_raw + 1.0) * 6.0))
        q_breath = (phase_q / 6.0) - 1.0
        if hop > 2.0:
            squash_y = 1.0 + min(0.08, hop * 0.0022)
            squash_x = 1.0 - min(0.05, hop * 0.0014)
        elif is_hit:
            squash_y = 0.94
            squash_x = 1.06
        else:
            squash_y = 1.0 + 0.024 * q_breath
            squash_x = 1.0 - 0.014 * q_breath

        target_h = max(8, int(round(base_h * squash_y)))
        target_w = max(8, int(round(base_h * aspect * squash_x)))

        sprite_mid_y = int(round(foot_y - target_h * 0.48))
        if stage_scale >= 0.65:
            aura_r = max(12, int(base_h * (0.48 + (0.06 if roar_active else 0.0))))
            aura_surf = pygame.Surface((aura_r * 2, aura_r * 2), pygame.SRCALPHA)
            gc = pal["glow"]
            peak_alpha = (36 if roar_active else 14 + stage * 4) + int(3 * breath_raw)
            for ring_i in range(6, 0, -1):
                frac = ring_i / 6.0
                ring_r = max(2, int(aura_r * frac))
                ring_a = max(2, int(peak_alpha * ((1.0 - frac + 0.16) ** 1.8) * 0.45))
                pygame.draw.circle(aura_surf, (gc[0], gc[1], gc[2], ring_a), (aura_r, aura_r), ring_r)
            surface.blit(aura_surf, (foot_x - aura_r, sprite_mid_y - aura_r))

        facing = cls._SPRITE2D_FACING.get((element, int(stage)), 0)
        flip = (facing < 0) if is_player else (facing > 0)
        sprite = cls._get_scaled_sprite2d(
            element, stage, target_w, target_h, is_hit=is_hit, flip=flip
        )
        if sprite is None:
            return False
        surface.blit(sprite, (foot_x - target_w // 2, int(round(foot_y - target_h * 0.95))))
        return True

    @classmethod
    def _draw_turntable_beast(
        cls, surface, beast, element, stage, pal, cx, cy, scale, stage_scale,
        anim_time, yaw, is_hit, hop_offset, is_player, draw_shadow
    ):
        """Render studio 3D CGI 8-angle turntable sprite with alive breathing, shadow & aura."""
        frames = cls._load_turntable_frames(element, stage)
        if frames is None:
            return False

        breath_raw = math.sin(anim_time * 3.0 + (0.0 if is_player else 1.4))
        hop = max(0.0, float(hop_offset))
        shake_x = random.randint(-6, 6) if is_hit else 0
        shake_y = random.randint(-4, 4) if is_hit else 0

        float_offset = breath_raw * 1.4 * scale if (stage >= 2 and element == "Hỏa") else 0.0
        foot_anchor = 63 if draw_shadow else 80
        foot_x = int(round(cx + shake_x))
        foot_y = int(round(cy + foot_anchor * stage_scale - hop - float_offset + shake_y))

        if draw_shadow:
            shadow_scale_h = max(0.70, 1.0 - hop * 0.004)
            shadow_w = int(134 * stage_scale * shadow_scale_h)
            shadow_h = int(38 * stage_scale * shadow_scale_h)
            shadow_y = int(cy + 60 * stage_scale)
            shadow_alpha = max(35, min(145, int(125 - hop * 1.6)))
            sh_surf = pygame.Surface((max(4, shadow_w), max(4, shadow_h)), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, int(shadow_alpha * 0.45)), (0, 0, shadow_w, shadow_h))
            cw, ch = int(shadow_w * 0.68), int(shadow_h * 0.62)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, shadow_alpha), ((shadow_w - cw) // 2, (shadow_h - ch) // 2, cw, ch))
            if stage >= 2:
                glow_c = pal["glow"]
                pygame.draw.ellipse(sh_surf, (glow_c[0], glow_c[1], glow_c[2], 125), (2, 2, shadow_w - 4, shadow_h - 4), 2)
                if stage == 3:
                    pygame.draw.ellipse(sh_surf, (255, 255, 255, 110), (10, 5, max(2, shadow_w - 20), max(2, shadow_h - 10)), 1)
            surface.blit(sh_surf, (foot_x - shadow_w // 2, shadow_y - shadow_h // 2))

        roar_active = (hop > 3.0) or (getattr(cls, "_roar_timer", 0.0) > 0.0 and is_player)
        base_dim = 154.0 * stage_scale

        phase_q = int(round((breath_raw + 1.0) * 6.0))
        q_breath = (phase_q / 6.0) - 1.0
        if hop > 2.0:
            squash_y = 1.0 + min(0.08, hop * 0.0022)
            squash_x = 1.0 - min(0.05, hop * 0.0014)
        elif is_hit:
            squash_y = 0.94
            squash_x = 1.06
        else:
            squash_y = 1.0 + 0.024 * q_breath
            squash_x = 1.0 - 0.014 * q_breath

        target_w = max(8, int(round(base_dim * squash_x)))
        target_h = max(8, int(round(base_dim * squash_y)))

        step_rad = math.pi / 4.0
        angle_idx = int(round((yaw % (2.0 * math.pi)) / step_rad)) % 8

        sprite_mid_y = int(round(foot_y - target_h * 0.48))
        if stage_scale >= 0.65:
            aura_r = max(12, int(base_dim * (0.48 + (0.06 if roar_active else 0.0))))
            aura_surf = pygame.Surface((aura_r * 2, aura_r * 2), pygame.SRCALPHA)
            gc = pal["glow"]
            peak_alpha = (36 if roar_active else 14 + stage * 4) + int(3 * breath_raw)
            for ring_i in range(6, 0, -1):
                frac = ring_i / 6.0
                ring_r = max(2, int(aura_r * frac))
                ring_a = max(2, int(peak_alpha * ((1.0 - frac + 0.16) ** 1.8) * 0.45))
                pygame.draw.circle(aura_surf, (gc[0], gc[1], gc[2], ring_a), (aura_r, aura_r), ring_r)
            surface.blit(aura_surf, (foot_x - aura_r, sprite_mid_y - aura_r))

        sprite = cls._get_scaled_turntable_sprite(
            frames, element, stage, angle_idx, target_w, target_h, is_hit=is_hit
        )

        blit_x = foot_x - target_w // 2
        blit_y = int(round(foot_y - target_h * 0.95))
        surface.blit(sprite, (blit_x, blit_y))

        if stage >= 2 and stage_scale >= 0.65:
            gc = pal["glow"]
            hi = pal.get("spec", (255, 255, 255))
            n_motes = 3 if stage == 2 else 5
            for i in range(n_motes):
                ang = anim_time * (1.35 + i * 0.18) + i * (2.0 * math.pi / n_motes)
                rx = math.cos(ang) * base_dim * 0.44
                ry = -target_h * (0.28 + 0.14 * i) + math.sin(ang * 1.7 + i) * 14.0 * stage_scale
                px = int(round(foot_x + rx))
                py = int(round(foot_y + ry))
                r_dot = max(2, int(round((2.6 if i % 2 == 0 else 1.8) * stage_scale)))
                mote = pygame.Surface((r_dot * 6, r_dot * 6), pygame.SRCALPHA)
                mc = r_dot * 3
                if element == "Lôi":
                    pts = [(mc - r_dot, mc - r_dot), (mc + 1, mc - 1), (mc - 1, mc + 1), (mc + r_dot, mc + r_dot)]
                    pygame.draw.lines(mote, (hi[0], hi[1], hi[2], 220), False, pts, 2)
                elif element == "Mộc":
                    pygame.draw.ellipse(mote, (gc[0], gc[1], gc[2], 185), (mc - r_dot, mc - r_dot // 2, r_dot * 2, r_dot + 1))
                    pygame.draw.circle(mote, (255, 195, 220, 210), (mc, mc), max(1, r_dot // 2))
                elif element == "Thủy":
                    pts = [(mc, mc - r_dot * 2), (mc + r_dot, mc), (mc, mc + r_dot * 2), (mc - r_dot, mc)]
                    pygame.draw.polygon(mote, (gc[0], gc[1], gc[2], 130), pts)
                    pygame.draw.circle(mote, (240, 252, 255, 215), (mc, mc), max(1, r_dot // 2))
                elif element == "Bóng Tối":
                    pygame.draw.circle(mote, (gc[0], gc[1], gc[2], 115), (mc, mc), r_dot * 2)
                    pygame.draw.circle(mote, (45, 16, 75, 210), (mc, mc), max(1, r_dot))
                else:
                    pygame.draw.circle(mote, (gc[0], gc[1], gc[2], 95), (mc, mc), r_dot * 2)
                    pygame.draw.circle(mote, (hi[0], hi[1], hi[2], 215), (mc, mc), max(1, r_dot - 1))
                surface.blit(mote, (px - mc, py - mc))

        return True

    @classmethod
    def draw_beast(
        cls, surface, beast, cx, cy, scale=1.0, anim_time=0.0,
        is_hit=False, img_loader=None, hop_offset=0.0, is_player=True,
        yaw_override=None, draw_shadow=True, stage_override=None
    ):
        stage = stage_override if stage_override is not None else getattr(beast, "stage", 1)
        element = getattr(beast, "element", "Hỏa")
        if element not in cls.PALETTES:
            element = "Hỏa"
        pal = cls.PALETTES[element]

        stage_scale = scale * (0.86 if stage == 1 else (0.98 if stage == 2 else 1.12))

        breath = math.sin(anim_time * 3.0)
        float_y = breath * 3.0 * scale - hop_offset
        shake_x = random.randint(-6, 6) if is_hit else 0
        shake_y = random.randint(-4, 4) if is_hit else 0

        center_x = cx + shake_x
        center_y = cy + float_y + shake_y

        if yaw_override is not None:
            yaw = yaw_override
        else:
            base_yaw = 0.46 if is_player else -0.46
            turntable = cls._global_yaw_offset if is_player else 0.0
            auto_spin = math.sin(anim_time * 0.85) * 0.30 if (cls._auto_rotate and is_player) else math.sin(anim_time * 1.1) * 0.14
            yaw = base_yaw + turntable + auto_spin

        if cls._draw_sprite2d_beast(
            surface, beast, element, stage, pal, cx, cy, scale, stage_scale,
            anim_time, yaw, is_hit, hop_offset, is_player, draw_shadow
        ):
            return

        if cls._draw_turntable_beast(
            surface, beast, element, stage, pal, cx, cy, scale, stage_scale,
            anim_time, yaw, is_hit, hop_offset, is_player, draw_shadow
        ):
            return

        pitch = 0.14 + math.sin(anim_time * 1.5) * 0.03 + (0.14 if is_hit else 0.0)
        cos_y, sin_y = math.cos(yaw), math.sin(yaw)
        cos_p, sin_p = math.cos(pitch), math.sin(pitch)
        cam_dist = 490.0

        ss = 1.75 if scale >= 0.55 else 1.30
        box_half = int(max(72, 150 * stage_scale))
        bw = box_half * 2
        bh = box_half * 2
        ss_w = int(bw * ss)
        ss_h = int(bh * ss)
        off_x = center_x - box_half
        off_y = center_y - box_half

        if draw_shadow:
            shadow_w = int(134 * stage_scale)
            shadow_h = int(38 * stage_scale)
            shadow_y = int(cy + 60 * stage_scale)
            shadow_alpha = max(40, min(145, int(125 - float_y * 3)))
            sh_surf = pygame.Surface((max(4, shadow_w), max(4, shadow_h)), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, int(shadow_alpha * 0.45)), (0, 0, shadow_w, shadow_h))
            cw, ch = int(shadow_w * 0.68), int(shadow_h * 0.62)
            pygame.draw.ellipse(sh_surf, (0, 0, 0, shadow_alpha), ((shadow_w - cw) // 2, (shadow_h - ch) // 2, cw, ch))
            if stage >= 2:
                glow_c = pal["glow"]
                pygame.draw.ellipse(sh_surf, (glow_c[0], glow_c[1], glow_c[2], 125), (2, 2, shadow_w - 4, shadow_h - 4), 2)
                if stage == 3:
                    pygame.draw.ellipse(sh_surf, (255, 255, 255, 110), (10, 5, max(2, shadow_w - 20), max(2, shadow_h - 10)), 1)
            surface.blit(sh_surf, (int(center_x - shadow_w // 2), int(shadow_y - shadow_h // 2)))

        phase_q = int(anim_time * 16) % 32
        roar_flag = 1 if ((hop_offset > 3.0) or (getattr(cls, "_roar_timer", 0.0) > 0.0 and is_player)) else 0
        pose_key = (element, stage, round(stage_scale, 2), round(yaw, 2), round(pitch, 2), bool(is_hit), phase_q, roar_flag)
        cached_surf = None if is_hit else cls._pose_cache.get(pose_key)
        if cached_surf is not None:
            surface.blit(cached_surf, (int(round(off_x)), int(round(off_y))))
            return

        def rot_pt(x, y, z):
            x1 = x * cos_y - z * sin_y
            z1 = x * sin_y + z * cos_y
            y2 = y * cos_p - z1 * sin_p
            z2 = y * sin_p + z1 * cos_p
            return x1, y2, z2

        def project_pt(x, y, z):
            x1, y2, z2 = rot_pt(x, y, z)
            persp = cam_dist / max(120.0, cam_dist + z2)
            sx = (box_half + x1 * stage_scale * persp) * ss
            sy = (box_half + y2 * stage_scale * persp) * ss
            return sx, sy, z2, persp

        c_body = pal["body"]
        c_dark = pal["body_dark"]
        c_sss = pal["body_sss"]
        c_rim_l = pal["rim_light"]
        c_spec = pal["spec"]
        c_belly = pal["belly"]
        c_belly_d = pal["belly_dark"]
        c_armor = pal["armor"]
        c_armor_d = pal["armor_dark"]
        c_horn = pal["horn"]
        c_horn_d = pal["horn_dark"]
        c_wing = pal["wing"]
        c_wing_d = pal["wing_dark"]
        c_glow = pal["glow"]
        c_rim = pal["rim"]
        c_eye = pal["eye"]
        skin_tex = pal["tex"]

        MAT_BRDF = {
            "skin":    (c_body,  c_dark,    c_sss, c_rim_l, c_spec,             0.78, 0.0, 0.34),
            "belly":   (c_belly, c_belly_d, c_sss, c_rim_l, (252, 238, 200),    0.82, 0.0, 0.24),
            "armor":   (c_armor, c_armor_d, c_sss, c_rim_l, (238, 224, 194),    0.58, 0.2, 0.08),
            "horn":    (c_horn,  c_horn_d,  c_sss, c_rim_l, (255, 248, 228),    0.28, 0.1, 0.04),
            "wing":    (c_wing,  c_wing_d,  c_sss, c_rim_l, (190, 232, 228),    0.70, 0.0, 0.44),
            "wing_2s": (c_wing,  c_wing_d,  c_sss, c_rim_l, (190, 232, 228),    0.70, 0.0, 0.44),
            "steel":   ((112, 134, 166), (34, 46, 68), (82, 118, 168), (190, 224, 255), (240, 248, 255), 0.22, 0.85, 0.0),
            "dark_tip":((42, 30, 38), (16, 10, 18), (90, 42, 48), c_rim_l, c_spec, 0.65, 0.0, 0.10),
        }
        if is_hit:
            MAT_BRDF = {k: ((255, 85, 85), (175, 28, 28), (255, 135, 135), (255, 210, 210), (255, 230, 230), 0.65, 0.0, 0.35) for k in MAT_BRDF}

        all_faces = []
        vfx_queue = []

        def add_loft(ctrl_pts, sub=2, radial_n=16, cross_fn=None, mat="skin", ao_ends=(0.88, 0.98), cap_start=True, cap_end=True, rib_freq=0.0):
            dense = cls._catmull_spline(ctrl_pts, sub=sub) if len(ctrl_pts) >= 3 and sub > 1 else ctrl_pts
            all_faces.extend(cls._build_loft_tube(dense, radial_n=radial_n, cross_fn=cross_fn, mat_tag=mat, ao_ends=ao_ends, cap_start=cap_start, cap_end=cap_end, rib_freq=rib_freq))

        def add_claws(base_pts, spread_dir, tip_off, r_base=1.4, mat="horn", ci_range=(-1, 0, 1)):
            for ci in ci_range:
                p0 = (base_pts[0] + spread_dir[0] * ci, base_pts[1] + spread_dir[1] * abs(ci), base_pts[2] + spread_dir[2] * ci, r_base, 1.0, r_base)
                p1 = (p0[0] + tip_off[0] + spread_dir[0] * ci * 0.2, p0[1] + tip_off[1], p0[2] + tip_off[2], max(0.26, r_base * 0.20), 1.0, max(0.26, r_base * 0.20))
                all_faces.extend(cls._build_loft_tube([p0, p1], radial_n=7, mat_tag=mat, ao_ends=(0.88, 1.0)))

        def add_orb(pt_3d, r_3d, col_outer, col_core=(255, 250, 225), z_bias=0.0):
            sx, sy, z2, persp = project_pt(*pt_3d)
            sr = max(2.0, r_3d * stage_scale * persp * ss)
            vfx_queue.append((z2 + z_bias, "glow_orb", (sx, sy, sr, col_outer, col_core)))

        def add_flame(base_3d, scale_f=1.0):
            bx, by, bz = base_3d
            fl = math.sin(anim_time * 9.0) * 3.0
            add_orb((bx, by - 6.5 * scale_f, bz), 11.5 * scale_f, (255, 86, 20), (255, 224, 72), z_bias=0.4)
            outer_pts = [
                (bx - 5.0 * scale_f, by + 2.0, bz),
                (bx - 8.5 * scale_f, by - 6.0 * scale_f, bz + 1.0),
                (bx - 6.0 * scale_f + fl * 0.5, by - 14.5 * scale_f, bz + 1.5),
                (bx - 1.2 + fl, by - 22.0 * scale_f, bz + 2.0),
                (bx + 3.6 * scale_f + fl * 0.4, by - 12.5 * scale_f, bz + 1.0),
                (bx + 7.5 * scale_f, by - 5.5 * scale_f, bz),
                (bx + 4.5 * scale_f, by + 2.0, bz),
            ]
            inner_pts = [
                (bx - 3.0 * scale_f, by + 1.0, bz - 0.5),
                (bx - 4.6 * scale_f, by - 5.0 * scale_f, bz),
                (bx - 1.0 + fl * 0.6, by - 15.0 * scale_f, bz + 1.0),
                (bx + 4.0 * scale_f, by - 4.5 * scale_f, bz),
                (bx + 2.5 * scale_f, by + 1.0, bz - 0.5),
            ]
            p_out = [project_pt(*p)[:2] for p in outer_pts]
            p_in = [project_pt(*p)[:2] for p in inner_pts]
            _, _, az_f, _ = project_pt(*base_3d)
            vfx_queue.append((az_f, "poly_raw", (p_out, (255, 98, 22, 230), None)))
            vfx_queue.append((az_f - 0.2, "poly_raw", (p_in, (255, 230, 82, 248), None)))

        def add_sculpted_head_eyes_brow(head_c, snout_c, skull_r, snout_r, jaw_open=0.0, eye_x_f=0.50, eye_y_off=-1.6, eye_z_f=0.68, is_fierce=True, is_slit=False, mat="skin", has_dragon_brow=False):
            hx, hy, hz = head_c
            def snout_cs(ang, ca, sa, t):
                c2, s2 = ca * (1.14 - t * 0.14), sa * (0.88 - (0.14 if sa > 0.25 else 0.0))
                return c2, s2

            mid_h = ((hx + snout_c[0]) * 0.52, (hy + snout_c[1]) * 0.48 - 1.0, (hz + snout_c[2]) * 0.52, skull_r * 0.88, 1.0, skull_r * 0.80)
            bk_h = (hx, hy + 0.5, hz + skull_r * 0.46, skull_r * 0.90, 1.0, skull_r * 0.92)
            cr_h = (hx, hy, hz, skull_r * 1.04, 1.0, skull_r * 0.92)
            tp_h = (snout_c[0], snout_c[1], snout_c[2], snout_r, 1.0, snout_r * 0.84)
            add_loft([bk_h, cr_h, mid_h, tp_h], sub=3, radial_n=18, cross_fn=snout_cs, mat=mat, ao_ends=(0.92, 1.0))

            j_drop = jaw_open if jaw_open > 1.0 else snout_r * 0.14
            jaw_p0 = (hx, hy + skull_r * 0.46, hz + 1.0, skull_r * 0.60, 1.0, skull_r * 0.52)
            jaw_p1 = ((hx + snout_c[0]) * 0.5, hy + skull_r * 0.48 + j_drop * 0.45, (hz + snout_c[2]) * 0.5, snout_r * 0.82, 1.0, snout_r * 0.66)
            jaw_p2 = (snout_c[0], snout_c[1] + snout_r * 0.52 + j_drop, snout_c[2] + 1.5, snout_r * 0.62, 1.0, snout_r * 0.46)
            add_loft([jaw_p0, jaw_p1, jaw_p2], sub=2, radial_n=14, mat="belly" if jaw_open > 2.5 else mat, ao_ends=(0.82, 0.96), cap_start=False)

            if jaw_open > 4.2:
                add_orb((snout_c[0], snout_c[1] + j_drop * 0.4, snout_c[2] - 2.0), 6.2 + stage * 1.4, c_glow, (255, 255, 240), z_bias=-5.5)

            if has_dragon_brow:
                for side in (-1.0, 1.0):
                    b0 = (snout_c[0] + side * (snout_r * 0.58), hy - skull_r * 0.28, (hz + snout_c[2]) * 0.52, 1.7, 1.0, 1.4)
                    b1 = (hx + side * (skull_r * 0.66), hy - skull_r * 0.42, hz - skull_r * 0.32, 2.6, 1.0, 2.2)
                    b2 = (hx + side * (skull_r * 0.72), hy - skull_r * 0.34, hz + 1.5, 2.2, 1.0, 2.0)
                    add_loft([b0, b1, b2], sub=2, radial_n=10, mat=mat, ao_ends=(0.90, 1.0))

            _, _, hz_cam, _ = project_pt(*head_c)
            for side in (-1.0, 1.0):
                sx_n, sy_n, nz_c, np_c = project_pt(snout_c[0] + side * (snout_r * 0.36), snout_c[1] - snout_r * 0.24, snout_c[2] - snout_r * 0.72)
                if nz_c < hz_cam + 3.0:
                    vfx_queue.append((nz_c - 4.0, "dot", (sx_n, sy_n, max(0.8, 0.9 * stage_scale * np_c * ss), c_rim)))

            gaze_dir = 1 if sin_y > 0.22 else (-1 if sin_y < -0.22 else 0)
            for side in (-1.0, 1.0):
                ex = hx + side * (skull_r * eye_x_f)
                ey = hy + eye_y_off
                ez = hz - (skull_r * eye_z_f)
                sx_e, sy_e, z2_e, persp_e = project_pt(ex, ey, ez)
                depth_front = (hz_cam - z2_e) / max(1.0, skull_r * stage_scale * persp_e)
                if depth_front > -0.15:
                    squash = max(0.40, min(1.0, 0.56 + depth_front * 0.55))
                    ry_px = max(3.4, skull_r * (0.21 if stage == 1 else 0.17) * stage_scale * persp_e * ss)
                    rx_px = max(3.6, ry_px * (1.35 if is_fierce else 1.22) * squash)
                    eim = cls._get_pil_eye(rx_px, ry_px, c_eye, is_fierce=is_fierce, is_slit=is_slit, side_sign=side, gaze_dir=gaze_dir)
                    vfx_queue.append((z2_e - 5.0, "eye", (eim, int(round(sx_e - eim.width * 0.5)), int(round(sy_e - eim.height * 0.5)))))

        def add_dragon_wing(sh_pt, el_pt, wr_pt, f1, f2, f3, f4, side, outer_mat="skin"):
            add_loft([sh_pt, el_pt, wr_pt, f1], sub=2, radial_n=10, mat=outer_mat, cap_start=False)
            add_loft([wr_pt, f2], sub=1, radial_n=8, mat=outer_mat)
            add_loft([wr_pt, f3], sub=1, radial_n=8, mat=outer_mat)
            add_loft([(wr_pt[0], wr_pt[1], wr_pt[2], 2.0, 1.0, 2.0), (wr_pt[0] + side * 2.8, wr_pt[1] - 6.8, wr_pt[2] - 3.5, 0.3, 1.0, 0.3)], sub=1, radial_n=7, mat="horn")
            w_cent = ((wr_pt[0] + f2[0] + f3[0]) * 0.33, (wr_pt[1] + f2[1] + f3[1]) * 0.33, (wr_pt[2] + f2[2] + f3[2]) * 0.33)
            for tri in [
                (sh_pt[:3], el_pt[:3], wr_pt[:3]),
                (sh_pt[:3], wr_pt[:3], w_cent),
                (sh_pt[:3], w_cent, f4),
                (wr_pt[:3], f3[:3], w_cent),
                (f3[:3], f4, w_cent),
                (wr_pt[:3], f2[:3], f3[:3]),
                (wr_pt[:3], f1[:3], f2[:3]),
            ]:
                ax, ay, az = tri[1][0]-tri[0][0], tri[1][1]-tri[0][1], tri[1][2]-tri[0][2]
                bx, by, bz = tri[2][0]-tri[0][0], tri[2][1]-tri[0][1], tri[2][2]-tri[0][2]
                nx, ny, nz = ay*bz - az*by, az*bx - ax*bz, ax*by - ay*bx
                nl = math.sqrt(nx*nx + ny*ny + nz*nz) + 1e-6
                all_faces.append((list(tri), (nx/nl, ny/nl, nz/nl), "wing_2s", 0.94))

        def add_horn_with_collar(p0, p1, p2, p3, r0, mat="horn"):
            add_loft([(p0[0], p0[1], p0[2], r0, 1.0, r0), (p1[0], p1[1], p1[2], r0 * 0.84, 1.0, r0 * 0.84)], sub=1, radial_n=10, mat="dark_tip", ao_ends=(0.82, 0.96))
            add_loft([
                (p1[0], p1[1], p1[2], r0 * 0.84, 1.0, r0 * 0.84),
                ((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, (p1[2] + p2[2]) * 0.5, r0 * 0.56, 1.0, r0 * 0.56),
                (p2[0], p2[1], p2[2], r0 * 0.30, 1.0, r0 * 0.30),
                (p3[0], p3[1], p3[2], 0.32, 1.0, 0.32),
            ], sub=2, radial_n=10, mat=mat, ao_ends=(0.90, 1.0))

        # ==================== ANIMATION KINEMATICS ====================
        is_roaring = (hop_offset > 3.0) or (getattr(cls, "_roar_timer", 0.0) > 0.0 and is_player)
        roar_k = 1.0 if is_roaring else 0.0
        chest_exp = breath * 1.1 + roar_k * 2.0
        head_nod = math.sin(anim_time * 2.4) * 1.8 - roar_k * 4.5
        head_turn = math.cos(anim_time * 1.6) * 2.0
        tail_wag = math.sin(anim_time * 3.5) * 8.5
        wing_flap = math.sin(anim_time * 4.2) * 10.5 - roar_k * 14.0
        walk_sway = math.sin(anim_time * 3.0) * 2.4
        jaw_open = roar_k * 6.5

        def torso_cs(ang, ca, sa, t):
            return ca * 1.15, sa * 0.90

        # ==================== 5 CINEMA-GRADE 3D CREATURE ARCHITECTURES ====================
        if element == "Hỏa":
            # ---------- HỎA: EMBER SALAMANDER -> FLARE DRAKE -> INFERNO DRAGONLORD ----------
            skull_r = 11.6 if stage == 1 else (12.0 if stage == 2 else 12.4)
            snout_r = 5.8 if stage == 1 else (5.4 if stage == 2 else 5.2)
            head_c = (head_turn, -34.0 - stage * 0.5 + head_nod, -14.5)
            snout_c = (head_turn * 1.2, -31.5 - stage * 0.5 + head_nod, -31.0 - stage * 2.2)

            spine_pts = [
                (0.0, 22.0, 12.0, 12.2, 1.0, 11.8),
                (0.0, 11.5 + chest_exp * 0.2, 4.0, 17.0 + chest_exp * 0.4, 1.0, 15.0),
                (0.0, -5.0 - chest_exp * 0.3, -5.0, 18.0 + chest_exp * 0.5, 1.0, 14.8),
                (head_turn * 0.4, -19.0 + head_nod * 0.4, -8.5, 9.6, 1.0, 9.0),
                (head_turn * 0.8, -32.0 + head_nod * 0.8, -11.0, 9.4, 1.0, 9.2),
            ]
            add_loft(spine_pts, sub=3, radial_n=20, cross_fn=torso_cs, mat="skin", cap_start=False)

            # Belly shield strictly forward (`rz = 4.4`) so back spine stays pure vermilion!
            belly_pts = [
                (0.0, 19.5, -2.5, 6.4, 1.0, 3.8),
                (0.0, 9.5 + chest_exp * 0.2, -10.5, 12.2 + chest_exp * 0.3, 1.0, 4.8),
                (0.0, -4.5 - chest_exp * 0.2, -16.8, 11.6 + chest_exp * 0.3, 1.0, 4.4),
                (head_turn * 0.3, -16.0 + head_nod * 0.2, -15.8, 6.2, 1.0, 3.6),
            ]
            add_loft(belly_pts, sub=3, radial_n=18, mat="belly", ao_ends=(0.90, 0.98), rib_freq=22.0)

            tail_pts = [
                (0.0, 18.0, 5.0, 10.6, 1.0, 10.6),
                (0.0, 22.0, 14.0, 11.6, 1.0, 11.6),
                (-12.0, 23.0, 26.0, 8.8, 1.0, 8.8),
                (-28.0 + tail_wag * 0.3, 15.0, 35.0, 5.8, 1.0, 5.8),
                (-42.0 - stage * 2.0 + tail_wag * 0.5, -2.0 - stage * 1.5, 38.0, 3.4, 1.0, 3.4),
                (-48.0 - stage * 2.0 + tail_wag * 0.6, -17.0 - stage * 2.0, 36.0, 1.9, 1.0, 1.9),
            ]
            add_loft(tail_pts, sub=2, radial_n=14, mat="skin", ao_ends=(0.88, 0.98), cap_start=False)
            add_flame(tail_pts[-1][:3], scale_f=(0.80 if stage == 1 else (1.02 if stage == 2 else 1.24)))

            add_sculpted_head_eyes_brow(head_c, snout_c, skull_r, snout_r, jaw_open=jaw_open, eye_x_f=0.52, eye_y_off=-1.6, eye_z_f=0.68, is_fierce=(stage >= 2), is_slit=(stage >= 2), has_dragon_brow=(stage >= 2))

            if stage == 2:
                add_loft([
                    (head_c[0], head_c[1] - 4.5, head_c[2] + 3.0, 3.6, 1.0, 3.6),
                    (head_c[0], head_c[1] - 11.5, head_c[2] + 15.0, 2.0, 1.0, 2.0),
                    (head_c[0], head_c[1] - 16.0, head_c[2] + 26.0, 0.35, 1.0, 0.35),
                ], sub=2, radial_n=10, mat="skin", cap_start=False)
            elif stage == 3:
                for side in (-1.0, 1.0):
                    add_horn_with_collar(
                        (head_c[0] + side * 7.0, head_c[1] - 4.5, head_c[2] + 4.0),
                        (head_c[0] + side * 9.0, head_c[1] - 8.0, head_c[2] + 9.0),
                        (head_c[0] + side * 14.5, head_c[1] - 17.5, head_c[2] + 25.0),
                        (head_c[0] + side * 17.2, head_c[1] - 23.0, head_c[2] + 39.0),
                        4.0, mat="horn"
                    )
                for sy, sz in ((-14.0, 7.0), (-2.0, 15.0), (10.0, 21.0)):
                    add_loft([(0.0, sy, sz, 2.8, 1.0, 2.8), (0.0, sy - 3.5, sz + 6.5, 1.4, 1.0, 1.4), (0.0, sy - 6.0, sz + 11.5, 0.3, 1.0, 0.3)], sub=1, radial_n=8, mat="horn")

            for side in (-1.0, 1.0):
                step_z = 3.5 if side > 0 else -3.5
                arm = [
                    (side * 11.5, -7.0, -2.5, 6.2, 1.0, 6.0),
                    (side * 16.5, -5.0, -3.0, 6.8, 1.0, 6.4),
                    (side * 22.0, 3.5, -1.5, 4.8, 1.0, 4.6),
                    (side * 21.0, 11.5, -13.0, 4.0, 1.0, 3.8),
                    (side * 19.5, 14.0, -18.5, 3.0, 1.0, 2.8),
                ]
                add_loft(arm, sub=2, radial_n=14, mat="skin", ao_ends=(0.82, 0.98), cap_start=False)
                add_claws(arm[-1][:3], (2.0, 0.5, 0.0), (side * 0.4, 2.6, -4.8), r_base=1.25)

                leg = [
                    (side * 8.5, 19.0, 9.0, 10.6, 1.0, 10.6),
                    (side * 12.5, 22.0, 10.0, 11.0, 1.0, 10.8),
                    (side * 14.5, 33.0, 0.0 + step_z + walk_sway * 0.3, 8.0, 1.0, 7.8),
                    (side * 14.0, 42.5, 8.0 + step_z + walk_sway * 0.3, 5.2, 1.0, 5.0),
                    (side * 14.0, 50.0, -3.5 + step_z + walk_sway * 0.4, 5.8, 1.0, 6.2),
                ]
                add_loft(leg, sub=2, radial_n=16, mat="skin", ao_ends=(0.82, 0.98), cap_start=False)
                add_claws((leg[-1][0], leg[-1][1] + 0.5, leg[-1][2] - 4.0), (2.6, 0.0, 0.0), (0.0, 1.5, -6.0), r_base=1.6)

            if stage >= 2:
                ws = 0.62 if stage == 2 else 1.0
                for side in (-1.0, 1.0):
                    add_dragon_wing(
                        (side * 11.0, -10.0, 2.0, 4.4 * ws, 1.0, 4.4 * ws),
                        (side * 28.0 * ws, -28.0 * ws + wing_flap * 0.3, 10.0, 3.6 * ws, 1.0, 3.6 * ws),
                        (side * 48.0 * ws, -52.0 * ws + wing_flap * 0.6, 14.0, 3.2 * ws, 1.0, 3.2 * ws),
                        (side * 96.0 * ws, -32.0 * ws + wing_flap, 26.0, 1.1, 1.0, 1.1),
                        (side * 76.0 * ws, -4.0 * ws + wing_flap * 0.7, 24.0, 1.0, 1.0, 1.0),
                        (side * 46.0 * ws, 10.0 * ws + wing_flap * 0.4, 18.0, 0.9, 1.0, 0.9),
                        (side * 13.0, 12.0, 6.0),
                        side
                    )

        elif element == "Thủy":
            # ---------- THỦY: TIDE TERRAPIN -> WAVE GUARDIAN -> HYDRO FORTRESS ----------
            skull_r = 12.2 if stage == 1 else (12.4 if stage == 2 else 12.6)
            snout_r = 6.2 if stage == 1 else (5.8 if stage == 2 else 5.6)
            head_c = (head_turn, -26.0 + head_nod, -16.5)
            snout_c = (head_turn * 1.2, -23.5 + head_nod, -29.0 - stage * 1.5)

            all_faces.extend(cls._build_shell_dome(11.0, 16.5, 26.5 + stage * 2.5, 28.5 + stage * 2.5, 17.5 + stage * 2.0, rows=7, cols=20))

            spine_pts = [
                (0.0, 21.0, 6.0, 13.0, 1.0, 12.4),
                (0.0, 9.0 + chest_exp * 0.2, -5.0, 16.8 + chest_exp * 0.4, 1.0, 14.2),
                (0.0, -7.0, -11.0, 14.0, 1.0, 11.8),
                (head_turn * 0.5, -23.0 + head_nod * 0.7, -15.0, 10.8, 1.0, 10.2),
            ]
            add_loft(spine_pts, sub=3, radial_n=18, cross_fn=torso_cs, mat="skin", cap_start=False)

            # Front Cream Plastron Plate (`rz = 4.4`)
            plastron_pts = [
                (0.0, 20.0, -4.5, 10.6, 1.0, 4.2),
                (0.0, 9.5 + chest_exp * 0.2, -16.0, 12.8 + chest_exp * 0.3, 1.0, 4.8),
                (0.0, -3.5, -18.5, 10.6, 1.0, 4.0),
            ]
            add_loft(plastron_pts, sub=3, radial_n=16, mat="belly", ao_ends=(0.90, 0.98), rib_freq=18.0)

            tail_pts = [
                (0.0, 20.0, 6.0, 9.8, 1.0, 9.8),
                (0.0, 22.0, 12.0, 9.6, 1.0, 9.6),
                (-16.0, 19.0, 22.0, 7.0, 1.0, 7.0),
                (-28.0 - stage * 3.5 + tail_wag * 0.4, 6.0, 28.0, 3.8, 1.0, 3.8),
            ]
            add_loft(tail_pts, sub=2, radial_n=14, mat="skin", ao_ends=(0.88, 0.98), cap_start=False)
            t_m, t_e = tail_pts[2][:3], tail_pts[3][:3]
            all_faces.append(([t_m, t_e, (t_e[0] - 6.0, t_e[1] - 11.0, t_e[2] + 3.0), (t_m[0] - 5.0, t_m[1] - 10.0, t_m[2] + 2.0)], (-0.5, -0.5, 0.6), "wing_2s", 0.95))

            add_sculpted_head_eyes_brow(head_c, snout_c, skull_r, snout_r, jaw_open=jaw_open, eye_x_f=0.52, eye_y_off=-1.6, eye_z_f=0.68, is_fierce=(stage >= 2), is_slit=False, has_dragon_brow=(stage == 3))

            if stage == 2:
                for side in (-1.0, 1.0):
                    e0 = (head_c[0] + side * 10.0, head_c[1] - 3.0, head_c[2] - 2.0)
                    e1 = (head_c[0] + side * 24.0, head_c[1] - 13.0, head_c[2] + 7.0)
                    e2 = (head_c[0] + side * 30.0, head_c[1] - 16.0, head_c[2] + 17.0)
                    e3 = (head_c[0] + side * 14.0, head_c[1] + 2.0, head_c[2] + 5.0)
                    all_faces.append(([e0, e1, e2, e3], (side * 0.4, -0.4, 0.6), "wing_2s", 0.96))
            elif stage == 3:
                for side in (-1.0, 1.0):
                    t_mount = (side * 18.0, -7.0, 12.0, 9.6, 1.0, 9.6)
                    c1 = (side * 24.5, -22.0, -1.0, 8.0, 1.0, 8.0)
                    c2 = (side * 26.5, -29.0, -14.0, 6.8, 1.0, 6.8)
                    add_loft([t_mount, c1], sub=2, radial_n=14, mat="armor", ao_ends=(0.86, 0.98), cap_start=False)
                    add_loft([c1, (side * 25.5, -25.5, -7.5, 7.2, 1.0, 7.2), c2], sub=2, radial_n=14, mat="steel", ao_ends=(0.90, 1.0))
                    add_orb((c2[0], c2[1], c2[2] - 2.0), 2.6, c_glow, (220, 250, 255), z_bias=-1.5)

            for side in (-1.0, 1.0):
                step_z = 2.5 if side > 0 else -2.5
                arm = [
                    (side * 12.0, -3.0, -5.0, 6.8, 1.0, 6.6),
                    (side * 16.5, -2.0, -5.0, 7.2, 1.0, 6.8),
                    (side * 22.0, 6.0, -7.0, 5.4, 1.0, 5.2),
                    (side * 20.5, 12.5, -16.5, 4.4, 1.0, 4.2),
                ]
                add_loft(arm, sub=2, radial_n=14, mat="skin", ao_ends=(0.84, 0.98), cap_start=False)
                add_claws(arm[-1][:3], (2.0, 0.5, 0.0), (side * 0.4, 2.5, -4.5), r_base=1.35)

                leg = [
                    (side * 9.5, 19.0, 4.0, 9.8, 1.0, 9.6),
                    (side * 14.5, 22.0, 4.0, 10.2, 1.0, 10.0),
                    (side * 16.0, 35.0, -1.0 + step_z + walk_sway * 0.3, 8.2, 1.0, 8.0),
                    (side * 15.5, 49.0, -5.0 + step_z + walk_sway * 0.4, 7.2, 1.0, 7.4),
                ]
                add_loft(leg, sub=2, radial_n=16, mat="skin", ao_ends=(0.84, 0.98), cap_start=False)
                add_claws((leg[-1][0], leg[-1][1] + 0.5, leg[-1][2] - 4.0), (2.7, 0.0, 0.0), (0.0, 1.5, -5.5), r_base=1.7)

        elif element == "Mộc":
            # ---------- MỘC: SPROUT FAWN -> BLOSSOM STAG -> SAKURA KIRIN ----------
            skull_r = 10.6 if stage == 1 else (11.0 if stage == 2 else 11.4)
            snout_r = 4.8 if stage == 1 else 4.6
            head_c = (head_turn, -29.0 + head_nod, -20.5)
            snout_c = (head_turn * 1.2, -26.5 + head_nod, -35.0 - stage * 1.5)

            spine_pts = [
                (0.0, 14.0, 22.0, 12.6, 1.0, 12.2),
                (0.0, 13.5, 4.0, 12.8, 1.0, 12.4),
                (0.0, 8.0 - chest_exp * 0.2, -14.0, 14.6 + chest_exp * 0.4, 1.0, 13.6),
                (head_turn * 0.4, -12.0 + head_nod * 0.3, -17.5, 8.8, 1.0, 8.6),
                (head_turn * 0.8, -26.0 + head_nod * 0.7, -19.5, 8.4, 1.0, 8.2),
            ]
            add_loft(spine_pts, sub=3, radial_n=18, cross_fn=torso_cs, mat="skin")

            add_loft([
                (0.0, 13.5, -19.0, 6.8, 1.0, 4.2),
                (0.0, 5.5, -24.5, 8.8, 1.0, 4.8),
                (0.0, -5.0, -23.0, 5.6, 1.0, 3.6),
            ], sub=3, radial_n=16, mat="belly", ao_ends=(0.90, 0.98))

            tail_pts = [
                (0.0, 13.0, 18.0, 6.2, 1.0, 6.2),
                (0.0, 12.0, 24.0, 6.2, 1.0, 6.2),
                (-10.0 + tail_wag * 0.2, 5.0, 30.0, 4.2, 1.0, 4.2),
                (-18.0 + tail_wag * 0.4, -5.0, 35.0, 1.4, 1.0, 1.4),
            ]
            add_loft(tail_pts, sub=2, radial_n=12, mat="wing", cap_start=False)

            # Gentle Soulful Serene Almond Doe Eyes (`is_fierce=False`)
            add_sculpted_head_eyes_brow(head_c, snout_c, skull_r, snout_r, jaw_open=jaw_open * 0.4, eye_x_f=0.50, eye_y_off=-1.6, eye_z_f=0.66, is_fierce=False, has_dragon_brow=False)

            for side in (-1.0, 1.0):
                add_loft([
                    (head_c[0] + side * 7.5, head_c[1] - 4.0, head_c[2], 3.4, 1.0, 3.2),
                    (head_c[0] + side * 17.0, head_c[1] - 9.0, head_c[2] + 4.0, 2.3, 1.0, 2.0),
                    (head_c[0] + side * 24.5, head_c[1] - 12.0, head_c[2] + 8.0, 0.6, 1.0, 0.6),
                ], sub=2, radial_n=10, mat="skin", cap_start=False)

            if stage == 1:
                all_faces.append(([
                    (head_c[0], head_c[1] - 10.0, head_c[2]),
                    (head_c[0] - 9.0, head_c[1] - 24.0, head_c[2] + 4.0),
                    (head_c[0] - 21.0, head_c[1] - 25.0, head_c[2] + 8.0),
                    (head_c[0] - 9.0, head_c[1] - 17.0, head_c[2] + 2.0),
                ], (0.0, -0.5, 0.7), "wing_2s", 0.96))
            else:
                for side in (-1.0, 1.0):
                    all_faces.append(([
                        (0.0, -5.0, -14.0),
                        (side * 16.0, 2.0, -14.0),
                        (side * 20.0, 11.0, -4.0),
                        (side * 11.0, 13.0, 6.0),
                    ], (side * 0.4, -0.4, 0.6), "wing_2s", 0.94))
                    a0 = (head_c[0] + side * 6.0, head_c[1] - 7.5, head_c[2] - 1.0, 3.0, 1.0, 3.0)
                    a1 = (head_c[0] + side * 14.5, head_c[1] - 18.0, head_c[2] + 3.0, 2.2, 1.0, 2.2)
                    a2 = (head_c[0] + side * (22.0 + stage * 3.0), head_c[1] - 28.0 - stage * 2.5, head_c[2] + 9.0, 1.6, 1.0, 1.6)
                    a3 = (head_c[0] + side * (17.0 + stage * 2.5), head_c[1] - 38.0 - stage * 3.0, head_c[2] + 12.0, 1.0, 1.0, 1.0)
                    add_loft([a0, a1, a2, a3], sub=2, radial_n=8, mat="armor")
                    for bc in (a2[:3], a3[:3]):
                        for pi in range(5):
                            ang_p = anim_time * 0.4 + pi * (2.0 * math.pi / 5.0)
                            px = bc[0] + math.cos(ang_p) * 5.0
                            py = bc[1] + math.sin(ang_p) * 5.0
                            all_faces.extend(cls._build_loft_tube([(bc[0], bc[1], bc[2], 1.4, 1.0, 1.4), (px, py, bc[2], 2.2, 1.0, 2.2)], radial_n=8, mat_tag="horn"))
                        add_orb((bc[0], bc[1], bc[2] - 1.5), 2.1, c_glow, (255, 245, 215))

                    if stage == 3:
                        tine = (head_c[0] + side * 23.0, head_c[1] - 24.0, head_c[2] - 9.0, 1.1, 1.0, 1.1)
                        add_loft([a1, tine], sub=1, radial_n=7, mat="armor")
                        add_loft([
                            (side * 9.0, 0.0, -4.0, 4.8, 1.0, 4.4),
                            (side * 33.0, -10.0 + wing_flap * 0.35, 6.0, 5.8, 1.0, 4.4),
                            (side * 56.0, -7.0 + wing_flap * 0.65, 18.0, 4.2, 1.0, 3.2),
                            (side * 70.0, 2.0 + wing_flap * 0.85, 26.0, 1.2, 1.0, 1.0),
                        ], sub=3, radial_n=12, mat="wing", cap_start=False)

            for side in (-1.0, 1.0):
                poise_y = -4.0 if (stage >= 2 and side > 0) else 0.0
                poise_z = -4.0 if (stage >= 2 and side > 0) else 0.0
                add_loft([
                    (side * 8.5, 11.0, -14.0, 6.8, 1.0, 6.6),
                    (side * 11.5, 14.0, -14.0, 7.0, 1.0, 6.6),
                    (side * 12.2, 29.0, -13.0 + walk_sway * 0.3 + poise_z * 0.5, 4.6, 1.0, 4.4),
                    (side * 11.8, 45.0 + poise_y, -16.0 + walk_sway * 0.5 + poise_z, 3.6, 1.0, 3.6),
                ], sub=2, radial_n=14, mat="skin", ao_ends=(0.84, 0.96), cap_start=False)
                add_loft([
                    (side * 11.8, 45.0 + poise_y, -16.0 + walk_sway * 0.5 + poise_z, 3.7, 1.0, 3.7),
                    (side * 11.8, 50.0 + poise_y, -17.5 + walk_sway * 0.5 + poise_z, 4.2, 1.0, 4.4),
                ], sub=1, radial_n=10, mat="armor")

                add_loft([
                    (side * 9.0, 13.0, 21.0, 8.6, 1.0, 8.4),
                    (side * 12.2, 16.0, 21.0, 8.8, 1.0, 8.6),
                    (side * 13.5, 27.0, 14.0, 6.2, 1.0, 6.0),
                    (side * 14.0, 37.0, 25.0 - walk_sway * 0.3, 4.2, 1.0, 4.0),
                    (side * 12.8, 45.0, 21.0 - walk_sway * 0.5, 3.6, 1.0, 3.6),
                ], sub=2, radial_n=14, mat="skin", ao_ends=(0.84, 0.96), cap_start=False)
                add_loft([
                    (side * 12.8, 45.0, 21.0 - walk_sway * 0.5, 3.7, 1.0, 3.7),
                    (side * 12.8, 50.0, 19.5 - walk_sway * 0.5, 4.2, 1.0, 4.4),
                ], sub=1, radial_n=10, mat="armor")

        elif element == "Lôi":
            # ---------- LÔI: VOLT KIT -> STORM LYNX -> RAIJIN THUNDER WOLF ----------
            skull_r = 11.6 if stage == 1 else (11.8 if stage == 2 else 12.0)
            snout_r = 5.4 if stage == 1 else 5.0
            head_c = (head_turn, -23.5 + head_nod, -23.0)
            snout_c = (head_turn * 1.2, -21.0 + head_nod, -36.5 - stage * 1.5)

            spine_pts = [
                (0.0, 14.0, 24.0, 12.8, 1.0, 12.4),
                (0.0, 12.5, 4.0, 11.6, 1.0, 11.2),
                (0.0, 5.0 - chest_exp * 0.25, -15.0, 17.4 + chest_exp * 0.4, 1.0, 15.2),
                (head_turn * 0.4, -10.5 + head_nod * 0.3, -20.0, 11.2, 1.0, 10.6),
                (head_turn * 0.8, -21.0 + head_nod * 0.7, -22.0, 10.2, 1.0, 9.8),
            ]
            add_loft(spine_pts, sub=3, radial_n=20, cross_fn=torso_cs, mat="skin")

            add_loft([
                (0.0, 12.0, -21.0, 7.6, 1.0, 4.4),
                (0.0, 2.5, -24.8, 9.8, 1.0, 4.8),
                (0.0, -7.5, -23.0, 6.4, 1.0, 3.8),
            ], sub=3, radial_n=16, mat="belly", ao_ends=(0.90, 0.98))

            tail_pts = [
                (0.0, 13.0, 20.0, 5.0, 1.0, 5.0),
                (0.0, 14.0, 24.0, 5.0, 1.0, 5.0),
                (-11.0, 7.0, 28.0, 3.8, 1.0, 3.8),
                (-22.0 + tail_wag * 0.3, -6.0, 32.0, 2.8, 1.0, 2.8),
                (-31.0 - stage * 4.0 + tail_wag * 0.5, -22.0 - stage * 3.0, 35.0, 2.0, 1.0, 2.0),
            ]
            add_loft(tail_pts, sub=2, radial_n=12, mat="armor", cap_start=False)
            all_faces.extend(cls._build_crystal(tail_pts[-1][:3], (-4.0, -9.0, 2.0), 6.2, 5.2, mat_tag="wing_2s"))
            if stage >= 2:
                add_orb(tail_pts[-1][:3], 3.6 + stage * 0.4, c_glow, (245, 255, 255))

            add_sculpted_head_eyes_brow(head_c, snout_c, skull_r, snout_r, jaw_open=jaw_open, eye_x_f=0.52, eye_y_off=-1.6, eye_z_f=0.68, is_fierce=(stage >= 2), is_slit=False, has_dragon_brow=(stage >= 2))

            # Sleek Swept-Back 45° Lynx Ears (with dark ear tips) + Tapered Cheek Fur Locks!
            for side in (-1.0, 1.0):
                add_loft([
                    (head_c[0] + side * 7.5, head_c[1] - 6.5, head_c[2] + 1.0, 5.0, 1.0, 4.0),
                    (head_c[0] + side * (16.5 + stage * 2.0), head_c[1] - 15.0 - stage * 2.0, head_c[2] + 9.0, 3.4, 1.0, 2.6),
                    (head_c[0] + side * (22.5 + stage * 3.0), head_c[1] - 23.0 - stage * 3.0, head_c[2] + 16.0, 0.7, 1.0, 0.7),
                ], sub=2, radial_n=10, mat="skin", cap_start=False)
                add_loft([
                    (head_c[0] + side * 9.0, head_c[1] + 2.0, head_c[2] - 4.0, 3.4, 1.0, 3.4),
                    (head_c[0] + side * 16.8, head_c[1] + 5.0, head_c[2] + 3.0, 0.8, 1.0, 0.8),
                ], sub=2, radial_n=8, mat="belly")

            if stage >= 2:
                # Radial Dark-Indigo Swept Mane Locks flaring BACK over shoulders (NO boxy cylinder intersect!)
                for ma, mx, my, mz in [
                    (0.0, 0.0, -14.0, -12.0),
                    (-1.0, -12.5, -9.0, -11.0),
                    (1.0, 12.5, -9.0, -11.0),
                    (-1.0, -15.5, 0.0, -9.0),
                    (1.0, 15.5, 0.0, -9.0),
                ]:
                    add_loft([
                        (mx, my, mz, 5.6, 1.0, 5.6),
                        (mx * 1.45, my - 4.0, mz + 10.0, 3.2, 1.0, 3.2),
                        (mx * 1.85, my - 2.0, mz + 21.0, 0.5, 1.0, 0.5),
                    ], sub=2, radial_n=10, mat="armor")
                # Swept Crest Horn
                add_loft([
                    (head_c[0], head_c[1] - 8.5, head_c[2] - 1.0, 4.4, 1.0, 4.4),
                    (head_c[0], head_c[1] - 18.0 - stage * 2.5, head_c[2] + 9.0, 2.6, 1.0, 2.6),
                    (head_c[0], head_c[1] - 26.0 - stage * 3.5, head_c[2] + 19.0, 0.45, 1.0, 0.45),
                ], sub=2, radial_n=10, mat="armor")
                if stage == 3:
                    for side in (-1.0, 1.0):
                        arc = [
                            (side * 12.0, -4.0, -2.0, 4.8, 1.0, 3.4),
                            (side * 34.0, -17.0 + wing_flap * 0.3, 10.0, 5.4, 1.0, 3.2),
                            (side * 56.0, -25.0 + wing_flap * 0.5, 22.0, 3.6, 1.0, 2.2),
                            (side * 66.0, -21.0 + wing_flap * 0.6, 28.0, 0.55, 1.0, 0.55),
                        ]
                        add_loft(arc, sub=2, radial_n=6, mat="wing", cap_start=False)
                        add_orb(arc[-1][:3], 3.3, c_glow, (245, 255, 255))

            paw_mat = "armor" if stage >= 2 else "skin"
            for side in (-1.0, 1.0):
                sh_s = (side * 9.5, 8.0, -15.0, 7.6, 1.0, 7.4)
                sh_l = (side * 12.8, 9.0, -15.0, 7.8, 1.0, 7.6)
                el_l = (side * 14.0, 26.0, -10.0, 5.6, 1.0, 5.4)
                wr_l = (side * 13.5, 38.0, -15.0 + walk_sway * 0.3, 4.6, 1.0, 4.6)
                pw_l = (side * 13.0, 49.0, -19.0 + walk_sway * 0.5, 5.0, 1.0, 5.2)
                add_loft([sh_s, sh_l, el_l], sub=2, radial_n=14, mat="skin", ao_ends=(0.84, 0.94), cap_start=False)
                add_loft([el_l, wr_l, pw_l], sub=2, radial_n=14, mat=paw_mat, ao_ends=(0.88, 0.98))
                add_claws((pw_l[0], pw_l[1] + 0.5, pw_l[2] - 3.5), (2.2, 0.0, 0.0), (0.0, 1.4, -4.5), r_base=1.25)

                hp_s = (side * 9.0, 14.0, 24.0, 9.0, 1.0, 8.8)
                hp_l = (side * 12.2, 15.0, 24.0, 9.2, 1.0, 9.0)
                st_l = (side * 14.5, 28.0, 16.0, 7.0, 1.0, 6.8)
                hk_l = (side * 15.0, 37.0, 28.0 - walk_sway * 0.3, 4.6, 1.0, 4.6)
                bp_l = (side * 13.5, 49.0, 22.0 - walk_sway * 0.5, 5.2, 1.0, 5.4)
                add_loft([hp_s, hp_l, st_l], sub=2, radial_n=14, mat="skin", ao_ends=(0.84, 0.94), cap_start=False)
                add_loft([st_l, hk_l, bp_l], sub=2, radial_n=14, mat=paw_mat, ao_ends=(0.88, 0.98))
                add_claws((bp_l[0], bp_l[1] + 0.5, bp_l[2] - 3.5), (2.2, 0.0, 0.0), (0.0, 1.4, -4.5), r_base=1.25)

        else:  # Bóng Tối
            # ---------- BÓNG TỐI: SHADOW IMP -> ECLIPSE GARGOYLE -> ABYSSAL WYVERN ----------
            skull_r = 11.8 if stage == 1 else (12.2 if stage == 2 else 12.4)
            snout_r = 5.4 if stage == 1 else 5.0
            head_c = (head_turn, -34.0 - stage * 0.5 + head_nod, -14.0)
            snout_c = (head_turn * 1.2, -31.5 - stage * 0.5 + head_nod, -30.0 - stage * 2.0)

            spine_pts = [
                (0.0, 21.0, 11.0, 12.2, 1.0, 11.8),
                (0.0, 8.0 + chest_exp * 0.2, 3.0, 16.8 + chest_exp * 0.4, 1.0, 14.8),
                (0.0, -7.0 - chest_exp * 0.3, -5.0, 17.0 + chest_exp * 0.5, 1.0, 14.0),
                (head_turn * 0.4, -20.0 + head_nod * 0.4, -9.0, 10.0, 1.0, 9.4),
                (head_turn * 0.8, -32.0 + head_nod * 0.8, -11.5, 9.6, 1.0, 9.2),
            ]
            add_loft(spine_pts, sub=3, radial_n=20, cross_fn=torso_cs, mat="skin", cap_start=False)

            belly_pts = [
                (0.0, 18.5, -2.0, 6.4, 1.0, 3.8),
                (0.0, 7.5 + chest_exp * 0.2, -10.5, 11.8 + chest_exp * 0.3, 1.0, 4.6),
                (0.0, -6.5 - chest_exp * 0.2, -16.8, 11.2 + chest_exp * 0.3, 1.0, 4.2),
                (head_turn * 0.3, -17.0 + head_nod * 0.2, -15.8, 6.0, 1.0, 3.4),
            ]
            add_loft(belly_pts, sub=3, radial_n=18, mat="belly", ao_ends=(0.90, 0.98), rib_freq=22.0)

            tail_pts = [
                (0.0, 17.5, 5.0, 10.2, 1.0, 10.2),
                (0.0, 21.0, 12.0, 11.2, 1.0, 11.2),
                (-10.0, 22.0, 24.0, 8.8, 1.0, 8.8),
                (-23.0 + tail_wag * 0.2, 15.0, 33.0, 6.0, 1.0, 6.0),
                (-35.0 - stage * 2.0 + tail_wag * 0.4, 2.0, 37.0, 3.4, 1.0, 3.4),
            ]
            add_loft(tail_pts, sub=2, radial_n=14, mat="skin", ao_ends=(0.88, 0.98), cap_start=False)
            all_faces.extend(cls._build_crystal(tail_pts[-1][:3], (-8.0, -10.0, 2.0), 5.2, 4.2, mat_tag="armor"))

            if stage == 3:
                for sy, sz in ((-14.0, 7.0), (-2.0, 14.0), (10.0, 19.0)):
                    add_loft([(0.0, sy, sz, 2.8, 1.0, 2.8), (0.0, sy - 3.5, sz + 6.5, 1.4, 1.0, 1.4), (0.0, sy - 6.0, sz + 11.5, 0.3, 1.0, 0.3)], sub=1, radial_n=7, mat="armor")
                all_faces.extend(cls._build_crystal((0.0, -5.5, -18.5), (0.0, -4.5, -2.5), 3.6, 2.4, mat_tag="wing_2s"))
                add_orb((0.0, -5.5, -19.5), 3.5, c_glow, (255, 225, 245), z_bias=-4.0)

            add_sculpted_head_eyes_brow(head_c, snout_c, skull_r, snout_r, jaw_open=jaw_open, eye_x_f=0.52, eye_y_off=-1.6, eye_z_f=0.68, is_fierce=True, is_slit=True, has_dragon_brow=(stage >= 2))

            _, _, hz_cam_d, _ = project_pt(*head_c)
            _, _, g_z, _ = project_pt(head_c[0], head_c[1] - 8.5, head_c[2] - 10.5)
            if g_z < hz_cam_d + 2.0:
                add_orb((head_c[0], head_c[1] - 8.5, head_c[2] - 10.5), 2.8 + stage * 0.4, c_glow, (255, 235, 250), z_bias=-5.2)

            for side in (-1.0, 1.0):
                add_horn_with_collar(
                    (head_c[0] + side * 6.8, head_c[1] - 5.0, head_c[2] + 3.0),
                    (head_c[0] + side * 9.0, head_c[1] - 9.0, head_c[2] + 8.0),
                    (head_c[0] + side * (13.5 + stage * 2.2), head_c[1] - 17.5 - stage * 2.0, head_c[2] + 19.0),
                    (head_c[0] + side * (17.5 + stage * 3.5), head_c[1] - 24.5 - stage * 3.2, head_c[2] + 30.0),
                    4.0, mat="horn" if stage >= 2 else "dark_tip"
                )

                step_z = 3.0 if side > 0 else -3.0
                arm = [
                    (side * 11.5, -6.0, -2.5, 6.2, 1.0, 6.0),
                    (side * 16.5, -4.5, -3.0, 6.6, 1.0, 6.2),
                    (side * 22.0, 4.0, -1.5, 4.6, 1.0, 4.4),
                    (side * 21.0, 12.0, -12.5, 3.8, 1.0, 3.6),
                    (side * 19.5, 15.0, -17.5, 3.0, 1.0, 2.8),
                ]
                add_loft(arm, sub=2, radial_n=14, mat="skin", ao_ends=(0.84, 0.98), cap_start=False)
                add_claws(arm[-1][:3], (2.0, 0.5, 0.0), (side * 0.4, 2.5, -4.5), r_base=1.25)

                leg = [
                    (side * 8.5, 19.0, 8.0, 10.2, 1.0, 10.0),
                    (side * 12.5, 22.0, 8.0, 10.6, 1.0, 10.4),
                    (side * 14.5, 33.0, step_z + walk_sway * 0.3, 8.0, 1.0, 7.8),
                    (side * 14.0, 43.0, 6.0 + step_z + walk_sway * 0.3, 5.2, 1.0, 5.0),
                    (side * 14.0, 50.0, -4.5 + step_z + walk_sway * 0.4, 5.8, 1.0, 6.0),
                ]
                add_loft(leg, sub=2, radial_n=16, mat="skin", ao_ends=(0.84, 0.98), cap_start=False)
                add_claws((leg[-1][0], leg[-1][1] + 0.5, leg[-1][2] - 4.0), (2.6, 0.0, 0.0), (0.0, 1.5, -5.8), r_base=1.6)

            ws = 0.38 if stage == 1 else (0.72 if stage == 2 else 1.02)
            for side in (-1.0, 1.0):
                add_dragon_wing(
                    (side * 11.0, -8.5, 2.0, 4.0 * ws + 1.0, 1.0, 4.0 * ws + 1.0),
                    (side * 28.0 * ws, -25.0 * ws + wing_flap * 0.3, 10.0, 3.2 * ws + 0.8, 1.0, 3.2 * ws + 0.8),
                    (side * 48.0 * ws, -48.0 * ws + wing_flap * 0.6, 14.0, 2.8 * ws + 0.6, 1.0, 2.8 * ws + 0.6),
                    (side * 94.0 * ws, -28.0 * ws + wing_flap, 26.0, 1.1, 1.0, 1.1),
                    (side * 74.0 * ws, -2.0 * ws + wing_flap * 0.7, 24.0, 1.0, 1.0, 1.0),
                    (side * 45.0 * ws, 10.0 * ws + wing_flap * 0.4, 18.0, 0.9, 1.0, 0.9),
                    (side * 13.0, 12.0, 6.0),
                    side, outer_mat="dark_tip" if stage >= 2 else "skin"
                )

        if stage >= 2:
            vfx_count = 2 if stage == 2 else 3
            for idx in range(vfx_count):
                ang = anim_time * 1.9 + idx * (2.0 * math.pi / vfx_count)
                ox_3d = math.cos(ang) * (72.0 + stage * 6.0)
                oz_3d = math.sin(ang) * (72.0 + stage * 6.0)
                oy_3d = -8.0 + math.sin(anim_time * 3.2 + idx * 1.3) * 14.0
                if element == "Mộc":
                    add_orb((ox_3d, oy_3d, oz_3d), 2.3 + stage * 0.3, c_horn, (255, 230, 242))
                else:
                    add_orb((ox_3d, oy_3d, oz_3d), 2.5 + stage * 0.3, c_glow, (255, 252, 235))

        # ==================== Z-SORTED VERTEX-NORMAL SHADING & SUBTLE ORGANIC MICRO-GRAIN ====================
        draw_list = []
        for f_verts, vn_world, mat_tag, ao_v in all_faces:
            tvs = [rot_pt(*v) for v in f_verts]
            ax, ay, az = tvs[1][0] - tvs[0][0], tvs[1][1] - tvs[0][1], tvs[1][2] - tvs[0][2]
            bx, by, bz = tvs[2][0] - tvs[0][0], tvs[2][1] - tvs[0][1], tvs[2][2] - tvs[0][2]
            fnz = ax * by - ay * bx
            two_sided = (mat_tag == "wing_2s")
            if not two_sided and fnz > 0.10:
                continue

            nx, ny, nz = rot_pt(*vn_world)
            if two_sided and nz > 0.0:
                nx, ny, nz = -nx, -ny, -nz

            base_c, dark_c, sss_c, rim_c, spec_c, rough, met, sss_k = MAT_BRDF.get(mat_tag, MAT_BRDF["skin"])
            rgba = cls._shade_pbr(nx, ny, nz, vn_world, mat_tag, base_c, dark_c, sss_c, rim_c, spec_c, roughness=rough, metalness=met, sss_amt=sss_k, ao=ao_v)

            pts_2d, z_sum = [], 0.0
            for x1, y2, z2 in tvs:
                persp = cam_dist / max(120.0, cam_dist + z2)
                pts_2d.append(((box_half + x1 * stage_scale * persp) * ss, (box_half + y2 * stage_scale * persp) * ss))
                z_sum += z2
            draw_list.append((z_sum / len(tvs), pts_2d, rgba))

        draw_list.sort(key=lambda item: item[0], reverse=True)
        mesh_canv = Image.new("RGBA", (ss_w, ss_h), (0, 0, 0, 0))
        dm = ImageDraw.Draw(mesh_canv)
        for _, pts_2d, rgba in draw_list:
            dm.polygon(pts_2d, fill=rgba, outline=rgba)

        # Clipped Smooth-Phong blend (zero mud blur!) + subtle fine organic stipple grain (26%)
        alpha_m = mesh_canv.split()[3]
        rgb_raw = mesh_canv.convert("RGB")
        rgb_phong = Image.blend(rgb_raw, rgb_raw.filter(ImageFilter.GaussianBlur(1.20)), 0.70)

        tex_rgb = cls._get_material_tex(skin_tex)
        t_crop = tex_rgb.crop((0, 0, ss_w, ss_h)) if (ss_w <= 640 and ss_h <= 640) else tex_rgb.resize((ss_w, ss_h), Image.Resampling.BILINEAR)
        grained = Image.blend(rgb_phong, ImageChops.soft_light(rgb_phong, t_crop), 0.26)

        canvas = grained.convert("RGBA")
        canvas.putalpha(alpha_m)

        if c_rim is not None:
            rim_a = alpha_m.filter(ImageFilter.GaussianBlur(0.70)).point(lambda a: min(160, int(a * 0.85)) if a > 24 else 0)
            rim_im = Image.new("RGBA", (ss_w, ss_h), (*c_rim, 255))
            rim_im.putalpha(rim_a)
            rim_im.alpha_composite(canvas)
            canvas = rim_im

        vfx_queue.sort(key=lambda item: item[0], reverse=True)
        back_vfx = [it for it in vfx_queue if it[0] > 14.0 and it[1] in ("glow_orb", "poly_raw")]
        front_vfx = [it for it in vfx_queue if it not in back_vfx]

        def _safe_comp_onto(dst_im, src_im, px, py):
            sw, sh = src_im.size
            sx0, sy0 = max(0, -px), max(0, -py)
            sx1, sy1 = min(sw, ss_w - px), min(sh, ss_h - py)
            if sx1 > sx0 and sy1 > sy0:
                dx, dy = max(0, px), max(0, py)
                patch = src_im if (sx0 == 0 and sy0 == 0 and sx1 == sw and sy1 == sh) else src_im.crop((sx0, sy0, sx1, sy1))
                dst_im.alpha_composite(patch, (dx, dy))

        def _render_vfx_list(target_im, items):
            d_t = ImageDraw.Draw(target_im)
            for _, kind, payload in items:
                if kind == "eye":
                    eye_im, ex_p, ey_p = payload
                    _safe_comp_onto(target_im, eye_im, ex_p, ey_p)
                elif kind == "dot":
                    sx, sy, sr, col_d = payload
                    d_t.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(*col_d, 255))
                elif kind == "poly_raw":
                    pts_r, fill_r, out_r = payload
                    if len(pts_r) >= 3:
                        d_t.polygon(pts_r, fill=fill_r, outline=out_r)
                elif kind == "glow_orb":
                    sx, sy, sr, col_outer, col_core = payload
                    sr_i = max(2, int(round(sr)))
                    orb_key = (sr_i, col_outer, col_core)
                    orb_im = cls._orb_pil_cache.get(orb_key)
                    if orb_im is None:
                        if len(cls._orb_pil_cache) > 120:
                            cls._orb_pil_cache.clear()
                        pad_o = sr_i + 6
                        dim = pad_o * 2
                        orb_im = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
                        do = ImageDraw.Draw(orb_im)
                        do.ellipse([pad_o - sr_i, pad_o - sr_i, pad_o + sr_i, pad_o + sr_i], fill=(*col_outer, 195))
                        rc_in = max(1, int(round(sr_i * 0.54)))
                        do.ellipse([pad_o - rc_in, pad_o - rc_in, pad_o + rc_in, pad_o + rc_in], fill=(*col_core, 250))
                        orb_im = orb_im.filter(ImageFilter.GaussianBlur(max(1.2, sr_i * 0.28)))
                        cls._orb_pil_cache[orb_key] = orb_im
                    _safe_comp_onto(target_im, orb_im, int(round(sx - orb_im.width * 0.5)), int(round(sy - orb_im.height * 0.5)))

        if back_vfx:
            scene_canv = Image.new("RGBA", (ss_w, ss_h), (0, 0, 0, 0))
            _render_vfx_list(scene_canv, back_vfx)
            scene_canv.alpha_composite(canvas)
            canvas = scene_canv

        _render_vfx_list(canvas, front_vfx)

        final_im = canvas.resize((bw, bh), Image.Resampling.LANCZOS) if ss > 1.01 else canvas
        pyg_surf = pygame.image.frombuffer(final_im.tobytes(), (bw, bh), "RGBA")
        if not is_hit:
            if len(cls._pose_cache) > 96:
                cls._pose_cache.clear()
            cls._pose_cache[pose_key] = pyg_surf
        surface.blit(pyg_surf, (int(round(off_x)), int(round(off_y))))
