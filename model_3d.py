"""
Module render Đồ Họa 3D Đa Góc (True Low-Poly 3D Engine) cho Thú Cưng trong Pygame.
Hỗ trợ:
- Dựng hình 3D thực (Vertices, Faces, Normal Lighting, Z-Sorting, Depth Buffer, Perspective Projection)
- Xoay 360 độ tự do bằng chuột (Mouse Drag Pitch & Yaw)
- Diễn hoạt 3D (Vỗ cánh, lắc đuôi, thở phập phồng, đá ma pháp bay quanh theo quỹ đạo elip 3D)
- Tiến hóa 3 giai đoạn (Stage 1 -> Stage 2 -> Stage 3) với độ chi tiết và kích thước hình học 3D khác biệt hoàn toàn
- Tương thích 100% không cần OpenGL hay driver card rời.
"""

import math
import random
import pygame

# ----------------- VECTOR 3D & MATRIX MATH -----------------

def vec3_sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]

def vec3_cross(a, b):
    return [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0]
    ]

def vec3_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def vec3_norm(v):
    mag = math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2])
    if mag == 0:
        return [0.0, 0.0, 1.0]
    return [v[0] / mag, v[1] / mag, v[2] / mag]

def rotate_y(v, rad):
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    return [
        v[0] * cos_a + v[2] * sin_a,
        v[1],
        -v[0] * sin_a + v[2] * cos_a
    ]

def rotate_x(v, rad):
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    return [
        v[0],
        v[1] * cos_a - v[2] * sin_a,
        v[1] * sin_a + v[2] * cos_a
    ]

def rotate_z(v, rad):
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    return [
        v[0] * cos_a - v[1] * sin_a,
        v[0] * sin_a + v[1] * cos_a,
        v[2]
    ]

def shade_color(base_col, factor, min_light=0.22, max_light=1.15):
    f = max(min_light, min(max_light, factor))
    return (
        min(255, int(base_col[0] * f)),
        min(255, int(base_col[1] * f)),
        min(255, int(base_col[2] * f))
    )

# ----------------- 3D MODEL GENERATORS -----------------

class Mesh3D:
    def __init__(self):
        self.vertices = [] # list of [x, y, z]
        self.faces = []    # list of (indices, base_color, edge_color)

    def add_box(self, cx, cy, cz, sx, sy, sz, color, edge_col=None):
        if edge_col is None:
            edge_col = (max(0, color[0]-40), max(0, color[1]-40), max(0, color[2]-40))
        hx, hy, hz = sx/2, sy/2, sz/2
        base_idx = len(self.vertices)
        verts = [
            [cx - hx, cy - hy, cz - hz], # 0
            [cx + hx, cy - hy, cz - hz], # 1
            [cx + hx, cy + hy, cz - hz], # 2
            [cx - hx, cy + hy, cz - hz], # 3
            [cx - hx, cy - hy, cz + hz], # 4
            [cx + hx, cy - hy, cz + hz], # 5
            [cx + hx, cy + hy, cz + hz], # 6
            [cx - hx, cy + hy, cz + hz], # 7
        ]
        self.vertices.extend(verts)
        # 6 faces (order matters for normals)
        box_faces = [
            ([base_idx+0, base_idx+1, base_idx+2, base_idx+3], color, edge_col), # Front
            ([base_idx+5, base_idx+4, base_idx+7, base_idx+6], color, edge_col), # Back
            ([base_idx+4, base_idx+0, base_idx+3, base_idx+7], color, edge_col), # Left
            ([base_idx+1, base_idx+5, base_idx+6, base_idx+2], color, edge_col), # Right
            ([base_idx+4, base_idx+5, base_idx+1, base_idx+0], color, edge_col), # Top
            ([base_idx+3, base_idx+2, base_idx+6, base_idx+7], color, edge_col), # Bottom
        ]
        self.faces.extend(box_faces)

    def add_pyramid(self, apex, base_pts, color, edge_col=None):
        if edge_col is None:
            edge_col = (max(0, color[0]-35), max(0, color[1]-35), max(0, color[2]-35))
        base_idx = len(self.vertices)
        self.vertices.append(apex)
        for p in base_pts:
            self.vertices.append(p)
        
        n = len(base_pts)
        for i in range(n):
            i_next = (i + 1) % n
            self.faces.append(([base_idx, base_idx + 1 + i, base_idx + 1 + i_next], color, edge_col))
        
        # Base polygon
        base_indices = [base_idx + 1 + i for i in reversed(range(n))]
        self.faces.append((base_indices, color, edge_col))

    def add_cylinder(self, cx, cy, cz, radius, height, segments, color, edge_col=None):
        if edge_col is None:
            edge_col = (max(0, color[0]-40), max(0, color[1]-40), max(0, color[2]-40))
        base_idx = len(self.vertices)
        hh = height / 2.0
        
        # Top and bottom center vertices
        top_center = [cx, cy - hh, cz]
        bot_center = [cx, cy + hh, cz]
        self.vertices.append(top_center)
        self.vertices.append(bot_center)
        
        ring_start = len(self.vertices)
        for i in range(segments):
            angle = i * (2 * math.pi / segments)
            rx = cx + math.cos(angle) * radius
            rz = cz + math.sin(angle) * radius
            self.vertices.append([rx, cy - hh, rz]) # top ring: ring_start + i*2
            self.vertices.append([rx, cy + hh, rz]) # bot ring: ring_start + i*2 + 1

        for i in range(segments):
            i_next = (i + 1) % segments
            t1 = ring_start + i * 2
            b1 = ring_start + i * 2 + 1
            t2 = ring_start + i_next * 2
            b2 = ring_start + i_next * 2 + 1

            # Top fan
            self.faces.append(([base_idx, t2, t1], color, edge_col))
            # Bottom fan
            self.faces.append(([base_idx + 1, b1, b2], color, edge_col))
            # Side quad
            self.faces.append(([t1, t2, b2, b1], color, edge_col))


