import cv2
import numpy as np
import math
import time
from core import (
    hsv_to_rgb, darken_color, lighten_color,
    draw_thick_rope, draw_electric_arc, draw_neon_joint,
    add_sparkle, update_sparkles,
    is_fist, is_open_hand, palms_facing,
    get_palm_center, get_palm_radius, is_index_pointing,
)

class DragonBallSystem:
    def __init__(self):
        self.ball_radius    = 0.0
        self.ball_pos       = None
        self.charge         = 0.0
        self.phase          = 0.0
        self.ring_angle     = 0.0
        self.particles      = []
        self.shockwaves     = []
        self.lightning_pts  = []
        self.exploding      = False
        self.explosion_life = 0.0
        self.prev_dist      = None
        self.ambient_glow   = 0.0

    def update(self, pos0, pos1, c0, c1, hand_dist, h, w):
        """آپدیت وقتی دو دست رو به روی هم هستن"""
        self.phase      += 0.08
        self.ring_angle  = (self.ring_angle + 3.5) % 360

        mx = (c0[0] + c1[0]) // 2
        my = (c0[1] + c1[1]) // 2
        if self.ball_pos is None:
            self.ball_pos = (mx, my)
        else:
            bx = int(self.ball_pos[0] * 0.7 + mx * 0.3)
            by = int(self.ball_pos[1] * 0.7 + my * 0.3)
            self.ball_pos = (bx, by)

        max_dist = min(w, h) * 0.7
        dist_ratio = min(1.0, hand_dist / max_dist)
        target_r = 30 + int(dist_ratio * 160)
        self.ball_radius = self.ball_radius * 0.85 + target_r * 0.15

        self.charge = max(0.0, min(1.0, 1.0 - dist_ratio * 0.9))
        self.ambient_glow = 0.5 + self.charge * 0.5

        if np.random.random() < 0.35 + self.charge * 0.5:
            angle  = np.random.uniform(0, 2 * math.pi)
            orbit_r = self.ball_radius * np.random.uniform(0.85, 1.35)
            speed  = np.random.uniform(0.02, 0.07) * (1 + self.charge)
            self.particles.append({
                'angle':    angle,
                'orbit_r':  orbit_r,
                'orbit_v':  speed * np.random.choice([-1, 1]),
                'tilt':     np.random.uniform(-0.6, 0.6),
                'life':     1.0,
                'decay':    np.random.uniform(0.012, 0.025),
                'size':     np.random.randint(2, 6),
                'hue':      np.random.uniform(175, 215),
            })

        if self.charge > 0.4 and np.random.random() < self.charge * 0.4:
            src = c0 if np.random.random() < 0.5 else c1
            self.lightning_pts.append({
                'src': src,
                'dst': self.ball_pos,
                'life': 0.3,
                'segs': np.random.randint(5, 9),
            })

        alive = []
        for p in self.particles:
            p['angle'] += p['orbit_v']
            p['life']  -= p['decay']
            if p['life'] > 0:
                alive.append(p)
        self.particles = alive

        alive_l = []
        for l in self.lightning_pts:
            l['life'] -= 0.07
            if l['life'] > 0:
                alive_l.append(l)
        self.lightning_pts = alive_l

        alive_w = []
        for sw in self.shockwaves:
            sw['r']    += sw['speed']
            sw['life'] -= 0.04
            if sw['life'] > 0 and sw['r'] < sw['max_r']:
                alive_w.append(sw)
        self.shockwaves = alive_w

        if self.exploding:
            self.explosion_life -= 0.025
            if self.explosion_life <= 0:
                self.exploding = False
                self.explosion_life = 0.0

    def trigger_explosion(self):
        """رها کردن گوی → انفجار"""
        if self.ball_pos is None:
            return
        self.exploding      = True
        self.explosion_life = 1.0
        bx, by = self.ball_pos
        r = int(self.ball_radius)

        for _ in range(120 + int(self.charge * 80)):
            angle = np.random.uniform(0, 2 * math.pi)
            speed = np.random.uniform(5.0, 22.0) * (0.8 + self.charge * 0.5)
            self.particles.append({
                'angle':    angle,
                'orbit_r':  r * np.random.uniform(0.2, 0.6),
                'orbit_v':  0.0,
                '_vx':      math.cos(angle) * speed,
                '_vy':      math.sin(angle) * speed,
                '_x':       float(bx),
                '_y':       float(by),
                '_free':    True,
                'life':     1.0,
                'decay':    np.random.uniform(0.015, 0.04),
                'size':     np.random.randint(4, 12),
                'hue':      np.random.uniform(170, 220),
                'tilt':     0.0,
            })

        for wi in range(4):
            self.shockwaves.append({
                'x': bx, 'y': by,
                'r': 8.0 + wi * 20,
                'max_r': 350.0 + wi * 80,
                'life': 1.0 - wi * 0.12,
                'speed': 10.0 + wi * 3,
            })
        self.ball_radius = 0.0
        self.ball_pos    = None
        self.charge      = 0.0

    def fade_out(self):
        """وقتی دست‌ها کنار رفتن"""
        self.ball_radius = max(0.0, self.ball_radius - 6.0)
        self.charge      = max(0.0, self.charge - 0.05)
        self.ambient_glow = max(0.0, self.ambient_glow - 0.04)
        self.phase      += 0.08
        self.ring_angle  = (self.ring_angle + 2.0) % 360
        alive = []
        for p in self.particles:
            p['life'] -= p['decay'] * 2
            if p['life'] > 0:
                alive.append(p)
        self.particles = alive
        alive_w = []
        for sw in self.shockwaves:
            sw['r']    += sw['speed']
            sw['life'] -= 0.06
            if sw['life'] > 0 and sw['r'] < sw['max_r']:
                alive_w.append(sw)
        self.shockwaves = alive_w

