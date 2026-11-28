import sys
import os
import time
import math
import random
import pygame

from models import (
    Beast, FarmPlot, CROPS_DATA, TYPE_CHART, ELEMENT_COLORS, DUNGEON_STAGES,
    ALL_SKILLS, ALL_SKILLS_DICT, EVOLUTION_DATA, Skill, ABYSS_STAGE
)
from graphics import (
    BeastRenderer, Particle, ShockwaveRing, FloatingText, FontCache, AmbientSpore, UIRenderer, ImageLoader, CombatProjectile, IconRenderer,
    COLOR_BG_DARK, COLOR_BG_LIGHT, COLOR_PANEL, COLOR_PANEL_HOVER, COLOR_PANEL_LIGHT,
    COLOR_BORDER, COLOR_BORDER_GLOW, COLOR_TEXT_WHITE, COLOR_TEXT_MUTED,
    COLOR_GOLD, COLOR_HP_GREEN, COLOR_HP_GREEN_DARK, COLOR_HP_RED, COLOR_HP_RED_DARK,
    COLOR_MP_BLUE, COLOR_MP_BLUE_DARK, COLOR_EXP_PURPLE
)
from sound_gen import SoundManager
from save_manager import save_game, load_game, get_default_data, SAVE_FILE
from worldmap import WorldMap, WORLD_W, WORLD_H, SPAWN as WORLD_SPAWN, dist_to_path, ELDER_POS, FRAGMENT_POS
from story import STORY_SCRIPTS, CHAPTER_OBJECTIVES, elder_dialogue

SCREEN_WIDTH = 1140
SCREEN_HEIGHT = 740
FPS = 60

REWARD_ITEM_LABELS = {
    "seed_fire": "Hạt Ớt Hỏa Diệm",
    "seed_water": "Hạt Dưa Băng Thanh",
    "seed_wood": "Hạt Mộc Linh",
    "seed_thunder": "Hạt Ngô Sấm Sét",
    "seed_golden": "Hạt Táo Vàng Thần Kỳ",
    "scroll_lightning": "Bí Kíp Lôi Đình Vạn Quân",
    "scroll_fire_dragon": "Bí Kíp Hỏa Long Nộ Tuyệt Diệt",
    "scroll_dark_dragon": "Bí Kíp Ma Long Diệt Thế",
    "mystery_egg": "Trứng Thú Bí Ẩn",
    "egg_thunder": "Trứng Lôi Thần",
    "egg_golden": "Trứng Hắc Long Hoàng Kim",
    "egg_light": "Trứng Thái Dương",
    "potion_heal": "Bình Hồi Máu",
    "potion_mana": "Bình Hồi Mana",
}

