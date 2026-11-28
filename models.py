import random
import time

TYPE_CHART = {
    "Hỏa": {"Mộc": 1.5, "Thủy": 0.7, "Hỏa": 1.0, "Lôi": 1.0, "Bóng Tối": 1.1, "Quang": 1.0},
    "Thủy": {"Hỏa": 1.5, "Mộc": 0.7, "Thủy": 1.0, "Lôi": 0.8, "Bóng Tối": 1.1, "Quang": 1.0},
    "Mộc": {"Thủy": 1.5, "Hỏa": 0.7, "Mộc": 1.0, "Lôi": 1.2, "Bóng Tối": 1.0, "Quang": 1.0},
    "Lôi": {"Thủy": 1.6, "Mộc": 0.8, "Hỏa": 1.1, "Lôi": 1.0, "Bóng Tối": 1.2, "Quang": 1.0},
    "Bóng Tối": {"Hỏa": 1.1, "Thủy": 1.1, "Mộc": 1.1, "Lôi": 1.1, "Bóng Tối": 1.0, "Quang": 0.7},
    "Quang": {"Hỏa": 1.0, "Thủy": 1.1, "Mộc": 1.1, "Lôi": 1.0, "Bóng Tối": 1.5, "Quang": 1.0}
}

ELEMENT_COLORS = {
    "Thường": (190, 195, 205),
    "Hỏa": (245, 80, 50),
    "Thủy": (55, 160, 255),
    "Mộc": (65, 205, 90),
    "Lôi": (255, 215, 45),
    "Bóng Tối": (160, 70, 230),
    "Quang": (255, 226, 120)
}

class Skill:
    def __init__(self, name, element, mp_cost, base_power, description, effect_type="damage", effect_value=0, unlock_level=1):
        self.name = name
        self.element = element
        self.mp_cost = mp_cost
        self.base_power = base_power
        self.description = description
        self.effect_type = effect_type
        self.effect_value = effect_value
        self.unlock_level = unlock_level

    def to_dict(self):
        return {
            "name": self.name,
            "element": self.element,
            "mp_cost": self.mp_cost,
            "base_power": self.base_power,
            "description": self.description,
            "effect_type": self.effect_type,
            "effect_value": self.effect_value,
            "unlock_level": self.unlock_level
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["name"], data["element"], data["mp_cost"], data["base_power"],
            data["description"],
            effect_type=data.get("effect_type", "damage"),
            effect_value=data.get("effect_value", 0),
            unlock_level=data.get("unlock_level", 1)
        )

