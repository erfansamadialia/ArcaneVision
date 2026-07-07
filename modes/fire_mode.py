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

class FireParticle:
    __slots__ = ['x','y','vx','vy','life','decay','size',
                 'hue','is_smoke','is_ember']
    def __init__(self, x, y, vx, vy, life, decay, size,
                 hue, is_smoke=False, is_ember=False):
        self.x=float(x); self.y=float(y)
        self.vx=vx;      self.vy=vy
        self.life=life;  self.decay=decay
        self.size=size;  self.hue=hue
        self.is_smoke=is_smoke; self.is_ember=is_ember

class FireSystem:
    def __init__(self):
        self.particles = []
        self.palm_centers = {}
        self.intensities  = {}

    def _finger_spread(self, pos):
        """شدت آتش = میانگین فاصله انگشت‌ها از کف"""
        tips  = [8, 12, 16, 20]
        base  = pos.get(0)
        if base is None: return 0.5
        dists = []
        for t in tips:
            if t in pos:
                d = math.hypot(pos[t][0]-base[0], pos[t][1]-base[1])
                dists.append(d)
        if not dists: return 0.5
        avg = sum(dists) / len(dists)
        return max(0.15, min(1.0, avg / 220.0))

    def spawn(self, cx, cy, intensity):
        n_fire  = int(6 + intensity * 10)
        n_smoke = int(2 + intensity * 4)
        n_ember = int(intensity * 4)

        for _ in range(n_fire):
            spread = 18 + intensity * 22
            vx = np.random.uniform(-spread*0.4, spread*0.4)
            vy = np.random.uniform(-5.5 - intensity*6, -2.0)
            hue= np.random.uniform(0, 35 + intensity*10)
            self.particles.append(FireParticle(
                cx + np.random.uniform(-spread/2, spread/2),
                cy,
                vx, vy,
                life=1.0,
                decay=np.random.uniform(0.025, 0.055),
                size=int(np.random.uniform(6, 14 + intensity*10)),
                hue=hue,
            ))

        for _ in range(n_smoke):
            spread = 22 + intensity * 18
            vx = np.random.uniform(-1.5, 1.5)
            vy = np.random.uniform(-3.5 - intensity*2, -1.5)
            self.particles.append(FireParticle(
                cx + np.random.uniform(-spread/2, spread/2),
                cy - 30 - intensity*20,
                vx, vy,
                life=0.7 + np.random.uniform(0, 0.3),
                decay=np.random.uniform(0.01, 0.022),
                size=int(np.random.uniform(8, 20 + intensity*12)),
                hue=0,
                is_smoke=True,
            ))

        for _ in range(n_ember):
            ang = np.random.uniform(0, 2*math.pi)
            spd = np.random.uniform(3, 9 + intensity*4)
            self.particles.append(FireParticle(
                cx + np.random.uniform(-15, 15),
                cy,
                math.cos(ang)*spd,
                math.sin(ang)*spd - 4,
                life=1.0,
                decay=np.random.uniform(0.018, 0.04),
                size=np.random.randint(2, 5),
                hue=np.random.uniform(15, 50),
                is_ember=True,
            ))

    def update(self, current_positions, h_img, w_img):
        self.palm_centers = {}
        self.intensities  = {}
        for hidx, pos in current_positions.items():
            if is_open_hand(pos, h_img, w_img):
                cx, cy = get_palm_center(pos) or (w_img//2, h_img//2)
                inten  = self._finger_spread(pos)
                self.palm_centers[hidx] = (cx, cy)
                self.intensities[hidx]  = inten
                self.spawn(cx, cy, inten)

        alive = []
        for p in self.particles:
            if p.is_smoke:
                p.x  += p.vx + np.random.uniform(-0.5, 0.5)
                p.y  += p.vy
                p.vx *= 0.98
                p.size = min(p.size + 0.3, 45)
            elif p.is_ember:
                p.x  += p.vx
                p.y  += p.vy
                p.vy += 0.25
                p.vx *= 0.97
            else:
                p.x  += p.vx + np.random.uniform(-0.8, 0.8)
                p.y  += p.vy
                p.vy *= 0.98
                p.hue = max(0, p.hue - 0.8)
                p.size = max(2, p.size - 0.15)

            p.life -= p.decay
            if p.life > 0 and 0 <= int(p.x) < w_img and -50 <= int(p.y) < h_img:
                alive.append(p)
        self.particles = alive

def draw_fire(layer, light_layer, fs: FireSystem):
    h_img, w_img = layer.shape[:2]

    for p in fs.particles:
        px, py = int(p.x), int(p.y)
        if not (0 <= px < w_img and 0 <= py < h_img):
            continue
        sz = max(1, int(p.size))
        a  = p.life

        if p.is_smoke:

            gray = int(60 * a)
            col  = (gray, gray, gray)
            cv2.circle(layer, (px,py), sz, col, -1, cv2.LINE_AA)

        elif p.is_ember:

            col  = (int(30*a), int(180*a), int(255*a))
            colg = (int(10*a), int(80*a),  int(150*a))
            cv2.circle(layer,      (px,py), sz,   col,  -1)
            cv2.circle(light_layer, (px,py), sz+5, colg, -1)

            tx = int(px - p.vx * 2)
            ty = int(py - p.vy * 2)
            if 0 <= tx < w_img and 0 <= ty < h_img:
                cv2.line(layer, (px,py), (tx,ty), col, 1, cv2.LINE_AA)

        else:

            hue = p.hue
            if hue < 15:
                r, g, b = 255, int(hue/15*120), 0
            elif hue < 30:
                r, g, b = 255, int(120+(hue-15)/15*135), 0
            else:
                r, g, b = 255, 255, int((hue-30)/10*180)
            col  = (int(b*a), int(g*a), int(r*a))
            colg = (int(b*a*0.3), int(g*a*0.3), int(r*a*0.3))

            cv2.circle(layer,      (px,py), sz,    col,  -1, cv2.LINE_AA)
            cv2.circle(light_layer, (px,py), sz+10, colg, -1)

            if sz > 4:
                core = (int(min(255,b*a+80)), int(min(255,g*a+60)),
                        min(255, 255))
                cv2.circle(layer, (px,py), sz//2, core, -1, cv2.LINE_AA)

    for hidx, (cx,cy) in fs.palm_centers.items():
        inten = fs.intensities.get(hidx, 0.5)
        pulse = int(12 + 8*math.sin(time.time()*8))
        cv2.circle(light_layer, (cx,cy),
                   int(20 + inten*30), (0, int(80*inten), int(180*inten)),
                   int(12*inten))
        cv2.circle(layer, (cx,cy), pulse,
                   (0, int(150*inten), int(255*inten)), 2, cv2.LINE_AA)

fire_sys = FireSystem()