MYTHIC_SCROLL_SKILLS = {
    "scroll_lightning": "Lôi Đình Vạn Quân",
    "scroll_fire_dragon": "Hỏa Long Nộ Tuyệt Diệt",
    "scroll_dark_dragon": "Ma Long Diệt Thế",
}

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Nông Trại Chiến Thú - Beast Farm & Arena")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_cache = FontCache()
        self.sound = SoundManager()
        self.img_loader = ImageLoader()

        # Load game data
        self.data = load_game()
        self.gold = self.data["gold"]
        self.beasts = self.data["beasts"]
        self.active_beast_idx = self.data["active_beast_idx"]
        self.plots = self.data["plots"]
        self.inventory = self.data["inventory"]
        self.max_unlocked_stage = self.data["max_unlocked_stage"]
        self.player_gender = self.data.get("player_gender") or "nam"

        # World map (free-roam story mode)
        self.world = None
        self._minimap = None
        self.wx, self.wy = float(WORLD_SPAWN[0]), float(WORLD_SPAWN[1])
        self.wdir = "down"
        self.wmoving = False
        self.wbob = 0.0
        self.wtrail = []
        self.world_near = None
        self.battle_return = "ARENA_SELECT"
        self._hero_cache = {}
        self._char_rects = {}

        # Story dialogue + wild encounters
        self.story_seen = set(self.data.get("story_seen") or [])
        self.dlg_lines = None
        self.dlg_idx = 0
        self.dlg_chars = 0.0
        self.dlg_action = None
        self.pending_outro = None
        self.wild_battle = False
        self.wild_rewards = (0, 0)
        self.enc_cooldown = 0.0

        # Post-game open world (after chapter 8)
        self.seal_fragments = set(self.data.get("seal_fragments") or [])
        self.abyss_cleared = bool(self.data.get("abyss_cleared"))
        self.abyss_battle = False

        # Ensure all beasts have stage attribute
        for b in self.beasts:
            if not hasattr(b, "stage"):
                b.stage = 1

        # Game state: "MENU", "FARM", "SANCTUARY", "ARENA_SELECT", "BATTLE", "SHOP"
        self.state = "MENU"
        self.mouse_pos = (0, 0)
        self.show_guide = False
        self.confirm_new_game = False
        self.battle_speed = 1
        self.saved_timer = 0.0
        self.is_fullscreen = False
        self._menu_rects = {}
        self._confirm_rects = {}
        
        # Modals
        self.show_skill_modal = False
        self.sell_pet_modal_idx = None # Index of pet pending sell confirmation
        
        # Farm selection
        self.selected_tool = "water"
        
        # Battle state
        self.current_stage = 1
        self.battle_enemy = None
        self.battle_turn = "player"
        self.battle_log = ["Trận đấu bắt đầu! Hãy chọn chiêu thức chiến thuật."]
        self.battle_action_timer = 0.0
        self.player_defending = False
        self.enemy_defending = False
        self.screen_shake = 0.0
        self.player_hit_anim = 0.0
        self.enemy_hit_anim = 0.0
        self.battle_result = None
        self.hit_flash = 0.0
        self.hit_flash_color = (255, 255, 255)
        self._hp_disp = {}
        self.hit_stop = 0.0
        self.battle_intro = 0.0
        self._fade_timer = 0.0
        self._last_state = self.state

        # Visual Effects & Pagination State
        self.particles = []
        self.shockwaves = []
        self.projectiles = []
        self.floating_texts = []
        self.ambient_spores = [AmbientSpore(SCREEN_WIDTH, SCREEN_HEIGHT) for _ in range(25)]
        self.anim_time = 0.0
        self.pet_hop_timer = 0.0
        self.farm_pet_x = 980
        self.farm_pet_y = 475
        self.sanctuary_page = 0
        self.skill_modal_page = 0
        self.frozen_turn_timer = 0.0
        self.last_battle_reward_label = ""

        # Egg Hatching Animation State
        self.hatching_egg = None
        self.hatching_timer = 0.0
        self.hatched_beast = None

        # Farm Elemental Passive Timers
        self.farm_water_timer = 0.0
        self.farm_dark_timer = 0.0


        # Sanctuary notification
        self.sanctuary_msg = "Kho Pet & Huấn Luyện: Bạn có thể Tiến Hóa, Đổi Chiêu hoặc Bán Thú lấy Vàng!"

        # Notification toast
        self.toast_msg = ""
        self.toast_timer = 0.0

        # Start Farm BGM
        self.sound.play_bgm("farm")

    def active_beast(self):
        if 0 <= self.active_beast_idx < len(self.beasts):
            return self.beasts[self.active_beast_idx]
        if self.beasts:
            return self.beasts[0]
        starter = Beast("Hỏa Long Con", "Hỏa Long", "Hỏa", level=1, stage=1)
        self.beasts.append(starter)
        return starter

    def show_toast(self, msg):
        self.toast_msg = msg
        self.toast_timer = 2.5

    def add_floating_text(self, text, x, y, color=(255, 255, 255), size=24, is_crit=False):
        self.floating_texts.append(FloatingText(text, x, y, color, size, is_crit))

    def spawn_particles(self, x, y, color, count=12, speed=2.5, shape="circle"):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            spd = random.uniform(0.8, speed)
            vx = math.cos(angle) * spd
            vy = math.sin(angle) * spd
            size = random.uniform(3, 7)
            lifespan = random.uniform(0.4, 0.8)
            self.particles.append(Particle(x, y, vx, vy, color, size, lifespan, shape))

    def trigger_shake(self, intensity=6.0):
        self.screen_shake = intensity

    def trigger_hit_flash(self, color=(255, 255, 255), duration=0.16):
        self.hit_flash = max(self.hit_flash, duration)
        self.hit_flash_color = color

    def _display_hp(self, beast):
        """Smoothed HP value for the bar, so health drains instead of teleporting."""
        return self._hp_disp.get(id(beast), float(beast.hp))

    def save(self):
        self.data["gold"] = self.gold
        self.data["player_gender"] = self.player_gender
        self.data["story_seen"] = sorted(self.story_seen)
        self.data["seal_fragments"] = sorted(self.seal_fragments)
        self.data["abyss_cleared"] = self.abyss_cleared
        self.data["beasts"] = self.beasts
        self.data["active_beast_idx"] = self.active_beast_idx
        self.data["plots"] = self.plots
        self.data["inventory"] = self.inventory
        self.data["max_unlocked_stage"] = self.max_unlocked_stage
        save_game(self.data)
        self.saved_timer = 2.5
        self.show_toast("Đã lưu tiến trình thành công!")
        self.sound.play("click")

    def autosave(self):
        """Silent save after big moments (evolution), with a small on-screen tick."""
        self.data["gold"] = self.gold
        self.data["beasts"] = self.beasts
        self.data["active_beast_idx"] = self.active_beast_idx
        self.data["plots"] = self.plots
        self.data["inventory"] = self.inventory
        self.data["player_gender"] = self.player_gender
        self.data["story_seen"] = sorted(self.story_seen)
        self.data["seal_fragments"] = sorted(self.seal_fragments)
        self.data["abyss_cleared"] = self.abyss_cleared
        self.data["max_unlocked_stage"] = self.max_unlocked_stage
        if save_game(self.data):
            self.saved_timer = 2.5

    def has_save(self):
        return os.path.exists(SAVE_FILE)

    def start_new_game(self):
        self.data = get_default_data()
        self.gold = self.data["gold"]
        self.beasts = self.data["beasts"]
        self.active_beast_idx = self.data["active_beast_idx"]
        self.plots = self.data["plots"]
        self.inventory = self.data["inventory"]
        self.max_unlocked_stage = self.data["max_unlocked_stage"]
        for b in self.beasts:
            if not hasattr(b, "stage"):
                b.stage = 1
        self.battle_enemy = None
        self.battle_result = None
        self.confirm_new_game = False
        self.player_gender = "nam"
        self.story_seen = set()
        self.pending_outro = None
        self.wild_battle = False
        self.seal_fragments = set()
        self.abyss_cleared = False
        self.abyss_battle = False
        self.wx, self.wy = float(WORLD_SPAWN[0]), float(WORLD_SPAWN[1])
        self.wtrail = []
        self.wdir = "down"
        self.state = "CHAR_SELECT"
        self.sound.play_bgm("farm")
        self.autosave()
        self.show_toast("Hãy chọn nhân vật của bạn!")

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            # Hit-stop: on a crit the whole world slows to a crawl for a beat
            if self.hit_stop > 0:
                self.hit_stop -= dt
                dt *= 0.07
            if self.state == "BATTLE" and self.battle_speed == 2:
                dt *= 2.0
            if self.saved_timer > 0:
                self.saved_timer = max(0.0, self.saved_timer - dt)
            if self.battle_intro > 0:
                self.battle_intro = max(0.0, self.battle_intro - dt)
            if self.state != self._last_state:
                self._last_state = self.state
                self._fade_timer = 0.28
            if self._fade_timer > 0:
                self._fade_timer = max(0.0, self._fade_timer - dt)
            self.anim_time += dt
            self.mouse_pos = pygame.mouse.get_pos()

            if self.screen_shake > 0:
                self.screen_shake = max(0.0, self.screen_shake - dt * 15)

            if self.player_hit_anim > 0:
                self.player_hit_anim = max(0.0, self.player_hit_anim - dt)
            if self.enemy_hit_anim > 0:
                self.enemy_hit_anim = max(0.0, self.enemy_hit_anim - dt)
            if self.hit_flash > 0:
                self.hit_flash = max(0.0, self.hit_flash - dt)

            # Smooth HP bars + ambient elemental embers while in battle
            if self.state == "BATTLE" and self.battle_enemy is not None:
                for _beast in (self.active_beast(), self.battle_enemy):
                    _key = id(_beast)
                    _cur = self._hp_disp.get(_key, float(_beast.hp))
                    _diff = float(_beast.hp) - _cur
                    _cur += _diff * min(1.0, dt * 6.0) if abs(_diff) > 0.5 else float(_beast.hp)
                    self._hp_disp[_key] = _cur
                if random.random() < dt * 7.0:
                    _src = random.choice([(310, 390), (830, 390)])
                    _elem = self.active_beast().element if _src[0] < 500 else self.battle_enemy.element
                    _col = ELEMENT_COLORS.get(_elem, (255, 200, 90))
                    self.spawn_particles(_src[0] + random.uniform(-70, 70), _src[1], _col, count=1, speed=0.7)
                # Victory confetti rain while the result modal is up
                if self.battle_result == "win" and random.random() < dt * 22.0:
                    _ccol = random.choice([COLOR_GOLD, (255, 120, 180), (110, 220, 255), (130, 255, 160)])
                    self.spawn_particles(random.uniform(80, SCREEN_WIDTH - 80), 150, _ccol, count=3, speed=1.1, shape="spark")

            if self.pet_hop_timer > 0:
                self.pet_hop_timer = max(0.0, self.pet_hop_timer - dt)

            if self.toast_timer > 0:
                self.toast_timer -= dt

            for plot in self.plots:
                plot.update(dt)

            for spore in self.ambient_spores:
                spore.update(dt)

            if self.state == "WORLD":
                self.update_world(dt)

            if self.state == "DIALOGUE" and self.dlg_lines:
                self.dlg_chars += dt * 52.0

            self.particles = [p for p in self.particles if p.update(dt)]
            self.shockwaves = [sw for sw in self.shockwaves if sw.update(dt)]
            self.projectiles = [p for p in self.projectiles if p.update(dt)]
            self.floating_texts = [ft for ft in self.floating_texts if ft.update(dt)]

            # Farm Pet Elemental Passive Buffs & Smooth 3D Roaming
            if self.state == "FARM":
                tx = getattr(self, "farm_pet_target_x", self.farm_pet_x)
                ty = getattr(self, "farm_pet_target_y", self.farm_pet_y)
                self.farm_pet_x += (tx - self.farm_pet_x) * min(1.0, dt * 4.2)
                self.farm_pet_y += (ty - self.farm_pet_y) * min(1.0, dt * 4.2)

                active_pet = self.active_beast()
                if active_pet.element == "Thủy":
                    self.farm_water_timer += dt
                    if self.farm_water_timer >= 22.0:
                        self.farm_water_timer = 0.0
                        w_count = 0
                        for p in self.plots:
                            if p.state == "growing" and not p.watered:
                                p.water()
                                w_count += 1
                        if w_count > 0:
                            self.sound.play("water")
                            self.spawn_particles(self.farm_pet_x, self.farm_pet_y - 20, (80, 200, 255), count=25)
                            self.show_toast(f"{active_pet.name} gọi mưa tưới ẩm {w_count} ô đất!")
                            self.add_floating_text("MƯA RÀO THỦY THẦN!", self.farm_pet_x, self.farm_pet_y - 60, (100, 210, 255), 22)
                
                elif active_pet.element == "Bóng Tối":
                    self.farm_dark_timer += dt
                    if self.farm_dark_timer >= 40.0:
                        self.farm_dark_timer = 0.0
                        bonus_gold = random.randint(20, 50)
                        self.gold += bonus_gold
                        self.sound.play("harvest")
                        self.spawn_particles(self.farm_pet_x, self.farm_pet_y - 20, COLOR_GOLD, count=22, shape="spark")
                        self.show_toast(f"{active_pet.name} nhặt được +{bonus_gold} Vàng từ hư không!")
                        self.add_floating_text(f"+{bonus_gold} Vàng!", self.farm_pet_x, self.farm_pet_y - 60, COLOR_GOLD, 22)

                elif active_pet.element == "Hỏa":
                    # Cây phát triển nhanh hơn 25% và chuyển sang chín chuẩn xác
                    for plot in self.plots:
                        if plot.state == "growing":
                            plot.update(dt * 0.25)

            # Egg Hatching Timer
            if self.hatching_egg and self.hatching_timer > 0:
                self.hatching_timer -= dt
                if self.hatching_timer <= 0.6 and not self.hatched_beast:
                    self.perform_egg_hatch()

            # Real-time 360° 3D Turntable Rotation for 3D Beasts
            if BeastRenderer._auto_rotate and self.state in ("SANCTUARY", "FARM"):
                BeastRenderer._global_yaw_offset = (BeastRenderer._global_yaw_offset + dt * 0.68) % (math.pi * 2.0)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.save()
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)
                elif event.type == pygame.MOUSEWHEEL:
                    self.handle_mousewheel(event.y)
                elif event.type == pygame.KEYDOWN:
                    self.handle_keydown(event.key)
                elif event.type == pygame.MOUSEMOTION:
                    self.mouse_pos = event.pos
                    if (event.buttons[0] or event.buttons[2]) and self.state in ("SANCTUARY", "FARM"):
                        BeastRenderer._global_yaw_offset = (BeastRenderer._global_yaw_offset + event.rel[0] * 0.018) % (math.pi * 2.0)

            if self.state == "BATTLE":
                self.update_battle(dt)

            self.draw()

        pygame.quit()
        sys.exit()

    def _quick_harvest_all(self):
        """Harvest every ready crop plot and emit shared audio/visual feedback."""
        count = 0
        for plot in self.plots:
            if plot.state == "ready":
                item = plot.harvest()
                if item:
                    self.inventory[item] = self.inventory.get(item, 0) + 1
                    count += 1
        if count > 0:
            self.sound.play("harvest")
            self.show_toast(f"Đã gặt nhanh {count} ô nông sản thành công!")
            self.spawn_particles(1010, 118, COLOR_GOLD, count=25, shape="spark")
        else:
            self.show_toast("Chưa có cây nào chín để gặt!")

    def handle_mousewheel(self, scroll_y):
        """Scroll pagination pages cleanly inside Sanctuary and Skill Modal."""
        step = -1 if scroll_y > 0 else 1
        if self.show_skill_modal:
            beast = self.active_beast()
            max_page = max(0, (len(beast.learned_skills) - 1) // 8)
            self.skill_modal_page = max(0, min(max_page, self.skill_modal_page + step))
        elif self.state == "SANCTUARY" and self.sell_pet_modal_idx is None and self.hatching_egg is None:
            max_page = max(0, (len(self.beasts) - 1) // 6)
            self.sanctuary_page = max(0, min(max_page, self.sanctuary_page + step))

    def handle_keydown(self, key):
        """Support intuitive keyboard shortcuts across modals, farm, sanctuary, and battle."""
        if key == pygame.K_F11:
            self.is_fullscreen = not self.is_fullscreen
            flags = pygame.FULLSCREEN if self.is_fullscreen else 0
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
            self.show_toast("Đã bật toàn màn hình (F11 để tắt)" if self.is_fullscreen else "Đã tắt toàn màn hình")
            return
        if key in (pygame.K_h, pygame.K_F1):
            self.show_guide = not self.show_guide
            self.sound.play("click")
            return
        if key == pygame.K_m and self.state in ("FARM", "SANCTUARY", "ARENA_SELECT", "SHOP"):
            self.state = "WORLD"
            self.sound.play("click")
            return
        if key == pygame.K_q and self.state == "WORLD":
            self.state = "QUESTS"
            self.sound.play("click")
            return
        if self.state == "QUESTS" and key in (pygame.K_q, pygame.K_ESCAPE, pygame.K_e, pygame.K_RETURN):
            self.state = "WORLD"
            self.sound.play("click")
            return
        if key == pygame.K_e and self.state == "WORLD":
            self.world_interact()
            return
        if self.state == "DIALOGUE" and key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
            self.advance_dialogue()
            return
        if key == pygame.K_ESCAPE:
            if self.show_guide:
                self.show_guide = False
                self.sound.play("click")
                return
            if self.confirm_new_game:
                self.confirm_new_game = False
                self.sound.play("click")
                return
            if self.show_skill_modal:
                self.show_skill_modal = False
                self.sound.play("click")
            elif self.sell_pet_modal_idx is not None:
                self.sell_pet_modal_idx = None
                self.sound.play("click")
            elif self.hatching_egg is not None and self.hatched_beast is not None:
                self.hatching_egg = None
                self.hatched_beast = None
                self.sound.play("click")
            return

        if self.show_skill_modal or self.sell_pet_modal_idx is not None or self.hatching_egg is not None:
            return

        if self.state == "FARM" and key == pygame.K_SPACE:
            self._quick_harvest_all()
        elif self.state == "BATTLE":
            if self.battle_result is not None or self.battle_turn != "player" or len(self.projectiles) > 0:
                return
            beast = self.active_beast()
            if beast.is_frozen:
                return
            slot_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]
            if key in slot_keys:
                idx = slot_keys.index(key)
                if idx < len(beast.skills):
                    skill = beast.skills[idx]
                    if beast.mp >= skill.mp_cost:
                        self.execute_player_skill(skill)
                    else:
                        self.show_toast("Không đủ Mana MP để thi triển chiêu này!")
                        self.sound.play("click")
            elif key == pygame.K_d:
                self.execute_player_defend()

    # ==================== INPUT / CLICK HANDLING ====================
    def handle_click(self, pos):
        x, y = pos

        # Guide overlay swallows clicks (click anywhere to close)
        if self.show_guide:
            self.show_guide = False
            self.sound.play("click")
            return

        # Quest log closes on any click
        if self.state == "QUESTS":
            self.state = "WORLD"
            self.sound.play("click")
            return

        # New-game confirmation modal
        if self.confirm_new_game:
            yes = self._confirm_rects.get("yes")
            no = self._confirm_rects.get("no")
            if yes and yes[0] <= x <= yes[0] + yes[2] and yes[1] <= y <= yes[1] + yes[3]:
                self.start_new_game()
                self.sound.play("win")
            elif no and no[0] <= x <= no[0] + no[2] and no[1] <= y <= no[1] + no[3]:
                self.confirm_new_game = False
                self.sound.play("click")
            return

        # Main menu has its own buttons and no top bar
        if self.state == "MENU":
            self.handle_menu_click(x, y)
            return

        # Character select has its own cards
        if self.state == "CHAR_SELECT":
            self.handle_char_select_click(x, y)
            return

        # Dialogue swallows clicks (advance text)
        if self.state == "DIALOGUE":
            self.advance_dialogue()
            return

        # "Out to world map" button on the hub screens
        if self.state in ("FARM", "SANCTUARY", "ARENA_SELECT", "SHOP"):
            if 946 <= x <= 1120 and 672 <= y <= 718:
                self.state = "WORLD"
                self.sound.play_bgm("farm")
                self.sound.play("click")
                return

        # If Hatching Modal is active
        if self.hatching_egg is not None:
            if self.hatched_beast is None:
                self.hatching_timer = 0.0
                self.perform_egg_hatch()
            else:
                self.hatching_egg = None
                self.hatched_beast = None
                self.sound.play("click")
            return

        # If Sell Confirmation Modal is active
        if self.sell_pet_modal_idx is not None:
            self.handle_sell_modal_click(x, y)
            return

        # If Skill Customization Modal is open
        if self.show_skill_modal:
            self.handle_skill_modal_click(x, y)
            return

        # Top navigation bar tabs (synchronized 100% with draw_top_bar)
        if 14 <= y <= 62:
            tab_targets = [
                (30, 165, "FARM"),
                (175, 360, "SANCTUARY"),
                (370, 515, "ARENA_SELECT"),
                (525, 655, "SHOP"),
            ]
            for x0, x1, target_state in tab_targets:
                if x0 <= x <= x1:
                    self.state = target_state
                    self.projectiles.clear()
                    self.shockwaves.clear()
                    self.sound.play_bgm("farm")
                    self.sound.play("click")
                    return
            # Toggle Music Button
            if 665 <= x <= 790:
                is_on = self.sound.toggle_music()
                if is_on:
                    bgm = "battle" if self.state == "BATTLE" else "farm"
                    self.sound.play_bgm(bgm)
                    self.show_toast("Đã BẬT nhạc nền!")
                else:
                    self.show_toast("Đã TẮT nhạc nền.")
                self.sound.play("click")
                return
            # Save Button
            elif 980 <= x <= 1110:
                self.save()
                return

        if self.state == "FARM":
            self.handle_farm_click(x, y)
        elif self.state == "SANCTUARY":
            self.handle_sanctuary_click(x, y)
        elif self.state == "ARENA_SELECT":
            self.handle_arena_select_click(x, y)
        elif self.state == "BATTLE":
            self.handle_battle_click(x, y)
        elif self.state == "SHOP":
            self.handle_shop_click(x, y)

    # ---------------- MAIN MENU / GUIDE ----------------
    def handle_menu_click(self, x, y):
        for key, rect in self._menu_rects.items():
            if not (rect[0] <= x <= rect[0] + rect[2] and rect[1] <= y <= rect[1] + rect[3]):
                continue
            if key == "continue":
                if self.has_save():
                    if "intro0" in STORY_SCRIPTS and "intro0" not in self.story_seen:
                        self.start_dialogue("intro0", ("WORLD", None))
                    else:
                        self.state = "WORLD"
                    self.sound.play_bgm("farm")
                    self.sound.play("click")
                else:
                    self.show_toast("Chưa có dữ liệu đã lưu — hãy bắt đầu Chơi Mới!")
            elif key == "new":
                if self.has_save():
                    self.confirm_new_game = True
                    self.sound.play("click")
                else:
                    self.start_new_game()
                    self.sound.play("win")
            elif key == "guide":
                self.show_guide = True
                self.sound.play("click")
            elif key == "music":
                is_on = self.sound.toggle_music()
                if is_on:
                    self.sound.play_bgm("battle" if self.state == "BATTLE" else "farm")
                self.show_toast("Đã BẬT nhạc nền!" if is_on else "Đã TẮT nhạc nền.")
            elif key == "sfx":
                is_on = self.sound.toggle_sfx()
                self.show_toast("Đã BẬT hiệu ứng âm thanh!" if is_on else "Đã TẮT hiệu ứng âm thanh.")
                if is_on:
                    self.sound.play("click")
            elif key == "exit":
                self.autosave()
                pygame.quit()
                sys.exit(0)
            return

    def draw_menu(self):
        bg = self.img_loader.get("bg_farm")
        if bg:
            self.screen.blit(bg, (0, 0))
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 12, 24, 165))
        self.screen.blit(overlay, (0, 0))

        f_title = self.font_cache.get(54, bold=True)
        f_sub = self.font_cache.get(19, bold=True)
        title = "NÔNG TRẠI CHIẾN THÚ"
        t_sh = f_title.render(title, True, (5, 6, 12))
        t_fg = f_title.render(title, True, COLOR_GOLD)
        tx = (SCREEN_WIDTH - t_fg.get_width()) // 2
        self.screen.blit(t_sh, (tx + 3, 74))
        self.screen.blit(t_fg, (tx, 70))
        sub = f_sub.render("Beast Farm & Arena — Trồng linh quả, nuôi linh thú, chinh phục đấu trường!", True, COLOR_TEXT_WHITE)
        self.screen.blit(sub, ((SCREEN_WIDTH - sub.get_width()) // 2, 142))

        # Showcase the player's lead beast on the right
        try:
            BeastRenderer.draw_beast(
                self.screen, self.active_beast(), 862, 408, scale=1.55,
                anim_time=self.anim_time, img_loader=self.img_loader, is_player=True
            )
        except Exception:
            pass

        has = self.has_save()
        items = [
            ("continue", "Chơi Tiếp" if has else "Chơi Tiếp (chưa có save)", (36, 122, 72) if has else (52, 58, 72), COLOR_HP_GREEN if has else (95, 105, 125)),
            ("new", "Chơi Mới", (200, 138, 24), COLOR_GOLD),
            ("guide", "Hướng Dẫn Chơi", (36, 78, 128), (90, 175, 245)),
            ("music", f"Nhạc Nền: {'BẬT' if self.sound.music_enabled else 'TẮT'}", (36, 56, 92), (95, 185, 255)),
            ("sfx", f"Âm Thanh: {'BẬT' if self.sound.sfx_enabled else 'TẮT'}", (36, 56, 92), (95, 185, 255)),
            ("exit", "Thoát Game", (122, 38, 42), (230, 80, 85)),
        ]
        self._menu_rects = {}
        bx, by, bw, bh, gap = 110, 218, 420, 54, 13
        f_btn = self.font_cache.get(18, bold=True)
        mx, my = self.mouse_pos
        for i, (key, label, bgc, bdc) in enumerate(items):
            rect = (bx, by + i * (bh + gap), bw, bh)
            self._menu_rects[key] = rect
            is_hover = rect[0] <= mx <= rect[0] + bw and rect[1] <= my <= rect[1] + bh
            UIRenderer.draw_button(self.screen, rect, label, f_btn, is_hover=is_hover, bg_color=bgc, border_color=bdc, radius=12)

        f_hint = self.font_cache.get(14, bold=True)
        hint = "Phím tắt: 1–4 dùng chiêu • D phòng thủ • H hướng dẫn • F11 toàn màn hình • Space gặt nhanh"
        h_surf = f_hint.render(hint, True, COLOR_TEXT_MUTED)
        self.screen.blit(h_surf, ((SCREEN_WIDTH - h_surf.get_width()) // 2, SCREEN_HEIGHT - 38))

    def draw_guide_modal(self):
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 6, 14, 215))
        self.screen.blit(dim, (0, 0))
        mw, mh = 840, 570
        mx = (SCREEN_WIDTH - mw) // 2
        my = (SCREEN_HEIGHT - mh) // 2
        UIRenderer.draw_card(self.screen, (mx, my, mw, mh), is_active=True, active_border_color=COLOR_GOLD, radius=16)
        f_t = self.font_cache.get(26, bold=True)
        t = f_t.render("HƯỚNG DẪN CHƠI", True, COLOR_GOLD)
        self.screen.blit(t, (mx + (mw - t.get_width()) // 2, my + 24))
        lines = [
            ("Mục tiêu", "Trồng linh quả ở Nông Trại → cho linh thú ăn để mạnh lên → thắng 8 ải Đấu Trường."),
            ("Nông Trại", "Chọn hạt giống rồi nhấp ô đất để gieo, tưới nước cho cây lớn nhanh x3,"),
            ("", "cây chín thì nhấp để thu hoạch. Phím Space: gặt nhanh tất cả."),
            ("Kho Pet", "Cho ăn linh quả (+EXP & chỉ số), ấp trứng, tiến hóa khi đủ cấp, đổi bộ chiêu."),
            ("Đấu Trường", "Mỗi lượt chọn 1 trong 4 chiêu (phím 1–4), D để phòng thủ, dùng bình hồi máu/mana khi cần."),
            ("Khắc hệ x1.5", "Hỏa > Mộc > Thủy > Hỏa • Lôi mạnh với Thủy • Bóng Tối mạnh đều mọi hệ."),
            ("Trạng thái", "Cháy: mất HP mỗi lượt • Đóng Băng: mất lượt • Tê Liệt: giảm 40% sức mạnh."),
            ("Lưu game", "Game tự lưu khi thắng trận, ấp trứng, tiến hóa — hoặc bấm nút Lưu Game bất cứ lúc nào."),
            ("Phím tắt", "H: hướng dẫn • F11: toàn màn hình • Esc: đóng bảng • Trong trận có nút Tốc Độ x2."),
        ]
        f_h = self.font_cache.get(16, bold=True)
        f_b = self.font_cache.get(15)
        ly = my + 74
        for head, body in lines:
            if head:
                hs = f_h.render(head + ":", True, (140, 220, 255))
                self.screen.blit(hs, (mx + 36, ly))
                bs = f_b.render(body, True, COLOR_TEXT_WHITE)
                self.screen.blit(bs, (mx + 36 + 150, ly + 1))
            else:
                bs = f_b.render(body, True, COLOR_TEXT_WHITE)
                self.screen.blit(bs, (mx + 36 + 150, ly + 1))
            ly += 34
        f_c = self.font_cache.get(15, bold=True)
        close = f_c.render("— Nhấp chuột hoặc nhấn Esc / H để đóng —", True, COLOR_GOLD)
        self.screen.blit(close, (mx + (mw - close.get_width()) // 2, my + mh - 44))

    def draw_confirm_new_game(self):
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 6, 14, 200))
        self.screen.blit(dim, (0, 0))
        mw, mh = 540, 250
        mx = (SCREEN_WIDTH - mw) // 2
        my = (SCREEN_HEIGHT - mh) // 2
        UIRenderer.draw_card(self.screen, (mx, my, mw, mh), is_active=True, active_border_color=COLOR_HP_RED, radius=16)
        f_t = self.font_cache.get(22, bold=True)
        f_b = self.font_cache.get(16)
        t = f_t.render("BẮT ĐẦU CHƠI MỚI?", True, (255, 130, 130))
        self.screen.blit(t, (mx + (mw - t.get_width()) // 2, my + 30))
        b1 = f_b.render("Dữ liệu hiện tại (vàng, linh thú, ải đã mở) sẽ bị XÓA", True, COLOR_TEXT_WHITE)
        b2 = f_b.render("và thay bằng một hành trình mới từ đầu. Chắc chắn chứ?", True, COLOR_TEXT_WHITE)
        self.screen.blit(b1, (mx + (mw - b1.get_width()) // 2, my + 78))
        self.screen.blit(b2, (mx + (mw - b2.get_width()) // 2, my + 104))
        f_btn = self.font_cache.get(17, bold=True)
        yes = (mx + 60, my + 160, 180, 50)
        no = (mx + mw - 240, my + 160, 180, 50)
        self._confirm_rects = {"yes": yes, "no": no}
        m_pos = self.mouse_pos
        UIRenderer.draw_button(self.screen, yes, "Chơi Mới", f_btn, is_hover=(yes[0] <= m_pos[0] <= yes[0] + yes[2] and yes[1] <= m_pos[1] <= yes[1] + yes[3]), bg_color=(150, 45, 50), border_color=COLOR_HP_RED, radius=11)
        UIRenderer.draw_button(self.screen, no, "Thôi, Quay Lại", f_btn, is_hover=(no[0] <= m_pos[0] <= no[0] + no[2] and no[1] <= m_pos[1] <= no[1] + no[3]), bg_color=(36, 122, 72), border_color=COLOR_HP_GREEN, radius=11)

    # ---------------- SELL PET MODAL ----------------
    def handle_sell_modal_click(self, x, y):
        mw, mh = 490, 270
        mx = (SCREEN_WIDTH - mw) // 2
        my = (SCREEN_HEIGHT - mh) // 2

        # Confirm YES Button
        if mx + 60 <= x <= mx + 200 and my + 175 <= y <= my + 225:
            idx = self.sell_pet_modal_idx
            if 0 <= idx < len(self.beasts):
                if len(self.beasts) <= 1:
                    self.show_toast("Không thể bán thú cuối cùng! Bạn cần ít nhất 1 linh thú.")
                    self.sell_pet_modal_idx = None
                    return

                sold_beast = self.beasts[idx]
                sell_val = sold_beast.get_sell_value()
                self.gold += sell_val
                self.beasts.pop(idx)

                # Adjust active beast index and sanctuary pagination cleanly
                if self.active_beast_idx >= len(self.beasts):
                    self.active_beast_idx = len(self.beasts) - 1
                max_page = max(0, (len(self.beasts) - 1) // 6)
                self.sanctuary_page = min(self.sanctuary_page, max_page)

                self.sound.play("win")
                self.spawn_particles(SCREEN_WIDTH//2, SCREEN_HEIGHT//2, COLOR_GOLD, count=30, shape="spark")
                self.show_toast(f"Đã bán [{sold_beast.name}] nhận +{sell_val} Vàng!")
                self.sanctuary_msg = f"Đã bán {sold_beast.name} thành công. Nhận được {sell_val} Vàng!"

            self.sell_pet_modal_idx = None
            return

        # Cancel NO Button
        if mx + 280 <= x <= mx + 420 and my + 175 <= y <= my + 225:
            self.sell_pet_modal_idx = None
            self.sound.play("click")
            return

    # ---------------- SKILL MODAL ----------------
    def handle_skill_modal_click(self, x, y):
        mw, mh = 860, 580
        mx = (SCREEN_WIDTH - mw) // 2
        my = (SCREEN_HEIGHT - mh) // 2

        if mx + mw - 55 <= x <= mx + mw - 15 and my + 15 <= y <= my + 55:
            self.show_skill_modal = False
            self.sound.play("click")
            return

        if mx + (mw - 180)//2 <= x <= mx + (mw - 180)//2 + 180 and my + mh - 60 <= y <= my + mh - 15:
            self.show_skill_modal = False
            self.sound.play("win")
            self.show_toast("Đã cập nhật bộ chiêu thức xuất trận!")
            return

        beast = self.active_beast()
        total_pages = max(1, (len(beast.learned_skills) + 7) // 8)
        self.skill_modal_page = max(0, min(self.skill_modal_page, total_pages - 1))

        # Pool pagination controls matching draw_skill_modal
        if total_pages > 1:
            if mx + mw - 148 <= x <= mx + mw - 120 and my + 204 <= y <= my + 228:
                self.skill_modal_page = (self.skill_modal_page - 1) % total_pages
                self.sound.play("click")
                return
            if mx + mw - 63 <= x <= mx + mw - 35 and my + 204 <= y <= my + 228:
                self.skill_modal_page = (self.skill_modal_page + 1) % total_pages
                self.sound.play("click")
                return

        eq_start_x = mx + 35
        eq_y = my + 114
        slot_w = 185
        slot_h = 75
        for i, eq_skill in enumerate(beast.skills):
            sx = eq_start_x + i * (slot_w + 14)
            if sx <= x <= sx + slot_w and eq_y <= y <= eq_y + slot_h:
                if len(beast.skills) > 1:
                    beast.unequip_skill(eq_skill.name)
                    self.sound.play("equip")
                    self.show_toast(f"Đã tháo chiêu [{eq_skill.name}]")
                else:
                    self.show_toast("Phải giữ lại ít nhất 1 chiêu để chiến đấu!")
                return

        pool_start_x = mx + 35
        pool_start_y = my + 240
        card_w = 380
        card_h = 68
        gap_x = 18
        gap_y = 12
        p_start = self.skill_modal_page * 8

        for slot_i, l_skill in enumerate(beast.learned_skills[p_start:p_start + 8]):
            col = slot_i % 2
            row = slot_i // 2
            bx = pool_start_x + col * (card_w + gap_x)
            by = pool_start_y + row * (card_h + gap_y)

            if bx <= x <= bx + card_w and by <= y <= by + card_h:
                is_equipped = any(s.name == l_skill.name for s in beast.skills)
                if is_equipped:
                    if len(beast.skills) > 1:
                        beast.unequip_skill(l_skill.name)
                        self.sound.play("equip")
                        self.show_toast(f"Đã tháo chiêu [{l_skill.name}]")
                    else:
                        self.show_toast("Phải giữ lại ít nhất 1 chiêu!")
                else:
                    beast.equip_skill(l_skill.name)
                    self.sound.play("equip")
                    self.show_toast(f"Đã trang bị [{l_skill.name}]!")
                return

    # ---------------- FARM ----------------
    def handle_farm_click(self, x, y):
        # Click vào đối tượng Pet trong Nông trại để tương tác cưng nựng
        dist_pet = math.hypot(x - self.farm_pet_x, y - self.farm_pet_y)
        if dist_pet < 85:
            self.pet_hop_timer = 0.35
            self.sound.play("win")
            self.spawn_particles(self.farm_pet_x, self.farm_pet_y - 30, (255, 120, 180), count=25, shape="spark")
            pet = self.active_beast()
            h = pet.pet()
            self.add_floating_text(f"Cưng nựng! Thân thiết {h}%", self.farm_pet_x, self.farm_pet_y - 70, (255, 120, 180), 22)
            self.show_toast(f"Bạn cưng nựng {pet.name}! Độ thân thiết: {h}% (+12 EXP)")
            return

        tools = [
            ("water", "Bình Tưới"),
            ("harvest", "Liềm Thu Hoạch"),
            ("seed_fire", "Hạt Ớt Hỏa"),
            ("seed_water", "Hạt Dưa Băng"),
            ("seed_wood", "Hạt Mộc Linh"),
            ("seed_thunder", "Hạt Ngô Sét"),
            ("seed_golden", "Hạt Táo Vàng")
        ]
        
        tool_start_x = 40
        btn_w = 142
        btn_h = 58
        tool_y = 650
        for i, (tool_id, _) in enumerate(tools):
            bx = tool_start_x + i * (btn_w + 12)
            if bx <= x <= bx + btn_w and tool_y <= y <= tool_y + btn_h:
                self.selected_tool = tool_id
                self.sound.play("click")
                return

        if 920 <= x <= 1100 and 95 <= y <= 142:
            self._quick_harvest_all()
            return

        grid_start_x = 60
        grid_start_y = 165
        plot_w = 235
        plot_h = 205
        gap_x = 24
        gap_y = 24

        for i, plot in enumerate(self.plots):
            col = i % 4
            row = i // 4
            px = grid_start_x + col * (plot_w + gap_x)
            py = grid_start_y + row * (plot_h + gap_y)

            if px <= x <= px + plot_w and py <= y <= py + plot_h:
                self.interact_plot(plot, px + plot_w//2, py + plot_h//2)
                return

    def interact_plot(self, plot, cx, cy):
        tool = self.selected_tool
        # Move 3D companion pet toward the plot being tended!
        self.farm_pet_target_x = max(120, min(1020, cx + 65))
        self.farm_pet_target_y = max(220, min(540, cy + 15))
        self.pet_hop_timer = 0.30

        if tool == "harvest":
            if plot.state == "ready":
                crop_id = plot.harvest()
                if crop_id:
                    count_add = 1
                    pet = self.active_beast()
                    # Mộc Passive: 45% cơ hội nhân đôi nông sản thu hoạch
                    if pet.element == "Mộc" and random.random() < 0.45:
                        count_add = 2
                        self.add_floating_text("Mộc Linh Nhân Đôi! x2", cx, cy - 45, (120, 255, 140), 22)

                    self.inventory[crop_id] = self.inventory.get(crop_id, 0) + count_add
                    crop_name = CROPS_DATA.get("seed_" + crop_id.split("_")[1], {}).get("name", "Nông sản")

                    # Lôi Passive: +50% EXP khi thu hoạch
                    exp_gain = 15
                    if pet.element == "Lôi":
                        exp_gain = 25
                        self.add_floating_text("Lôi Gia Tốc +EXP!", cx, cy - 65, COLOR_GOLD, 20)
                    pet.add_exp(exp_gain)

                    self.show_toast(f"Thu hoạch được: +{count_add} {crop_name}!")
                    self.sound.play("harvest")
                    self.spawn_particles(cx, cy, COLOR_GOLD, count=22, shape="spark")
                    self.add_floating_text(f"+{count_add} {crop_name}", cx, cy - 25, COLOR_GOLD, 24)
            else:
                self.show_toast("Cây này chưa chín để thu hoạch!")
        elif tool == "water":
            if plot.state == "growing":
                if plot.water():
                    self.sound.play("water")
                    self.spawn_particles(cx, cy, (80, 185, 255), count=20)
                    self.add_floating_text("Tưới Nước! x3 Tốc Độ", cx, cy - 20, (110, 210, 255), 22)
                else:
                    self.show_toast("Ô đất này đã được tưới ẩm rồi!")
            elif plot.state == "empty":
                self.show_toast("Hãy gieo hạt trước khi tưới nước!")
        elif tool.startswith("seed_"):
            if plot.state == "empty":
                if self.inventory.get(tool, 0) > 0:
                    self.inventory[tool] -= 1
                    plot.plant(tool)
                    self.sound.play("plant")
                    self.spawn_particles(cx, cy, (140, 95, 55), count=14)
                    seed_name = CROPS_DATA[tool]["name"]
                    self.show_toast(f"Đã gieo {seed_name}! Hãy tưới nước để cây lớn nhanh.")
                else:
                    self.show_toast("Bạn đã hết hạt giống này! Hãy vào Cửa Hàng để mua thêm.")
            else:
                self.show_toast("Ô đất này đã có cây trồng rồi!")

    # ---------------- SANCTUARY (KHO PET & TIẾN HÓA & BÁN PET) ----------------
    def handle_sanctuary_click(self, x, y):
        # 1. Click on Pet Cards & Pagination in the Grid Storage (Left column)
        list_x = 40
        list_y = 156
        card_w = 460
        card_h = 77
        gap = 9
        total_pages = max(1, (len(self.beasts) + 5) // 6)
        self.sanctuary_page = max(0, min(self.sanctuary_page, total_pages - 1))

        if total_pages > 1:
            if list_x + 312 <= x <= list_x + 338 and list_y - 25 <= y <= list_y - 3:
                self.sanctuary_page = (self.sanctuary_page - 1) % total_pages
                self.sound.play("click")
                return
            if list_x + 434 <= x <= list_x + 460 and list_y - 25 <= y <= list_y - 3:
                self.sanctuary_page = (self.sanctuary_page + 1) % total_pages
                self.sound.play("click")
                return

        page_start = self.sanctuary_page * 6
        for slot_i, beast in enumerate(self.beasts[page_start:page_start + 6]):
            actual_idx = page_start + slot_i
            by = list_y + slot_i * (card_h + gap)
            
            # Button [♦ Ra Trận] inside card
            btn_active = (list_x + card_w - 170, by + 12, 85, 28)
            if btn_active[0] <= x <= btn_active[0] + btn_active[2] and btn_active[1] <= y <= btn_active[1] + btn_active[3]:
                self.active_beast_idx = actual_idx
                self.preview_stage_override = None
                self.sound.play("click")
                self.show_toast(f"Đã chọn [{beast.name}] xuất trận!")
                return

            # Button [Bán] inside card
            btn_sell = (list_x + card_w - 78, by + 12, 68, 28)
            if btn_sell[0] <= x <= btn_sell[0] + btn_sell[2] and btn_sell[1] <= y <= btn_sell[1] + btn_sell[3]:
                if len(self.beasts) <= 1:
                    self.show_toast("Không thể bán linh thú cuối cùng!")
                else:
                    self.sell_pet_modal_idx = actual_idx
                    self.sound.play("click")
                return

            # Clicking anywhere on the card selects it for detailed viewing
            if list_x <= x <= list_x + card_w and by <= y <= by + card_h:
                self.active_beast_idx = actual_idx
                self.preview_stage_override = None
                self.sound.play("click")
                return

        beast = self.active_beast()

        # Nhấp chuột trực tiếp vào đối tượng Thú 3D, nút Xem Thử Hình Thái 3D hoặc Bàn Xoay 360°
        right_panel_x = 520
        right_panel_y = 150
        model_cx = right_panel_x + 145
        model_cy = right_panel_y + 130

        # 3D Evolution Stage Preview Buttons ([Bậc 1] [Bậc 2] [Bậc 3])
        prev_y = right_panel_y + 12
        for st_idx in (1, 2, 3):
            px_b = right_panel_x + 28 + (st_idx - 1) * 80
            if px_b <= x <= px_b + 74 and prev_y <= y <= prev_y + 24:
                self.preview_stage_override = None if st_idx == beast.stage else st_idx
                self.sound.play("click")
                self.show_toast(f"Đang xem [{beast.name}] ở Hình Thái Bậc {st_idx}!")
                return

        if math.hypot(x - model_cx, y - model_cy) < 90:
            self.pet_hop_timer = 0.35
            self.sound.play("win")
            self.spawn_particles(model_cx, model_cy - 20, (255, 120, 180), count=25, shape="spark")
            h = beast.pet()
            self.add_floating_text(f"Thân thiết! {h}%", model_cx, model_cy - 60, (255, 120, 180), 24)
            self.show_toast(f"Bạn đã cưng nựng {beast.name}! Thân thiết: {h}% (+12 EXP)")
            return

        # 2. Main Right Column Action Buttons (synced with draw_sanctuary div_y=415)
        # [TIẾN HÓA THẦN THÚ] Button
        if 545 <= x <= 720 and 431 <= y <= 479:
            can, msg = beast.can_evolve()
            if can:
                succ, evo_msg = beast.evolve()
                if succ:
                    self.preview_stage_override = None
                    self.pet_hop_timer = 0.55
                    self.sound.play("win")
                    self.spawn_particles(680, 260, COLOR_GOLD, count=50, shape="spark")
                    self.shockwaves.append(ShockwaveRing(665, 280, COLOR_GOLD, max_radius=120, duration=0.45))
                    self.add_floating_text("TIẾN HÓA THẦN THÚ!", 680, 180, COLOR_GOLD, 30, is_crit=True)
                    self.sanctuary_msg = evo_msg
                    self.show_toast(f"Tiến hóa thành công: {beast.name}!")
                    self.autosave()
            else:
                self.show_toast(msg)
                self.sound.play("click")
            return

        # [Đổi Chiêu] Button
        if 735 <= x <= 905 and 431 <= y <= 479:
            self.skill_modal_page = 0
            self.show_skill_modal = True
            self.sound.play("click")
            return

        # [Hồi Phục] Button
        if 920 <= x <= 1075 and 431 <= y <= 479:
            beast.hp = beast.max_hp
            beast.mp = beast.max_mp
            beast.reset_battle_status()
            self.pet_hop_timer = 0.35
            self.sound.play("win")
            self.spawn_particles(680, 260, COLOR_HP_GREEN, count=25)
            self.sanctuary_msg = f"{beast.name} đã được hồi đầy 100% Máu và Mana!"
            self.show_toast("Đã hồi phục toàn bộ!")
            return

        # [Ấp Trứng Thú Mới] Button
        if 545 <= x <= 755 and 658 <= y <= 700:
            self.try_hatch_egg()
            return

        # 3. Feed Buttons: 5 Crops
        feed_start_x = 545
        feed_start_y = 535
        btn_w = 98
        btn_h = 70
        gap_f = 11

        crop_keys = ["crop_fire", "crop_water", "crop_wood", "crop_thunder", "crop_golden"]
        for i, c_key in enumerate(crop_keys):
            bx = feed_start_x + i * (btn_w + gap_f)
            if bx <= x <= bx + btn_w and feed_start_y <= y <= feed_start_y + btn_h:
                count = self.inventory.get(c_key, 0)
                if count > 0:
                    self.inventory[c_key] -= 1
                    msg = beast.feed(c_key)
                    self.sanctuary_msg = msg
                    self.sound.play("eat")
                    self.spawn_particles(680, 260, (255, 230, 100), count=25, shape="spark")
                    self.add_floating_text("+EXP & CHỈ SỐ!", 680, 210, COLOR_GOLD, 24, is_crit=True)
                    self.show_toast(msg)
                else:
                    self.show_toast("Bạn chưa có loại nông sản này trong kho!")
                return

    def try_hatch_egg(self):
        eggs = ["egg_light", "egg_thunder", "egg_golden", "mystery_egg"]
        found_egg = None
        for egg in eggs:
            if self.inventory.get(egg, 0) > 0:
                found_egg = egg
                break

        if not found_egg:
            self.show_toast("Bạn không có trứng thú nào để ấp! Hãy thắng đấu trường hoặc mua trong Cửa Hàng.")
            return

        self.inventory[found_egg] -= 1
        self.hatching_egg = found_egg
        self.hatching_timer = 2.4
        self.hatched_beast = None
        self.sound.play("magic")
        self.show_toast("Bắt đầu nghi thức ấp trứng ma thuật...")

    def perform_egg_hatch(self):
        egg = self.hatching_egg
        new_beast = None
        if egg == "egg_thunder":
            new_beast = Beast("Hổ Sấm Con", "Hổ Sấm", "Lôi", level=3, stage=1)
        elif egg == "egg_golden":
            new_beast = Beast("Hắc Long Con", "Hắc Long", "Bóng Tối", level=5, stage=1)
        elif egg == "egg_light":
            new_beast = Beast("Ưng Sư Con", "Ưng Sư", "Quang", level=5, stage=1)
        else:
            species_pool = [
                ("Rùa Băng Pha Lê", "Rùa Băng", "Thủy"),
                ("Nai Hoa Con", "Nai Hoa", "Mộc"),
                ("Hổ Sấm Con", "Hổ Sấm", "Lôi"),
                ("Hỏa Long Con", "Rồng Lửa", "Hỏa")
            ]
            chosen = random.choice(species_pool)
            new_beast = Beast(chosen[0], chosen[1], chosen[2], level=2, stage=1)

        self.beasts.append(new_beast)
        self.active_beast_idx = len(self.beasts) - 1
        self.sanctuary_page = self.active_beast_idx // 6
        self.hatched_beast = new_beast
        self.sound.play("win")
        self.spawn_particles(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, COLOR_GOLD, count=60, shape="spark")
        self.sanctuary_msg = f"CHÚC MỪNG! Trứng đã nở ra {new_beast.name} ({new_beast.element})!"
        self.show_toast(f"Ấp thành công: {new_beast.name}!")
        self.save()

    # ---------------- ARENA SELECT ----------------
    def handle_arena_select_click(self, x, y):
        start_x = 70
        start_y = 150
        card_w = 480
        card_h = 120
        gap_x = 30
        gap_y = 20

        for i, stage_info in enumerate(DUNGEON_STAGES):
            col = i % 2
            row = i // 2
            bx = start_x + col * (card_w + gap_x)
            by = start_y + row * (card_h + gap_y)

            if bx <= x <= bx + card_w and by <= y <= by + card_h:
                stage_num = stage_info["stage"]
                if stage_num <= self.max_unlocked_stage:
                    self.battle_return = "ARENA_SELECT"
                    self.start_battle(stage_info)
                else:
                    self.show_toast("Ải này đang bị khóa! Vượt qua các ải trước để mở khóa.")
                return

    def start_battle(self, stage_info):
        self.current_stage = stage_info["stage"]
        self.abyss_battle = stage_info.get("stage") == 9
        self.battle_enemy = stage_info["enemy"]()
        
        beast = self.active_beast()
        beast.reset_battle_status()
        self.battle_enemy.reset_battle_status()

        if beast.hp <= 0:
            beast.hp = max(1, beast.max_hp // 2)
            self.show_toast(f"{beast.name} vừa được sơ cứu hồi 50% HP để xuất trận!")

        self.battle_turn = "player"
        self.player_defending = False
        self.enemy_defending = False
        self.battle_log = [
            f"Bước vào {stage_info['name']}!",
            f"Đối thủ xuất hiện: {self.battle_enemy.name} (Lv.{self.battle_enemy.level})!"
        ]
        self.battle_result = None
        self._hp_disp = {id(beast): float(beast.hp), id(self.battle_enemy): float(self.battle_enemy.hp)}
        self.hit_flash = 0.0
        self.battle_intro = 0.85
        self.state = "BATTLE"
        self.sound.play_bgm("battle")
        self.sound.play("magic")

    # ---------------- BATTLE TURN-BASED ----------------
    def handle_battle_click(self, x, y):
        if self.battle_result is not None:
            if 470 <= x <= 670 and 480 <= y <= 535:
                self.wild_battle = False
                self.abyss_battle = False
                self.state = self.battle_return
                self.sound.play_bgm("farm")
                self.sound.play("click")
                if self.state == "WORLD" and self.pending_outro:
                    _outro = self.pending_outro
                    self.pending_outro = None
                    self.start_dialogue(_outro, ("WORLD", None))
            return

        # Speed toggle works any time, it never consumes a turn
        if 970 <= x <= 1090 and 615 <= y <= 685:
            self.battle_speed = 2 if self.battle_speed == 1 else 1
            self.show_toast(f"Tốc độ trận đấu: x{self.battle_speed}")
            self.sound.play("click")
            return

        if self.battle_turn != "player" or len(self.projectiles) > 0:
            return

        beast = self.active_beast()

        if beast.is_frozen:
            beast.is_frozen = False
            self.battle_log.append(f"{beast.name} bị Đóng Băng nên mất lượt!")
            self.add_floating_text("BỊ ĐÓNG BĂNG!", 310, 240, (140, 220, 255), 24)
            self.battle_turn = "enemy"
            self.battle_action_timer = 1.0
            return

        skills_start_x = 50
        skills_start_y = 530
        btn_w = 245
        btn_h = 75
        gap = 16

        for i, skill in enumerate(beast.skills[:4]):
            col = i % 2
            row = i // 2
            bx = skills_start_x + col * (btn_w + gap)
            by = skills_start_y + row * (btn_h + gap)

            if bx <= x <= bx + btn_w and by <= y <= by + btn_h:
                if beast.mp >= skill.mp_cost:
                    self.execute_player_skill(skill)
                else:
                    self.show_toast("Không đủ Mana MP để thi triển chiêu này!")
                    self.sound.play("click")
                return

        if 580 <= x <= 755 and 530 <= y <= 600:
            self.execute_player_defend()
            return

        if 775 <= x <= 950 and 530 <= y <= 600:
            self.execute_player_item("potion_heal")
            return

        if 775 <= x <= 950 and 615 <= y <= 685:
            self.execute_player_item("potion_mana")
            return

        if 970 <= x <= 1090 and 530 <= y <= 600:
            self.battle_log.append("Bạn đã chủ động rút lui an toàn.")
            self.projectiles.clear()
            self.shockwaves.clear()
            self.wild_battle = False
            self.pending_outro = None
            self.state = self.battle_return
            self.sound.play_bgm("farm")
            self.sound.play("click")
            return

    def execute_player_skill(self, skill):
        beast = self.active_beast()
        enemy = self.battle_enemy

        beast.mp -= skill.mp_cost
        self.pet_hop_timer = 0.45
        elem_color = ELEMENT_COLORS.get(skill.element, (255, 255, 255))

        if skill.effect_type == "heal":
            heal_amt = int(beast.max_hp * (skill.effect_value / 100.0))
            beast.hp = min(beast.max_hp, beast.hp + heal_amt)
            beast.burn_turns = 0
            self.sound.play("win")
            if skill.element == "Quang":
                # Holy light heal: golden pillar of light around the beast
                self.spawn_particles(310, 315, (255, 226, 120), count=34, shape="spark")
                self.spawn_particles(310, 300, (255, 250, 220), count=16)
                self.shockwaves.append(ShockwaveRing(310, 305, (255, 226, 120), max_radius=96, duration=0.45))
                self.add_floating_text(f"+{heal_amt} HP", 310, 240, (255, 226, 120), 26)
            else:
                self.spawn_particles(310, 315, COLOR_HP_GREEN, count=25)
                self.add_floating_text(f"+{heal_amt} HP", 310, 240, COLOR_HP_GREEN, 26)
            self.battle_log.append(f"{beast.name} thi triển [{skill.name}]! Hồi phục +{heal_amt} HP.")
            self.finish_player_turn()
            return

        if skill.effect_type == "atk_buff":
            beast.atk_buff_turns = 3
            self.sound.play("win")
            self.spawn_particles(310, 315, (255, 120, 50), count=20)
            if skill.name == "Tụ Điện Siêu Tốc":
                mp_gain = 25
                beast.mp = min(beast.max_mp, beast.mp + mp_gain)
                self.battle_log.append(f"{beast.name} dùng [{skill.name}]! Tăng 40% ATK & hồi +{mp_gain} MP!")
                self.add_floating_text(f"+40% CÔNG & +{mp_gain} MP!", 310, 240, COLOR_GOLD, 22)
            else:
                self.battle_log.append(f"{beast.name} dùng [{skill.name}]! Tăng 40% ATK trong 3 lượt!")
                self.add_floating_text("TĂNG 40% CÔNG!", 310, 240, COLOR_GOLD, 24)
            self.finish_player_turn()
            return

        if skill.effect_type == "def_buff":
            beast.def_buff_turns = 3
            self.sound.play("water")
            self.spawn_particles(310, 315, (80, 180, 255), count=20)
            self.battle_log.append(f"{beast.name} dùng [{skill.name}]! Tăng 50% DEF trong 3 lượt!")
            self.add_floating_text("TĂNG 50% THỦ!", 310, 240, (100, 200, 255), 24)
            self.finish_player_turn()
            return

        eff = TYPE_CHART.get(skill.element, {}).get(enemy.element, 1.0)
        current_atk = beast.get_effective_atk() * (1.4 if beast.atk_buff_turns > 0 else 1.0)
        current_enemy_def = enemy.defense * (1.5 if enemy.def_buff_turns > 0 else 1.0)

        base = (current_atk * 1.5 + skill.base_power) - (current_enemy_def * 0.7)
        base = max(10, base)
        dmg = int(base * eff * random.uniform(0.9, 1.15))
        
        is_crit = random.random() < 0.15
        if is_crit:
            dmg = int(dmg * 1.6)

        if self.enemy_defending:
            dmg = max(5, int(dmg * 0.5))

        def on_projectile_hit():
            if self.state != "BATTLE" or self.battle_result is not None:
                return
            enemy.hp = max(0, enemy.hp - dmg)
            self.enemy_hit_anim = 0.35
            self.trigger_shake(7.0 if is_crit else 4.0)
            self.trigger_hit_flash(elem_color, duration=0.22 if is_crit else 0.14)
            if is_crit:
                self.hit_stop = 0.09
            self.sound.play("hit" if skill.element == "Thường" else "magic")
            self.spawn_particles(830, 315, elem_color, count=42 if is_crit else 25, shape="spark")
            self.shockwaves.append(ShockwaveRing(830, 305, elem_color, max_radius=88 if is_crit else 72, duration=0.35))
            if skill.element == "Quang":
                # Burst of holy light; far stronger against darkness
                vs_dark = enemy.element == "Bóng Tối"
                self.spawn_particles(830, 305, (255, 250, 220), count=30 if vs_dark else 16, shape="spark")
                self.shockwaves.append(ShockwaveRing(830, 305, (255, 244, 190), max_radius=130 if vs_dark else 96, duration=0.5))
                if vs_dark:
                    self.trigger_hit_flash((255, 236, 170), duration=0.18)

            crit_tag = " [BẠO KÍCH!]" if is_crit else ""
            eff_tag = " (Siêu hiệu quả!)" if eff > 1.2 else (" (Ít hiệu quả...)" if eff < 0.9 else "")
            self.battle_log.append(f"{beast.name} tung [{skill.name}]! Gây {dmg} sát thương{crit_tag}{eff_tag}")
            self.add_floating_text(f"-{dmg}{crit_tag}", 830, 240, elem_color, 26, is_crit)

            if skill.effect_type == "lifesteal":
                steal_amt = int(dmg * (skill.effect_value / 100.0))
                beast.hp = min(beast.max_hp, beast.hp + steal_amt)
                self.add_floating_text(f"+{steal_amt} HP", 310, 240, COLOR_HP_GREEN, 22)
                self.spawn_particles(310, 315, COLOR_HP_GREEN, count=15)
                self.battle_log.append(f"{beast.name} hút sinh lực hồi phục +{steal_amt} HP!")

            if skill.effect_type == "burn":
                enemy.burn_turns = 3
                enemy.burn_dmg = skill.effect_value
                self.battle_log.append(f"{enemy.name} bị bốc cháy! Sẽ mất {enemy.burn_dmg} HP mỗi lượt.")

            if skill.effect_type == "freeze":
                if random.randint(1, 100) <= skill.effect_value:
                    enemy.is_frozen = True
                    self.battle_log.append(f"{enemy.name} bị Đóng Băng hoàn toàn và mất lượt tới!")
                    self.spawn_particles(830, 315, (140, 220, 255), count=25)

            if skill.effect_type == "paralyze":
                enemy.is_paralyzed = True
                self.battle_log.append(f"{enemy.name} bị Tê Liệt! Sức mạnh giảm 40%.")

            if enemy.hp <= 0:
                self.handle_battle_win()
            else:
                self.finish_player_turn()

        # Launch spell projectile
        self.sound.play("magic")
        proj = CombatProjectile((310 + 40, 305 - 20), (830 - 40, 305 - 20), skill.element, skill.name, on_impact=on_projectile_hit)
        self.projectiles.append(proj)

    def finish_player_turn(self):
        beast = self.active_beast()
        if beast.atk_buff_turns > 0:
            beast.atk_buff_turns -= 1
        if beast.def_buff_turns > 0:
            beast.def_buff_turns -= 1

        if beast.burn_turns > 0:
            beast.hp = max(0, beast.hp - beast.burn_dmg)
            beast.burn_turns -= 1
            self.battle_log.append(f"{beast.name} chịu {beast.burn_dmg} sát thương do Thiêu Đốt!")
            self.add_floating_text(f"-{beast.burn_dmg} Cháy", 310, 220, (255, 90, 40), 22)
            if beast.hp <= 0:
                self.handle_battle_lose()
                return

        self.player_defending = False
        self.battle_turn = "enemy"
        self.battle_action_timer = 1.0

    def execute_player_defend(self):
        beast = self.active_beast()
        self.player_defending = True
        mp_regen = 14
        beast.mp = min(beast.max_mp, beast.mp + mp_regen)
        self.battle_log.append(f"{beast.name} vào thế Phòng Thủ! Giảm 50% sát thương và hồi +{mp_regen} MP.")
        self.sound.play("water")
        self.add_floating_text(f"+{mp_regen} MP", 310, 240, COLOR_MP_BLUE, 22)
        self.spawn_particles(310, 315, (100, 185, 255), count=15)
        self.finish_player_turn()

    def execute_player_item(self, item_id):
        beast = self.active_beast()
        count = self.inventory.get(item_id, 0)
        if count <= 0:
            self.show_toast("Bạn đã hết bình thuốc này trong kho đồ!")
            return

        self.inventory[item_id] -= 1
        if item_id == "potion_heal":
            heal_amt = int(beast.max_hp * 0.45) + 30
            beast.hp = min(beast.max_hp, beast.hp + heal_amt)
            self.sound.play("win")
            self.spawn_particles(310, 315, COLOR_HP_GREEN, count=20)
            self.battle_log.append(f"{beast.name} uống Bình Hồi Máu! Phục hồi +{heal_amt} HP.")
            self.add_floating_text(f"+{heal_amt} HP", 310, 240, COLOR_HP_GREEN, 24)
        elif item_id == "potion_mana":
            mana_amt = 35
            beast.mp = min(beast.max_mp, beast.mp + mana_amt)
            self.sound.play("magic")
            self.spawn_particles(310, 315, COLOR_MP_BLUE, count=20)
            self.battle_log.append(f"{beast.name} uống Bình Mana! Phục hồi +{mana_amt} MP.")
            self.add_floating_text(f"+{mana_amt} MP", 310, 240, COLOR_MP_BLUE, 24)

        self.finish_player_turn()

    def update_battle(self, dt):
        if self.battle_result is not None or len(self.projectiles) > 0:
            return
        beast = self.active_beast()
        if self.battle_turn == "player" and beast.is_frozen:
            self.frozen_turn_timer += dt
            if self.frozen_turn_timer >= 0.70:
                self.frozen_turn_timer = 0.0
                beast.is_frozen = False
                self.battle_log.append(f"{beast.name} bị Đóng Băng nên mất lượt!")
                self.add_floating_text("BỊ ĐÓNG BĂNG!", 310, 240, (140, 220, 255), 24)
                self.finish_player_turn()
            return
        self.frozen_turn_timer = 0.0
        if self.battle_turn == "enemy":
            self.battle_action_timer -= dt
            if self.battle_action_timer <= 0:
                self.execute_enemy_turn()

    def execute_enemy_turn(self):
        enemy = self.battle_enemy
        beast = self.active_beast()

        if enemy.is_frozen:
            enemy.is_frozen = False
            self.battle_log.append(f"{enemy.name} bị Đóng Băng nên không thể hành động!")
            self.add_floating_text("BỊ ĐÓNG BĂNG!", 830, 240, (140, 220, 255), 24)
            self.finish_enemy_turn()
            return

        usable_skills = [s for s in enemy.skills if enemy.mp >= s.mp_cost]
        if usable_skills and random.random() < 0.75:
            skill = max(usable_skills, key=lambda s: s.base_power)
            enemy.mp -= skill.mp_cost

            eff = TYPE_CHART.get(skill.element, {}).get(beast.element, 1.0)
            enemy_atk = enemy.atk * (0.6 if enemy.is_paralyzed else 1.0)
            player_def = beast.get_effective_def()
            base = (enemy_atk * 1.5 + skill.base_power) - (player_def * 0.7)
            base = max(8, base)
            dmg = int(base * eff * random.uniform(0.9, 1.15))

            if self.player_defending:
                dmg = max(4, int(dmg * 0.5))

            def on_enemy_hit():
                if self.state != "BATTLE" or self.battle_result is not None:
                    return
                beast.hp = max(0, beast.hp - dmg)
                self.player_hit_anim = 0.35
                self.trigger_shake(5.0)
                self.trigger_hit_flash((255, 90, 90), duration=0.14)
                self.sound.play("hit")

                elem_color = ELEMENT_COLORS.get(skill.element, (255, 255, 255))
                self.spawn_particles(310, 315, elem_color, count=20)
                self.shockwaves.append(ShockwaveRing(310, 305, elem_color, max_radius=72, duration=0.35))
                self.battle_log.append(f"{enemy.name} đáp trả bằng [{skill.name}]! Gây {dmg} sát thương lên {beast.name}.")
                self.add_floating_text(f"-{dmg}", 310, 240, COLOR_HP_RED, 26)

                if beast.hp <= 0:
                    self.handle_battle_lose()
                else:
                    self.finish_enemy_turn()

            self.sound.play("magic")
            proj = CombatProjectile((830 - 40, 305 - 20), (310 + 40, 305 - 20), skill.element, skill.name, on_impact=on_enemy_hit)
            self.projectiles.append(proj)
        else:
            enemy_atk = enemy.atk * (0.6 if enemy.is_paralyzed else 1.0)
            player_def = beast.get_effective_def()
            dmg = max(5, int((enemy_atk * 1.2 - player_def * 0.6) * random.uniform(0.9, 1.1)))
            if self.player_defending:
                dmg = max(3, int(dmg * 0.5))

            def on_enemy_strike():
                if self.state != "BATTLE" or self.battle_result is not None:
                    return
                beast.hp = max(0, beast.hp - dmg)
                self.player_hit_anim = 0.3
                self.trigger_shake(4.0)
                self.trigger_hit_flash((255, 90, 90), duration=0.12)
                self.sound.play("hit")
                self.spawn_particles(310, 315, (210, 210, 210), count=15)
                self.shockwaves.append(ShockwaveRing(310, 305, (220, 220, 235), max_radius=62, duration=0.30))
                self.battle_log.append(f"{enemy.name} cắn trúng {beast.name}! Gây {dmg} sát thương.")
                self.add_floating_text(f"-{dmg}", 310, 240, COLOR_HP_RED, 24)

                if beast.hp <= 0:
                    self.handle_battle_lose()
                else:
                    self.finish_enemy_turn()

            proj = CombatProjectile((830 - 40, 305 - 20), (310 + 40, 305 - 20), "Thường", "Tấn Công", on_impact=on_enemy_strike)
            self.projectiles.append(proj)

    def finish_enemy_turn(self):
        enemy = self.battle_enemy
        if enemy.burn_turns > 0:
            enemy.hp = max(0, enemy.hp - enemy.burn_dmg)
            enemy.burn_turns -= 1
            self.battle_log.append(f"{enemy.name} chịu {enemy.burn_dmg} sát thương do Thiêu Đốt!")
            self.add_floating_text(f"-{enemy.burn_dmg} Cháy", 830, 220, (255, 90, 40), 22)
            if enemy.hp <= 0:
                self.handle_battle_win()
                return

        self.enemy_defending = False
        self.battle_turn = "player"

    def handle_battle_win(self):
        self.battle_result = "win"
        self.sound.play("win")
        self.spawn_particles(570, 310, COLOR_GOLD, count=40, shape="spark")

        if self.wild_battle:
            self.wild_battle = False
            wg, we = self.wild_rewards
            self.gold += wg
            leveled = self.active_beast().add_exp(we)
            self.battle_log.append(f"VICTORY! Đã thanh tẩy {self.battle_enemy.name}!")
            self.battle_log.append(f"Nhận thưởng: +{wg} Vàng, +{we} EXP cho {self.active_beast().name}!")
            if leveled:
                self.battle_log.append(f"CHÚC MỪNG! {self.active_beast().name} đã lên CẤP {self.active_beast().level}!")
            self.save()
            return

        if self.abyss_battle:
            first_clear = not self.abyss_cleared
            if first_clear and "abyss_outro" in STORY_SCRIPTS and "abyss_outro" not in self.story_seen:
                self.pending_outro = "abyss_outro"
            self.abyss_cleared = True
            reward_gold = ABYSS_STAGE["reward_gold"]
            reward_exp = ABYSS_STAGE["reward_exp"]
            self.gold += reward_gold
            leveled = self.active_beast().add_exp(reward_exp)
            self.battle_log.append("VICTORY! Cổ Thần Hư Không đã tan vào hư vô!")
            self.battle_log.append(f"Nhận thưởng: +{reward_gold} Vàng, +{reward_exp} EXP cho {self.active_beast().name}!")
            if first_clear:
                reward_item = ABYSS_STAGE.get("reward_item")
                if reward_item and self.inventory.get(reward_item, 0) < 99:
                    self.inventory[reward_item] = self.inventory.get(reward_item, 0) + 1
                    self.battle_log.append("Nhận thêm phần thưởng phá đảo: Trứng Thần Thú Vàng!")
            if leveled:
                self.battle_log.append(f"CHÚC MỪNG! {self.active_beast().name} đã lên CẤP {self.active_beast().level}!")
            self.save()
            return

        if self.current_stage == self.max_unlocked_stage:
            _outro = f"outro{self.current_stage}"
            if _outro in STORY_SCRIPTS and _outro not in self.story_seen:
                self.pending_outro = _outro

        stage_info = DUNGEON_STAGES[self.current_stage - 1]
        reward_gold = stage_info["reward_gold"]
        reward_exp = stage_info["reward_exp"]
        reward_item = stage_info["reward_item"]

        self.gold += reward_gold
        leveled = self.active_beast().add_exp(reward_exp)
        mythic_skill_name = MYTHIC_SCROLL_SKILLS.get(reward_item)
        if mythic_skill_name and mythic_skill_name in ALL_SKILLS_DICT:
            skill_obj = ALL_SKILLS_DICT[mythic_skill_name]
            if self.active_beast().learn_skill(skill_obj):
                self.last_battle_reward_label = f"Học bí kíp: {mythic_skill_name}"
            else:
                self.gold += 150
                self.last_battle_reward_label = f"{REWARD_ITEM_LABELS.get(reward_item, mythic_skill_name)} (Đã học -> +150 Vàng)"
        else:
            self.inventory[reward_item] = self.inventory.get(reward_item, 0) + 1
            self.last_battle_reward_label = REWARD_ITEM_LABELS.get(reward_item, reward_item)

        if self.current_stage == self.max_unlocked_stage and self.max_unlocked_stage < len(DUNGEON_STAGES):
            self.max_unlocked_stage += 1

        # Thưởng trứng đặc biệt: thắng ải 6 (Lôi Báo) -> Trứng Lôi Thần,
        # thắng trùm cuối ải 8 (Hắc Long Ma Hoàng) -> Trứng Hắc Long Hoàng Kim
        # + Trứng Thái Dương (Hắc Long canh giữ quả trứng ánh sáng này)
        bonus_eggs = []
        if self.current_stage == 6:
            bonus_eggs = ["egg_thunder"]
        elif self.current_stage == 8:
            bonus_eggs = ["egg_golden", "egg_light"]
        for bonus_egg in bonus_eggs:
            self.inventory[bonus_egg] = self.inventory.get(bonus_egg, 0) + 1
            self.battle_log.append(f"THƯỞNG ĐẶC BIỆT: Nhận {REWARD_ITEM_LABELS.get(bonus_egg, bonus_egg)}! Vào Kho Pet để ấp.")

        self.battle_log.append(f"VICTORY! Bạn đã đánh bại {self.battle_enemy.name}!")
        self.battle_log.append(f"Nhận thưởng: +{reward_gold} Vàng, +{reward_exp} EXP cho {self.active_beast().name}!")
        if leveled:
            self.battle_log.append(f"CHÚC MỪNG! {self.active_beast().name} đã lên CẤP {self.active_beast().level}!")
            can_evo, _ = self.active_beast().can_evolve()
            if can_evo:
                self.battle_log.append(f"♦ {self.active_beast().name} đã đủ điều kiện TIẾN HÓA! Hãy vào Kho Pet.")
        self.save()

    def handle_battle_lose(self):
        self.battle_result = "lose"
        self.sound.play("defeat")
        self.battle_log.append(f"{self.active_beast().name} đã gục ngã... Trận đấu kết thúc!")
        self.battle_log.append("Hãy về nông trại trồng hoa quả để tăng cường chỉ số cho thú cưng.")

    # ---------------- SHOP ----------------
    def handle_shop_click(self, x, y):
        shop_items = [
            ("seed_fire", "Hạt Ớt Hỏa Diệm", 10, "seed"),
            ("seed_water", "Hạt Dưa Băng Thanh", 12, "seed"),
            ("seed_wood", "Hạt Mộc Linh", 15, "seed"),
            ("seed_thunder", "Hạt Ngô Sấm Sét", 18, "seed"),
            ("seed_golden", "Hạt Táo Vàng Thần Kỳ", 45, "seed"),
            ("potion_heal", "Bình Hồi Máu (45% HP)", 30, "item"),
            ("potion_mana", "Bình Hồi Mana (+35 MP)", 25, "item"),
            ("mystery_egg", "Trứng Thú Bí Ẩn (Ấp Thú)", 200, "item"),
            ("scroll_fire", "Bí Kíp Bão Lửa (Học Chiêu Hỏa)", 150, "scroll"),
            ("scroll_water", "Bí Kíp Băng Tiễn (Đóng Băng)", 160, "scroll"),
            ("scroll_wood", "Bí Kíp Gai Hút Máu (Lifesteal)", 170, "scroll"),
            ("scroll_thunder", "Bí Kíp Thiên Lôi (Sấm Sét)", 180, "scroll")
        ]

        start_x = 50
        start_y = 185
        card_w = 480
        card_h = 42
        gap = 6

        for i, (item_id, name, price, itype) in enumerate(shop_items):
            by = start_y + i * (card_h + gap)
            if start_x <= x <= start_x + card_w and by <= y <= by + card_h:
                if itype == "scroll":
                    scroll_map = {
                        "scroll_fire": ALL_SKILLS_DICT.get("Bão Lửa Cuồng Nộ"),
                        "scroll_water": ALL_SKILLS_DICT.get("Băng Tiễn Tê Tái"),
                        "scroll_wood": ALL_SKILLS_DICT.get("Gai Hút Máu"),
                        "scroll_thunder": ALL_SKILLS_DICT.get("Lôi Đình Vạn Quân")
                    }
                    skill_to_learn = scroll_map.get(item_id)
                    beast = self.active_beast()
                    if skill_to_learn and any(s.name == skill_to_learn.name for s in beast.learned_skills):
                        self.sound.play("click")
                        self.show_toast(f"{beast.name} đã học chiêu này từ trước!")
                        return
                    if self.gold >= price and skill_to_learn:
                        self.gold -= price
                        beast.learn_skill(skill_to_learn)
                        self.sound.play("win")
                        self.spawn_particles(x, y, COLOR_GOLD, count=10)
                        self.show_toast(f"{beast.name} đã học: [{skill_to_learn.name}]!")
                    else:
                        self.show_toast("Bạn không đủ Vàng để mua món này!")
                    return

                if self.gold >= price:
                    self.gold -= price
                    self.sound.play("click")
                    self.spawn_particles(x, y, COLOR_GOLD, count=10)
                    self.inventory[item_id] = self.inventory.get(item_id, 0) + 1
                    self.show_toast(f"Đã mua 1x {name}!")
                else:
                    self.show_toast("Bạn không đủ Vàng để mua món này!")
                return

        sell_crops = [
            ("crop_fire", "Ớt Hỏa Diệm", 25),
            ("crop_water", "Dưa Băng Thanh", 30),
            ("crop_wood", "Quả Mộc Linh", 35),
            ("crop_thunder", "Ngô Sấm Sét", 40),
            ("crop_golden", "Táo Vàng Thần Kỳ", 90)
        ]

        sell_start_x = 590
        for i, (c_id, name, sell_p) in enumerate(sell_crops):
            by = start_y + i * (card_h + gap)
            if sell_start_x <= x <= sell_start_x + card_w and by <= y <= by + card_h:
                count = self.inventory.get(c_id, 0)
                if count > 0:
                    self.inventory[c_id] -= 1
                    self.gold += sell_p
                    self.sound.play("harvest")
                    self.spawn_particles(x, y, COLOR_GOLD, count=12)
                    self.show_toast(f"Đã bán 1x {name} nhận +{sell_p} Vàng!")
                else:
                    self.show_toast("Bạn không có nông sản này để bán!")
                return

    # ==================== RENDERING ====================
    def draw(self):
        ox = random.uniform(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0
        oy = random.uniform(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0

        self.screen.fill(COLOR_BG_DARK)
        top_grad = pygame.Surface((SCREEN_WIDTH, 350), pygame.SRCALPHA)
        pygame.draw.rect(top_grad, (25, 34, 55, 80), (0, 0, SCREEN_WIDTH, 350))
        self.screen.blit(top_grad, (0, 0))

        for spore in self.ambient_spores:
            spore.draw(self.screen, self.anim_time)

        if self.state == "MENU":
            self.draw_menu()
        elif self.state == "CHAR_SELECT":
            self.draw_char_select()
        elif self.state == "DIALOGUE":
            self.draw_dialogue()
        elif self.state == "WORLD":
            self.draw_world()
        elif self.state == "QUESTS":
            self.draw_world()
            self.draw_quest_log()
        elif self.state == "FARM":
            self.draw_farm(ox, oy)
        elif self.state == "SANCTUARY":
            self.draw_sanctuary(ox, oy)
        elif self.state == "ARENA_SELECT":
            self.draw_arena_select(ox, oy)
        elif self.state == "BATTLE":
            self.draw_battle(ox, oy)
        elif self.state == "SHOP":
            self.draw_shop(ox, oy)

        UIRenderer.draw_vignette(self.screen, SCREEN_WIDTH, SCREEN_HEIGHT)

        for sw in self.shockwaves:
            sw.draw(self.screen)

        for p in self.particles:
            p.draw(self.screen)

        for proj in self.projectiles:
            proj.draw(self.screen)

        for ft in self.floating_texts:
            ft.draw(self.screen, self.font_cache)

        if self.state not in ("MENU", "WORLD", "CHAR_SELECT", "DIALOGUE"):
            self.draw_top_bar()

            # "Out to world map" button on the hub screens
            if self.state in ("FARM", "SANCTUARY", "ARENA_SELECT", "SHOP"):
                _mr = (946, 672, 174, 46)
                _mh = (_mr[0] <= self.mouse_pos[0] <= _mr[0] + _mr[2] and _mr[1] <= self.mouse_pos[1] <= _mr[1] + _mr[3])
                UIRenderer.draw_button(
                    self.screen, _mr, "Ra Map (M)", self.font_cache.get(15, bold=True), is_hover=_mh,
                    bg_color=(30, 84, 52), border_color=(90, 200, 130), text_color=(200, 255, 220), radius=10,
                )

            # Small "saved" tick so the player knows progress is safe
            if self.saved_timer > 0:
                f_sv = self.font_cache.get(13, bold=True)
                sv = f_sv.render("✓ Đã lưu", True, (140, 255, 170))
                sv_bg = pygame.Surface((sv.get_width() + 20, 24), pygame.SRCALPHA)
                pygame.draw.rect(sv_bg, (10, 26, 18, 200), (0, 0, sv_bg.get_width(), 24), border_radius=8)
                self.screen.blit(sv_bg, (SCREEN_WIDTH - sv_bg.get_width() - 12, 80))
                self.screen.blit(sv, (SCREEN_WIDTH - sv.get_width() - 22, 84))

        if self.show_skill_modal:
            self.draw_skill_modal()

        if self.sell_pet_modal_idx is not None:
            self.draw_sell_modal()

        if self.hatching_egg is not None:
            self.draw_hatching_modal()

        if self.confirm_new_game:
            self.draw_confirm_new_game()

        if self.show_guide:
            self.draw_guide_modal()

        if self.toast_timer > 0:
            self.draw_toast()

        # Screen-transition fade when switching scenes
        if self._fade_timer > 0:
            _fa = int(190 * min(1.0, self._fade_timer / 0.28))
            _fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            _fade.fill((4, 6, 12, _fa))
            self.screen.blit(_fade, (0, 0))

        pygame.display.flip()

    # ==================== WORLD MAP (FREE-ROAM) ====================
    def ensure_world(self):
        if self.world is None:
            self.world = WorldMap()
            self._minimap = pygame.transform.smoothscale(self.world.surface, (168, 126))
        return self.world

    def hero_sprite(self, gender, direction, height=88):
        """Procedural flat-2D hero in the same hand-drawn shape style as the
        Village Elder and the map (Nghia asked for this over the CGI sprite).
        Drawn in a 48x76 box, feet at the bottom. Cached per (gender, dir, h)."""
        key = (gender, direction, height)
        if key in self._hero_cache:
            return self._hero_cache[key]
        u = height / 76.0
        W = max(2, int(48 * u))
        img = pygame.Surface((W, height), pygame.SRCALPHA)
        boy = gender == "boy"
        skin = (238, 198, 160)
        hair = (94, 60, 36) if boy else (172, 92, 42)
        cloth = (76, 124, 58) if boy else (204, 96, 106)
        cloth_dark = (58, 98, 44) if boy else (172, 74, 88)

        def R(x, y, w, h, col, rad=0):
            pygame.draw.rect(img, col, (x * u, y * u, w * u, h * u), border_radius=int(rad * u))

        def C(x, y, r, col):
            pygame.draw.circle(img, col, (int(x * u), int(y * u)), max(1, int(r * u)))

        def P(pts, col):
            pygame.draw.polygon(img, col, [(x * u, y * u) for x, y in pts])

        prof = direction in ("left", "right")
        back = direction == "up"
        flip = direction == "left"
        cx = 27 if prof else 24  # head centre shifts toward facing side in profile

        # Legs & footwear
        if prof:
            R(19, 57, 6, 12, (84, 74, 110) if boy else skin)
            R(27, 57, 6, 12, (84, 74, 110) if boy else skin)
            R(18, 68, 8, 6, (96, 64, 36) if boy else (120, 60, 70))
            R(27, 68, 8, 6, (96, 64, 36) if boy else (120, 60, 70))
        else:
            if boy:
                R(17, 57, 6, 12, (84, 74, 110))
                R(25, 57, 6, 12, (84, 74, 110))
                R(16, 68, 8, 6, (96, 64, 36))
                R(25, 68, 8, 6, (96, 64, 36))
            else:
                R(18, 59, 5, 11, skin)
                R(25, 59, 5, 11, skin)
                R(17, 69, 7, 5, (120, 60, 70))
                R(25, 69, 7, 5, (120, 60, 70))

        # Body
        if prof:
            P([(19, 34), (33, 34), (35, 60), (18, 60)], cloth)
            R(29, 36, 5, 16, cloth_dark)          # front arm
            C(31, 54, 3, skin)
            R(17, 36, 4, 14, cloth_dark)          # back arm
        else:
            if boy:
                P([(15, 34), (33, 34), (35, 59), (13, 59)], cloth)
                R(13, 49, 22, 4, (122, 82, 46))   # belt
            else:
                P([(16, 34), (32, 34), (38, 61), (10, 61)], cloth)  # dress flare
                P([(20, 34), (28, 34), (24, 40)], (246, 240, 226))  # collar
            R(10, 36, 5, 15, cloth_dark)          # arms
            R(33, 36, 5, 15, cloth_dark)
            C(12, 53, 3, skin)
            C(36, 53, 3, skin)
            if back and boy:
                R(17, 38, 14, 17, (140, 100, 58))  # backpack
                R(17, 44, 14, 2, (110, 76, 42))

        # Head
        if back:
            C(cx, 21, 12, hair)                    # back of head: all hair
            if boy:
                P([(12, 24), (36, 24), (34, 34), (14, 34)], hair)
            else:
                R(11, 16, 26, 32, hair, 6)         # long hair down the back
                C(24, 16, 12, hair)
        elif prof:
            C(cx, 21, 12, skin)
            C(cx - 3, 16, 11, hair)                # hair swept over top/back
            P([(cx - 13, 20), (cx - 2, 8), (cx + 8, 12), (cx - 6, 22)], hair)
            if not boy:
                R(cx - 14, 16, 7, 26, hair, 3)     # long hair behind
                C(cx + 6, 12, 3.4, (255, 120, 150))
            C(cx + 6, 22, 1.6, (30, 26, 34))       # one eye
        else:
            C(cx, 21, 12, skin)
            if boy:
                C(cx, 14, 11, hair)                # messy top hair
                C(cx - 8, 10, 5, hair)
                C(cx + 2, 8, 5.5, hair)
                C(cx + 9, 11, 4.5, hair)
                P([(cx - 11, 18), (cx + 11, 18), (cx + 6, 24), (cx, 20), (cx - 6, 24)], hair)
            else:
                R(9, 14, 6, 32, hair, 3)           # long side hair
                R(33, 14, 6, 32, hair, 3)
                C(cx, 13, 11.5, hair)
                P([(cx - 11, 17), (cx + 11, 17), (cx + 7, 22), (cx - 7, 22)], hair)
                C(cx + 10, 13, 3.2, (255, 120, 150))  # ribbon
            C(cx - 4.5, 22, 1.6, (30, 26, 34))     # eyes
            C(cx + 4.5, 22, 1.6, (30, 26, 34))
            P([(cx - 2, 27), (cx + 2, 27), (cx, 29)], (196, 110, 96))  # mouth

        if flip:
            img = pygame.transform.flip(img, True, False)
        self._hero_cache[key] = img
        return img

    def _world_feet(self, x, y):
        return pygame.Rect(int(x) - 15, int(y) - 7, 30, 14)

    def update_world(self, dt):
        world = self.ensure_world()
        keys = pygame.key.get_pressed()
        dx = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])
        self.wmoving = (dx != 0 or dy != 0)
        if self.wmoving:
            length = math.hypot(dx, dy)
            speed = 268.0
            vx, vy = dx / length * speed * dt, dy / length * speed * dt
            if abs(dx) >= abs(dy) and dx != 0:
                self.wdir = "right" if dx > 0 else "left"
            elif dy != 0:
                self.wdir = "down" if dy > 0 else "up"
            nx = min(max(self.wx + vx, 30), WORLD_W - 30)
            if not any(self._world_feet(nx, self.wy).colliderect(c) for c in world.colliders):
                self.wx = nx
            ny = min(max(self.wy + vy, 60), WORLD_H - 16)
            if not any(self._world_feet(self.wx, ny).colliderect(c) for c in world.colliders):
                self.wy = ny
            self.wbob += dt * 11.0
        self.wtrail.append((self.wx, self.wy))
        if len(self.wtrail) > 110:
            self.wtrail = self.wtrail[-110:]

        feet = self._world_feet(self.wx, self.wy)
        self.world_near = None
        if math.hypot(self.wx - ELDER_POS[0], self.wy - ELDER_POS[1]) < 82:
            self.world_near = ("ELDER", None)
        elif feet.colliderect(world.farm_zone):
            self.world_near = ("FARM", None)
        else:
            for g in world.gates:
                if feet.colliderect(g["zone"]):
                    self.world_near = ("STAGE", g["stage"])
                    break

        # Post-game: collect Ancient Seal fragments by walking over them
        if self.max_unlocked_stage > 8:
            for fid, (fx, fy) in enumerate(FRAGMENT_POS):
                if fid not in self.seal_fragments and math.hypot(self.wx - fx, self.wy - fy) < 44:
                    self.seal_fragments.add(fid)
                    self.autosave()
                    self.sound.play("win")
                    n = len(self.seal_fragments)
                    if n >= 8 and "seals_complete" in STORY_SCRIPTS and "seals_complete" not in self.story_seen:
                        self.start_dialogue("seals_complete", ("WORLD", None))
                    else:
                        self.show_toast(f"Nhặt được Mảnh Ấn Cổ! ({n}/8)")
                    break

        # Wild encounters: straying off the path into tall grass is risky
        if self.enc_cooldown > 0:
            self.enc_cooldown = max(0.0, self.enc_cooldown - dt)
        elif self.wmoving and dist_to_path(self.wx, self.wy) > 52:
            if random.random() < dt / 9.0:
                self.start_wild_battle()

    def world_interact(self):
        if not self.world_near:
            return
        kind, payload = self.world_near
        if kind == "ELDER":
            self.talk_to_elder()
            return
        if kind == "STAGE" and payload == 8 and self.max_unlocked_stage > 8:
            # Post-game: the stage-8 gate now leads down to the Abyss
            if len(self.seal_fragments) < 8:
                self.show_toast(f"Phong ấn Đáy Vực còn khóa! Cần đủ 8 Mảnh Ấn Cổ (đang có {len(self.seal_fragments)}/8).")
                self.sound.play("click")
            elif "abyss_intro" in STORY_SCRIPTS and "abyss_intro" not in self.story_seen:
                self.start_dialogue("abyss_intro", ("ABYSS", None))
            else:
                self.start_abyss_battle()
            return
        if kind == "FARM":
            self.state = "FARM"
            self.sound.play_bgm("farm")
            self.sound.play("click")
            return
        stage_info = DUNGEON_STAGES[payload - 1]
        if payload <= self.max_unlocked_stage:
            intro_key = f"intro{payload}"
            if intro_key in STORY_SCRIPTS and intro_key not in self.story_seen:
                self.start_dialogue(intro_key, ("BATTLE", stage_info))
            else:
                self.battle_return = "WORLD"
                self.start_battle(stage_info)
        else:
            self.show_toast("Hắc Vụ phong ấn nơi này! Hãy thắng ải trước để mở đường.")
            self.sound.play("click")

    def _pet_follower_pos(self):
        if len(self.wtrail) > 30:
            return self.wtrail[-30]
        return (self.wx - 46, self.wy + 6)

    def draw_world(self):
        world = self.ensure_world()
        cam_x = int(min(max(self.wx - SCREEN_WIDTH / 2, 0), WORLD_W - SCREEN_WIDTH))
        cam_y = int(min(max(self.wy - SCREEN_HEIGHT / 2, 0), WORLD_H - SCREEN_HEIGHT))
        self.screen.blit(world.surface, (0, 0), pygame.Rect(cam_x, cam_y, SCREEN_WIDTH, SCREEN_HEIGHT))
        t = self.anim_time
        f_plate = self.font_cache.get(13, bold=True)

        def plate(cx, cy, text, border, text_col=(255, 255, 255)):
            surf = f_plate.render(text, True, text_col)
            r = pygame.Rect(cx - surf.get_width() // 2 - 9, cy - 11, surf.get_width() + 18, 22)
            bg = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            pygame.draw.rect(bg, (10, 14, 24, 205), (0, 0, r.w, r.h), border_radius=8)
            self.screen.blit(bg, r.topleft)
            pygame.draw.rect(self.screen, border, r, 1, border_radius=8)
            self.screen.blit(surf, (cx - surf.get_width() // 2, cy - surf.get_height() // 2))

        # Farm plate
        fx, fy = 300 - cam_x, 1540 - 128 - cam_y
        if -80 < fx < SCREEN_WIDTH + 80 and -40 < fy < SCREEN_HEIGHT + 40:
            plate(fx, fy, "Nông Trại Của Bạn", (120, 220, 140))

        # Gates: name plates + dark fog on locked ones
        for g in world.gates:
            stage_info = DUNGEON_STAGES[g["stage"] - 1]
            elem = stage_info["enemy"]().element
            ecol = ELEMENT_COLORS.get(elem, (200, 200, 200))
            sx, sy = g["x"] - cam_x, g["y"] - cam_y
            if not (-160 < sx < SCREEN_WIDTH + 160 and -160 < sy < SCREEN_HEIGHT + 160):
                continue
            locked = g["stage"] > self.max_unlocked_stage
            if locked:
                fog = pygame.Surface((230, 190), pygame.SRCALPHA)
                for i in range(6):
                    ox = 115 + int(46 * math.sin(t * 0.9 + i * 1.7))
                    oy = 92 + int(30 * math.cos(t * 0.7 + i * 2.3))
                    pygame.draw.circle(fog, (26, 12, 44, 105), (ox, oy), 52 - i * 4)
                self.screen.blit(fog, (sx - 115, sy - 128))
            plate(sx, sy - 138, f"{g['stage']}. {stage_info['name']}", (90, 95, 115) if locked else ecol,
                  (150, 155, 170) if locked else (255, 255, 255))

        # Ancient Seal fragments (post-game): glowing shards to collect
        if self.max_unlocked_stage > 8:
            for fid, (fxw, fyw) in enumerate(FRAGMENT_POS):
                if fid in self.seal_fragments:
                    continue
                sx, sy = fxw - cam_x, fyw - cam_y
                if not (-60 < sx < SCREEN_WIDTH + 60 and -60 < sy < SCREEN_HEIGHT + 60):
                    continue
                bob_f = int(math.sin(t * 2.2 + fid * 1.3) * 5)
                pulse = 15 + int(5 * math.sin(t * 3.0 + fid))
                glow = pygame.Surface((70, 70), pygame.SRCALPHA)
                pygame.draw.circle(glow, (255, 190, 60, 70), (35, 35), pulse + 12)
                pygame.draw.circle(glow, (255, 190, 60, 110), (35, 35), pulse)
                self.screen.blit(glow, (sx - 35, sy - 61 + bob_f))
                ang = t * 1.6 + fid
                pts = [(sx + 13 * math.cos(ang + k * math.pi / 2), sy - 26 + bob_f + 13 * math.sin(ang + k * math.pi / 2)) for k in range(4)]
                pygame.draw.polygon(self.screen, (255, 214, 90), pts)
                pts2 = [(sx + 6 * math.cos(ang + k * math.pi / 2), sy - 26 + bob_f + 6 * math.sin(ang + k * math.pi / 2)) for k in range(4)]
                pygame.draw.polygon(self.screen, (255, 246, 200), pts2)
                pygame.draw.ellipse(self.screen, (0, 0, 0), (sx - 12, sy - 4, 24, 7))

        # Player + elder (drawn back-to-front by y). No pet follower on the
        # world map: its CGI sprite clashed with the map style (Nghia, 2026-11-28).
        bob_h = int(abs(math.sin(self.wbob)) * 5) if self.wmoving else int(math.sin(t * 2.2) * 1.5)
        hero = self.hero_sprite("boy" if self.player_gender == "nam" else "girl", self.wdir, 88)

        def draw_hero():
            sx, sy = int(self.wx - cam_x), int(self.wy - cam_y)
            pygame.draw.ellipse(self.screen, (0, 0, 0, 80), (sx - 19, sy - 4, 38, 10))
            self.screen.blit(hero, (sx - hero.get_width() // 2, sy - 86 - bob_h))

        def draw_elder():
            sx, sy = int(ELDER_POS[0] - cam_x), int(ELDER_POS[1] - cam_y)
            if not (-90 < sx < SCREEN_WIDTH + 90 and -120 < sy < SCREEN_HEIGHT + 90):
                return
            bob_e = int(math.sin(t * 1.8) * 1.5)
            top = sy - 74 + bob_e
            pygame.draw.ellipse(self.screen, (0, 0, 0, 80), (sx - 19, sy - 4, 38, 10))
            # Staff with glowing orb
            pygame.draw.line(self.screen, (110, 78, 44), (sx + 17, top + 26), (sx + 21, sy - 1), 4)
            glow_r = 7 + int(math.sin(t * 2.6) * 1.6)
            pygame.draw.circle(self.screen, (255, 214, 90), (sx + 17, top + 22), glow_r)
            pygame.draw.circle(self.screen, (255, 244, 200), (sx + 17, top + 22), 3)
            # Robe
            pygame.draw.polygon(self.screen, (36, 74, 86), [(sx - 9, top + 24), (sx + 9, top + 24), (sx + 15, sy - 2), (sx - 15, sy - 2)])
            pygame.draw.line(self.screen, (212, 175, 55), (sx, top + 26), (sx, sy - 3), 2)
            pygame.draw.polygon(self.screen, (30, 62, 74), [(sx - 9, top + 26), (sx - 17, top + 44), (sx - 8, top + 46)])
            pygame.draw.polygon(self.screen, (30, 62, 74), [(sx + 9, top + 26), (sx + 15, top + 42), (sx + 7, top + 46)])
            # Head, white hair & beard
            pygame.draw.circle(self.screen, (238, 198, 160), (sx, top + 15), 11)
            pygame.draw.polygon(self.screen, (238, 240, 246), [(sx - 8, top + 20), (sx + 8, top + 20), (sx + 3, top + 40), (sx - 3, top + 40)])
            pygame.draw.circle(self.screen, (238, 240, 246), (sx, top + 6), 10)
            pygame.draw.circle(self.screen, (238, 198, 160), (sx, top + 14), 9)
            pygame.draw.circle(self.screen, (30, 26, 34), (sx - 3, top + 13), 1)
            pygame.draw.circle(self.screen, (30, 26, 34), (sx + 3, top + 13), 1)
            plate(sx, top - 16, "Trưởng Làng", (212, 175, 55))
            # Quest marker
            if self.max_unlocked_stage <= 8 or not self.abyss_cleared:
                my = top - 44 + int(math.sin(t * 3.0) * 3)
                pygame.draw.circle(self.screen, (255, 196, 40), (sx, my), 9)
                f_mark = self.font_cache.get(14, bold=True)
                mark = f_mark.render("!", True, (40, 30, 4))
                self.screen.blit(mark, (sx - mark.get_width() // 2, my - mark.get_height() // 2))

        draw_order = sorted(
            [(self.wy, draw_hero), (ELDER_POS[1], draw_elder)],
            key=lambda item: item[0],
        )
        for _, draw_fn in draw_order:
            draw_fn()

        # HUD: title + gold
        f_hud = self.font_cache.get(15, bold=True)
        title = f_hud.render("Thung Lũng Linh Thú", True, (255, 240, 190))
        hud_bg = pygame.Surface((title.get_width() + 26, 34), pygame.SRCALPHA)
        pygame.draw.rect(hud_bg, (10, 14, 24, 200), (0, 0, hud_bg.get_width(), 34), border_radius=9)
        self.screen.blit(hud_bg, (12, 12))
        self.screen.blit(title, (25, 19))
        gold = f_hud.render(f"{self.gold} Vàng", True, COLOR_GOLD)
        self.screen.blit(gold, (25, 52))

        # Current objective banner
        f_obj = self.font_cache.get(13, bold=True)
        if self.max_unlocked_stage <= 8:
            cur_stage = DUNGEON_STAGES[self.max_unlocked_stage - 1]
            obj_text = f"Chương {self.max_unlocked_stage}: {cur_stage['name']}  •  Q: Sổ nhiệm vụ"
        elif len(self.seal_fragments) < 8:
            obj_text = f"Hậu truyện: Săn Mảnh Ấn Cổ ({len(self.seal_fragments)}/8)  •  Q: Sổ nhiệm vụ"
        elif not self.abyss_cleared:
            obj_text = "Hậu truyện: Cổ Thần Hư Không đang chờ ở Cổng 8 — Vực Sâu Bóng Tối!  •  Q: Sổ nhiệm vụ"
        else:
            obj_text = "Thung lũng yên bình thật sự — tự do khám phá!  •  Q: Sổ nhiệm vụ"
        obj = f_obj.render(obj_text, True, (255, 226, 150))
        ob = pygame.Surface((obj.get_width() + 20, 26), pygame.SRCALPHA)
        pygame.draw.rect(ob, (10, 14, 24, 185), (0, 0, ob.get_width(), 26), border_radius=8)
        self.screen.blit(ob, (12, 82))
        self.screen.blit(obj, (22, 88))

        # Minimap
        mm = pygame.Rect(SCREEN_WIDTH - 182, 12, 168, 126)
        pygame.draw.rect(self.screen, (8, 10, 18), mm.inflate(6, 6), border_radius=8)
        self.screen.blit(self._minimap, mm.topleft)
        pygame.draw.rect(self.screen, (120, 130, 155), mm.inflate(6, 6), 1, border_radius=8)
        sc_x, sc_y = 168 / WORLD_W, 126 / WORLD_H
        pygame.draw.circle(self.screen, (110, 255, 150), (mm.x + int(300 * sc_x), mm.y + int(1540 * sc_y)), 3)
        for g in world.gates:
            col = (150, 155, 170) if g["stage"] > self.max_unlocked_stage else (255, 215, 90)
            pygame.draw.circle(self.screen, col, (mm.x + int(g["x"] * sc_x), mm.y + int(g["y"] * sc_y)), 3)
        if self.max_unlocked_stage > 8:
            for fid, (fxw, fyw) in enumerate(FRAGMENT_POS):
                if fid in self.seal_fragments:
                    continue
                pygame.draw.circle(self.screen, (255, 205, 70), (mm.x + int(fxw * sc_x), mm.y + int(fyw * sc_y)), 3)
                pygame.draw.circle(self.screen, (255, 246, 200), (mm.x + int(fxw * sc_x), mm.y + int(fyw * sc_y)), 1)
        if int(t * 2.4) % 2 == 0:
            pygame.draw.circle(self.screen, (255, 255, 255), (mm.x + int(self.wx * sc_x), mm.y + int(self.wy * sc_y)), 4)
        pygame.draw.circle(self.screen, (255, 90, 90), (mm.x + int(self.wx * sc_x), mm.y + int(self.wy * sc_y)), 2)

        # Hint + interact prompt
        f_hint = self.font_cache.get(13)
        hint = f_hint.render("WASD / phím mũi tên: di chuyển  •  E: tương tác  •  Q: Sổ nhiệm vụ", True, (225, 232, 245))
        hb = pygame.Surface((hint.get_width() + 20, 26), pygame.SRCALPHA)
        pygame.draw.rect(hb, (10, 14, 24, 170), (0, 0, hb.get_width(), 26), border_radius=8)
        self.screen.blit(hb, (12, SCREEN_HEIGHT - 38))
        self.screen.blit(hint, (22, SCREEN_HEIGHT - 33))

        if self.world_near:
            kind, payload = self.world_near
            if kind == "ELDER":
                msg = "E — Nói chuyện với Trưởng Làng"
            elif kind == "FARM":
                msg = "E — Vào Nông Trại"
            elif payload == 8 and self.max_unlocked_stage > 8:
                if len(self.seal_fragments) < 8:
                    msg = f"Đáy Vực Sâu — cần đủ 8 Mảnh Ấn Cổ (đang có {len(self.seal_fragments)}/8)"
                elif self.abyss_cleared:
                    msg = "E — Đánh lại Cổ Thần Hư Không"
                else:
                    msg = "E — Xuống Đáy Vực: Cổ Thần Hư Không!"
            else:
                si = DUNGEON_STAGES[payload - 1]
                msg = (f"E — Thách đấu: {si['name']}" if payload <= self.max_unlocked_stage
                       else f"{si['name']} — đang bị Hắc Vụ phong ấn")
            f_pr = self.font_cache.get(17, bold=True)
            surf = f_pr.render(msg, True, (255, 244, 200))
            r = pygame.Rect(SCREEN_WIDTH // 2 - surf.get_width() // 2 - 16, SCREEN_HEIGHT - 92, surf.get_width() + 32, 40)
            pb = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            pygame.draw.rect(pb, (16, 20, 34, 225), (0, 0, r.w, r.h), border_radius=11)
            self.screen.blit(pb, r.topleft)
            pygame.draw.rect(self.screen, COLOR_GOLD, r, 2, border_radius=11)
            self.screen.blit(surf, (SCREEN_WIDTH // 2 - surf.get_width() // 2, SCREEN_HEIGHT - 82))

    # ==================== QUEST LOG ====================
    def draw_quest_log(self):
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 6, 12, 120))
        self.screen.blit(dim, (0, 0))
        panel = pygame.Rect(110, 88, SCREEN_WIDTH - 220, 592)
        UIRenderer.draw_card(self.screen, (panel.x, panel.y, panel.w, panel.h), is_hover=False, is_active=True, active_border_color=COLOR_GOLD, radius=16)
        f_title = self.font_cache.get(24, bold=True)
        title = f_title.render("Sổ Nhiệm Vụ — Hành Trình Thanh Tẩy Thung Lũng", True, COLOR_GOLD)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, panel.y + 18))

        f_name = self.font_cache.get(16, bold=True)
        f_obj = self.font_cache.get(13)
        f_chip = self.font_cache.get(12, bold=True)
        post = self.max_unlocked_stage > 8
        step = 49 if post else 60
        row_h = 44 if post else 54
        obj_dy = 25 if post else 31

        rows = []
        for stage in range(1, 9):
            si = DUNGEON_STAGES[stage - 1]
            if stage < self.max_unlocked_stage:
                status, chip_col, row_alpha, active = "ĐÃ XONG", (86, 204, 120), 235, False
            elif stage == self.max_unlocked_stage:
                status, chip_col, row_alpha, active = "ĐANG MỞ", (255, 196, 40), 255, True
            else:
                status, chip_col, row_alpha, active = "PHONG ẤN", (130, 138, 155), 200, False
            rows.append((f"Chương {stage} — {si['name']}", CHAPTER_OBJECTIVES[stage], status, chip_col, row_alpha, active, stage <= self.max_unlocked_stage))
        if post:
            n_frag = len(self.seal_fragments)
            rows.append(("Hậu truyện — Săn Mảnh Ấn Cổ",
                         "Tìm 8 Mảnh Ấn Cổ rải khắp thung lũng — xem các chấm vàng trên bản đồ nhỏ.",
                         "ĐÃ XONG" if n_frag >= 8 else f"{n_frag}/8",
                         (86, 204, 120) if n_frag >= 8 else (255, 196, 40), 255, n_frag < 8, True))
            if self.abyss_cleared:
                a_status, a_col, a_active = "ĐÃ XONG", (86, 204, 120), False
            elif n_frag >= 8:
                a_status, a_col, a_active = "ĐANG MỞ", (255, 196, 40), True
            else:
                a_status, a_col, a_active = "PHONG ẤN", (130, 138, 155), False
            rows.append(("Hậu truyện — Cổ Thần Hư Không",
                         "Mang đủ 8 Mảnh Ấn Cổ tới Cổng 8 để mở Đáy Vực Sâu và đối mặt trùm cuối thật sự.",
                         a_status, a_col, 255, a_active, True))

        y = panel.y + 62
        for name_t, obj_t, status, chip_col, row_alpha, active, unlocked in rows:
            row = pygame.Rect(panel.x + 22, y, panel.w - 44, row_h)
            rb = pygame.Surface((row.w, row.h), pygame.SRCALPHA)
            pygame.draw.rect(rb, (18, 24, 40, row_alpha), (0, 0, row.w, row.h), border_radius=10)
            self.screen.blit(rb, row.topleft)
            if active:
                pygame.draw.rect(self.screen, (255, 196, 40), row, 2, border_radius=10)
            nm = f_name.render(name_t, True, COLOR_TEXT_WHITE if unlocked else (150, 156, 170))
            self.screen.blit(nm, (row.x + 14, row.y + 5))
            obj = f_obj.render(obj_t, True, (205, 214, 230) if unlocked else (140, 147, 162))
            self.screen.blit(obj, (row.x + 14, row.y + obj_dy))
            chip = f_chip.render(status, True, (12, 16, 24))
            chip_r = pygame.Rect(row.right - chip.get_width() - 26, row.y + (row_h - 22) // 2, chip.get_width() + 16, 22)
            pygame.draw.rect(self.screen, chip_col, chip_r, border_radius=11)
            self.screen.blit(chip, (chip_r.x + 8, chip_r.y + 4))
            y += step

        f_foot = self.font_cache.get(13)
        if post:
            foot = "Hậu truyện: gom đủ 8 Mảnh Ấn Cổ để mở Đáy Vực Sâu ở Cổng 8.  •  Q / Esc / Click: đóng"
        else:
            foot = "Hoàn thành chương đang mở để mở đường tới chương tiếp theo.  •  Q / Esc / Click: đóng"
        fs = f_foot.render(foot, True, COLOR_TEXT_MUTED)
        self.screen.blit(fs, (SCREEN_WIDTH // 2 - fs.get_width() // 2, panel.bottom - 30))

    # ==================== CHARACTER SELECT ====================
    def draw_char_select(self):
        self.screen.fill((13, 18, 30))
        f_title = self.font_cache.get(32, bold=True)
        title = f_title.render("Chọn Nhân Vật Của Bạn", True, COLOR_GOLD)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 56))
        f_sub = self.font_cache.get(16)
        sub = f_sub.render("Người bạn đồng hành sẽ cùng bạn khám phá Thung Lũng Linh Thú", True, COLOR_TEXT_MUTED)
        self.screen.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, 104))

        cards = [
            ("nam", (170, 160, 360, 430), "NAM", "Thiếu niên chăn thú quyết tâm"),
            ("nu", (610, 160, 360, 430), "NỮ", "Thiếu nữ chăn thú lanh lợi"),
        ]
        self._char_rects = {}
        f_name = self.font_cache.get(24, bold=True)
        f_desc = self.font_cache.get(15)
        for gender, rect, label, desc in cards:
            self._char_rects[gender] = rect
            hover = (rect[0] <= self.mouse_pos[0] <= rect[0] + rect[2] and rect[1] <= self.mouse_pos[1] <= rect[1] + rect[3])
            UIRenderer.draw_card(self.screen, rect, is_hover=hover, is_active=hover, active_border_color=COLOR_GOLD, radius=16)
            sprite = self.hero_sprite("boy" if gender == "nam" else "girl", "down", 300)
            self.screen.blit(sprite, (rect[0] + rect[2] // 2 - sprite.get_width() // 2, rect[1] + 26))
            name = f_name.render(label, True, COLOR_GOLD if hover else COLOR_TEXT_WHITE)
            self.screen.blit(name, (rect[0] + rect[2] // 2 - name.get_width() // 2, rect[1] + 338))
            d = f_desc.render(desc, True, COLOR_TEXT_MUTED)
            self.screen.blit(d, (rect[0] + rect[2] // 2 - d.get_width() // 2, rect[1] + 376))

    def handle_char_select_click(self, x, y):
        for gender, rect in self._char_rects.items():
            if rect[0] <= x <= rect[0] + rect[2] and rect[1] <= y <= rect[1] + rect[3]:
                self.player_gender = gender
                self.autosave()
                self.sound.play_bgm("farm")
                self.sound.play("win")
                if "intro0" in STORY_SCRIPTS and "intro0" not in self.story_seen:
                    self.start_dialogue("intro0", ("WORLD", None))
                else:
                    self.state = "WORLD"
                    self.show_toast("Chào mừng đến Thung Lũng Linh Thú! Đi tới các cổng để bắt đầu hành trình.")
                return

    # ==================== STORY DIALOGUE ====================
    def start_dialogue(self, key, action):
        lines = STORY_SCRIPTS.get(key)
        if not lines:
            self._finish_dialogue_action(action)
            return
        self.story_seen.add(key)
        self.autosave()
        self.start_dialogue_lines(lines, action)

    def start_dialogue_lines(self, lines, action):
        self.dlg_lines = lines
        self.dlg_idx = 0
        self.dlg_chars = 0.0
        self.dlg_action = action
        self.state = "DIALOGUE"
        self.sound.play("click")

    def talk_to_elder(self):
        self.start_dialogue_lines(elder_dialogue(self.max_unlocked_stage), ("WORLD", None))

    def start_abyss_battle(self):
        self.abyss_battle = True
        self.battle_return = "WORLD"
        self.start_battle(ABYSS_STAGE)

    def advance_dialogue(self):
        if not self.dlg_lines:
            return
        text = self.dlg_lines[self.dlg_idx][2]
        if self.dlg_chars < len(text):
            self.dlg_chars = float(len(text))
            return
        self.dlg_idx += 1
        self.dlg_chars = 0.0
        self.sound.play("click")
        if self.dlg_idx >= len(self.dlg_lines):
            action = self.dlg_action
            self.dlg_lines = None
            self.dlg_action = None
            self._finish_dialogue_action(action)

    def _finish_dialogue_action(self, action):
        if not action:
            self.state = "WORLD"
            return
        kind, payload = action
        if kind == "BATTLE":
            self.battle_return = "WORLD"
            self.start_battle(payload)
        elif kind == "ABYSS":
            self.start_abyss_battle()
        else:
            self.state = "WORLD"
        self.enc_cooldown = max(self.enc_cooldown, 6.0)

    def _dlg_portrait(self, speaker):
        if speaker == "hero":
            return self.hero_sprite("boy" if self.player_gender == "nam" else "girl", "down", 104)
        if speaker.startswith("beast:"):
            try:
                _, elem, stg = speaker.split(":")
                src = BeastRenderer._load_sprite2d(elem, int(stg))
                if src is not None:
                    canvas = pygame.Surface((104, 104), pygame.SRCALPHA)
                    sw, sh = src.get_size()
                    k = min(104 / sw, 104 / sh)
                    scaled = pygame.transform.smoothscale(src, (max(1, int(sw * k)), max(1, int(sh * k))))
                    canvas.blit(scaled, ((104 - scaled.get_width()) // 2, 104 - scaled.get_height()))
                    return canvas
            except Exception:
                pass
        return None

    def draw_dialogue(self):
        self.draw_world()
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 6, 12, 90))
        self.screen.blit(dim, (0, 0))
        if not self.dlg_lines:
            return
        speaker, name, text = self.dlg_lines[self.dlg_idx]
        box = pygame.Rect(36, SCREEN_HEIGHT - 196, SCREEN_WIDTH - 72, 164)
        UIRenderer.draw_card(self.screen, (box.x, box.y, box.w, box.h), is_hover=False, is_active=True, active_border_color=COLOR_GOLD, radius=14)
        portrait = self._dlg_portrait(speaker)
        text_x = box.x + 28
        if portrait:
            pr = pygame.Rect(box.x + 18, box.y + 30, 104, 104)
            pygame.draw.rect(self.screen, (16, 22, 36), pr, border_radius=10)
            pygame.draw.rect(self.screen, (90, 100, 125), pr, 1, border_radius=10)
            self.screen.blit(portrait, pr.topleft)
            text_x = box.x + 140
        f_name = self.font_cache.get(16, bold=True)
        name_surf = f_name.render(name, True, COLOR_GOLD)
        np_bg = pygame.Surface((name_surf.get_width() + 20, 28), pygame.SRCALPHA)
        pygame.draw.rect(np_bg, (24, 30, 48, 235), (0, 0, np_bg.get_width(), 28), border_radius=8)
        self.screen.blit(np_bg, (text_x, box.y + 14))
        self.screen.blit(name_surf, (text_x + 10, box.y + 19))
        f_text = self.font_cache.get(18)
        shown = text[: int(self.dlg_chars)]
        # word wrap
        max_w = box.x + box.w - 28 - text_x
        words = shown.split(" ")
        lines, cur = [], ""
        for w_ in words:
            trial = (cur + " " + w_).strip()
            if f_text.size(trial)[0] <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w_
        if cur:
            lines.append(cur)
        for i, ln in enumerate(lines[:4]):
            self.screen.blit(f_text.render(ln, True, COLOR_TEXT_WHITE), (text_x, box.y + 54 + i * 27))
        if self.dlg_chars >= len(text) and int(self.anim_time * 2.2) % 2 == 0:
            f_hint = self.font_cache.get(13, bold=True)
            hint = f_hint.render("E / Click ▼", True, (170, 220, 255))
            self.screen.blit(hint, (box.x + box.w - hint.get_width() - 18, box.y + box.h - 26))

    # ==================== WILD ENCOUNTERS ====================
    def start_wild_battle(self):
        pool = DUNGEON_STAGES[: max(1, min(self.max_unlocked_stage, len(DUNGEON_STAGES)))]
        template = random.choice(pool)
        enemy = template["enemy"]()
        gold = random.randint(15, 40)
        exp = random.randint(25, 55)
        post = self.max_unlocked_stage > 8
        golden = False
        if post:
            # Post-game open world: wild beasts scale with your strongest pet
            strongest = max((b.level for b in self.beasts), default=1)
            over = max(0, strongest - enemy.level)
            if over > 0:
                f = min(2.2, 1 + 0.13 * over)
                enemy.max_hp = int(enemy.max_hp * f)
                enemy.hp = enemy.max_hp
                enemy.atk = int(enemy.atk * f)
                enemy.defense = int(enemy.defense * (1 + (f - 1) * 0.7))
            mult = min(3.0, 1 + 0.18 * strongest)
            gold = int(gold * mult)
            exp = int(exp * mult)
            golden = random.random() < 0.08
        enemy.name = ("Hoàng Kim " if golden else "") + enemy.name + " Hoang Dã"
        self.wild_battle = True
        self.wild_rewards = (gold * 5, exp * 3) if golden else (gold, exp)
        self.battle_return = "WORLD"
        fake_stage = {
            "stage": max(1, min(self.max_unlocked_stage, len(DUNGEON_STAGES))),
            "name": "Đồng Cỏ Hoang Dã",
            "enemy": lambda e=enemy: e,
            "reward_gold": 0, "reward_exp": 0, "reward_item": None,
        }
        self.start_battle(fake_stage)
        if golden:
            self.battle_log.insert(0, "Một linh thú HOÀNG KIM cực hiếm xuất hiện! Thắng nó sẽ được thưởng hậu hĩnh!")
        else:
            self.battle_log.insert(0, "Một linh thú hoang dã nhiễm Hắc Vụ nhảy ra tấn công!")

    def draw_top_bar(self):
        # Royal Dark Glass Header with Golden Trim
        header_surf = pygame.Surface((SCREEN_WIDTH, 74), pygame.SRCALPHA)
        pygame.draw.rect(header_surf, (12, 16, 28, 242), (0, 0, SCREEN_WIDTH, 72))
        pygame.draw.rect(header_surf, (28, 38, 62, 160), (0, 0, SCREEN_WIDTH, 34))
        self.screen.blit(header_surf, (0, 0))

        # Double bottom border with golden glow accent
        pygame.draw.line(self.screen, (38, 52, 82), (0, 71), (SCREEN_WIDTH, 71), 2)
        pygame.draw.line(self.screen, COLOR_GOLD, (30, 72), (SCREEN_WIDTH - 30, 72), 1)

        tabs = [
            ("FARM", "Nông Trại", "farm", (30, 14, 135, 46)),
            ("SANCTUARY", "Kho Pet & Tiến Hóa", "pet", (175, 14, 185, 46)),
            ("ARENA_SELECT", "Đấu Trường", "arena", (370, 14, 145, 46)),
            ("SHOP", "Cửa Hàng", "shop", (525, 14, 130, 46))
        ]

        mx, my = self.mouse_pos
        f_tab = self.font_cache.get(15, bold=True)
        for state_key, label, icon_k, rect in tabs:
            is_active = (self.state == state_key) or (self.state == "BATTLE" and state_key == "ARENA_SELECT")
            is_hover = (rect[0] <= mx <= rect[0] + rect[2] and rect[1] <= my <= rect[1] + rect[3])

            UIRenderer.draw_card(self.screen, rect, is_hover=is_hover, is_active=is_active, active_border_color=COLOR_GOLD, radius=11)
            if is_active:
                pygame.draw.rect(self.screen, COLOR_GOLD, (rect[0] + 18, rect[1] + rect[3] - 4, rect[2] - 36, 3), border_radius=2)

            txt_col = COLOR_GOLD if is_active else ((255, 255, 255) if is_hover else COLOR_TEXT_WHITE)
            sh = f_tab.render(label, True, (6, 8, 14))
            txt = f_tab.render(label, True, txt_col)
            tot_w = txt.get_width() + 20
            tx = rect[0] + (rect[2] - tot_w) // 2 + 20
            ty = rect[1] + (rect[3] - txt.get_height()) // 2
            IconRenderer.draw_badge_icon(self.screen, icon_k, tx - 11, rect[1] + rect[3] // 2, size=14)
            self.screen.blit(sh, (tx + 1, ty + 1))
            self.screen.blit(txt, (tx, ty))

        # Music Toggle Button
        music_rect = (665, 14, 125, 46)
        is_m_hover = (music_rect[0] <= mx <= music_rect[0] + music_rect[2] and music_rect[1] <= my <= music_rect[1] + music_rect[3])
        m_label = "Nhạc: BẬT" if self.sound.music_enabled else "Nhạc: TẮT"
        UIRenderer.draw_button(
            self.screen, music_rect, m_label, f_tab, is_hover=is_m_hover,
            bg_color=(36, 56, 92) if self.sound.music_enabled else (38, 42, 54),
            border_color=(95, 185, 255) if self.sound.music_enabled else (95, 105, 125),
            text_color=(165, 230, 255) if self.sound.music_enabled else (160, 165, 180),
            radius=10, icon_kind="music_on" if self.sound.music_enabled else "music_off"
        )

        # Sculpted Gold Treasury Pill
        gold_pill = (800, 14, 168, 46)
        pygame.draw.rect(self.screen, (18, 24, 38), gold_pill, border_radius=12)
        pygame.draw.rect(self.screen, (165, 125, 35), gold_pill, 2, border_radius=12)
        # Custom 3D Gold Coin Emblem
        coin_cx, coin_cy = gold_pill[0] + 24, gold_pill[1] + 23
        pygame.draw.circle(self.screen, (195, 130, 15), (coin_cx, coin_cy + 1), 13)
        pygame.draw.circle(self.screen, COLOR_GOLD, (coin_cx, coin_cy), 12)
        pygame.draw.circle(self.screen, (255, 248, 195), (coin_cx - 3, coin_cy - 3), 4)
        f_gold = self.font_cache.get(19, bold=True)
        gold_sh = f_gold.render(f"{self.gold} Vàng", True, (8, 10, 16))
        gold_txt = f_gold.render(f"{self.gold} Vàng", True, COLOR_GOLD)
        self.screen.blit(gold_sh, (coin_cx + 21, gold_pill[1] + 11))
        self.screen.blit(gold_txt, (coin_cx + 20, gold_pill[1] + 10))

        # Save Game Button
        save_rect = (980, 14, 130, 46)
        is_save_hover = (save_rect[0] <= mx <= save_rect[0] + save_rect[2] and save_rect[1] <= my <= save_rect[1] + save_rect[3])
        UIRenderer.draw_button(
            self.screen, save_rect, "Lưu Game", f_tab, is_hover=is_save_hover,
            bg_color=(36, 122, 72), border_color=COLOR_HP_GREEN, radius=10, icon_kind="save"
        )

    def draw_toast(self):
        f = self.font_cache.get(18, bold=True)
        t_surf = f.render(self.toast_msg, True, (255, 255, 255))
        w = t_surf.get_width() + 56
        h = 46
        rx = (SCREEN_WIDTH - w) // 2
        ry = 84

        toast_bg = pygame.Surface((w + 8, h + 8), pygame.SRCALPHA)
        pygame.draw.rect(toast_bg, (0, 0, 0, 130), (4, 5, w, h), border_radius=14)
        pygame.draw.rect(toast_bg, (16, 22, 36, 242), (0, 0, w, h), border_radius=14)
        self.screen.blit(toast_bg, (rx, ry))
        pygame.draw.rect(self.screen, COLOR_GOLD, (rx, ry, w, h), 2, border_radius=14)
        pygame.draw.circle(self.screen, COLOR_GOLD, (rx + 18, ry + h // 2), 5)
        self.screen.blit(t_surf, (rx + 32, ry + (h - t_surf.get_height()) // 2))

    # ---------------- DRAW FARM ----------------
    def draw_farm(self, ox, oy):
        bg_farm = self.img_loader.get("bg_farm")
        if bg_farm:
            self.screen.blit(bg_farm, (ox * 0.2, oy * 0.2))
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((12, 18, 30, 140))
            self.screen.blit(overlay, (0, 0))

        # Drifting cloud shadows sweeping slowly across the farm
        for _ci, (_spd, _cy, _cw) in enumerate([(11.0, 250, 340), (7.0, 470, 460), (15.0, 620, 280)]):
            _cx = int((self.anim_time * _spd + _ci * 430) % (SCREEN_WIDTH + 560) - 280)
            _cloud = pygame.Surface((_cw, 90), pygame.SRCALPHA)
            pygame.draw.ellipse(_cloud, (0, 0, 0, 34), (0, 18, _cw, 54))
            pygame.draw.ellipse(_cloud, (0, 0, 0, 26), (int(_cw * 0.22), 0, int(_cw * 0.55), 62))
            self.screen.blit(_cloud, (_cx, _cy))

        farm_pet = self.active_beast()
        f_pass = farm_pet.get_farm_passive()
        UIRenderer.draw_section_header(
            self.screen, 50 + ox, 86 + oy,
            "NÔNG TRẠI LINH THÚ THẦN THOẠI",
            f"Nội tại [{farm_pet.name}]: {f_pass['name']} — {f_pass['desc']}",
            self.font_cache
        )

        mx, my = self.mouse_pos
        btn_rect = (920 + ox, 95 + oy, 180, 46)
        is_h_hover = (btn_rect[0] <= mx <= btn_rect[0] + btn_rect[2] and btn_rect[1] <= my <= btn_rect[1] + btn_rect[3])
        f_btn = self.font_cache.get(15, bold=True)
        UIRenderer.draw_button(
            self.screen, btn_rect, "Gặt Nhanh Tất Cả", f_btn, is_hover=is_h_hover,
            bg_color=(200, 138, 24), border_color=COLOR_GOLD, radius=11, icon_kind="farm"
        )

        grid_start_x = 60 + ox
        grid_start_y = 165 + oy
        plot_w = 235
        plot_h = 205
        gap_x = 24
        gap_y = 24

        f_plot = self.font_cache.get(17, bold=True)
        f_plot_small = self.font_cache.get(13, bold=True)

        for i, plot in enumerate(self.plots):
            col = i % 4
            row = i // 4
            px = int(grid_start_x + col * (plot_w + gap_x))
            py = int(grid_start_y + row * (plot_h + gap_y))

            is_p_hover = (px <= mx <= px + plot_w and py <= my <= py + plot_h)

            # 1. Soft Plot Shadow
            sh_s = pygame.Surface((plot_w + 10, plot_h + 10), pygame.SRCALPHA)
            pygame.draw.rect(sh_s, (0, 0, 0, 110), (5, 6, plot_w, plot_h), border_radius=16)
            self.screen.blit(sh_s, (px - 5, py - 3))

            # 2. 3D Timber Outer Frame
            wood_outer = (92, 62, 38) if not is_p_hover else (118, 82, 50)
            pygame.draw.rect(self.screen, wood_outer, (px, py, plot_w, plot_h), border_radius=16)
            # Inner Soil Bed
            soil_color = (62, 42, 26) if not plot.watered else (36, 24, 15)
            pygame.draw.rect(self.screen, soil_color, (px + 6, py + 6, plot_w - 12, plot_h - 12), border_radius=12)

            # Deep Soil Furrows
            furrow_col = (48, 32, 19) if not plot.watered else (26, 17, 10)
            for furrow_y in range(py + 52, py + plot_h - 32, 24):
                pygame.draw.line(self.screen, furrow_col, (px + 18, furrow_y), (px + plot_w - 18, furrow_y), 4)

            # Glowing Border for state
            if plot.state == "ready":
                border_color = COLOR_GOLD
                border_w = 3
            elif plot.watered:
                border_color = (90, 195, 255)
                border_w = 2
            elif is_p_hover:
                border_color = COLOR_BORDER_GLOW
                border_w = 2
            else:
                border_color = (125, 92, 62)
                border_w = 2
            pygame.draw.rect(self.screen, border_color, (px, py, plot_w, plot_h), border_w, border_radius=16)

            # Corner gold rivets
            for rx_c, ry_c in [(px + 10, py + 10), (px + plot_w - 11, py + 10), (px + 10, py + plot_h - 11), (px + plot_w - 11, py + plot_h - 11)]:
                pygame.draw.circle(self.screen, (185, 145, 90), (rx_c, ry_c), 2)

            # Top Plot Status Pill
            pill_bg = pygame.Surface((plot_w - 24, 24), pygame.SRCALPHA)
            pygame.draw.rect(pill_bg, (14, 18, 28, 175), (0, 0, plot_w - 24, 24), border_radius=6)
            self.screen.blit(pill_bg, (px + 12, py + 10))

            tag_str = f"Ô ĐẤT #{i+1}" + ("  • ĐÃ TƯỚI" if plot.watered else "")
            p_header = f_plot_small.render(tag_str, True, (130, 220, 255) if plot.watered else (210, 190, 165))
            self.screen.blit(p_header, (px + 20, py + 13))

            cx = px + plot_w // 2
            cy = py + plot_h // 2 + 8

            if plot.state == "empty":
                # Subtle planting target circle
                pygame.draw.circle(self.screen, (80, 56, 36), (cx, cy - 4), 24, 2)
                txt = f_plot.render("Đất Trống", True, (185, 165, 140))
                self.screen.blit(txt, (cx - txt.get_width() // 2, cy - 15))
                hint = f_plot_small.render("Chọn hạt giống để gieo", True, (145, 125, 105))
                self.screen.blit(hint, (cx - hint.get_width() // 2, cy + 16))
            elif plot.state == "growing":
                c_data = CROPS_DATA.get(plot.crop_type, {})
                c_name = c_data.get("name", "Cây Trồng")
                c_color = c_data.get("color", (100, 200, 100))

                progress = plot.growth_progress
                sprout_h = int(16 + progress * 34)

                # Mound of rich soil at base
                pygame.draw.ellipse(self.screen, (42, 28, 16), (cx - 24, cy + 20, 48, 16))
                # Lush stem & leaves
                pygame.draw.line(self.screen, (65, 195, 75), (cx, cy + 26), (cx, cy + 26 - sprout_h), 6)
                pygame.draw.ellipse(self.screen, (85, 225, 95), (cx - 22, cy + 16 - sprout_h // 2, 22, 11))
                pygame.draw.ellipse(self.screen, (85, 225, 95), (cx + 2, cy + 12 - sprout_h // 2, 22, 11))

                # Growing elemental fruit bud at top
                IconRenderer.draw_item_icon(self.screen, plot.crop_type, cx, cy + 20 - sprout_h, radius=int(8 + progress * 9))

                c_txt = f_plot.render(c_name, True, c_color)
                self.screen.blit(c_txt, (cx - c_txt.get_width() // 2, py + 36))

                bar_w = plot_w - 32
                bar_h = 14
                bar_x = px + 16
                bar_y = py + plot_h - 28
                UIRenderer.draw_gradient_bar(
                    self.screen, bar_x, bar_y, bar_w, bar_h, progress,
                    (75, 230, 115), (30, 145, 65), f"Đang lớn: {int(progress * 100)}%", self.font_cache
                )
            elif plot.state == "ready":
                c_data = CROPS_DATA.get(plot.crop_type, {})
                c_name = c_data.get("name", "Nông Sản")
                c_color = c_data.get("color", COLOR_GOLD)

                pulse = (math.sin(self.anim_time * 5.5) + 1) * 2.5
                # Golden aura behind ripe crop
                aura_s = pygame.Surface((84, 84), pygame.SRCALPHA)
                pygame.draw.circle(aura_s, (c_color[0], c_color[1], c_color[2], 70), (42, 42), int(30 + pulse))
                self.screen.blit(aura_s, (cx - 42, cy - 48))

                # Lush bush & large ripe fruit icon
                pygame.draw.ellipse(self.screen, (45, 165, 65), (cx - 32, cy + 4, 64, 24))
                pygame.draw.ellipse(self.screen, (65, 205, 85), (cx - 26, cy, 52, 20))
                IconRenderer.draw_item_icon(self.screen, plot.crop_type, cx, cy - 10 - int(pulse * 0.6), radius=int(21 + pulse * 0.5))

                c_txt = f_plot.render(c_name, True, c_color)
                self.screen.blit(c_txt, (cx - c_txt.get_width() // 2, py + 36))

                # Golden harvest badge
                rib_w, rib_h = plot_w - 28, 24
                rib_x, rib_y = px + 14, py + plot_h - 32
                pygame.draw.rect(self.screen, (195, 135, 20), (rib_x, rib_y, rib_w, rib_h), border_radius=7)
                pygame.draw.rect(self.screen, COLOR_GOLD, (rib_x, rib_y, rib_w, rib_h), 1, border_radius=7)
                r_txt = f_plot_small.render("♦ ĐÃ CHÍN • THU HOẠCH ♦", True, (255, 255, 255))
                self.screen.blit(r_txt, (cx - r_txt.get_width() // 2, rib_y + 3))

        # Hiển thị Linh Thú như 1 Đối Tượng 3D Đồng Hành Trong Nông Trại
        pet_x = self.farm_pet_x + ox
        pet_y = self.farm_pet_y + oy
        hop_offset = (math.sin(self.pet_hop_timer * math.pi / 0.35) * 26) if self.pet_hop_timer > 0 else 0.0

        BeastRenderer.draw_beast(
            self.screen, farm_pet, pet_x, pet_y, scale=1.05,
            anim_time=self.anim_time, img_loader=self.img_loader, hop_offset=hop_offset
        )

        # Bảng tên kính mờ sang trọng & gợi ý cưng nựng
        f_tag = self.font_cache.get(13, bold=True)
        tag_str = f"{farm_pet.name} • Thân {farm_pet.happiness}% (Chạm cưng nựng)"
        tag_t = f_tag.render(tag_str, True, COLOR_GOLD)
        tag_w = tag_t.get_width() + 40
        tag_h = 26
        tag_bx = max(10, min(SCREEN_WIDTH - tag_w - 10, int(pet_x - tag_w // 2)))
        tag_by = int(pet_y - int(122 * 1.05) - hop_offset)
        tag_surf = pygame.Surface((tag_w, tag_h), pygame.SRCALPHA)
        pygame.draw.rect(tag_surf, (12, 18, 30, 225), (0, 0, tag_w, tag_h), border_radius=8)
        pygame.draw.rect(tag_surf, COLOR_GOLD, (0, 0, tag_w, tag_h), 1, border_radius=8)
        self.screen.blit(tag_surf, (tag_bx, tag_by))
        IconRenderer.draw_badge_icon(self.screen, "pet", tag_bx + 15, tag_by + tag_h // 2, size=12)
        self.screen.blit(tag_t, (tag_bx + 26, tag_by + 4))

        self.draw_farm_toolbar()

    def draw_farm_toolbar(self):
        panel_y = 602
        dock_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT - panel_y), pygame.SRCALPHA)
        pygame.draw.rect(dock_surf, (12, 17, 28, 242), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT - panel_y))
        pygame.draw.rect(dock_surf, (28, 38, 62, 120), (0, 0, SCREEN_WIDTH, 28))
        self.screen.blit(dock_surf, (0, panel_y))
        pygame.draw.line(self.screen, (52, 72, 110), (0, panel_y), (SCREEN_WIDTH, panel_y), 2)
        pygame.draw.line(self.screen, COLOR_GOLD, (40, panel_y + 1), (SCREEN_WIDTH - 40, panel_y + 1), 1)

        f_tool = self.font_cache.get(15, bold=True)
        f_count = self.font_cache.get(12, bold=True)

        tools = [
            ("water", "Bình Tưới", (75, 190, 255)),
            ("harvest", "Thu Hoạch", COLOR_GOLD),
            ("seed_fire", "Ớt Hỏa", CROPS_DATA["seed_fire"]["color"]),
            ("seed_water", "Dưa Băng", CROPS_DATA["seed_water"]["color"]),
            ("seed_wood", "Mộc Linh", CROPS_DATA["seed_wood"]["color"]),
            ("seed_thunder", "Ngô Sét", CROPS_DATA["seed_thunder"]["color"]),
            ("seed_golden", "Táo Vàng", CROPS_DATA["seed_golden"]["color"])
        ]

        tool_start_x = 40
        btn_w = 142
        btn_h = 58
        btn_y = 650
        mx, my = self.mouse_pos

        title_lbl = f_tool.render("THANH CÔNG CỤ & TÚI HẠT GIỐNG (Chọn công cụ rồi nhấp vào ô đất):", True, COLOR_TEXT_WHITE)
        IconRenderer.draw_badge_icon(self.screen, "farm", tool_start_x + 7, panel_y + 23, size=13)
        self.screen.blit(title_lbl, (tool_start_x + 20, panel_y + 14))

        for i, (tool_id, label, color) in enumerate(tools):
            bx = tool_start_x + i * (btn_w + 12)
            is_selected = (self.selected_tool == tool_id)
            is_hover = (bx <= mx <= bx + btn_w and btn_y <= my <= btn_y + btn_h)

            UIRenderer.draw_card(
                self.screen, (bx, btn_y, btn_w, btn_h),
                is_hover=is_hover, is_active=is_selected, active_border_color=COLOR_GOLD, radius=12
            )

            # Custom Vector Icon on the left of each tool button
            IconRenderer.draw_item_icon(self.screen, tool_id, bx + 26, btn_y + btn_h // 2, radius=14)

            txt = f_tool.render(label, True, color if (is_selected or is_hover) else COLOR_TEXT_WHITE)
            self.screen.blit(txt, (bx + 46, btn_y + 9))

            if tool_id.startswith("seed_"):
                cnt = self.inventory.get(tool_id, 0)
                cnt_txt = f_count.render(f"Số lượng: {cnt}", True, COLOR_GOLD if cnt > 0 else (130, 140, 155))
                self.screen.blit(cnt_txt, (bx + 46, btn_y + 33))
            else:
                act_txt = f_count.render("Vô hạn", True, (130, 190, 235))
                self.screen.blit(act_txt, (bx + 46, btn_y + 33))

    # ---------------- DRAW SANCTUARY (KHO PET THÔNG MINH & 3D EVOLUTION) ----------------
    def draw_sanctuary(self, ox, oy):
        bg_sanc = self.img_loader.get("bg_sanctuary")
        if bg_sanc:
            self.screen.blit(bg_sanc, (ox * 0.15, oy * 0.15))
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 14, 24, 155))
            self.screen.blit(overlay, (0, 0))

        f_bold = self.font_cache.get(16, bold=True)
        f_norm = self.font_cache.get(13)
        f_stat = self.font_cache.get(14, bold=True)
        mx, my = self.mouse_pos

        UIRenderer.draw_section_header(
            self.screen, 40 + ox, 84 + oy,
            "THÁNH ĐỊA LINH THÚ & TIẾN HÓA THẦN THOẠI",
            self.sanctuary_msg,
            self.font_cache
        )

        # ================= LEFT COLUMN: PET STORAGE GRID (460px wide) =================
        list_x = 40 + ox
        list_y = 156 + oy
        card_w = 460
        card_h = 77
        gap = 9
        total_pages = max(1, (len(self.beasts) + 5) // 6)
        self.sanctuary_page = max(0, min(self.sanctuary_page, total_pages - 1))

        lbl_pet_list = f_bold.render(f"ĐỘI HÌNH LINH THÚ ({len(self.beasts)}):", True, COLOR_TEXT_WHITE)
        IconRenderer.draw_badge_icon(self.screen, "pet", list_x + 8, list_y - 12, size=14)
        self.screen.blit(lbl_pet_list, (list_x + 22, list_y - 22))

        if total_pages > 1:
            f_pg = self.font_cache.get(12, bold=True)
            btn_pg_l = (list_x + 312, list_y - 25, 26, 22)
            btn_pg_r = (list_x + 434, list_y - 25, 26, 22)
            UIRenderer.draw_button(
                self.screen, btn_pg_l, "◄", f_pg,
                is_hover=(btn_pg_l[0] <= mx <= btn_pg_l[0] + btn_pg_l[2] and btn_pg_l[1] <= my <= btn_pg_l[1] + btn_pg_l[3]),
                bg_color=(36, 52, 84), border_color=(95, 145, 220), radius=5
            )
            pg_txt = f_pg.render(f"Trang {self.sanctuary_page + 1}/{total_pages}", True, COLOR_GOLD)
            self.screen.blit(pg_txt, (list_x + 386 - pg_txt.get_width() // 2, list_y - 21))
            UIRenderer.draw_button(
                self.screen, btn_pg_r, "►", f_pg,
                is_hover=(btn_pg_r[0] <= mx <= btn_pg_r[0] + btn_pg_r[2] and btn_pg_r[1] <= my <= btn_pg_r[1] + btn_pg_r[3]),
                bg_color=(36, 52, 84), border_color=(95, 145, 220), radius=5
            )

        page_start = self.sanctuary_page * 6
        for slot_i, beast in enumerate(self.beasts[page_start:page_start + 6]):
            actual_idx = page_start + slot_i
            by = list_y + slot_i * (card_h + gap)
            is_active = (actual_idx == self.active_beast_idx)
            is_card_hover = (list_x <= mx <= list_x + card_w and by <= my <= by + card_h)

            UIRenderer.draw_card(
                self.screen, (list_x, by, card_w, card_h),
                is_hover=is_card_hover, is_active=is_active, active_border_color=COLOR_GOLD, radius=13
            )

            # Circular 3D Beast Portrait Avatar
            BeastRenderer.draw_avatar(self.screen, beast, list_x + 38, by + card_h // 2, size=54, img_loader=self.img_loader)

            # Name & Stars
            stage_stars = "♦" * getattr(beast, "stage", 1)
            b_name = f_bold.render(f"{beast.name} {stage_stars}", True, COLOR_GOLD if is_active else COLOR_TEXT_WHITE)
            self.screen.blit(b_name, (list_x + 74, by + 11))

            b_info = f_norm.render(f"Hệ {beast.element} • Cấp {beast.level} • Thân {beast.happiness}% • HP {beast.hp}/{beast.max_hp}", True, COLOR_TEXT_MUTED)
            self.screen.blit(b_info, (list_x + 74, by + 36))

            # Button 1: [♦ Ra Trận]
            btn_active = (list_x + card_w - 170, by + 12, 85, 28)
            is_act_h = (btn_active[0] <= mx <= btn_active[0] + btn_active[2] and btn_active[1] <= my <= btn_active[1] + btn_active[3])
            UIRenderer.draw_button(
                self.screen, btn_active, "♦ Ra Trận" if is_active else "Chọn Ra", f_norm,
                is_hover=is_act_h,
                bg_color=(36, 125, 72) if is_active else (42, 54, 80),
                border_color=COLOR_HP_GREEN if is_active else (85, 110, 155),
                radius=6
            )

            # Button 2: [Bán]
            btn_sell = (list_x + card_w - 78, by + 12, 68, 28)
            is_sell_h = (btn_sell[0] <= mx <= btn_sell[0] + btn_sell[2] and btn_sell[1] <= my <= btn_sell[1] + btn_sell[3])
            UIRenderer.draw_button(
                self.screen, btn_sell, "Bán", f_norm,
                is_hover=is_sell_h,
                bg_color=(125, 38, 42), border_color=(225, 85, 90), radius=6, icon_kind="gold"
            )

            # Evolution Ready Notice on card
            can_evo, _ = beast.can_evolve()
            if can_evo:
                evo_ready_tag = f_norm.render("♦ ĐỦ CẤP TIẾN HÓA!", True, COLOR_GOLD)
                self.screen.blit(evo_ready_tag, (list_x + card_w - evo_ready_tag.get_width() - 12, by + 48))

        # ================= RIGHT COLUMN: 3D BEAST MODEL & TRAINING (580px wide) =================
        active_beast = self.active_beast()
        right_panel_x = 520 + ox
        right_panel_y = 150 + oy
        right_panel_w = 580
        right_panel_h = 560

        UIRenderer.draw_card(self.screen, (right_panel_x, right_panel_y, right_panel_w, right_panel_h), is_active=True, active_border_color=(85, 125, 195), radius=16)

        # Arcane Showcase Pedestal & Spotlight behind 3D Beast
        model_cx = right_panel_x + 145
        model_cy = right_panel_y + 130
        elem_col = ELEMENT_COLORS.get(active_beast.element, COLOR_GOLD)

        # Glowing radial aura behind showcase beast
        spot_s = pygame.Surface((240, 240), pygame.SRCALPHA)
        pygame.draw.circle(spot_s, (elem_col[0], elem_col[1], elem_col[2], 32), (120, 120), 105)
        pygame.draw.circle(spot_s, (elem_col[0], elem_col[1], elem_col[2], 55), (120, 120), 68)
        self.screen.blit(spot_s, (model_cx - 120, model_cy - 120))

        # Sculpted stone/magic pedestal ring at beast feet
        ped_y = model_cy + 78
        pygame.draw.ellipse(self.screen, (24, 34, 56), (model_cx - 95, ped_y - 16, 190, 38))
        pygame.draw.ellipse(self.screen, elem_col, (model_cx - 95, ped_y - 16, 190, 38), 2)
        pygame.draw.ellipse(self.screen, (38, 52, 84), (model_cx - 72, ped_y - 10, 144, 24))

        hop_offset = (math.sin(self.pet_hop_timer * math.pi / 0.35) * 26) if self.pet_hop_timer > 0 else 0.0
        cur_preview_stage = getattr(self, "preview_stage_override", None)
        BeastRenderer.draw_beast(
            self.screen, active_beast, model_cx, model_cy + 4, scale=1.16,
            anim_time=self.anim_time, img_loader=self.img_loader, hop_offset=hop_offset,
            stage_override=cur_preview_stage
        )

        # 3D Evolution Form Preview Selector ([Bậc 1] [Bậc 2] [Bậc 3])
        prev_y = right_panel_y + 12
        f_rot = self.font_cache.get(12, bold=True)
        shown_stage = cur_preview_stage if cur_preview_stage is not None else active_beast.stage
        for st_idx in (1, 2, 3):
            px_b = right_panel_x + 28 + (st_idx - 1) * 80
            b_rect = (px_b, prev_y, 74, 24)
            is_sel = (shown_stage == st_idx)
            is_hov = (b_rect[0] <= mx <= b_rect[0] + b_rect[2] and b_rect[1] <= my <= b_rect[1] + b_rect[3])
            lbl_st = f"Bậc {st_idx} " + ("♦" * st_idx)
            UIRenderer.draw_button(
                self.screen, b_rect, lbl_st, f_rot, is_hover=is_hov,
                bg_color=(175, 112, 22) if is_sel else (32, 44, 68),
                border_color=COLOR_GOLD if is_sel else (82, 112, 165), radius=6
            )

        # (Beasts use flat 2D illustrated sprites now — no rotate controls.)

        # Right side of Model: Beast Header & Stats
        info_x = right_panel_x + 285
        info_y = right_panel_y + 20

        st_info = active_beast.get_stage_info()
        f_name_big = self.font_cache.get(22, bold=True)
        name_t = f_name_big.render(f"{active_beast.name}", True, COLOR_GOLD)
        self.screen.blit(name_t, (info_x, info_y))

        title_t = f_bold.render(f"{st_info['title']} • Hệ {active_beast.element} • Cấp {active_beast.level}", True, elem_col)
        self.screen.blit(title_t, (info_x, info_y + 28))

        desc_font = self.font_cache.get(11)
        desc_t = desc_font.render(st_info['desc'], True, COLOR_TEXT_MUTED)
        if desc_t.get_width() > 278:
            # Trim gracefully within panel border
            txt_s = st_info['desc']
            while len(txt_s) > 10 and desc_font.size(txt_s + "...")[0] > 278:
                txt_s = txt_s[:-1]
            desc_t = desc_font.render(txt_s + "...", True, COLOR_TEXT_MUTED)
        self.screen.blit(desc_t, (info_x, info_y + 53))

        # HP / MP / EXP Bars
        hp_pct = max(0.0, active_beast.hp / active_beast.max_hp)
        UIRenderer.draw_gradient_bar(self.screen, info_x, info_y + 76, 270, 16, hp_pct, COLOR_HP_GREEN, COLOR_HP_GREEN_DARK, f"HP: {active_beast.hp}/{active_beast.max_hp}", self.font_cache)

        mp_pct = max(0.0, active_beast.mp / active_beast.max_mp)
        UIRenderer.draw_gradient_bar(self.screen, info_x, info_y + 98, 270, 15, mp_pct, COLOR_MP_BLUE, COLOR_MP_BLUE_DARK, f"MP: {active_beast.mp}/{active_beast.max_mp}", self.font_cache)

        exp_pct = max(0.0, min(1.0, active_beast.exp / active_beast.max_exp))
        UIRenderer.draw_gradient_bar(self.screen, info_x, info_y + 119, 270, 15, exp_pct, (185, 115, 255), (125, 55, 205), f"EXP: {active_beast.exp}/{active_beast.max_exp}", self.font_cache)

        # Numerical Stats in horizontal badges
        badge_y = info_y + 142
        stat_items = [
            ("sword", f"Công: {active_beast.get_effective_atk()}", (255, 110, 95)),
            ("shield", f"Thủ: {active_beast.get_effective_def()}", (105, 205, 255)),
            ("lightning", f"Tốc: {active_beast.spd}", COLOR_GOLD)
        ]
        for si, (icon_k, s_label, s_col) in enumerate(stat_items):
            bx = info_x + si * 92
            pygame.draw.rect(self.screen, (26, 34, 52), (bx, badge_y, 88, 26), border_radius=7)
            pygame.draw.rect(self.screen, s_col, (bx, badge_y, 88, 26), 1, border_radius=7)
            stxt = self.font_cache.get(12, bold=True).render(s_label, True, s_col)
            tot_bw = stxt.get_width() + 16
            tx_b = bx + (88 - tot_bw) // 2 + 16
            IconRenderer.draw_badge_icon(self.screen, icon_k, tx_b - 9, badge_y + 13, size=11, color=s_col)
            self.screen.blit(stxt, (tx_b, badge_y + 5))

        # Bonding / Thân thiết bar & Farm Passive info
        bond_y = badge_y + 32
        bond_pct = active_beast.happiness / 100.0
        bond_label = f"Thân Thiết: {active_beast.happiness}%" + (" (♦ +15% Công/Thủ!)" if active_beast.happiness >= 100 else "")
        UIRenderer.draw_gradient_bar(self.screen, info_x, bond_y, 270, 15, bond_pct, (255, 120, 185), (195, 55, 120), bond_label, self.font_cache)

        # Farm Passive Card
        f_pass = active_beast.get_farm_passive()
        pass_card_y = bond_y + 20
        pygame.draw.rect(self.screen, (22, 30, 48), (info_x, pass_card_y, 270, 44), border_radius=8)
        pygame.draw.rect(self.screen, (70, 105, 155), (info_x, pass_card_y, 270, 44), 1, border_radius=8)

        IconRenderer.draw_badge_icon(self.screen, "home", info_x + 16, pass_card_y + 13, size=12)
        t_pname = f_stat.render(f"Nội tại: {f_pass['name']}", True, (135, 225, 255))
        self.screen.blit(t_pname, (info_x + 26, pass_card_y + 4))
        t_pdesc = self.font_cache.get(12).render(f_pass['desc'], True, COLOR_TEXT_MUTED)
        self.screen.blit(t_pdesc, (info_x + 10, pass_card_y + 24))

        # Divider line
        div_y = right_panel_y + 265
        pygame.draw.line(self.screen, COLOR_BORDER, (right_panel_x + 20, div_y), (right_panel_x + right_panel_w - 20, div_y), 1)

        # 3 Main Action Buttons
        can_evo, evo_hint = active_beast.can_evolve()
        btn_evo = (right_panel_x + 25, div_y + 16, 175, 48)
        is_evo_h = (btn_evo[0] <= mx <= btn_evo[0] + btn_evo[2] and btn_evo[1] <= my <= btn_evo[1] + btn_evo[3])
        UIRenderer.draw_button(
            self.screen, btn_evo, "TIẾN HÓA", f_bold, is_hover=is_evo_h,
            bg_color=(195, 125, 22), border_color=COLOR_GOLD, radius=10, enabled=can_evo, icon_kind="evo"
        )

        btn_skill = (right_panel_x + 215, div_y + 16, 170, 48)
        is_sk_h = (btn_skill[0] <= mx <= btn_skill[0] + btn_skill[2] and btn_skill[1] <= my <= btn_skill[1] + btn_skill[3])
        UIRenderer.draw_button(
            self.screen, btn_skill, "Đổi Chiêu", f_bold, is_hover=is_sk_h,
            bg_color=(42, 72, 130), border_color=(105, 175, 255), radius=10, icon_kind="scroll"
        )

        btn_rest = (right_panel_x + 400, div_y + 16, 155, 48)
        is_r_h = (btn_rest[0] <= mx <= btn_rest[0] + btn_rest[2] and btn_rest[1] <= my <= btn_rest[1] + btn_rest[3])
        UIRenderer.draw_button(
            self.screen, btn_rest, "Hồi Phục", f_bold, is_hover=is_r_h,
            bg_color=(34, 118, 68), border_color=COLOR_HP_GREEN, radius=10, icon_kind="rest"
        )

        # Evolution Hint / Condition Line
        evo_desc_txt = f_norm.render(f"♦ Tiến hóa: {evo_hint}", True, COLOR_GOLD if can_evo else (165, 180, 205))
        self.screen.blit(evo_desc_txt, (right_panel_x + 25, div_y + 72))

        # Feeding Section (Cho ăn 5 loại nông sản với icon minh họa)
        feed_lbl = f_bold.render("LINH QUẢ NÔNG TRẠI (TĂNG VĨNH VIỄN CHỈ SỐ & EXP):", True, COLOR_TEXT_WHITE)
        self.screen.blit(feed_lbl, (right_panel_x + 25, div_y + 96))

        feed_x = right_panel_x + 25
        feed_y = div_y + 120
        feed_w = 98
        feed_h = 70
        gap_f = 11

        crops_feed = [
            ("crop_fire", "Ớt Hỏa", "+3 ATK", CROPS_DATA["seed_fire"]["color"]),
            ("crop_water", "Dưa Băng", "+15 HP", CROPS_DATA["seed_water"]["color"]),
            ("crop_wood", "Quả Mộc", "+2 DEF", CROPS_DATA["seed_wood"]["color"]),
            ("crop_thunder", "Ngô Sét", "+2 SPD", CROPS_DATA["seed_thunder"]["color"]),
            ("crop_golden", "Táo Vàng", "+ALL", CROPS_DATA["seed_golden"]["color"])
        ]

        for fi, (c_id, c_name, c_buff, c_col) in enumerate(crops_feed):
            fx = feed_x + fi * (feed_w + gap_f)
            cnt = self.inventory.get(c_id, 0)
            is_feed_h = (fx <= mx <= fx + feed_w and feed_y <= my <= feed_y + feed_h)

            UIRenderer.draw_card(
                self.screen, (fx, feed_y, feed_w, feed_h),
                is_hover=is_feed_h and cnt > 0, is_active=(cnt > 0 and is_feed_h),
                active_border_color=c_col, radius=10
            )

            # Mini fruit icon on left of card
            IconRenderer.draw_item_icon(self.screen, c_id, fx + 20, feed_y + 24, radius=10)

            fn = self.font_cache.get(13, bold=True).render(c_name, True, c_col)
            self.screen.blit(fn, (fx + 34, feed_y + 6))

            fb = self.font_cache.get(12, bold=True).render(c_buff, True, (255, 235, 145))
            self.screen.blit(fb, (fx + 34, feed_y + 24))

            fc = f_norm.render(f"Kho: {cnt}", True, COLOR_GOLD if cnt > 0 else (120, 128, 145))
            self.screen.blit(fc, (fx + (feed_w - fc.get_width()) // 2, feed_y + 46))

        # Bottom Hatch Egg Button with inventory counter
        total_eggs = self.inventory.get("mystery_egg", 0) + self.inventory.get("egg_thunder", 0) + self.inventory.get("egg_golden", 0) + self.inventory.get("egg_light", 0)
        btn_hatch = (right_panel_x + 25, right_panel_y + right_panel_h - 52, 210, 42)
        is_hatch_h = (btn_hatch[0] <= mx <= btn_hatch[0] + btn_hatch[2] and btn_hatch[1] <= my <= btn_hatch[1] + btn_hatch[3])
        has_egg = total_eggs > 0
        UIRenderer.draw_button(
            self.screen, btn_hatch, f"Ấp Trứng ({total_eggs})", f_bold, is_hover=is_hatch_h,
            bg_color=(195, 120, 28), border_color=COLOR_GOLD, radius=9, enabled=has_egg, icon_kind="egg"
        )

        lbl_egg_info = f_norm.render(
            "Ấp trứng thần thú mới để bổ sung chiến lực!" if has_egg else "Mua trứng tại Cửa Hàng hoặc thắng Đấu Trường!",
            True, COLOR_GOLD if has_egg else COLOR_TEXT_MUTED
        )
        self.screen.blit(lbl_egg_info, (right_panel_x + 248, right_panel_y + right_panel_h - 40))

    # ---------------- DRAW HATCHING ANIMATION MODAL ----------------
    def draw_hatching_modal(self):
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((6, 9, 18, 238))
        self.screen.blit(dim, (0, 0))

        cx = SCREEN_WIDTH // 2
        cy = SCREEN_HEIGHT // 2

        f_big = self.font_cache.get(28, bold=True)
        f_mid = self.font_cache.get(18, bold=True)
        f_norm = self.font_cache.get(15)

        # Magic Pedestal
        ped_y = cy + 90
        pygame.draw.ellipse(self.screen, (28, 40, 68), (cx - 160, ped_y - 26, 320, 54))
        pygame.draw.ellipse(self.screen, COLOR_GOLD if self.hatched_beast else COLOR_BORDER_GLOW, (cx - 160, ped_y - 26, 320, 54), 2)
        pygame.draw.ellipse(self.screen, (48, 72, 118), (cx - 115, ped_y - 16, 230, 34))

        # Rotating/pulsing glow aura
        pulse = 0.5 + 0.5 * math.sin(self.anim_time * 5.0)
        aura_rad = int(95 + 32 * pulse)
        aura_surf = pygame.Surface((aura_rad * 2, aura_rad * 2), pygame.SRCALPHA)
        aura_col = (255, 215, 80, int(65 + 50 * pulse)) if self.hatched_beast else (100, 185, 255, int(55 + 40 * pulse))
        pygame.draw.circle(aura_surf, aura_col, (aura_rad, aura_rad), aura_rad)
        self.screen.blit(aura_surf, (cx - aura_rad, ped_y - 30 - aura_rad))

        if self.hatched_beast is None:
            shake = math.sin(self.hatching_timer * 22.0) * 12.0
            egg_w, egg_h = 92, 122
            egg_surf = pygame.Surface((egg_w + 30, egg_h + 30), pygame.SRCALPHA)

            egg_col = (255, 215, 60) if self.hatching_egg == "egg_golden" else ((255, 240, 170) if self.hatching_egg == "egg_light" else ((160, 220, 255) if self.hatching_egg == "egg_thunder" else (240, 185, 120)))
            pygame.draw.ellipse(egg_surf, (20, 25, 35), (15, 15, egg_w, egg_h))
            pygame.draw.ellipse(egg_surf, egg_col, (15, 15, egg_w, egg_h))
            pygame.draw.ellipse(egg_surf, (255, 255, 255, 165), (28, 25, egg_w * 0.45, egg_h * 0.5))

            if self.hatching_timer < 1.6:
                crack_col = (255, 255, 255)
                pygame.draw.lines(egg_surf, crack_col, False, [(60, 45), (52, 65), (68, 78), (55, 100)], 3)
                if self.hatching_timer < 1.0:
                    pygame.draw.lines(egg_surf, crack_col, False, [(52, 65), (35, 75), (42, 95)], 2)
                    pygame.draw.lines(egg_surf, crack_col, False, [(68, 78), (85, 85), (78, 105)], 2)

            rot_egg = pygame.transform.rotate(egg_surf, shake)
            self.screen.blit(rot_egg, (cx - rot_egg.get_width() // 2, ped_y - 30 - rot_egg.get_height() // 2))

            t_egg = f_big.render("ĐANG ẤP TRỨNG MA THUẬT...", True, COLOR_GOLD)
            self.screen.blit(t_egg, (cx - t_egg.get_width() // 2, cy - 170))

            t_desc = f_norm.render("Năng lượng nguyên tố đang hội tụ... Vỏ trứng sắp nứt! (Nhấp chuột để mở nhanh)", True, COLOR_TEXT_WHITE)
            self.screen.blit(t_desc, (cx - t_desc.get_width() // 2, cy - 130))
        else:
            b = self.hatched_beast
            BeastRenderer.draw_beast(
                self.screen, b, cx, ped_y - 20, scale=1.75,
                anim_time=self.anim_time, img_loader=self.img_loader, is_player=True
            )

            t_congrats = f_big.render("♦ CHÚC MỪNG! THẦN THÚ ĐÃ NỞ RA! ♦", True, COLOR_GOLD)
            self.screen.blit(t_congrats, (cx - t_congrats.get_width() // 2, cy - 205))

            elem_col = ELEMENT_COLORS.get(b.element, (255, 255, 255))
            t_name = f_big.render(f"{b.name} (Hệ {b.element})", True, elem_col)
            self.screen.blit(t_name, (cx - t_name.get_width() // 2, cy - 165))

            t_info = f_mid.render(f"Cấp độ: {b.level} • HP: {b.max_hp} • ATK: {b.atk} • DEF: {b.defense} • SPD: {b.spd}", True, COLOR_TEXT_WHITE)
            self.screen.blit(t_info, (cx - t_info.get_width() // 2, cy - 130))

            pass_info = b.get_farm_passive()
            t_pass = f_norm.render(f"Nội tại nông trại: [{pass_info['name']}] - {pass_info['desc']}", True, (160, 225, 255))
            self.screen.blit(t_pass, (cx - t_pass.get_width() // 2, cy + 140))

            btn_claim = (cx - 140, cy + 175, 280, 52)
            UIRenderer.draw_button(
                self.screen, btn_claim, "NHẬN CHIẾN THÚ", f_mid, is_hover=True,
                bg_color=(40, 140, 75), border_color=COLOR_HP_GREEN, radius=12, icon_kind="pet"
            )

    # ---------------- DRAW SELL PET CONFIRMATION MODAL ----------------
    def draw_sell_modal(self):
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 6, 14, 225))
        self.screen.blit(dim, (0, 0))

        mw, mh = 490, 270
        mx = (SCREEN_WIDTH - mw) // 2
        my = (SCREEN_HEIGHT - mh) // 2

        UIRenderer.draw_card(self.screen, (mx, my, mw, mh), is_active=True, active_border_color=(235, 85, 90), radius=16)

        f_title = self.font_cache.get(22, bold=True)
        f_norm = self.font_cache.get(16)
        f_btn = self.font_cache.get(17, bold=True)
        m_pos = self.mouse_pos

        idx = self.sell_pet_modal_idx
        if 0 <= idx < len(self.beasts):
            beast = self.beasts[idx]
            sell_val = beast.get_sell_value()

            t = f_title.render("XÁC NHẬN BÁN LINH THÚ", True, COLOR_GOLD)
            self.screen.blit(t, (mx + (mw - t.get_width()) // 2, my + 24))

            BeastRenderer.draw_avatar(self.screen, beast, mx + 64, my + 104, size=58, img_loader=self.img_loader)

            q1 = f_norm.render(f"Bạn muốn bán [{beast.name}] (Cấp {beast.level})?", True, COLOR_TEXT_WHITE)
            self.screen.blit(q1, (mx + 106, my + 82))

            q2 = f_norm.render(f"Nhận ngay vào ngân khố: +{sell_val} Vàng!", True, COLOR_GOLD)
            self.screen.blit(q2, (mx + 106, my + 112))

            btn_yes = (mx + 60, my + 175, 140, 48)
            is_y_h = (btn_yes[0] <= m_pos[0] <= btn_yes[0] + btn_yes[2] and btn_yes[1] <= m_pos[1] <= btn_yes[1] + btn_yes[3])
            UIRenderer.draw_button(
                self.screen, btn_yes, "ĐỒNG Ý BÁN", f_btn, is_hover=is_y_h,
                bg_color=(165, 42, 48), border_color=(245, 95, 100), radius=10
            )

            btn_no = (mx + 280, my + 175, 140, 48)
            is_n_h = (btn_no[0] <= m_pos[0] <= btn_no[0] + btn_no[2] and btn_no[1] <= m_pos[1] <= btn_no[1] + btn_no[3])
            UIRenderer.draw_button(
                self.screen, btn_no, "HỦY BỎ", f_btn, is_hover=is_n_h,
                bg_color=(48, 64, 96), border_color=(110, 150, 215), radius=10
            )

    # ---------------- DRAW SKILL CUSTOMIZATION MODAL ----------------
    def draw_skill_modal(self):
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 6, 14, 220))
        self.screen.blit(dim, (0, 0))

        mw, mh = 860, 580
        mx = (SCREEN_WIDTH - mw) // 2
        my = (SCREEN_HEIGHT - mh) // 2

        UIRenderer.draw_card(self.screen, (mx, my, mw, mh), is_active=True, active_border_color=COLOR_BORDER_GLOW, radius=18)

        f_title = self.font_cache.get(23, bold=True)
        f_sub = self.font_cache.get(14)
        f_name = self.font_cache.get(16, bold=True)
        f_desc = self.font_cache.get(13)

        beast = self.active_beast()
        BeastRenderer.draw_avatar(self.screen, beast, mx + 52, my + 44, size=46, img_loader=self.img_loader)

        t = f_title.render(f"TÙY CHỈNH BỘ CHIÊU THỨC — {beast.name}", True, COLOR_GOLD)
        self.screen.blit(t, (mx + 86, my + 20))

        sub = f_sub.render("Nhấp vào chiêu thức để Trang Bị hoặc Tháo Ra. Tối đa 4 kỹ năng mang vào trận đấu.", True, COLOR_TEXT_MUTED)
        self.screen.blit(sub, (mx + 86, my + 50))

        x_btn = (mx + mw - 50, my + 20, 32, 32)
        pygame.draw.rect(self.screen, (145, 42, 48), x_btn, border_radius=8)
        pygame.draw.rect(self.screen, (235, 95, 100), x_btn, 1, border_radius=8)
        x_txt = f_title.render("×", True, (255, 255, 255))
        self.screen.blit(x_txt, (x_btn[0] + 8, x_btn[1] - 2))

        eq_lbl = f_name.render("BỘ CHIÊU ĐANG XUẤT TRẬN (Tối đa 4 ô):", True, COLOR_TEXT_WHITE)
        self.screen.blit(eq_lbl, (mx + 35, my + 86))

        eq_start_x = mx + 35
        eq_y = my + 114
        slot_w = 185
        slot_h = 75

        m_pos = self.mouse_pos
        for i in range(4):
            sx = eq_start_x + i * (slot_w + 14)
            is_slot_hover = (sx <= m_pos[0] <= sx + slot_w and eq_y <= m_pos[1] <= eq_y + slot_h)

            if i < len(beast.skills):
                s = beast.skills[i]
                col = ELEMENT_COLORS.get(s.element, (200, 200, 200))
                UIRenderer.draw_card(self.screen, (sx, eq_y, slot_w, slot_h), is_hover=is_slot_hover, is_active=True, active_border_color=col, radius=11)

                sn = f_name.render(s.name, True, col)
                self.screen.blit(sn, (sx + 12, eq_y + 10))

                sc = f_desc.render(f"Hệ {s.element} • {s.mp_cost} MP", True, COLOR_TEXT_MUTED)
                self.screen.blit(sc, (sx + 12, eq_y + 34))

                sp = f_desc.render(f"Uy lực: {s.base_power}" if s.base_power > 0 else f"Hiệu ứng: {s.effect_type}", True, COLOR_GOLD)
                self.screen.blit(sp, (sx + 12, eq_y + 52))
            else:
                pygame.draw.rect(self.screen, (22, 28, 42), (sx, eq_y, slot_w, slot_h), border_radius=11)
                pygame.draw.rect(self.screen, (58, 70, 95), (sx, eq_y, slot_w, slot_h), 1, border_radius=11)
                empty_t = f_desc.render("[ Ô Kỹ Năng Trống ]", True, (115, 128, 150))
                self.screen.blit(empty_t, (sx + (slot_w - empty_t.get_width()) // 2, eq_y + 28))

        total_pages = max(1, (len(beast.learned_skills) + 7) // 8)
        self.skill_modal_page = max(0, min(self.skill_modal_page, total_pages - 1))
        pool_lbl = f_name.render(f"KHO CHIÊU THỨC ĐÃ LĨNH HỘI ({len(beast.learned_skills)} kỹ năng):", True, COLOR_TEXT_WHITE)
        self.screen.blit(pool_lbl, (mx + 35, my + 208))

        if total_pages > 1:
            f_pg = self.font_cache.get(12, bold=True)
            btn_sp_l = (mx + mw - 148, my + 204, 28, 24)
            btn_sp_r = (mx + mw - 63, my + 204, 28, 24)
            UIRenderer.draw_button(
                self.screen, btn_sp_l, "◄", f_pg,
                is_hover=(btn_sp_l[0] <= m_pos[0] <= btn_sp_l[0] + btn_sp_l[2] and btn_sp_l[1] <= m_pos[1] <= btn_sp_l[1] + btn_sp_l[3]),
                bg_color=(36, 52, 84), border_color=(95, 145, 220), radius=5
            )
            pg_txt = f_pg.render(f"{self.skill_modal_page + 1}/{total_pages}", True, COLOR_GOLD)
            self.screen.blit(pg_txt, (mx + mw - 92 - pg_txt.get_width() // 2, my + 208))
            UIRenderer.draw_button(
                self.screen, btn_sp_r, "►", f_pg,
                is_hover=(btn_sp_r[0] <= m_pos[0] <= btn_sp_r[0] + btn_sp_r[2] and btn_sp_r[1] <= m_pos[1] <= btn_sp_r[1] + btn_sp_r[3]),
                bg_color=(36, 52, 84), border_color=(95, 145, 220), radius=5
            )

        pool_start_x = mx + 35
        pool_start_y = my + 240
        card_w = 380
        card_h = 68
        gap_x = 18
        gap_y = 12
        p_start = self.skill_modal_page * 8

        for slot_i, l_skill in enumerate(beast.learned_skills[p_start:p_start + 8]):
            col = slot_i % 2
            row = slot_i // 2
            bx = pool_start_x + col * (card_w + gap_x)
            by = pool_start_y + row * (card_h + gap_y)

            is_equipped = any(s.name == l_skill.name for s in beast.skills)
            is_hover = (bx <= m_pos[0] <= bx + card_w and by <= m_pos[1] <= by + card_h)

            elem_col = ELEMENT_COLORS.get(l_skill.element, (220, 220, 220))
            UIRenderer.draw_card(
                self.screen, (bx, by, card_w, card_h),
                is_hover=is_hover, is_active=is_equipped,
                active_border_color=COLOR_GOLD if is_equipped else elem_col, radius=10
            )

            sn = f_name.render(l_skill.name, True, elem_col)
            self.screen.blit(sn, (bx + 14, by + 8))

            tag_str = "♦ ĐANG DÙNG" if is_equipped else "+ TRANG BỊ"
            tag_color = COLOR_GOLD if is_equipped else (130, 205, 255)
            st = f_desc.render(tag_str, True, tag_color)
            self.screen.blit(st, (bx + card_w - st.get_width() - 14, by + 10))

            sd = f_desc.render(l_skill.description, True, COLOR_TEXT_MUTED)
            self.screen.blit(sd, (bx + 14, by + 31))

            scost = f_desc.render(f"Tiêu hao: {l_skill.mp_cost} MP  |  Uy lực: {l_skill.base_power}", True, COLOR_GOLD if l_skill.base_power > 0 else (105, 230, 155))
            self.screen.blit(scost, (bx + 14, by + 48))

        btn_f = (mx + (mw - 180) // 2, my + mh - 58, 180, 44)
        is_f_h = (btn_f[0] <= m_pos[0] <= btn_f[0] + btn_f[2] and btn_f[1] <= m_pos[1] <= btn_f[1] + btn_f[3])
        UIRenderer.draw_button(
            self.screen, btn_f, "XONG / LƯU CHIÊU", f_name, is_hover=is_f_h,
            bg_color=(38, 130, 75), border_color=COLOR_HP_GREEN, radius=10
        )

    # ---------------- DRAW ARENA SELECT ----------------
    def draw_arena_select(self, ox, oy):
        bg_arena = self.img_loader.get("bg_arena")
        if bg_arena:
            scaled_bg = pygame.transform.smoothscale(bg_arena, (SCREEN_WIDTH, SCREEN_HEIGHT))
            self.screen.blit(scaled_bg, (ox * 0.15, oy * 0.15))
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 14, 24, 185))
            self.screen.blit(overlay, (0, 0))

        f_bold = self.font_cache.get(18, bold=True)
        f_norm = self.font_cache.get(13)

        active_b = self.active_beast()
        UIRenderer.draw_section_header(
            self.screen, 70 + ox, 86 + oy,
            "ĐẤU TRƯỜNG THỬ THÁCH — VƯỢT THÁP THẦN THÚ",
            f"Chiến thú xuất trận: {active_b.name} (Hệ {active_b.element} • Cấp {active_b.level} • Bậc {active_b.stage} • HP {active_b.hp}/{active_b.max_hp})",
            self.font_cache
        )

        # Mini active beast badge on top-right of Arena screen
        BeastRenderer.draw_avatar(self.screen, active_b, 1035 + ox, 112 + oy, size=56, img_loader=self.img_loader)

        start_x = 70 + ox
        start_y = 150 + oy
        card_w = 480
        card_h = 120
        gap_x = 30
        gap_y = 20
        mx, my = self.mouse_pos

        if not hasattr(self, "_stage_preview_enemies"):
            self._stage_preview_enemies = [st["enemy"]() for st in DUNGEON_STAGES]

        for i, stage_info in enumerate(DUNGEON_STAGES):
            col = i % 2
            row = i // 2
            bx = start_x + col * (card_w + gap_x)
            by = start_y + row * (card_h + gap_y)

            stage_num = stage_info["stage"]
            is_unlocked = (stage_num <= self.max_unlocked_stage)
            is_card_hover = (bx <= mx <= bx + card_w and by <= my <= by + card_h)

            preview_enemy = self._stage_preview_enemies[i]
            e_col = ELEMENT_COLORS.get(preview_enemy.element, COLOR_GOLD)

            UIRenderer.draw_card(
                self.screen, (bx, by, card_w, card_h),
                is_hover=is_card_hover and is_unlocked,
                is_active=(stage_num == self.max_unlocked_stage),
                active_border_color=COLOR_GOLD, radius=14
            )

            # Boss / Enemy 3D Avatar Preview on the left of card
            BeastRenderer.draw_avatar(self.screen, preview_enemy, bx + 44, by + card_h // 2, size=62, img_loader=self.img_loader)

            # Stage Pill
            pill_rect = (bx + 84, by + 14, 72, 26)
            pygame.draw.rect(self.screen, (215, 70, 48) if is_unlocked else (52, 58, 72), pill_rect, border_radius=6)
            pygame.draw.rect(self.screen, e_col if is_unlocked else (85, 92, 110), pill_rect, 1, border_radius=6)
            p_txt = self.font_cache.get(14, bold=True).render(f"Ải {stage_num}", True, (255, 255, 255))
            self.screen.blit(p_txt, (pill_rect[0] + (pill_rect[2] - p_txt.get_width()) // 2, pill_rect[1] + 3))

            s_name = f_bold.render(stage_info["name"], True, COLOR_TEXT_WHITE if is_unlocked else (125, 132, 148))
            self.screen.blit(s_name, (bx + 166, by + 14))

            s_desc = f_norm.render(
                stage_info["desc"] if is_unlocked else "[Chưa mở khóa] Hãy vượt qua ải trước",
                True, COLOR_TEXT_MUTED if is_unlocked else (100, 108, 125)
            )
            self.screen.blit(s_desc, (bx + 84, by + 48))

            if is_unlocked:
                rew = f_norm.render(f"Thưởng: +{stage_info['reward_gold']} Vàng  •  ♦+{stage_info['reward_exp']} EXP", True, COLOR_GOLD)
                self.screen.blit(rew, (bx + 84, by + 84))

                btn_f = (bx + card_w - 118, by + 76, 104, 34)
                is_f_h = (btn_f[0] <= mx <= btn_f[0] + btn_f[2] and btn_f[1] <= my <= btn_f[1] + btn_f[3])
                UIRenderer.draw_button(
                    self.screen, btn_f, "CHIẾN", self.font_cache.get(15, bold=True),
                    is_hover=is_f_h, bg_color=(195, 48, 42), border_color=(255, 115, 105), radius=8, icon_kind="sword"
                )

    # ---------------- DRAW BATTLE ----------------
    def draw_battle(self, ox, oy):
        arena_top = 72
        arena_h = 438

        bg_arena = self.img_loader.get("bg_arena")
        if bg_arena:
            self.screen.blit(bg_arena, (ox * 0.3, arena_top + oy * 0.3))
            arena_overlay = pygame.Surface((SCREEN_WIDTH, arena_h), pygame.SRCALPHA)
            arena_overlay.fill((10, 14, 24, 105))
            self.screen.blit(arena_overlay, (0, arena_top))
        else:
            pygame.draw.rect(self.screen, (18, 22, 34), (0, arena_top, SCREEN_WIDTH, arena_h))

        f_name = self.font_cache.get(16, bold=True)
        f_stat = self.font_cache.get(13, bold=True)
        f_badge = self.font_cache.get(12, bold=True)

        player_beast = self.active_beast()
        enemy = self.battle_enemy

        # Center VS Turn Banner at top of Arena
        vs_w, vs_h = 220, 42
        vs_x, vs_y = (SCREEN_WIDTH - vs_w) // 2 + int(ox), 112 + int(oy)
        is_p_turn = (self.battle_turn == "player")
        UIRenderer.draw_card(
            self.screen, (vs_x, vs_y, vs_w, vs_h),
            is_active=True, active_border_color=COLOR_GOLD if is_p_turn else COLOR_HP_RED, radius=20
        )
        turn_str = "LƯỢT CỦA BẠN" if is_p_turn else "LƯỢT ĐỐI THỦ"
        t_turn = self.font_cache.get(15, bold=True).render(turn_str, True, COLOR_GOLD if is_p_turn else (255, 120, 120))
        tot_tw = t_turn.get_width() + 20
        tx_t = vs_x + (vs_w - tot_tw) // 2 + 20
        IconRenderer.draw_badge_icon(self.screen, "lightning" if is_p_turn else "fire", tx_t - 11, vs_y + vs_h // 2, size=13)
        self.screen.blit(t_turn, (tx_t, vs_y + 10))

        # Elemental Combat Platforms under Player & Enemy
        p_cx, p_cy = 310 + ox, 305 + oy
        e_cx, e_cy = 830 + ox, 305 + oy
        # Battle intro: both beasts slide in from their own side (ease-out)
        if self.battle_intro > 0:
            _t = 1.0 - max(0.0, self.battle_intro) / 0.85
            _ease = 1.0 - (1.0 - _t) ** 3
            p_cx -= int((1.0 - _ease) * 260)
            e_cx += int((1.0 - _ease) * 260)
        elem_col = ELEMENT_COLORS.get(player_beast.element, (100, 190, 255))
        e_elem_col = ELEMENT_COLORS.get(enemy.element, (255, 95, 95))

        # Player glowing arena ring (pulsing, layered glow)
        p_ring_y = int(p_cy + 105)
        pygame.draw.ellipse(self.screen, (18, 28, 46), (int(p_cx - 125), p_ring_y - 22, 250, 46))
        for _layer in range(3):
            _pulse = 0.5 + 0.5 * math.sin(self.anim_time * 3.0 - _layer * 0.55)
            _grow = int(_layer * 5 + _pulse * 4)
            _glow = pygame.Surface((250 + _grow * 2, 46 + _grow), pygame.SRCALPHA)
            pygame.draw.ellipse(_glow, (elem_col[0], elem_col[1], elem_col[2], int(36 + 46 * _pulse)), (0, 0, 250 + _grow * 2, 46 + _grow), 3)
            self.screen.blit(_glow, (int(p_cx - 125 - _grow), p_ring_y - 22 - _grow // 2))
        pygame.draw.ellipse(self.screen, elem_col, (int(p_cx - 125), p_ring_y - 22, 250, 46), 2)

        # Enemy glowing arena ring (pulsing, layered glow)
        e_ring_y = int(e_cy + 105)
        pygame.draw.ellipse(self.screen, (32, 20, 32), (int(e_cx - 125), e_ring_y - 22, 250, 46))
        for _layer in range(3):
            _pulse = 0.5 + 0.5 * math.sin(self.anim_time * 3.0 + 1.4 - _layer * 0.55)
            _grow = int(_layer * 5 + _pulse * 4)
            _glow = pygame.Surface((250 + _grow * 2, 46 + _grow), pygame.SRCALPHA)
            pygame.draw.ellipse(_glow, (e_elem_col[0], e_elem_col[1], e_elem_col[2], int(36 + 46 * _pulse)), (0, 0, 250 + _grow * 2, 46 + _grow), 3)
            self.screen.blit(_glow, (int(e_cx - 125 - _grow), e_ring_y - 22 - _grow // 2))
        pygame.draw.ellipse(self.screen, e_elem_col, (int(e_cx - 125), e_ring_y - 22, 250, 46), 2)

        # Draw 3D Beasts with 3D Action Hop/Roar animation
        p_hop = (math.sin(self.pet_hop_timer * math.pi / 0.45) * 24.0) if self.pet_hop_timer > 0 else 0.0
        BeastRenderer.draw_beast(
            self.screen, player_beast, p_cx, p_cy, scale=1.35,
            anim_time=self.anim_time, is_hit=(self.player_hit_anim > 0),
            img_loader=self.img_loader, is_player=True, hop_offset=p_hop
        )
        BeastRenderer.draw_beast(
            self.screen, enemy, e_cx, e_cy, scale=1.35,
            anim_time=self.anim_time, is_hit=(self.enemy_hit_anim > 0),
            img_loader=self.img_loader, is_player=False
        )

        # ================= PLAYER HUD CARD =================
        p_box_x, p_box_y, p_box_w, p_box_h = 55 + ox, 92 + oy, 385, 108
        UIRenderer.draw_card(
            self.screen, (p_box_x, p_box_y, p_box_w, p_box_h),
            is_active=(self.battle_turn == "player"), active_border_color=(85, 185, 255), radius=14
        )
        BeastRenderer.draw_avatar(self.screen, player_beast, p_box_x + 38, p_box_y + p_box_h // 2, size=56, img_loader=self.img_loader)

        stars = "♦" * player_beast.stage
        p_label = f"{player_beast.name} {stars} (Lv.{player_beast.level})"
        p_font = f_name if f_name.size(p_label)[0] <= 232 else self.font_cache.get(14, bold=True)
        p_txt = p_font.render(p_label, True, COLOR_TEXT_WHITE)
        self.screen.blit(p_txt, (p_box_x + 74, p_box_y + 13))

        elem_tag = f_stat.render(f"Hệ {player_beast.element}", True, elem_col)
        self.screen.blit(elem_tag, (p_box_x + p_box_w - elem_tag.get_width() - 14, p_box_y + 15))

        badge_x = p_box_x + 74
        for cond, b_label, b_col in [
            (player_beast.atk_buff_turns > 0, "+ATK", COLOR_GOLD),
            (player_beast.def_buff_turns > 0, "+DEF", (100, 200, 255)),
            (player_beast.burn_turns > 0, "CHÁY", (255, 90, 40)),
        ]:
            if cond:
                b_txt = f_badge.render(b_label, True, b_col)
                self.screen.blit(b_txt, (badge_x, p_box_y - 18))
                badge_x += 62

        hp_pct = max(0.0, self._display_hp(player_beast) / player_beast.max_hp)
        hp_color_bright = COLOR_HP_GREEN if hp_pct > 0.3 else COLOR_HP_RED
        hp_color_dark = COLOR_HP_GREEN_DARK if hp_pct > 0.3 else COLOR_HP_RED_DARK
        UIRenderer.draw_gradient_bar(self.screen, p_box_x + 74, p_box_y + 46, 294, 18, hp_pct, hp_color_bright, hp_color_dark, f"HP: {player_beast.hp}/{player_beast.max_hp}", self.font_cache, anim_time=self.anim_time)

        mp_pct = max(0.0, player_beast.mp / player_beast.max_mp)
        UIRenderer.draw_gradient_bar(self.screen, p_box_x + 74, p_box_y + 72, 294, 16, mp_pct, COLOR_MP_BLUE, COLOR_MP_BLUE_DARK, f"MP: {player_beast.mp}/{player_beast.max_mp}", self.font_cache, anim_time=self.anim_time)

        # ================= ENEMY HUD CARD =================
        e_box_x, e_box_y, e_box_w, e_box_h = 700 + ox, 92 + oy, 385, 108
        UIRenderer.draw_card(
            self.screen, (e_box_x, e_box_y, e_box_w, e_box_h),
            is_active=(self.battle_turn == "enemy"), active_border_color=COLOR_HP_RED, radius=14
        )
        BeastRenderer.draw_avatar(self.screen, enemy, e_box_x + 38, e_box_y + e_box_h // 2, size=56, img_loader=self.img_loader)

        e_stars = "♦" * enemy.stage
        e_label = f"{enemy.name} {e_stars} (Lv.{enemy.level})"
        e_font = f_name if f_name.size(e_label)[0] <= 212 else self.font_cache.get(14, bold=True)
        e_txt = e_font.render(e_label, True, COLOR_TEXT_WHITE)
        self.screen.blit(e_txt, (e_box_x + 74, e_box_y + 13))

        e_elem_tag = f_stat.render(f"Hệ {enemy.element}", True, e_elem_col)
        self.screen.blit(e_elem_tag, (e_box_x + e_box_w - e_elem_tag.get_width() - 14, e_box_y + 15))

        e_badge_x = e_box_x + 74
        for cond, b_label, b_col in [
            (enemy.burn_turns > 0, "CHÁY", (255, 90, 40)),
            (enemy.is_frozen, "ĐÓNG BĂNG", (140, 220, 255)),
            (enemy.is_paralyzed, "TÊ LIỆT", COLOR_GOLD),
        ]:
            if cond:
                b_txt = f_badge.render(b_label, True, b_col)
                self.screen.blit(b_txt, (e_badge_x, e_box_y - 18))
                e_badge_x += 75

        e_hp_pct = max(0.0, self._display_hp(enemy) / enemy.max_hp)
        e_hp_bright = COLOR_HP_GREEN if e_hp_pct > 0.3 else COLOR_HP_RED
        e_hp_dark = COLOR_HP_GREEN_DARK if e_hp_pct > 0.3 else COLOR_HP_RED_DARK
        UIRenderer.draw_gradient_bar(self.screen, e_box_x + 74, e_box_y + 46, 294, 18, e_hp_pct, e_hp_bright, e_hp_dark, f"HP: {enemy.hp}/{enemy.max_hp}", self.font_cache, anim_time=self.anim_time)

        e_mp_pct = max(0.0, enemy.mp / enemy.max_mp)
        UIRenderer.draw_gradient_bar(self.screen, e_box_x + 74, e_box_y + 72, 294, 16, e_mp_pct, COLOR_MP_BLUE, COLOR_MP_BLUE_DARK, f"MP: {enemy.mp}/{enemy.max_mp}", self.font_cache, anim_time=self.anim_time)

        # Battle Announcer Banner
        if self.battle_log:
            f_log = self.font_cache.get(16, bold=True)
            last_msg = self.battle_log[-1]
            log_txt = f_log.render(last_msg, True, COLOR_GOLD)
            lw = max(420, log_txt.get_width() + 56)
            lx = (SCREEN_WIDTH - lw) // 2
            UIRenderer.draw_card(self.screen, (lx, 452, lw, 40), is_active=False, radius=10)
            self.screen.blit(log_txt, ((SCREEN_WIDTH - log_txt.get_width()) // 2, 461))

        # Danger pulse when the player's beast is close to falling
        _p_pct = player_beast.hp / max(1, player_beast.max_hp)
        if self.battle_result is None and _p_pct <= 0.3:
            _danger = int(56 + 34 * math.sin(self.anim_time * 6.0))
            UIRenderer.draw_vignette(self.screen, SCREEN_WIDTH, SCREEN_HEIGHT, strength=_danger, color=(190, 25, 25))
        if self.battle_result == "lose":
            _dark = pygame.Surface((SCREEN_WIDTH, arena_h), pygame.SRCALPHA)
            _dark.fill((8, 4, 10, 110))
            self.screen.blit(_dark, (0, arena_top))

        # Brief elemental flash when a hit lands
        if self.hit_flash > 0:
            _fa = int(72 * min(1.0, self.hit_flash / 0.16))
            _flash = pygame.Surface((SCREEN_WIDTH, arena_h), pygame.SRCALPHA)
            _flash.fill((self.hit_flash_color[0], self.hit_flash_color[1], self.hit_flash_color[2], _fa))
            self.screen.blit(_flash, (0, arena_top))

        self.draw_battle_controls()

        if self.battle_result:
            self.draw_battle_result_modal()

    def draw_battle_controls(self):
        panel_y = 510
        deck_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT - panel_y), pygame.SRCALPHA)
        pygame.draw.rect(deck_surf, (12, 17, 28, 245), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT - panel_y))
        pygame.draw.rect(deck_surf, (26, 36, 58, 120), (0, 0, SCREEN_WIDTH, 32))
        self.screen.blit(deck_surf, (0, panel_y))
        pygame.draw.line(self.screen, (52, 72, 110), (0, panel_y), (SCREEN_WIDTH, panel_y), 2)
        pygame.draw.line(self.screen, COLOR_GOLD, (40, panel_y + 1), (SCREEN_WIDTH - 40, panel_y + 1), 1)

        beast = self.active_beast()
        f_skill = self.font_cache.get(16, bold=True)
        f_sub = self.font_cache.get(12, bold=True)
        mx, my = self.mouse_pos

        skills_start_x = 50
        skills_start_y = 530
        btn_w = 245
        btn_h = 75
        gap = 16

        for i, skill in enumerate(beast.skills[:4]):
            col = i % 2
            row = i // 2
            bx = skills_start_x + col * (btn_w + gap)
            by = skills_start_y + row * (btn_h + gap)

            can_use = (beast.mp >= skill.mp_cost) and (self.battle_turn == "player") and (len(self.projectiles) == 0)
            is_hover = (bx <= mx <= bx + btn_w and by <= my <= by + btn_h)
            elem_col = ELEMENT_COLORS.get(skill.element, (220, 220, 220))

            UIRenderer.draw_card(
                self.screen, (bx, by, btn_w, btn_h),
                is_hover=is_hover and can_use, is_active=can_use and is_hover,
                active_border_color=elem_col, radius=11
            )
            if can_use:
                pygame.draw.rect(self.screen, elem_col, (bx, by, btn_w, btn_h), 2, border_radius=11)
                # Breathing glow while it is the player's turn
                if self.battle_turn == "player":
                    _pl = 0.5 + 0.5 * math.sin(self.anim_time * 4.0 + i * 0.9)
                    _glow = pygame.Surface((btn_w + 10, btn_h + 10), pygame.SRCALPHA)
                    pygame.draw.rect(_glow, (elem_col[0], elem_col[1], elem_col[2], int(28 + 42 * _pl)), (0, 0, btn_w + 10, btn_h + 10), 3, border_radius=13)
                    self.screen.blit(_glow, (bx - 5, by - 5))

            # Left elemental accent stripe
            pygame.draw.rect(self.screen, elem_col if can_use else (75, 82, 95), (bx + 6, by + 10, 4, btn_h - 20), border_radius=2)

            s_name = f_skill.render(skill.name, True, elem_col if can_use else (115, 122, 138))
            self.screen.blit(s_name, (bx + 18, by + 9))

            cost_str = f"Hệ {skill.element}  •  {skill.mp_cost} MP" if skill.mp_cost > 0 else f"Hệ {skill.element}  •  0 MP"
            _not_enough_mp = beast.mp < skill.mp_cost
            _cost_col = (255, 105, 105) if _not_enough_mp else (COLOR_TEXT_MUTED if can_use else (90, 95, 110))
            s_cost = f_sub.render(cost_str + (" (thiếu MP!)" if _not_enough_mp else ""), True, _cost_col)
            self.screen.blit(s_cost, (bx + 18, by + 33))

            eff_label = f"Uy lực: {skill.base_power}" if skill.base_power > 0 else f"Hiệu ứng: {skill.effect_type.upper()}"
            s_dmg = f_sub.render(eff_label, True, COLOR_GOLD if can_use else (95, 95, 105))
            self.screen.blit(s_dmg, (bx + 18, by + 51))

            # Elemental Counter / Effectiveness Indicator on Skill Card
            if skill.base_power > 0 and self.battle_enemy is not None:
                eff_mult = TYPE_CHART.get(skill.element, {}).get(self.battle_enemy.element, 1.0)
                if eff_mult > 1.2:
                    eff_badge = f_sub.render("▲ Khắc Hệ x1.5", True, COLOR_HP_GREEN if can_use else (80, 130, 95))
                    self.screen.blit(eff_badge, (bx + btn_w - eff_badge.get_width() - 10, by + 51))
                elif eff_mult < 0.9:
                    eff_badge = f_sub.render("• Bị Khắc x0.7", True, (235, 130, 95) if can_use else (120, 85, 75))
                    self.screen.blit(eff_badge, (bx + btn_w - eff_badge.get_width() - 10, by + 51))

        # Tactical Action Buttons
        btn_def = (580, 530, 175, 70)
        is_def_h = (btn_def[0] <= mx <= btn_def[0] + btn_def[2] and btn_def[1] <= my <= btn_def[1] + btn_def[3])
        UIRenderer.draw_button(
            self.screen, btn_def, "Phòng Thủ", f_skill, is_hover=is_def_h,
            bg_color=(36, 78, 128), border_color=(90, 175, 245),
            sub_label="Giảm 50% ST & +14 MP", sub_font=f_sub, sub_color=(175, 225, 255), radius=11, icon_kind="shield"
        )

        btn_hp = (775, 530, 175, 70)
        hp_count = self.inventory.get("potion_heal", 0)
        is_hp_h = (btn_hp[0] <= mx <= btn_hp[0] + btn_hp[2] and btn_hp[1] <= my <= btn_hp[1] + btn_hp[3])
        UIRenderer.draw_button(
            self.screen, btn_hp, f"Hồi Máu ({hp_count})", f_skill, is_hover=is_hp_h,
            bg_color=(34, 118, 68), border_color=COLOR_HP_GREEN,
            sub_label="Phục hồi 45% Max HP", sub_font=f_sub, sub_color=(175, 245, 195), radius=11, enabled=(hp_count > 0), icon_kind="potion_hp"
        )

        btn_mp = (775, 615, 175, 70)
        mp_count = self.inventory.get("potion_mana", 0)
        is_mp_h = (btn_mp[0] <= mx <= btn_mp[0] + btn_mp[2] and btn_mp[1] <= my <= btn_mp[1] + btn_mp[3])
        UIRenderer.draw_button(
            self.screen, btn_mp, f"Hồi Mana ({mp_count})", f_skill, is_hover=is_mp_h,
            bg_color=(28, 72, 148), border_color=COLOR_MP_BLUE,
            sub_label="Phục hồi +35 MP", sub_font=f_sub, sub_color=(175, 220, 255), radius=11, enabled=(mp_count > 0), icon_kind="potion_mp"
        )

        btn_run = (970, 530, 120, 70)
        is_run_h = (btn_run[0] <= mx <= btn_run[0] + btn_run[2] and btn_run[1] <= my <= btn_run[1] + btn_run[3])
        UIRenderer.draw_button(
            self.screen, btn_run, "Rút Lui", f_skill, is_hover=is_run_h,
            bg_color=(122, 38, 42), border_color=(230, 80, 85), radius=11, icon_kind="flag"
        )

        btn_spd = (970, 615, 120, 70)
        is_spd_h = (btn_spd[0] <= mx <= btn_spd[0] + btn_spd[2] and btn_spd[1] <= my <= btn_spd[1] + btn_spd[3])
        UIRenderer.draw_button(
            self.screen, btn_spd, f"Tốc Độ x{self.battle_speed}", f_skill, is_hover=is_spd_h,
            bg_color=(86, 62, 16) if self.battle_speed == 2 else (42, 48, 62),
            border_color=COLOR_GOLD if self.battle_speed == 2 else (110, 120, 140),
            sub_label="Bấm để đổi x1/x2", sub_font=f_sub, sub_color=(220, 210, 180), radius=11, icon_kind="lightning"
        )

    def draw_battle_result_modal(self):
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 6, 14, 210))
        self.screen.blit(dim, (0, 0))

        mw, mh = 540, 350
        mx = (SCREEN_WIDTH - mw) // 2
        my = (SCREEN_HEIGHT - mh) // 2

        border_col = COLOR_GOLD if self.battle_result == "win" else COLOR_HP_RED
        UIRenderer.draw_card(self.screen, (mx, my, mw, mh), is_active=True, active_border_color=border_col, radius=18)

        f_res = self.font_cache.get(26, bold=True)
        f_info = self.font_cache.get(18, bold=True)
        f_btn = self.font_cache.get(19, bold=True)
        m_pos = self.mouse_pos

        if self.battle_result == "win":
            t = f_res.render("♦ CHIẾN THẮNG HUY HOÀNG! ♦", True, COLOR_GOLD)
            self.screen.blit(t, (mx + (mw - t.get_width()) // 2, my + 28))

            stage_info = DUNGEON_STAGES[self.current_stage - 1]
            rw1 = f_info.render(f"+ Thưởng Ngân Khố: +{stage_info['reward_gold']} Vàng", True, COLOR_TEXT_WHITE)
            rw2 = f_info.render(f"♦ Điểm Kinh Nghiệm: +{stage_info['reward_exp']} EXP", True, (185, 225, 255))
            reward_label = self.last_battle_reward_label or REWARD_ITEM_LABELS.get(stage_info["reward_item"], stage_info["reward_item"])
            rw3 = f_info.render(f"♦ Chiến Lợi Phẩm: {reward_label}", True, COLOR_GOLD)

            self.screen.blit(rw1, (mx + 95, my + 100))
            self.screen.blit(rw2, (mx + 95, my + 140))
            self.screen.blit(rw3, (mx + 95, my + 180))
        else:
            t = f_res.render("THẤT BẠI TRONG TRẬN ĐẤU", True, COLOR_HP_RED)
            self.screen.blit(t, (mx + (mw - t.get_width()) // 2, my + 28))

            rw1 = f_info.render("Linh thú của bạn đã cạn kiệt sinh lực.", True, COLOR_TEXT_WHITE)
            rw2 = f_info.render("Hãy quay về Nông Trại thu hoạch linh quả,", True, COLOR_TEXT_MUTED)
            rw3 = f_info.render("cho thú ăn nâng cấp chỉ số rồi tái đấu!", True, COLOR_GOLD)

            self.screen.blit(rw1, (mx + 85, my + 100))
            self.screen.blit(rw2, (mx + 85, my + 140))
            self.screen.blit(rw3, (mx + 85, my + 180))

        btn_c = (470, 480, 200, 52)
        is_c_h = (btn_c[0] <= m_pos[0] <= btn_c[0] + btn_c[2] and btn_c[1] <= m_pos[1] <= btn_c[1] + btn_c[3])
        UIRenderer.draw_button(
            self.screen, btn_c, "TIẾP TỤC", f_btn, is_hover=is_c_h,
            bg_color=(42, 135, 82) if self.battle_result == "win" else (140, 48, 52),
            border_color=COLOR_HP_GREEN if self.battle_result == "win" else COLOR_HP_RED,
            radius=12
        )

    # ---------------- DRAW SHOP ----------------
    def draw_shop(self, ox, oy):
        bg_sanc = self.img_loader.get("bg_sanctuary")
        if bg_sanc:
            self.screen.blit(bg_sanc, (ox * 0.12, oy * 0.12))
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 14, 24, 180))
            self.screen.blit(overlay, (0, 0))

        f_bold = self.font_cache.get(16, bold=True)
        f_norm = self.font_cache.get(13, bold=True)

        UIRenderer.draw_section_header(
            self.screen, 50 + ox, 84 + oy,
            "THƯƠNG HỘI HOÀNG GIA & BÍ KÍP VÕ HỌC",
            "Mua hạt giống thần kỳ, bình tiên dược, trứng thần thú và bán nông sản thu hoạch lấy Vàng!",
            self.font_cache
        )

        lbl_buy = f_bold.render("VẬT PHẨM & BÍ KÍP CHIÊU THỨC:", True, COLOR_TEXT_WHITE)
        IconRenderer.draw_badge_icon(self.screen, "shop", 57 + ox, 165 + oy, size=13)
        self.screen.blit(lbl_buy, (70 + ox, 155 + oy))

        shop_items = [
            ("seed_fire", "Hạt Ớt Hỏa Diệm", 10, CROPS_DATA["seed_fire"]["color"]),
            ("seed_water", "Hạt Dưa Băng Thanh", 12, CROPS_DATA["seed_water"]["color"]),
            ("seed_wood", "Hạt Mộc Linh", 15, CROPS_DATA["seed_wood"]["color"]),
            ("seed_thunder", "Hạt Ngô Sấm Sét", 18, CROPS_DATA["seed_thunder"]["color"]),
            ("seed_golden", "Hạt Táo Vàng Thần Kỳ", 45, CROPS_DATA["seed_golden"]["color"]),
            ("potion_heal", "Bình Hồi Máu (45% HP)", 30, COLOR_HP_GREEN),
            ("potion_mana", "Bình Hồi Mana (+35 MP)", 25, COLOR_MP_BLUE),
            ("mystery_egg", "Trứng Thú Bí Ẩn (Ấp Thú)", 200, COLOR_GOLD),
            ("scroll_fire", "Bí Kíp Bão Lửa (Chiêu Hỏa)", 150, (255, 90, 50)),
            ("scroll_water", "Bí Kíp Băng Tiễn (Đóng Băng)", 160, (70, 180, 255)),
            ("scroll_wood", "Bí Kíp Gai Hút Máu (Lifesteal)", 170, (80, 220, 100)),
            ("scroll_thunder", "Bí Kíp Thiên Lôi (Sấm Sét)", 180, COLOR_GOLD)
        ]

        start_x = 50 + ox
        start_y = 185 + oy
        card_w = 480
        card_h = 42
        gap = 6
        mx, my = self.mouse_pos

        for i, (item_id, name, price, col) in enumerate(shop_items):
            by = start_y + i * (card_h + gap)
            can_buy = (self.gold >= price)
            is_hover = (start_x <= mx <= start_x + card_w and by <= my <= by + card_h)

            UIRenderer.draw_card(self.screen, (start_x, by, card_w, card_h), is_hover=is_hover, is_active=is_hover and can_buy, active_border_color=col, radius=9)

            # Custom vector icon
            IconRenderer.draw_item_icon(self.screen, item_id, start_x + 24, by + card_h // 2, radius=12)

            i_txt = f_bold.render(name, True, col)
            self.screen.blit(i_txt, (start_x + 46, by + 10))

            if item_id.startswith("scroll_"):
                tag_b = f_norm.render("♦ Học ngay", True, (150, 210, 255))
                self.screen.blit(tag_b, (start_x + 285, by + 12))
            else:
                owned = self.inventory.get(item_id, 0)
                o_txt = f_norm.render(f"Đang có: {owned}", True, COLOR_TEXT_MUTED)
                self.screen.blit(o_txt, (start_x + 285, by + 12))

            btn_b = (start_x + card_w - 95, by + 6, 85, 30)
            UIRenderer.draw_button(
                self.screen, btn_b, f"{price} G", f_norm, is_hover=is_hover and can_buy,
                bg_color=(36, 125, 72), border_color=COLOR_HP_GREEN,
                text_color=COLOR_GOLD if can_buy else (140, 145, 160), radius=7, enabled=can_buy
            )

        sell_x = 590 + ox
        lbl_sell = f_bold.render("THU MUA NÔNG SẢN GIÁ CAO:", True, COLOR_TEXT_WHITE)
        IconRenderer.draw_badge_icon(self.screen, "gold", sell_x + 7, 165 + oy, size=13)
        self.screen.blit(lbl_sell, (sell_x + 20, 155 + oy))

        sell_crops = [
            ("crop_fire", "Ớt Hỏa Diệm", 25, CROPS_DATA["seed_fire"]["color"]),
            ("crop_water", "Dưa Băng Thanh", 30, CROPS_DATA["seed_water"]["color"]),
            ("crop_wood", "Quả Mộc Linh", 35, CROPS_DATA["seed_wood"]["color"]),
            ("crop_thunder", "Ngô Sấm Sét", 40, CROPS_DATA["seed_thunder"]["color"]),
            ("crop_golden", "Táo Vàng Thần Kỳ", 90, CROPS_DATA["seed_golden"]["color"])
        ]

        for i, (c_id, name, sell_p, col) in enumerate(sell_crops):
            by = start_y + i * (card_h + gap)
            count = self.inventory.get(c_id, 0)
            is_hover = (sell_x <= mx <= sell_x + card_w and by <= my <= by + card_h)

            UIRenderer.draw_card(self.screen, (sell_x, by, card_w, card_h), is_hover=is_hover, is_active=is_hover and count > 0, active_border_color=COLOR_GOLD, radius=9)

            IconRenderer.draw_item_icon(self.screen, c_id, sell_x + 24, by + card_h // 2, radius=12)

            c_txt = f_bold.render(name, True, col)
            self.screen.blit(c_txt, (sell_x + 46, by + 10))

            cnt_txt = f_norm.render(f"Trong kho: {count}", True, COLOR_GOLD if count > 0 else (130, 138, 155))
            self.screen.blit(cnt_txt, (sell_x + 248, by + 12))

            btn_s = (sell_x + card_w - 95, by + 6, 85, 30)
            UIRenderer.draw_button(
                self.screen, btn_s, f"+{sell_p} G", f_norm, is_hover=is_hover and count > 0,
                bg_color=(185, 118, 26), border_color=COLOR_GOLD,
                text_color=(255, 255, 255) if count > 0 else (140, 145, 160), radius=7, enabled=(count > 0)
            )


if __name__ == "__main__":
    game = Game()
    game.run()