# KHO CHIÊU THỨC TOÀN NĂNG
ALL_SKILLS = [
    # Hệ Thường
    Skill("Tấn Công Thường", "Thường", 0, 18, "Cú va chạm vật lý căn bản, không tốn MP.", "damage", 0, 1),
    Skill("Vận Khí Hồi Phục", "Thường", 14, 0, "Dồn chân khí phục hồi 35% Max HP tức thì.", "heal", 35, 2),
    Skill("Chiến Khí Bộc Phát", "Thường", 12, 0, "Gồng nội lực tăng 40% Sức Tấn Công trong 3 lượt.", "atk_buff", 40, 3),
    Skill("Khiên Kim Cương", "Thường", 10, 0, "Ngưng tụ lá chắn tăng 50% Phòng Thủ trong 3 lượt.", "def_buff", 50, 4),

    # Hệ Hỏa
    Skill("Hỏa Cầu", "Hỏa", 10, 32, "Bắn quả cầu lửa rực cháy thiêu đốt kẻ địch.", "damage", 0, 1),
    Skill("Thiêu Đốt Linh Hồn", "Hỏa", 16, 28, "Ngọn lửa bám dính gây hiệu ứng Cháy rút 18 HP mỗi lượt.", "burn", 18, 3),
    Skill("Bão Lửa Cuồng Nộ", "Hỏa", 22, 52, "Cuồng phong lửa bốc lên ngùn ngụt xé toạc trận địa.", "damage", 0, 5),
    Skill("Hỏa Long Nộ Tuyệt Diệt", "Hỏa", 32, 75, "TUYỆT CHIÊU TỐI THƯỢNG: Triệu hồi rồng lửa giáng đòn hủy diệt!", "damage", 0, 8),
    Skill("Viêm Đế Long Thần Quyết", "Hỏa", 40, 95, "THẦN CHIÊU TIẾN HÓA BẬC 3: Biển lửa thiêu rụi trời đất!", "damage", 0, 10),

    # Hệ Thủy
    Skill("Thủy Pháo", "Thủy", 10, 30, "Xả dòng nước áp lực cực cao đẩy lùi đối thủ.", "damage", 0, 1),
    Skill("Băng Tiễn Tê Tái", "Thủy", 16, 26, "Phóng mũi tên băng, 50% Đóng Băng đối phương mất 1 lượt.", "freeze", 50, 3),
    Skill("Suối Nguồn Tái Sinh", "Thủy", 20, 0, "Dòng suối thần kỳ hồi 45% Max HP và giải độc.", "heal", 45, 4),
    Skill("Đại Hồng Thủy Cuồng Loạn", "Thủy", 30, 72, "TUYỆT CHIÊU TỐI THƯỢNG: Sóng thần dâng trào cuốn phăng tất cả!", "damage", 0, 8),
    Skill("Băng Thần Tuyệt Đối", "Thủy", 38, 92, "THẦN CHIÊU TIẾN HÓA BẬC 3: Đóng băng không gian và hồi phục HP!", "lifesteal", 40, 10),

    # Hệ Mộc
    Skill("Dây Gai Lá", "Mộc", 8, 28, "Dùng roi gai nhọn quất mạnh vào đối phương.", "damage", 0, 1),
    Skill("Gai Hút Máu", "Mộc", 16, 36, "Đâm gai hút sinh lực, hồi lại 50% sát thương gây ra.", "lifesteal", 50, 3),
    Skill("Độc Dược Hoa Rừng", "Mộc", 14, 24, "Phun phấn hoa độc làm đối thủ nhiễm độc rút máu 3 lượt.", "burn", 16, 4),
    Skill("Bão Lá Thần Bí", "Mộc", 28, 70, "TUYỆT CHIÊU TỐI THƯỢNG: Vũ điệu ngàn hoa lá cổ thụ xé tan giáp!", "damage", 0, 8),
    Skill("Sâm Lâm Khôi Phục Trảm", "Mộc", 36, 90, "THẦN CHIÊU TIẾN HÓA BẬC 3: Cổ thụ thần thánh phục hồi toàn diện!", "lifesteal", 60, 10),

    # Hệ Lôi
    Skill("Tia Chớp Bạc", "Lôi", 12, 34, "Phóng tia điện sắc bén rực sáng xé toạc màn đêm.", "damage", 0, 1),
    Skill("Sấm Giật Tê Liệt", "Lôi", 18, 30, "Điện trường cực mạnh làm đối thủ Tê Liệt giảm 40% ATK.", "paralyze", 40, 3),
    Skill("Tụ Điện Siêu Tốc", "Lôi", 10, 0, "Tích tụ lôi điện tăng 40% Tốc Độ SPD và hồi 25 MP.", "atk_buff", 30, 4),
    Skill("Lôi Đình Vạn Quân", "Lôi", 32, 78, "TUYỆT CHIÊU TỐI THƯỢNG: Trăm vạn tia sét giáng xuống mặt đất!", "damage", 0, 8),
    Skill("Thiên Nộ Diệt Thế Lôi", "Lôi", 42, 100, "THẦN CHIÊU TIẾN HÓA BẬC 3: Cửu thiên lôi đình sát thương cực đại!", "damage", 0, 10),

    # Hệ Bóng Tối
    Skill("Ám Khí Vực Thẳm", "Bóng Tối", 12, 35, "Sóng xung kích tà ác nuốt chửng ánh sáng.", "damage", 0, 1),
    Skill("Hắc Ám Nuốt Chửng", "Bóng Tối", 20, 42, "Hút 50% sát thương gây ra đồng thời làm giảm giáp địch.", "lifesteal", 50, 4),
    Skill("Ma Long Diệt Thế", "Bóng Tối", 35, 85, "TUYỆT CHIÊU TỐI THƯỢNG: Đòn hủy diệt của Ma Long bóng đêm!", "damage", 0, 8),
    Skill("Bóng Đêm Hư Vô Tối Thượng", "Bóng Tối", 45, 110, "THẦN CHIÊU TIẾN HÓA BẬC 3: Tuyệt kỹ hủy diệt toàn bộ màn đêm!", "damage", 0, 10),

    # Hệ Quang
    Skill("Quang Tiễn", "Quang", 12, 34, "Mũi tên ánh sáng xuyên qua mọi bóng tối.", "damage", 0, 1),
    Skill("Thánh Quang Hồi Phục", "Quang", 16, 0, "Ánh sáng thánh khiết phục hồi 40% Max HP.", "heal", 40, 3),
    Skill("Hào Quang Chói Lóa", "Quang", 18, 44, "Bùng nổ hào quang thiêu đốt kẻ địch bằng ánh sáng thuần khiết.", "damage", 0, 5),
    Skill("Thái Dương Phán Quyết", "Quang", 36, 88, "TUYỆT CHIÊU TỐI THƯỢNG: Phán quyết của mặt trời thiêu rụi tà ác!", "damage", 0, 8),
    Skill("Thiên Quang Diệt Ám", "Quang", 46, 112, "THẦN CHIÊU TIẾN HÓA BẬC 3: Ánh sáng thiên giới xóa sổ mọi bóng đêm!", "damage", 0, 10)
]