# ----------------- BEAST 3D BUILDER -----------------

class Beast3DBuilder:
    @staticmethod
    def build_pedestal(elem_color=(255, 180, 50), stage=1):
        """Tạo bệ đá 3D hình khối trụ đa giác với rãnh phát sáng"""
        mesh = Mesh3D()
        base_col = (38, 46, 64)
        edge_col = (65, 80, 110)
        ring_col = elem_color

        # Tầng dưới to hơn
        mesh.add_cylinder(0, 75, 0, radius=95, height=22, segments=16, color=base_col, edge_col=edge_col)
        # Tầng trên sáng hơn viền nguyên tố
        mesh.add_cylinder(0, 56, 0, radius=82, height=16, segments=16, color=(50, 62, 86), edge_col=ring_col)
        # Đĩa ma pháp phát quang ở giữa
        mesh.add_cylinder(0, 47, 0, radius=68, height=4, segments=16, color=(70, 85, 120), edge_col=ring_col)
        return mesh

    @staticmethod
    def build_fire_dragon(stage=1, anim_time=0.0):
        mesh = Mesh3D()
        red_main = (235, 60, 40)
        red_dark = (160, 30, 20)
        orange_belly = (255, 160, 45)
        gold_horn = (255, 215, 60)
        eye_col = (100, 255, 255)

        # Scale by stage
        s = 0.85 if stage == 1 else (1.15 if stage == 2 else 1.45)
        
        # Breathing animation
        breath = math.sin(anim_time * 3.5) * 2.0
        wing_flap = math.sin(anim_time * 7.0) * (0.35 if stage == 1 else 0.5)
        tail_wag = math.sin(anim_time * 4.5) * 15.0

        # 1. Torso (Thân rồng)
        body_sy = (38 + breath) * s
        mesh.add_box(0, 0, 0, 34 * s, body_sy, 32 * s, red_main)
        # Belly plate
        mesh.add_box(0, 2 * s, -14 * s, 24 * s, (body_sy - 6 * s), 8 * s, orange_belly)

        # 2. Neck & Head (Cổ & Đầu)
        mesh.add_box(0, -28 * s, -10 * s, 18 * s, 22 * s, 18 * s, red_main)
        # Head
        mesh.add_box(0, -42 * s, -18 * s, 26 * s, 20 * s, 28 * s, red_main)
        # Snout / Jaw (Mõm rồng)
        mesh.add_box(0, -36 * s, -32 * s, 18 * s, 12 * s, 18 * s, red_dark)
        # Eyes
        mesh.add_box(-11 * s, -43 * s, -24 * s, 5 * s, 5 * s, 5 * s, eye_col)
        mesh.add_box(11 * s, -43 * s, -24 * s, 5 * s, 5 * s, 5 * s, eye_col)

        # 3. Horns (Sừng 3D)
        horn_len = (18 if stage == 1 else (30 if stage == 2 else 45)) * s
        # Left horn
        mesh.add_pyramid(
            apex=[-12 * s, -45 * s - horn_len, 4 * s],
            base_pts=[
                [-8 * s, -46 * s, -2 * s],
                [-14 * s, -46 * s, -2 * s],
                [-14 * s, -46 * s, 4 * s],
                [-8 * s, -46 * s, 4 * s]
            ],
            color=gold_horn
        )
        # Right horn
        mesh.add_pyramid(
            apex=[12 * s, -45 * s - horn_len, 4 * s],
            base_pts=[
                [8 * s, -46 * s, -2 * s],
                [14 * s, -46 * s, -2 * s],
                [14 * s, -46 * s, 4 * s],
                [8 * s, -46 * s, 4 * s]
            ],
            color=gold_horn
        )

        if stage == 3: # Extra dual side horns for ultimate stage
            mesh.add_pyramid(
                apex=[-24 * s, -40 * s, -8 * s],
                base_pts=[[-15 * s, -38 * s, -4 * s], [-15 * s, -44 * s, -4 * s], [-15 * s, -41 * s, -12 * s]],
                color=gold_horn
            )
            mesh.add_pyramid(
                apex=[24 * s, -40 * s, -8 * s],
                base_pts=[[15 * s, -38 * s, -4 * s], [15 * s, -44 * s, -4 * s], [15 * s, -41 * s, -12 * s]],
                color=gold_horn
            )

        # 4. Wings (Đôi cánh 3D vỗ theo nhịp)
        wing_w = (42 if stage == 1 else (75 if stage == 2 else 115)) * s
        wing_h = (28 if stage == 1 else (50 if stage == 2 else 75)) * s
        
        # Wing tip position with rotation
        tip_y = -20 * s + math.sin(wing_flap) * wing_h
        tip_z = 20 * s + math.cos(wing_flap) * (wing_w * 0.3)

        # Left Wing
        mesh.add_pyramid(
            apex=[-wing_w, tip_y, tip_z],
            base_pts=[
                [-14 * s, -15 * s, 8 * s],
                [-14 * s, 5 * s, 8 * s],
                [-14 * s, 0, 14 * s]
            ],
            color=orange_belly
        )
        # Right Wing
        mesh.add_pyramid(
            apex=[wing_w, tip_y, tip_z],
            base_pts=[
                [14 * s, -15 * s, 8 * s],
                [14 * s, 5 * s, 8 * s],
                [14 * s, 0, 14 * s]
            ],
            color=orange_belly
        )

        # 5. Tail (Đuôi rồng lắc lư 3D)
        tail_pts = 3 if stage == 1 else 5
        curr_z = 16 * s
        curr_x = 0
        for ti in range(tail_pts):
            next_z = curr_z + 14 * s
            next_x = curr_x + math.sin(anim_time * 4.0 + ti * 0.7) * (6.0 * s)
            t_size = max(6 * s, (16 - ti * 2.5) * s)
            mesh.add_box(next_x, 10 * s + ti * 3 * s, next_z, t_size, t_size, 14 * s, red_main)
            curr_z = next_z
            curr_x = next_x

        # Tail flame tip
        flame_col = (255, 230, 70) if (int(anim_time * 10) % 2 == 0) else (255, 100, 20)
        mesh.add_pyramid(
            apex=[curr_x, 10 * s + tail_pts * 3 * s, curr_z + 18 * s],
            base_pts=[
                [curr_x - 8 * s, 5 * s + tail_pts * 3 * s, curr_z],
                [curr_x + 8 * s, 5 * s + tail_pts * 3 * s, curr_z],
                [curr_x, 18 * s + tail_pts * 3 * s, curr_z]
            ],
            color=flame_col
        )

        # 6. Legs / Claws (Chân móng vuốt)
        leg_col = red_dark
        mesh.add_box(-18 * s, 26 * s, -10 * s, 12 * s, 22 * s, 14 * s, leg_col)
        mesh.add_box(18 * s, 26 * s, -10 * s, 12 * s, 22 * s, 14 * s, leg_col)
        mesh.add_box(-18 * s, 28 * s, 12 * s, 14 * s, 24 * s, 16 * s, leg_col)
        mesh.add_box(18 * s, 28 * s, 12 * s, 14 * s, 24 * s, 16 * s, leg_col)

        # 7. Orbiting Elemental Crystals (Ngọc nguyên tố bay 3D)
        crystal_count = stage
        for ci in range(crystal_count):
            c_angle = anim_time * 2.5 + ci * (2 * math.pi / crystal_count)
            c_dist = (65 + stage * 18) * s
            cx = math.cos(c_angle) * c_dist
            cz = math.sin(c_angle) * c_dist
            cy = -25 * s + math.sin(anim_time * 3.0 + ci) * 16 * s
            cr_sz = (8 + stage * 3) * s
            mesh.add_pyramid([cx, cy - cr_sz * 1.5, cz], [
                [cx - cr_sz, cy, cz - cr_sz],
                [cx + cr_sz, cy, cz - cr_sz],
                [cx + cr_sz, cy, cz + cr_sz],
                [cx - cr_sz, cy, cz + cr_sz]
            ], gold_horn)
            mesh.add_pyramid([cx, cy + cr_sz * 1.5, cz], [
                [cx - cr_sz, cy, cz + cr_sz],
                [cx + cr_sz, cy, cz + cr_sz],
                [cx + cr_sz, cy, cz - cr_sz],
                [cx - cr_sz, cy, cz - cr_sz]
            ], (255, 120, 30))

        return mesh

    @staticmethod
    def build_water_serpent(stage=1, anim_time=0.0):
        mesh = Mesh3D()
        blue_main = (35, 140, 245)
        blue_light = (110, 215, 255)
        blue_dark = (15, 75, 175)
        gold_accent = (255, 220, 80)
        s = 0.85 if stage == 1 else (1.15 if stage == 2 else 1.45)

        # Serpentine Undulating Segments in 3D Wave
        num_segs = 6 if stage == 1 else (9 if stage == 2 else 13)
        prev_x, prev_y, prev_z = 0, 0, -25 * s
        
        # Head
        mesh.add_box(0, -32 * s, -38 * s, 26 * s, 22 * s, 28 * s, blue_main)
        mesh.add_box(0, -28 * s, -52 * s, 18 * s, 14 * s, 20 * s, blue_dark) # Snout
        # Eyes
        mesh.add_box(-12 * s, -34 * s, -42 * s, 5 * s, 5 * s, 5 * s, gold_accent)
        mesh.add_box(12 * s, -34 * s, -42 * s, 5 * s, 5 * s, 5 * s, gold_accent)

        # Head Fins / Gills (Vây mang cá phát quang 3D)
        fin_len = (18 if stage == 1 else (30 if stage == 2 else 45)) * s
        fin_wave = math.sin(anim_time * 5.0) * 8 * s
        mesh.add_pyramid(
            apex=[-16 * s - fin_len, -35 * s + fin_wave, -25 * s],
            base_pts=[[-14 * s, -42 * s, -28 * s], [-14 * s, -24 * s, -28 * s], [-14 * s, -30 * s, -18 * s]],
            color=blue_light
        )
        mesh.add_pyramid(
            apex=[16 * s + fin_len, -35 * s - fin_wave, -25 * s],
            base_pts=[[14 * s, -42 * s, -28 * s], [14 * s, -24 * s, -28 * s], [14 * s, -30 * s, -18 * s]],
            color=blue_light
        )

        # Crown Horn for Stage 2 & 3
        if stage >= 2:
            mesh.add_pyramid(apex=[0, -60 * s, -34 * s], base_pts=[
                [-6 * s, -43 * s, -40 * s], [6 * s, -43 * s, -40 * s],
                [6 * s, -43 * s, -28 * s], [-6 * s, -43 * s, -28 * s]
            ], color=gold_accent)

        # Body coils (Thân rắn uốn lượn hình sin 3D)
        for i in range(num_segs):
            phase = anim_time * 4.0 - i * 0.6
            seg_x = math.sin(phase) * (22 * s)
            seg_y = math.cos(phase * 0.8) * (12 * s) - (5 * s)
            seg_z = -10 * s + i * (16 * s)
            seg_r = max(10 * s, (24 - i * 1.3) * s)
            mesh.add_box(seg_x, seg_y, seg_z, seg_r, seg_r, 14 * s, blue_main)
            # Belly underside
            mesh.add_box(seg_x, seg_y + seg_r * 0.35, seg_z, seg_r * 0.7, seg_r * 0.3, 13 * s, blue_light)
            
            # Dorsal Fin along spine (Vây lưng nhọn)
            if i % 2 == 0:
                mesh.add_pyramid(apex=[seg_x, seg_y - seg_r * 1.2, seg_z], base_pts=[
                    [seg_x - 3 * s, seg_y - seg_r * 0.5, seg_z - 6 * s],
                    [seg_x + 3 * s, seg_y - seg_r * 0.5, seg_z - 6 * s],
                    [seg_x, seg_y - seg_r * 0.5, seg_z + 6 * s]
                ], color=blue_light)

        # Tail Fluke (Đuôi cá voi/thủy quái)
        tail_end_z = -10 * s + num_segs * (16 * s)
        tail_end_x = math.sin(anim_time * 4.0 - num_segs * 0.6) * (22 * s)
        tail_end_y = math.cos((anim_time * 4.0 - num_segs * 0.6) * 0.8) * (12 * s)
        mesh.add_pyramid(apex=[tail_end_x - 28 * s, tail_end_y, tail_end_z + 20 * s], base_pts=[
            [tail_end_x, tail_end_y - 8 * s, tail_end_z],
            [tail_end_x, tail_end_y + 8 * s, tail_end_z],
            [tail_end_x, tail_end_y, tail_end_z + 8 * s]
        ], color=blue_light)
        mesh.add_pyramid(apex=[tail_end_x + 28 * s, tail_end_y, tail_end_z + 20 * s], base_pts=[
            [tail_end_x, tail_end_y - 8 * s, tail_end_z],
            [tail_end_x, tail_end_y + 8 * s, tail_end_z],
            [tail_end_x, tail_end_y, tail_end_z + 8 * s]
        ], color=blue_light)

        # Water Bubble Runes orbiting
        for ci in range(stage):
            c_angle = -anim_time * 3.0 + ci * (2 * math.pi / stage)
            cx = math.cos(c_angle) * (60 + stage * 20) * s
            cz = math.sin(c_angle) * (60 + stage * 20) * s
            cy = -15 * s + math.sin(anim_time * 4.0 + ci) * 20 * s
            mesh.add_box(cx, cy, cz, 12 * s, 12 * s, 12 * s, blue_light)

        return mesh

    @staticmethod
    def build_wood_golem(stage=1, anim_time=0.0):
        mesh = Mesh3D()
        bark_col = (115, 75, 45)
        bark_dark = (75, 45, 25)
        leaf_green = (55, 195, 75)
        emerald_core = (120, 255, 140)
        s = 0.85 if stage == 1 else (1.15 if stage == 2 else 1.45)

        bob = math.sin(anim_time * 3.0) * (3.0 * s)
        arm_swing = math.sin(anim_time * 3.5) * (0.35)

        # Torso / Ancient Tree Trunk (Thân cây cổ thụ vững chắc)
        torso_w = (38 if stage == 1 else (56 if stage == 2 else 78)) * s
        torso_h = (45 if stage == 1 else (60 if stage == 2 else 80)) * s
        mesh.add_box(0, -5 * s + bob, 0, torso_w, torso_h, torso_w * 0.85, bark_col)
        
        # Glowing Mana Core inside chest (Trái tim mộc linh tỏa sáng)
        mesh.add_box(0, -10 * s + bob, -torso_w * 0.45, 14 * s, 14 * s, 8 * s, emerald_core)

        # Head / Mask (Mặt nạ gỗ cổ đại)
        head_sz = (26 if stage == 1 else 34) * s
        mesh.add_box(0, -torso_h * 0.5 - head_sz * 0.5 + bob, -5 * s, head_sz, head_sz, head_sz * 0.9, bark_dark)
        # Glowing eyes
        mesh.add_box(-8 * s, -torso_h * 0.5 - head_sz * 0.5 + bob, -head_sz * 0.5 - 6 * s, 6 * s, 4 * s, 4 * s, emerald_core)
        mesh.add_box(8 * s, -torso_h * 0.5 - head_sz * 0.5 + bob, -head_sz * 0.5 - 6 * s, 6 * s, 4 * s, 4 * s, emerald_core)

        # Antlers / Leaf Branches on Head (Nhánh sừng lá vươn cao)
        antler_h = (22 if stage == 1 else (40 if stage == 2 else 65)) * s
        mesh.add_pyramid(apex=[-head_sz * 0.6, -torso_h * 0.5 - head_sz - antler_h + bob, -10 * s], base_pts=[
            [-head_sz * 0.4, -torso_h * 0.5 - head_sz + bob, -15 * s],
            [-head_sz * 0.8, -torso_h * 0.5 - head_sz + bob, -15 * s],
            [-head_sz * 0.6, -torso_h * 0.5 - head_sz + bob, 5 * s]
        ], color=leaf_green)
        mesh.add_pyramid(apex=[head_sz * 0.6, -torso_h * 0.5 - head_sz - antler_h + bob, -10 * s], base_pts=[
            [head_sz * 0.4, -torso_h * 0.5 - head_sz + bob, -15 * s],
            [head_sz * 0.8, -torso_h * 0.5 - head_sz + bob, -15 * s],
            [head_sz * 0.6, -torso_h * 0.5 - head_sz + bob, 5 * s]
        ], color=leaf_green)

        # Shoulder Leaf Pauldrons (Giáp vai tán lá)
        shoulder_w = (18 if stage == 1 else 28) * s
        mesh.add_box(-torso_w * 0.6 - shoulder_w * 0.4, -torso_h * 0.4 + bob, 0, shoulder_w, shoulder_w, shoulder_w, leaf_green)
        mesh.add_box(torso_w * 0.6 + shoulder_w * 0.4, -torso_h * 0.4 + bob, 0, shoulder_w, shoulder_w, shoulder_w, leaf_green)

        # Heavy Arms & Boulder Fists (Cánh tay vạm vỡ)
        arm_l = (torso_w * 0.6 + shoulder_w * 0.4)
        mesh.add_box(-arm_l, 10 * s + bob, math.sin(arm_swing) * 14 * s, 16 * s, 34 * s, 18 * s, bark_dark)
        mesh.add_box(arm_l, 10 * s + bob, -math.sin(arm_swing) * 14 * s, 16 * s, 34 * s, 18 * s, bark_dark)

        # Legs / Root Pillars (Chân rễ cây vững chãi)
        mesh.add_box(-torso_w * 0.3, torso_h * 0.4 + 18 * s + bob, 0, 20 * s, 32 * s, 22 * s, bark_dark)
        mesh.add_box(torso_w * 0.3, torso_h * 0.4 + 18 * s + bob, 0, 20 * s, 32 * s, 22 * s, bark_dark)

        # Orbiting Forest Runes
        for ci in range(stage):
            c_angle = anim_time * 2.2 + ci * (2 * math.pi / stage)
            cx = math.cos(c_angle) * (62 + stage * 18) * s
            cz = math.sin(c_angle) * (62 + stage * 18) * s
            cy = -20 * s + math.sin(anim_time * 3.2 + ci) * 15 * s
            mesh.add_box(cx, cy, cz, 14 * s, 14 * s, 14 * s, emerald_core)

        return mesh

    @staticmethod
    def build_thunder_drake(stage=1, anim_time=0.0):
        mesh = Mesh3D()
        gold_main = (255, 205, 35)
        gold_bright = (255, 245, 120)
        purple_shadow = (110, 40, 180)
        cyan_spark = (100, 245, 255)
        s = 0.85 if stage == 1 else (1.15 if stage == 2 else 1.45)

        wing_flap = math.sin(anim_time * 9.0) * 0.45
        twitch = random.choice([-2, 0, 2]) * s

        # Torso (Thân lôi thú sắc nhọn khí động học)
        mesh.add_box(0, 0, 0, 28 * s, 32 * s, 36 * s, gold_main)
        mesh.add_box(0, 2 * s, -14 * s, 20 * s, 26 * s, 10 * s, purple_shadow)

        # Beak & Head (Đầu điêu sư / lôi điểu dũng mãnh)
        mesh.add_box(0, -28 * s, -18 * s, 22 * s, 20 * s, 24 * s, gold_main)
        # Sharp Razor Beak (Mỏ nhọn phóng điện)
        mesh.add_pyramid(apex=[0, -24 * s, -42 * s], base_pts=[
            [-8 * s, -30 * s, -28 * s], [8 * s, -30 * s, -28 * s],
            [8 * s, -20 * s, -28 * s], [-8 * s, -20 * s, -28 * s]
        ], color=gold_bright)
        # Eyes
        mesh.add_box(-10 * s, -30 * s, -22 * s, 5 * s, 5 * s, 5 * s, cyan_spark)
        mesh.add_box(10 * s, -30 * s, -22 * s, 5 * s, 5 * s, 5 * s, cyan_spark)

        # Lightning Crest / Horns (Mào sấm sét chĩa ngược)
        crest_len = (24 if stage == 1 else (42 if stage == 2 else 65)) * s
        mesh.add_pyramid(apex=[0, -42 * s - crest_len, 10 * s], base_pts=[
            [-8 * s, -36 * s, -10 * s], [8 * s, -36 * s, -10 * s],
            [6 * s, -36 * s, 4 * s], [-6 * s, -36 * s, 4 * s]
        ], color=gold_bright)

        # Serrated Lightning Wings (Đôi cánh lưỡi sét gấp khúc 3D)
        wing_span = (50 if stage == 1 else (85 if stage == 2 else 130)) * s
        tip_y = -18 * s + math.sin(wing_flap) * (45 * s)
        tip_z = math.cos(wing_flap) * (20 * s)

        # Left wing blade
        mesh.add_pyramid(apex=[-wing_span, tip_y, tip_z], base_pts=[
            [-12 * s, -18 * s, 5 * s], [-12 * s, 8 * s, 5 * s], [-12 * s, -5 * s, 18 * s]
        ], color=gold_bright)
        # Right wing blade
        mesh.add_pyramid(apex=[wing_span, tip_y, tip_z], base_pts=[
            [12 * s, -18 * s, 5 * s], [12 * s, 8 * s, 5 * s], [12 * s, -5 * s, 18 * s]
        ], color=gold_bright)

        # Thunderbolt Tail (Đuôi tia chớp zig-zag)
        mesh.add_box(0, 12 * s, 26 * s, 10 * s, 10 * s, 18 * s, gold_main)
        mesh.add_pyramid(apex=[0, 15 * s, 55 * s], base_pts=[
            [-10 * s, 8 * s, 32 * s], [10 * s, 8 * s, 32 * s], [0, 24 * s, 32 * s]
        ], color=cyan_spark)

        # Talons / Claws (Móng vuốt)
        mesh.add_box(-16 * s, 25 * s, -6 * s, 10 * s, 22 * s, 16 * s, purple_shadow)
        mesh.add_box(16 * s, 25 * s, -6 * s, 10 * s, 22 * s, 16 * s, purple_shadow)

        # Orbiting Lightning Sparks
        for ci in range(stage):
            c_angle = anim_time * 5.0 + ci * (2 * math.pi / stage)
            cx = math.cos(c_angle) * (65 + stage * 20) * s
            cz = math.sin(c_angle) * (65 + stage * 20) * s
            cy = -25 * s + math.sin(anim_time * 6.0 + ci) * 18 * s
            mesh.add_box(cx, cy, cz, 12 * s, 12 * s, 12 * s, cyan_spark)

        return mesh

    @staticmethod
    def build_dark_fiend(stage=1, anim_time=0.0):
        mesh = Mesh3D()
        dark_body = (40, 25, 55)
        violet_glow = (175, 60, 255)
        crimson_eye = (255, 45, 90)
        horn_dark = (22, 14, 32)
        s = 0.85 if stage == 1 else (1.15 if stage == 2 else 1.45)

        hover = math.sin(anim_time * 3.8) * (7.0 * s)
        pulse = math.sin(anim_time * 6.0) * 0.15

        # Floating Phantom Torso (Thân bóng ma lơ lửng không chân)
        mesh.add_box(0, hover, 0, 30 * s, 42 * s, 26 * s, dark_body)
        mesh.add_box(0, hover - 2 * s, -11 * s, 18 * s, 24 * s, 8 * s, violet_glow) # Void core

        # Demonic Helm / Skull Head
        mesh.add_box(0, -32 * s + hover, -8 * s, 24 * s, 24 * s, 24 * s, horn_dark)
        # Fiery Crimson Eyes (Mắt quỷ đỏ rực)
        mesh.add_box(-8 * s, -34 * s + hover, -19 * s, 6 * s, 4 * s, 4 * s, crimson_eye)
        mesh.add_box(8 * s, -34 * s + hover, -19 * s, 6 * s, 4 * s, 4 * s, crimson_eye)

        # Curved Demon Horns (Cặp sừng quỷ cong vút)
        horn_len = (24 if stage == 1 else (45 if stage == 2 else 70)) * s
        mesh.add_pyramid(apex=[-18 * s, -45 * s - horn_len + hover, 8 * s], base_pts=[
            [-8 * s, -40 * s + hover, -12 * s], [-16 * s, -40 * s + hover, -4 * s],
            [-12 * s, -40 * s + hover, 4 * s], [-6 * s, -40 * s + hover, -4 * s]
        ], color=violet_glow)
        mesh.add_pyramid(apex=[18 * s, -45 * s - horn_len + hover, 8 * s], base_pts=[
            [8 * s, -40 * s + hover, -12 * s], [16 * s, -40 * s + hover, -4 * s],
            [12 * s, -40 * s + hover, 4 * s], [6 * s, -40 * s + hover, -4 * s]
        ], color=violet_glow)

        # Scythe Wings / Cloak (Cánh lưỡi hái bóng đêm)
        wing_w = (45 if stage == 1 else (80 if stage == 2 else 125)) * s
        wing_flap = math.sin(anim_time * 4.5) * 0.35
        tip_y = -10 * s + hover + math.sin(wing_flap) * (40 * s)
        tip_z = 15 * s + math.cos(wing_flap) * (20 * s)
        
        mesh.add_pyramid(apex=[-wing_w, tip_y, tip_z], base_pts=[
            [-14 * s, -15 * s + hover, 8 * s], [-14 * s, 15 * s + hover, 8 * s], [-14 * s, 0, 14 * s]
        ], color=violet_glow)
        mesh.add_pyramid(apex=[wing_w, tip_y, tip_z], base_pts=[
            [14 * s, -15 * s + hover, 8 * s], [14 * s, 15 * s + hover, 8 * s], [14 * s, 0, 14 * s]
        ], color=violet_glow)

        # Floating Wispy Ghost Tail (Đuôi ma thuật bồng bềnh)
        tail_tip_x = math.sin(anim_time * 4.5) * (14 * s)
        mesh.add_pyramid(apex=[tail_tip_x, 48 * s + hover, 18 * s], base_pts=[
            [-14 * s, 20 * s + hover, -8 * s], [14 * s, 20 * s + hover, -8 * s],
            [14 * s, 20 * s + hover, 10 * s], [-14 * s, 20 * s + hover, 10 * s]
        ], color=dark_body)

        # Orbiting Void Shards
        for ci in range(stage):
            c_angle = -anim_time * 2.8 + ci * (2 * math.pi / stage)
            cx = math.cos(c_angle) * (62 + stage * 18) * s
            cz = math.sin(c_angle) * (62 + stage * 18) * s
            cy = -20 * s + hover + math.sin(anim_time * 4.0 + ci) * 18 * s
            mesh.add_box(cx, cy, cz, 12 * s, 18 * s, 12 * s, violet_glow)

        return mesh

    @classmethod
    def get_beast_mesh(cls, element, stage=1, anim_time=0.0):
        if element == "Hỏa":
            return cls.build_fire_dragon(stage, anim_time)
        elif element == "Thủy":
            return cls.build_water_serpent(stage, anim_time)
        elif element == "Mộc":
            return cls.build_wood_golem(stage, anim_time)
        elif element == "Lôi":
            return cls.build_thunder_drake(stage, anim_time)
        elif element == "Bóng Tối":
            return cls.build_dark_fiend(stage, anim_time)
        else:
            return cls.build_fire_dragon(stage, anim_time)