def draw_dragonball_overlay(frame, db: DragonBallSystem):
    h_img, w_img = frame.shape[:2]

    if db.ambient_glow > 0.01 and db.ball_pos:
        charge    = db.charge
        bx_a, by_a = db.ball_pos

        dim_alpha = charge * 0.38
        frame[:] = (frame * (1.0 - dim_alpha)).astype(np.uint8)

        light_radius = int(db.ball_radius * 4.5 + 120)
        light_layer  = np.zeros((h_img, w_img), dtype=np.float32)
        cv2.circle(light_layer, (bx_a, by_a), light_radius, 1.0, -1)
        k = (light_radius * 2 + 1) | 1
        k = min(k, 201)
        light_blur = cv2.GaussianBlur(light_layer, (k, k), light_radius // 2.5)

        light_b = (light_blur * 255 * charge * 0.55).astype(np.uint8)
        light_g = (light_blur * 210 * charge * 0.45).astype(np.uint8)
        light_r = (light_blur *  60 * charge * 0.30).astype(np.uint8)
        light_color = cv2.merge([light_b, light_g, light_r])
        frame[:] = np.clip(frame.astype(np.int32) + light_color, 0, 255).astype(np.uint8)

    for sw in db.shockwaves:
        ri   = int(sw['r'])
        lf   = sw['life']
        bx_s = int(sw.get('x', w_img // 2))
        by_s = int(sw.get('y', h_img // 2))

        cv2.circle(frame, (bx_s, by_s), ri,
                   (int(255 * lf), int(240 * lf), int(180 * lf)),
                   max(1, int(4 * lf)), cv2.LINE_AA)

        if ri > 8:
            cv2.circle(frame, (bx_s, by_s), ri + 6,
                       (int(80 * lf), int(180 * lf), int(255 * lf)),
                       max(1, int(2 * lf)), cv2.LINE_AA)

    if db.ball_pos is None and not db.shockwaves and not db.particles:
        return

    if db.ball_pos:
        bx, by = db.ball_pos
        r = max(1, int(db.ball_radius))

        glow_layer_db = np.zeros_like(frame)
        for gi in range(4):
            gr    = int(r * (1.5 + gi * 0.6))
            alpha = max(0, 120 - gi * 28)
            cv2.circle(glow_layer_db, (bx, by), gr, (alpha, alpha // 2, 10), -1)
        k_g = (r * 3 + 1) | 1
        k_g = min(k_g, 151)
        glow_blur_db = cv2.GaussianBlur(glow_layer_db, (k_g, k_g), r)
        cv2.addWeighted(frame, 1.0, glow_blur_db, 0.7, 0, frame)

        ball_layer = np.zeros_like(frame)

        cv2.circle(ball_layer, (bx, by), r, (200, 235, 255), -1)
        k_b = (r + 1) | 1
        k_b = min(k_b, 61)
        ball_soft = cv2.GaussianBlur(ball_layer, (k_b, k_b), r // 4)
        cv2.addWeighted(frame, 1.0, ball_soft, 0.8, 0, frame)

        cv2.circle(frame, (bx, by), max(1, r - 2), (230, 248, 255), -1, cv2.LINE_AA)

        hl = max(2, r // 4)
        cv2.circle(frame, (bx - r // 3, by - r // 3), hl, (255, 255, 255), -1, cv2.LINE_AA)

        cv2.circle(frame, (bx, by), r, (120, 180, 220), 2, cv2.LINE_AA)

        for ri_idx in range(3):
            ring_r = int(r * (1.18 + ri_idx * 0.32))
            tilt   = 0.32 + ri_idx * 0.14
            ang_off = db.ring_angle * (1.0 + ri_idx * 0.35)
            n_segs  = 20 + ri_idx * 8
            for si in range(n_segs):
                if si % 5 == 4:
                    continue
                a1 = math.radians((si / n_segs) * 360 + ang_off)
                a2 = math.radians(((si + 0.7) / n_segs) * 360 + ang_off)
                x1 = int(bx + ring_r * math.cos(a1))
                y1 = int(by + ring_r * math.sin(a1) * tilt)
                x2 = int(bx + ring_r * math.cos(a2))
                y2 = int(by + ring_r * math.sin(a2) * tilt)
                bright = 0.55 + 0.45 * math.sin(db.phase * 2.5 + ri_idx * 1.3 + si * 0.3)
                rc, gc, bc = hsv_to_rgb(188 + ri_idx * 14, 1.0, bright)
                cv2.line(frame, (x1, y1), (x2, y2), (bc, gc, rc),
                         1 + ri_idx, cv2.LINE_AA)

        charge_pct = int(db.charge * 100)
        cv2.putText(frame, f"{charge_pct}%",
                    (bx - 20, by + 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (200, 255, 255), 2, cv2.LINE_AA)

    for p in db.particles:
        if p.get('_free'):
            p['_x'] += p['_vx']
            p['_y'] += p['_vy']
            p['_vx'] *= 0.94
            p['_vy'] = p['_vy'] * 0.94 + 0.15
            px_, py_ = int(p['_x']), int(p['_y'])
        else:
            if db.ball_pos is None:
                continue
            bx2, by2 = db.ball_pos
            px_ = int(bx2 + p['orbit_r'] * math.cos(p['angle']))
            py_ = int(by2 + p['orbit_r'] * math.sin(p['angle']) *
                      (0.38 + 0.25 * math.sin(p['tilt'] + db.phase)))
        if not (0 <= px_ < w_img and 0 <= py_ < h_img):
            continue
        sz = max(1, int(p['size'] * p['life']))
        lf = p['life']
        rc, gc, bc = hsv_to_rgb(p['hue'], 1.0, 1.0)

        cv2.circle(frame, (px_, py_), sz + 2,
                   (int(bc * lf * 0.35), int(gc * lf * 0.35), int(rc * lf * 0.35)), -1)

        cv2.circle(frame, (px_, py_), sz,
                   (int(bc * lf), int(gc * lf), int(rc * lf)), -1)
        if sz > 2:
            cv2.circle(frame, (px_, py_), max(1, sz - 1), (255, 255, 255), 1)

    for lt in db.lightning_pts:
        if db.ball_pos is None:
            continue
        src  = lt['src']
        dst  = db.ball_pos
        lf   = lt['life']
        segs = lt['segs']
        pts  = [src]
        for si in range(1, segs):
            tx = int(src[0] + (dst[0] - src[0]) * si / segs)
            ty = int(src[1] + (dst[1] - src[1]) * si / segs)
            tx += np.random.randint(-12, 13)
            ty += np.random.randint(-8,  9)
            pts.append((tx, ty))
        pts.append(dst)
        for j in range(len(pts) - 1):

            cv2.line(frame, pts[j], pts[j+1],
                     (int(200 * lf), int(220 * lf), int(80 * lf)),
                     2, cv2.LINE_AA)

            cv2.line(frame, pts[j], pts[j+1],
                     (int(255 * lf), int(255 * lf), int(220 * lf)),
                     1, cv2.LINE_AA)

energy_ball = DragonBallSystem()
_db_was_active = False