ALL_SKILLS_DICT = {s.name: s for s in ALL_SKILLS}

# THÔNG TIN CÁC GIAI ĐOẠN TIẾN HÓA (3 STAGES CHO MỖI HỆ)
EVOLUTION_DATA = {
    "Hỏa": [
        {"stage": 1, "name": "Hỏa Long Con", "title": "♦ Con Non", "req_level": 1, "desc": "Bé rồng lửa nhỏ nhắn, đuôi bập bùng đốm lửa ấm áp."},
        {"stage": 2, "name": "Hỏa Nham Chiến Long", "title": "♦♦ Chiến Thú", "req_level": 5, "desc": "Chiến long bọc giáp nham thạch, sừng lớn và cánh vảy rực lửa chiến đấu."},
        {"stage": 3, "name": "Viêm Đế Cổ Long", "title": "♦♦♦ Thần Thú", "req_level": 10, "desc": "Thần rồng hỏa ngục thượng cổ, khí chất bá đạo thiêu đốt vạn vật."}
    ],
    "Thủy": [
        {"stage": 1, "name": "Rùa Băng Pha Lê", "title": "♦ Con Non", "req_level": 1, "desc": "Bé rùa mai xanh ngọc trong suốt, bơi lội giữa bọt nước the mát."},
        {"stage": 2, "name": "Băng Giáp Thần Quy", "title": "♦♦ Chiến Thú", "req_level": 5, "desc": "Thần quy mai bọc tinh thể băng gai nhọn, phòng ngự kiên cố như thành lũy."},
        {"stage": 3, "name": "Hải Hoàng Thủy Long Quy", "title": "♦♦♦ Thần Thú", "req_level": 10, "desc": "Cổ thú biển sâu mang uy lực sóng thần thống trị đại dương."}
    ],
    "Mộc": [
        {"stage": 1, "name": "Nai Hoa Con", "title": "♦ Con Non", "req_level": 1, "desc": "Bé nai xanh đáng yêu, lưng đốm trắng và đội nụ hoa hồng nhỏ trên đầu."},
        {"stage": 2, "name": "Mộc Tinh Chiến Thú", "title": "♦♦ Chiến Thú", "req_level": 5, "desc": "Chiến thú hoa gai sắc lẹm, dây leo quất mạnh mẽ và hút sinh lực."},
        {"stage": 3, "name": "Sâm Lâm Thần Thú", "title": "♦♦♦ Thần Thú", "req_level": 10, "desc": "Cự thú rừng thiêng ngàn năm, mang sinh mệnh bất diệt của đất mẹ."}
    ],
    "Lôi": [
        {"stage": 1, "name": "Hổ Sấm Con", "title": "♦ Con Non", "req_level": 1, "desc": "Bé hổ vàng vằn sét phát sáng, mắt xanh tròn xoe và cái đuôi cụt hình tia chớp."},
        {"stage": 2, "name": "Lôi Báo Siêu Tốc", "title": "♦♦ Chiến Thú", "req_level": 5, "desc": "Chiến thú báo sét chuyển động với tốc độ âm thanh, phóng điện tê liệt."},
        {"stage": 3, "name": "Cửu Thiên Lôi Thần", "title": "♦♦♦ Thần Thú", "req_level": 10, "desc": "Thần thú sấm sét tối cao vần vũ mây trời, chưởng ra thiên kiếp."}
    ],
    "Bóng Tối": [
        {"stage": 1, "name": "Hắc Long Con", "title": "♦ Con Non", "req_level": 1, "desc": "Rồng bóng tối nhỏ mang đôi mắt đỏ rực bí ẩn."},
        {"stage": 2, "name": "Bóng Ma Tà Long", "title": "♦♦ Chiến Thú", "req_level": 5, "desc": "Tà long hắc ám với đôi cánh gai xé toạc bóng đêm."},
        {"stage": 3, "name": "Hắc Long Ma Hoàng", "title": "♦♦♦ Thần Thú", "req_level": 10, "desc": "Chúa tể bóng tối tối thượng nuốt chửng toàn bộ ánh sáng."}
    ],
    "Quang": [
        {"stage": 1, "name": "Ưng Sư Con", "title": "♦ Con Non", "req_level": 1, "desc": "Bé ưng sư lông trắng muốt, mỏ vàng và đôi cánh con phát sáng ấm áp."},
        {"stage": 2, "name": "Thiên Ưng Sư", "title": "♦♦ Chiến Thú", "req_level": 5, "desc": "Ưng sư thiên giới bờm vàng, đôi cánh lớn viền vàng xé gió bầu trời."},
        {"stage": 3, "name": "Thái Dương Thần Ưng", "title": "♦♦♦ Thần Thú", "req_level": 10, "desc": "Thần ưng mặt trời mang vòng hào quang thái dương, khắc tinh của bóng tối."}
    ]
}