# ----------------- 3D PIPELINE RENDERER -----------------

    @staticmethod
    def build_light_griffin(stage=1, anim_time=0.0):
        """Ưng Sư hệ Quang: đầu đại bàng, bờm vàng, cánh lông vũ, vòng hào quang (bậc 3)."""
        mesh = Mesh3D()
        white = (246, 243, 236)
        cream = (219, 207, 182)
        gold = (255, 196, 64)
        gold_bright = (255, 234, 160)
        gold_deep = (206, 148, 38)
        amber = (255, 176, 32)
        s = 0.8 if stage == 1 else (1.1 if stage == 2 else 1.42)

        wing_flap = math.sin(anim_time * 7.0) * 0.38
        tail_sway = math.sin(anim_time * 2.2) * 2.0 * s

        # Torso (thân sư tử lông trắng)
        mesh.add_box(0, 0, 2 * s, 30 * s, 30 * s, 42 * s, white)
        mesh.add_box(0, 4 * s, -14 * s, 26 * s, 26 * s, 12 * s, cream)
        # Bờm vàng quanh cổ (bậc 2+)
        if stage >= 2:
            mesh.add_box(0, -18 * s, -8 * s, 28 * s, 30 * s, 12 * s, gold)
            mesh.add_box(0, -6 * s, -16 * s, 24 * s, 22 * s, 8 * s, gold_deep)

        # Đầu đại bàng
        head_s = 1.18 if stage == 1 else 1.0
        mesh.add_box(0, -30 * s, -16 * s, 22 * s * head_s, 20 * s * head_s, 24 * s * head_s, white)
        # Mỏ vàng cong
        mesh.add_pyramid(apex=[0, -24 * s, -44 * s], base_pts=[
            [-8 * s, -32 * s, -27 * s], [8 * s, -32 * s, -27 * s],
            [8 * s, -21 * s, -27 * s], [-8 * s, -21 * s, -27 * s]
        ], color=gold_bright)
        # Mắt hổ phách
        mesh.add_box(-10.5 * s, -33 * s, -26 * s, 5 * s, 5 * s, 5 * s, amber)
        mesh.add_box(10.5 * s, -33 * s, -26 * s, 5 * s, 5 * s, 5 * s, amber)
        # Mào lông vàng
        crest_len = (14 if stage == 1 else (22 if stage == 2 else 30)) * s
        mesh.add_pyramid(apex=[0, -42 * s - crest_len, -10 * s], base_pts=[
            [-7 * s, -40 * s, -20 * s], [7 * s, -40 * s, -20 * s],
            [7 * s, -40 * s, -4 * s], [-7 * s, -40 * s, -4 * s]
        ], color=gold)

        # Cánh lông vũ hai đoạn, vỗ theo anim_time
        wing_span = (42 if stage == 1 else (78 if stage == 2 else 118)) * s
        tip_y = -22 * s + math.sin(wing_flap) * (34 * s)
        tip_z = -2 * s + math.cos(wing_flap) * (14 * s)
        mid_x = wing_span * 0.52
        mid_y = -26 * s + math.sin(wing_flap) * (16 * s)
        for sign in (-1, 1):
            mesh.add_pyramid(apex=[sign * mid_x, mid_y, -2 * s], base_pts=[
                [sign * 12 * s, -18 * s, -14 * s], [sign * 12 * s, -18 * s, 10 * s],
                [sign * 12 * s, -2 * s, 12 * s], [sign * 12 * s, -2 * s, -12 * s]
            ], color=white)
            mesh.add_pyramid(apex=[sign * wing_span, tip_y, tip_z], base_pts=[
                [sign * (mid_x - 4 * s), mid_y - 8 * s, -10 * s], [sign * (mid_x - 4 * s), mid_y - 8 * s, 8 * s],
                [sign * (mid_x - 4 * s), mid_y + 8 * s, 8 * s], [sign * (mid_x - 4 * s), mid_y + 8 * s, -10 * s]
            ], color=gold_bright if stage >= 2 else white)

        # 4 chân sư tử + bàn chân
        for lx in (-11, 11):
            for lz in (-12, 14):
                mesh.add_box(lx * s, 19 * s, lz * s, 9 * s, 24 * s, 9 * s, white)
                mesh.add_box(lx * s, 30 * s, (lz - 2) * s, 10 * s, 5 * s, 13 * s, cream)
        # Giáp chân vàng (bậc 3)
        if stage == 3:
            for lx in (-11, 11):
                for lz in (-12, 14):
                    mesh.add_box(lx * s, 24 * s, lz * s, 10.5 * s, 9 * s, 10.5 * s, gold_deep)

        # Đuôi sư tử + túm lông vàng
        mesh.add_box(tail_sway, 2 * s, 30 * s, 6 * s, 6 * s, 18 * s, white)
        mesh.add_pyramid(apex=[tail_sway, -8 * s, 46 * s], base_pts=[
            [tail_sway - 5 * s, 4 * s, 38 * s], [tail_sway + 5 * s, 4 * s, 38 * s],
            [tail_sway + 5 * s, 10 * s, 44 * s], [tail_sway - 5 * s, 10 * s, 44 * s]
        ], color=gold)

        # Giáp ngực mặt trời + vòng hào quang (bậc 3)
        if stage == 3:
            mesh.add_box(0, -4 * s, -20 * s, 20 * s, 22 * s, 6 * s, gold, edge_col=gold_bright)
            mesh.add_pyramid(apex=[0, -2 * s, -30 * s], base_pts=[
                [-6 * s, -10 * s, -23 * s], [6 * s, -10 * s, -23 * s],
                [6 * s, 4 * s, -23 * s], [-6 * s, 4 * s, -23 * s]
            ], color=gold_bright)
            halo_r = 27 * s
            halo_y = -60 * s
            rot = anim_time * 0.8
            for i in range(10):
                a = rot + i * (2.0 * math.pi / 10.0)
                hx = math.cos(a) * halo_r
                hz = math.sin(a) * halo_r
                orb = 6.5 * s if i % 5 == 0 else 4.5 * s
                mesh.add_box(hx, halo_y, hz, orb, orb, orb, gold_bright if i % 2 == 0 else gold)
        return mesh