class Beast:
    def __init__(self, name, species, element, level=1, exp=0, 
                 base_hp=100, base_mp=40, base_atk=20, base_def=12, base_spd=10,
                 stage=1):
        self.name = name
        self.species = species
        self.element = element
        self.level = level
        self.exp = exp
        self.max_exp = level * 100
        self.stage = stage # 1, 2, or 3
        
        # Base stats scale with evolution stage
        stage_mult = 1.0 + (stage - 1) * 0.4
        self.max_hp = int((base_hp + (level - 1) * 22) * stage_mult)
        self.hp = self.max_hp
        self.max_mp = int((base_mp + (level - 1) * 8) * stage_mult)
        self.mp = self.max_mp
        self.atk = int((base_atk + (level - 1) * 5) * stage_mult)
        self.defense = int((base_def + (level - 1) * 3) * stage_mult)
        self.spd = int((base_spd + (level - 1) * 2) * stage_mult)
        
        # Happiness & Bonding (Độ thân thiết: 0-100)
        self.happiness = 50

        # Skill Pool & Equipped Skills
        self.learned_skills = self._get_initial_learned_skills()
        self.skills = self.learned_skills[:4]

        # Combat buffs & debuffs
        self.atk_buff_turns = 0
        self.def_buff_turns = 0
        self.burn_turns = 0
        self.burn_dmg = 0
        self.is_frozen = False
        self.is_paralyzed = False

    def get_stage_info(self):
        evo_list = EVOLUTION_DATA.get(self.element, EVOLUTION_DATA["Hỏa"])
        idx = max(0, min(len(evo_list)-1, self.stage - 1))
        return evo_list[idx]

    def get_next_stage_info(self):
        evo_list = EVOLUTION_DATA.get(self.element, EVOLUTION_DATA["Hỏa"])
        if self.stage < len(evo_list):
            return evo_list[self.stage]
        return None

    def can_evolve(self):
        next_evo = self.get_next_stage_info()
        if not next_evo:
            return False, "Đã đạt cấp tiến hóa tối đa (Bậc 3: Thần Thú)!"
        if self.level < next_evo["req_level"]:
            return False, f"Cần đạt Cấp độ {next_evo['req_level']} để tiến hóa lên {next_evo['name']}!"
        return True, f"Có thể tiến hóa thành {next_evo['name']}!"

    def evolve(self):
        can, msg = self.can_evolve()
        if not can:
            return False, msg

        self.stage += 1
        next_info = self.get_stage_info()
        old_name = self.name
        self.name = next_info["name"]
        self.species = next_info["name"]

        # Huge stat boost upon evolution!
        hp_boost = 60 + self.stage * 30
        mp_boost = 25 + self.stage * 15
        atk_boost = 18 + self.stage * 8
        def_boost = 14 + self.stage * 6
        spd_boost = 10 + self.stage * 4

        self.max_hp += hp_boost
        self.hp = self.max_hp
        self.max_mp += mp_boost
        self.mp = self.max_mp
        self.atk += atk_boost
        self.defense += def_boost
        self.spd += spd_boost

        # Unlock high tier skill for this stage
        evo_skill_map = {
            ("Hỏa", 2): "Hỏa Long Nộ Tuyệt Diệt",
            ("Hỏa", 3): "Viêm Đế Long Thần Quyết",
            ("Thủy", 2): "Đại Hồng Thủy Cuồng Loạn",
            ("Thủy", 3): "Băng Thần Tuyệt Đối",
            ("Mộc", 2): "Bão Lá Thần Bí",
            ("Mộc", 3): "Sâm Lâm Khôi Phục Trảm",
            ("Lôi", 2): "Lôi Đình Vạn Quân",
            ("Lôi", 3): "Thiên Nộ Diệt Thế Lôi",
            ("Bóng Tối", 2): "Ma Long Diệt Thế",
            ("Bóng Tối", 3): "Bóng Đêm Hư Vô Tối Thượng"
        }
        skill_name = evo_skill_map.get((self.element, self.stage))
        if skill_name and skill_name in ALL_SKILLS_DICT:
            new_skill = ALL_SKILLS_DICT[skill_name]
            self.learn_skill(new_skill)

        return True, f"TIẾN HÓA THÀNH CÔNG! {old_name} đã tiến hóa thành [{self.name}] {next_info['title']}!"

    def get_sell_value(self):
        # Base sell price: Level * 70 + Stage bonus
        return int(self.level * 70 + (self.stage - 1) * 200 + 50)

    def _get_initial_learned_skills(self):
        pool = [ALL_SKILLS_DICT["Tấn Công Thường"]]
        
        elem_defaults = {
            "Hỏa": ["Hỏa Cầu", "Thiêu Đốt Linh Hồn", "Vận Khí Hồi Phục", "Bão Lửa Cuồng Nộ"],
            "Thủy": ["Thủy Pháo", "Băng Tiễn Tê Tái", "Suối Nguồn Tái Sinh", "Khiên Kim Cương"],
            "Mộc": ["Dây Gai Lá", "Gai Hút Máu", "Độc Dược Hoa Rừng", "Chiến Khí Bộc Phát"],
            "Lôi": ["Tia Chớp Bạc", "Sấm Giật Tê Liệt", "Tụ Điện Siêu Tốc", "Vận Khí Hồi Phục"],
            "Bóng Tối": ["Ám Khí Vực Thẳm", "Hắc Ám Nuốt Chửng", "Chiến Khí Bộc Phát"],
            "Quang": ["Quang Tiễn", "Thánh Quang Hồi Phục", "Chiến Khí Bộc Phát"]
        }
        
        skill_names = elem_defaults.get(self.element, ["Hỏa Cầu", "Vận Khí Hồi Phục"])
        for sname in skill_names:
            if sname in ALL_SKILLS_DICT:
                s = ALL_SKILLS_DICT[sname]
                if s not in pool:
                    pool.append(s)
        return pool

    def learn_skill(self, skill):
        for s in self.learned_skills:
            if s.name == skill.name:
                return False
        self.learned_skills.append(skill)
        if len(self.skills) < 4:
            self.skills.append(skill)
        return True

    def equip_skill(self, skill_name):
        target_skill = next((s for s in self.learned_skills if s.name == skill_name), None)
        if not target_skill or any(s.name == target_skill.name for s in self.skills):
            return False
        if len(self.skills) >= 4:
            self.skills.pop(0)
        self.skills.append(target_skill)
        return True

    def unequip_skill(self, skill_name):
        if len(self.skills) <= 1:
            return False
        for s in self.skills:
            if s.name == skill_name:
                self.skills.remove(s)
                return True
        return False

    def add_exp(self, amount):
        leveled_up = False
        self.exp += amount
        while self.exp >= self.max_exp:
            self.exp -= self.max_exp
            self.level += 1
            self.max_exp = int(self.level * 110)
            
            hp_gain = 25 + random.randint(1, 6)
            mp_gain = 10 + random.randint(1, 4)
            atk_gain = 6 + random.randint(1, 3)
            def_gain = 4 + random.randint(1, 2)
            spd_gain = 3 + random.randint(1, 2)
            
            self.max_hp += hp_gain
            self.hp = self.max_hp
            self.max_mp += mp_gain
            self.mp = self.max_mp
            self.atk += atk_gain
            self.defense += def_gain
            self.spd += spd_gain
            leveled_up = True

            for s in ALL_SKILLS:
                if s.unlock_level <= self.level and (s.element == self.element or s.element == "Thường"):
                    self.learn_skill(s)

        return leveled_up

    def feed(self, food_id):
        self.happiness = min(100, getattr(self, "happiness", 50) + 8)
        if food_id == "crop_fire":
            self.atk += 3
            self.add_exp(50)
            return f"{self.name} ăn Ớt Hỏa Diệm! ATK +3, Thân thiết +8%, EXP +50"
        elif food_id == "crop_water":
            self.max_hp += 15
            self.hp = min(self.max_hp, self.hp + 40)
            self.add_exp(50)
            return f"{self.name} ăn Dưa Băng Thanh! Max HP +15, Thân thiết +8%, EXP +50"
        elif food_id == "crop_wood":
            self.defense += 2
            self.hp = self.max_hp
            self.add_exp(50)
            return f"{self.name} ăn Quả Mộc Linh! DEF +2, Hồi đầy máu, Thân thiết +8%, EXP +50"
        elif food_id == "crop_thunder":
            self.spd += 2
            self.max_mp += 5
            self.mp = self.max_mp
            self.add_exp(50)
            return f"{self.name} ăn Ngô Sấm Sét! SPD +2, Max MP +5, Thân thiết +8%, EXP +50"
        elif food_id == "crop_golden":
            self.atk += 4
            self.defense += 3
            self.max_hp += 25
            self.hp = self.max_hp
            self.happiness = 100
            self.add_exp(180)
            return f"{self.name} ăn Táo Vàng! Toàn bộ chỉ số tăng vọt! Thân thiết đạt 100%! EXP +180"
        return "Đã cho thú ăn thành công!"

    def pet(self):
        old_h = getattr(self, "happiness", 50)
        gain = 6 if old_h < 80 else (3 if old_h < 100 else 0)
        self.happiness = min(100, old_h + gain)
        self.add_exp(12)
        return self.happiness

    def get_effective_atk(self):
        bond = 1.15 if getattr(self, "happiness", 50) >= 100 else 1.0
        return int(self.atk * bond)

    def get_effective_def(self):
        bond = 1.15 if getattr(self, "happiness", 50) >= 100 else 1.0
        return int(self.defense * bond)

    def get_farm_passive(self):
        passives = {
            "Hỏa": {
                "name": "Hơi Ấm Hỏa Long", 
                "desc": "Cây trồng trên toàn nông trại lớn nhanh hơn +25%!"
            },
            "Thủy": {
                "name": "Mưa Rào Thủy Thần", 
                "desc": "Tự động gọi mưa tưới ẩm toàn bộ đất nông trại định kỳ!"
            },
            "Mộc": {
                "name": "Mộc Linh Chúc Phúc", 
                "desc": "Có 45% cơ hội nhân đôi số nông sản khi thu hoạch!"
            },
            "Lôi": {
                "name": "Thiên Lôi Gia Tốc", 
                "desc": "Thêm +50% EXP khi thu hoạch nông sản và cưng nựng!"
            },
            "Bóng Tối": {
                "name": "Hư Không Tụ Tài", 
                "desc": "Thỉnh thoảng nhặt được thêm Vàng hoặc Trứng Quý từ hư không!"
            }
        }
        return passives.get(self.element, passives["Hỏa"])

    def reset_battle_status(self):
        self.atk_buff_turns = 0
        self.def_buff_turns = 0
        self.burn_turns = 0
        self.burn_dmg = 0
        self.is_frozen = False
        self.is_paralyzed = False

    def to_dict(self):
        return {
            "name": self.name,
            "species": self.species,
            "element": self.element,
            "level": self.level,
            "exp": self.exp,
            "max_exp": self.max_exp,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "mp": self.mp,
            "max_mp": self.max_mp,
            "atk": self.atk,
            "defense": self.defense,
            "spd": self.spd,
            "stage": self.stage,
            "happiness": getattr(self, "happiness", 50),
            "learned_skills": [s.to_dict() for s in self.learned_skills],
            "skills": [s.to_dict() for s in self.skills]
        }

    @classmethod
    def from_dict(cls, data):
        beast = cls(
            data["name"], data["species"], data["element"],
            level=max(1, int(data.get("level", 1))),
            exp=max(0, int(data.get("exp", 0))),
            stage=max(1, min(3, int(data.get("stage", 1))))
        )
        beast.max_exp = max(1, int(data.get("max_exp", beast.level * 100)))
        beast.max_hp = max(1, int(data.get("max_hp", beast.max_hp)))
        beast.hp = max(0, min(beast.max_hp, int(data.get("hp", beast.max_hp))))
        beast.max_mp = max(1, int(data.get("max_mp", beast.max_mp)))
        beast.mp = max(0, min(beast.max_mp, int(data.get("mp", beast.max_mp))))
        beast.atk = max(1, int(data.get("atk", beast.atk)))
        beast.defense = max(0, int(data.get("defense", beast.defense)))
        beast.spd = max(1, int(data.get("spd", beast.spd)))
        beast.happiness = max(0, min(100, int(data.get("happiness", 50))))
        
        if "learned_skills" in data and data["learned_skills"]:
            beast.learned_skills = [Skill.from_dict(s) for s in data["learned_skills"]]
        else:
            beast.learned_skills = beast._get_initial_learned_skills()

        if "skills" in data and data["skills"]:
            beast.skills = [Skill.from_dict(s) for s in data["skills"]]
        else:
            beast.skills = beast.learned_skills[:4]
            
        return beast

CROPS_DATA = {
    "seed_fire": {
        "name": "Ớt Hỏa Diệm",
        "crop_id": "crop_fire",
        "growth_time": 10,
        "sell_price": 25,
        "seed_price": 10,
        "color": (230, 60, 40),
        "desc": "Quả ớt cay nồng rực cháy, cho thú ăn tăng mạnh Sức Tấn Công (ATK)."
    },
    "seed_water": {
        "name": "Dưa Băng Thanh",
        "crop_id": "crop_water",
        "growth_time": 12,
        "sell_price": 30,
        "seed_price": 12,
        "color": (50, 160, 240),
        "desc": "Quả dưa mọng nước the mát, cho thú ăn tăng Máu Tối Đa (Max HP)."
    },
    "seed_wood": {
        "name": "Quả Mộc Linh",
        "crop_id": "crop_wood",
        "growth_time": 14,
        "sell_price": 35,
        "seed_price": 15,
        "color": (60, 195, 80),
        "desc": "Quả tinh hoa của đất rừng, cho thú ăn tăng Giáp Phòng Thủ (DEF)."
    },
    "seed_thunder": {
        "name": "Ngô Sấm Sét",
        "crop_id": "crop_thunder",
        "growth_time": 15,
        "sell_price": 40,
        "seed_price": 18,
        "color": (240, 210, 45),
        "desc": "Bắp ngô tích tụ điện trường, cho thú ăn tăng Tốc Độ (SPD) và Năng Lượng."
    },
    "seed_golden": {
        "name": "Táo Vàng Thần Kỳ",
        "crop_id": "crop_golden",
        "growth_time": 25,
        "sell_price": 90,
        "seed_price": 45,
        "color": (255, 215, 0),
        "desc": "Thần quả vô cùng quý hiếm, tăng vượt bậc toàn bộ thuộc tính và EXP!"
    }
}