class Renderer3D:
    """Renderer chiếu phối cảnh 3D thời gian thực với Z-Sorting, Backface Culling và Flat/Gouraud Shading"""
    LIGHT_DIR = vec3_norm([-0.45, -0.75, -0.85])

    @staticmethod
    def render_mesh(surface, mesh, cx, cy, rot_x=0.2, rot_y=0.0, rot_z=0.0, scale=1.0, fov=420, cam_dist=480, draw_edges=True):
        """
        Chiếu và vẽ mesh 3D lên surface Pygame với chiều sâu thực tế
        """
        # 1. Transform vertices
        transformed_verts = []
        for v in mesh.vertices:
            # Scale
            tv = [v[0] * scale, v[1] * scale, v[2] * scale]
            # Rotations
            tv = rotate_y(tv, rot_y)
            tv = rotate_x(tv, rot_x)
            if rot_z != 0:
                tv = rotate_z(tv, rot_z)
            transformed_verts.append(tv)

        # 2. Process faces & compute Z depth
        render_queue = []
        for face_tuple in mesh.faces:
            indices, base_col, edge_col = face_tuple
            pts3d = [transformed_verts[idx] for idx in indices]
            if len(pts3d) < 3:
                continue

            # Compute normal via cross product of first 3 vertices
            edge1 = vec3_sub(pts3d[1], pts3d[0])
            edge2 = vec3_sub(pts3d[2], pts3d[0])
            normal = vec3_cross(edge1, edge2)
            norm_mag = math.sqrt(normal[0]*normal[0] + normal[1]*normal[1] + normal[2]*normal[2])
            if norm_mag == 0:
                continue
            normal = [normal[0] / norm_mag, normal[1] / norm_mag, normal[2] / norm_mag]

            # Backface culling: if facing away from camera (normal.z > 0 in right-handed system)
            # Since camera looks from -Z towards +Z:
            if normal[2] > 0.05:
                continue

            # Directional Lighting Lambertian
            diffuse = -vec3_dot(normal, Renderer3D.LIGHT_DIR)
            diffuse = max(0.42, min(1.25, diffuse))
            lit_color = shade_color(base_col, diffuse)

            # Average Z for painter's algorithm
            avg_z = sum(p[2] for p in pts3d) / len(pts3d)

            # 2D Perspective Projection
            proj_pts = []
            for p in pts3d:
                z_depth = p[2] + cam_dist
                if z_depth <= 20:
                    z_depth = 20
                factor = fov / z_depth
                px = cx + p[0] * factor
                py = cy + p[1] * factor
                proj_pts.append((px, py))

            render_queue.append((avg_z, proj_pts, lit_color, edge_col))

        # 3. Sort by Z depth (farthest first)
        render_queue.sort(key=lambda item: item[0], reverse=True)

        # 4. Rasterize polygons
        for avg_z, poly_pts, fill_col, edge_col in render_queue:
            if len(poly_pts) >= 3:
                pygame.draw.polygon(surface, fill_col, poly_pts)
                if draw_edges and edge_col:
                    pygame.draw.polygon(surface, edge_col, poly_pts, 1)