class FarmPlot:
    def __init__(self):
        self.state = "empty"
        self.crop_type = None
        self.planted_time = 0
        self.watered = False
        self.growth_progress = 0.0

    def plant(self, seed_type):
        if self.state == "empty":
            self.state = "growing"
            self.crop_type = seed_type
            self.planted_time = time.time()
            self.watered = False
            self.growth_progress = 0.0
            return True
        return False

    def water(self):
        if self.state == "growing" and not self.watered:
            self.watered = True
            return True
        return False

    def update(self, dt):
        if self.state == "growing" and self.crop_type:
            speed = 1.0 if self.watered else 0.35
            growth_time = CROPS_DATA[self.crop_type]["growth_time"]
            self.growth_progress += (dt * speed) / growth_time
            if self.growth_progress >= 1.0:
                self.growth_progress = 1.0
                self.state = "ready"

    def harvest(self):
        if self.state == "ready" and self.crop_type:
            harvested_crop = CROPS_DATA[self.crop_type]["crop_id"]
            self.state = "empty"
            self.crop_type = None
            self.growth_progress = 0.0
            self.watered = False
            return harvested_crop
        return None

    def to_dict(self):
        return {
            "state": self.state,
            "crop_type": self.crop_type,
            "watered": self.watered,
            "growth_progress": self.growth_progress
        }

    @classmethod
    def from_dict(cls, data):
        plot = cls()
        plot.state = data.get("state", "empty")
        plot.crop_type = data.get("crop_type", None)
        plot.watered = data.get("watered", False)
        plot.growth_progress = data.get("growth_progress", 0.0)
        return plot

DUNGEON_STAGES = [
    {
        "stage": 1,
        "name": "Rừng Sồi Khởi Đầu",
        "desc": "Nai Hoa hoang dã bảo vệ lối vào rừng.",
        "enemy": lambda: Beast("Nai Hoa Hoang", "Nai Hoa", "Mộc", level=1, base_hp=80, base_atk=16, base_def=8, stage=1),
        "reward_gold": 50,
        "reward_exp": 60,
        "reward_item": "seed_fire"
    },
    {
        "stage": 2,
        "name": "Suối Nước Ngầm",
        "desc": "Cóc Nước Khổng Lồ bắn bọt nước cản lối.",
        "enemy": lambda: Beast("Cóc Thủy Tinh", "Cóc Biển", "Thủy", level=2, base_hp=120, base_atk=7, base_def=12, stage=1),
        "reward_gold": 80,
        "reward_exp": 90,
        "reward_item": "seed_water"
    },
    {
        "stage": 3,
        "name": "Đồi Gió Hú",
        "desc": "Hổ Sấm Con hung hãn tấn công với tốc độ cao.",
        "enemy": lambda: Beast("Hổ Sấm Con", "Hổ Sấm", "Lôi", level=3, base_hp=105, base_atk=18, base_def=10, base_spd=18, stage=1),
        "reward_gold": 120,
        "reward_exp": 130,
        "reward_item": "seed_thunder"
    },
    {
        "stage": 4,
        "name": "Khe Nứt Dung Nham",
        "desc": "Thằn Lằn Lửa sống trong lòng nham thạch bỏng rát.",
        "enemy": lambda: Beast("Hỏa Kỳ Lân Con", "Rồng Lửa", "Hỏa", level=4, base_hp=170, base_atk=12, base_def=15, stage=1),
        "reward_gold": 160,
        "reward_exp": 180,
        "reward_item": "seed_wood"
    },
    {
        "stage": 5,
        "name": "Đầm Lầy U Ám",
        "desc": "Chiến thú Rùa Băng Tiến Hóa Bậc 2 với lớp vỏ phòng thủ kiên cố.",
        "enemy": lambda: Beast("Băng Giáp Thần Quy", "Rùa Băng", "Thủy", level=5, base_hp=170, base_atk=6, base_def=22, stage=2),
        "reward_gold": 220,
        "reward_exp": 240,
        "reward_item": "seed_golden"
    },
    {
        "stage": 6,
        "name": "Đỉnh Sấm Sét",
        "desc": "Lôi Báo Tiến Hóa Bậc 2 gầm thét trên tầng mây sấm sét.",
        "enemy": lambda: Beast("Lôi Báo Siêu Tốc", "Hổ Sấm", "Lôi", level=7, base_hp=130, base_atk=6, base_def=22, base_spd=26, stage=2),
        "reward_gold": 300,
        "reward_exp": 320,
        "reward_item": "scroll_lightning"
    },
    {
        "stage": 7,
        "name": "Miệng Núi Lửa Bất Diệt",
        "desc": "Hỏa Nham Chiến Long thức giấc sau giấc ngủ ngàn năm.",
        "enemy": lambda: Beast("Hỏa Nham Chiến Long", "Rồng Lửa", "Hỏa", level=9, base_hp=210, base_atk=2, base_def=30, stage=2),
        "reward_gold": 450,
        "reward_exp": 460,
        "reward_item": "scroll_fire_dragon"
    },
    {
        "stage": 8,
        "name": "Vực Sâu Bóng Tối - TRÙM CUỐI",
        "desc": "Hắc Long Ma Hoàng BẬC 3 - Kẻ thống trị bóng tối với sức mạnh hủy diệt!",
        "enemy": lambda: Beast("Hắc Long Ma Hoàng", "Hắc Long", "Bóng Tối", level=12, base_hp=130, base_mp=120, base_atk=2, base_def=40, base_spd=28, stage=3),
        "reward_gold": 1000,
        "reward_exp": 1000,
        "reward_item": "scroll_dark_dragon"
    }
]

# Post-game hidden boss, unlocked at stage-8 gate with all 8 seal fragments
ABYSS_STAGE = {
    "stage": 9,
    "name": "Đáy Vực Sâu — Ấn Cổ Phong Ấn",
    "desc": "Cổ Thần Hư Không, thực thể cổ xưa bị phong ấn dưới Vực Sâu từ trước khi thung lũng có tên.",
    "enemy": lambda: Beast("Cổ Thần Hư Không", "Cổ Thần", "Bóng Tối", level=15, base_hp=220, base_mp=160, base_atk=2, base_def=25, base_spd=30, stage=3),
    "reward_gold": 2000,
    "reward_exp": 1500,
    "reward_item": "egg_golden"
}
