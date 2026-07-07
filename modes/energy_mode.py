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

class EnergySystem:
    def __init__(self):
        self.particles   = []
        self.shockwaves  = []
        self.bolt_phase  = 0.0
        self.intensity   = 0.0
        self.last_fist   = {0: False, 1: False}

    def spawn_explosion(self, x, y, color, n=60):
        """انفجار ذرات + موج‌های متحدالمرکز"""
        for _ in range(n):
            angle = np.random.uniform(0, 2*math.pi)
            speed = np.random.uniform(4.0, 18.0)
            self.particles.append({
                'x': float(x), 'y': float(y),
                'vx': math.cos(angle)*speed,
                'vy': math.sin(angle)*speed,
                'life': 1.0,
                'decay': np.random.uniform(0.014, 0.032),
                'size': np.random.randint(4, 12),
                'color': color,
                'grav': np.random.uniform(0.08, 0.25),
            })

        self.shockwaves.append({
            'x': x, 'y': y, 'r': 5.0, 'max_r': 320.0,
            'life': 1.0, 'color': color, 'speed': 9.0,
        })

        self.shockwaves.append({
            'x': x, 'y': y, 'r': 5.0, 'max_r': 220.0,
            'life': 0.85, 'color': color, 'speed': 5.5,
        })

        self.shockwaves.append({
            'x': x, 'y': y, 'r': 5.0, 'max_r': 400.0,
            'life': 0.65, 'color': color, 'speed': 12.0,
        })

    def update(self):
        self.bolt_phase = (self.bolt_phase + 0.18) % (2*math.pi)

        alive_p = []
        for p in self.particles:
            p['x'] += p['vx']; p['y'] += p['vy']
            p['vy'] += p['grav']
            p['vx'] *= 0.96;   p['vy'] *= 0.96
            p['life'] -= p['decay']
            if p['life'] > 0:
                alive_p.append(p)
        self.particles = alive_p

        alive_w = []
        for sw in self.shockwaves:
            sw['r'] += sw['speed']
            sw['life'] -= 0.045
            if sw['life'] > 0 and sw['r'] < sw['max_r']:
                alive_w.append(sw)
        self.shockwaves = alive_w

energy_sys = EnergySystem()

PAINT_PALETTE = [
    (0,   "قرمز"),
    (30,  "نارنجی"),
    (60,  "زرد"),
    (120, "سبز"),
    (180, "فیروزه‌ای"),
    (210, "آبی"),
    (260, "بنفش"),
    (300, "صورتی"),
    (330, "گلبهی"),
]

def draw_energy_bolt(layer, light_layer, p1, p2, intensity, phase, h_img, w_img):
    """رسم برق Tesla بین دو نقطه"""
    if intensity < 0.02: return

    x1, y1 = p1;  x2, y2 = p2
    dist = math.hypot(x2-x1, y2-y1)
    if dist < 10: return

    dist_norm = min(1.0, dist / 600.0)
    hue_base  = 220 + int(dist_norm * 60)
    bright    = max(0.4, 1.0 - dist_norm * 0.5) * intensity

    def bolt_color(h, b, extra=0.0):
        h2 = (h + extra) % 360
        c  = b * 1.0
        x_ = c * (1 - abs((h2/60)%2 - 1))
        m  = 0.0
        if h2 < 60:   r,g,b_ = c,x_,0
        elif h2<120:  r,g,b_ = x_,c,0
        elif h2<180:  r,g,b_ = 0,c,x_
        elif h2<240:  r,g,b_ = 0,x_,c
        elif h2<300:  r,g,b_ = x_,0,c
        else:         r,g,b_ = c,0,x_
        return (int((b_+m)*255), int((g+m)*255), int((r+m)*255))

    main_col  = bolt_color(hue_base, bright)
    core_col  = bolt_color(hue_base, min(1.0, bright*1.5), -20)
    glow_col  = bolt_color(hue_base, bright*0.4)

    n_strands = 3
    for si in range(n_strands):
        pts = [(x1, y1)]
        segs = 12
        phase_off = si * 2.1
        for seg in range(1, segs):
            t_ = seg / segs
            bx = x1 + (x2-x1)*t_
            by = y1 + (y2-y1)*t_

            dx = x2-x1; dy = y2-y1
            perp_x = -dy/dist; perp_y = dx/dist
            jitter_amp = dist * 0.12 * intensity * (1 - abs(2*t_-1))
            jitter_val = jitter_amp * math.sin(phase + phase_off + seg*1.3)

            noise = np.random.uniform(-jitter_amp*0.3, jitter_amp*0.3)
            bx += perp_x * (jitter_val + noise)
            by += perp_y * (jitter_val + noise)
            pts.append((int(bx), int(by)))
        pts.append((x2, y2))

        for j in range(len(pts)-1):
            cv2.line(light_layer, pts[j], pts[j+1], glow_col, 8, cv2.LINE_AA)

        w_ = max(1, 3-si)
        for j in range(len(pts)-1):
            cv2.line(layer, pts[j], pts[j+1], main_col, w_, cv2.LINE_AA)

        if si == 0:
            for j in range(len(pts)-1):
                cv2.line(layer, pts[j], pts[j+1], core_col, 1, cv2.LINE_AA)

    pulse = int(8 + 6*math.sin(phase*2))
    for px_, py_ in [p1, p2]:
        cv2.circle(light_layer, (px_, py_), pulse+8, glow_col, -1)
        cv2.circle(layer,      (px_, py_), pulse,   main_col, -1)
        cv2.circle(layer,      (px_, py_), max(2,pulse//2), core_col, -1)

    n_sparks = int(8 * intensity)
    for _ in range(n_sparks):
        t_ = np.random.random()
        bx = int(x1 + (x2-x1)*t_)
        by = int(y1 + (y2-y1)*t_)
        spark_len = int(np.random.uniform(5, 20) * intensity)
        ang = np.random.uniform(0, 2*math.pi)
        ex  = int(bx + math.cos(ang)*spark_len)
        ey  = int(by + math.sin(ang)*spark_len)
        if 0<=bx<w_img and 0<=by<h_img:
            cv2.line(layer, (bx,by), (ex,ey), core_col, 1, cv2.LINE_AA)

def draw_energy_effects(layer, light_layer, es: EnergySystem):
    """رسم ذرات و موج‌های انفجار"""
    h_img, w_img = layer.shape[:2]

    for sw in es.shockwaves:
        r = int(sw['r'])
        alpha_sw = sw['life']
        col = tuple(int(c * alpha_sw) for c in sw['color'])
        col_g = tuple(int(c * alpha_sw * 0.5) for c in sw['color'])
        cv2.circle(layer,      (int(sw['x']), int(sw['y'])), r, col,   2, cv2.LINE_AA)
        cv2.circle(light_layer, (int(sw['x']), int(sw['y'])), r, col_g, 8, cv2.LINE_AA)

        if r > 20:
            cv2.circle(layer, (int(sw['x']), int(sw['y'])), r-10,
                       tuple(int(c*alpha_sw*0.5) for c in sw['color']), 1, cv2.LINE_AA)

    for p in es.particles:
        px_, py_ = int(p['x']), int(p['y'])
        if not (0 <= px_ < w_img and 0 <= py_ < h_img): continue
        sz   = max(1, int(p['size'] * p['life']))
        col  = tuple(int(c * p['life']) for c in p['color'])
        col_g= tuple(int(c * p['life'] * 0.6) for c in p['color'])
        cv2.circle(layer,      (px_, py_), sz,   col,   -1)
        cv2.circle(light_layer, (px_, py_), sz+4, col_g, -1)

        trail_x = int(px_ - p['vx'] * 2)
        trail_y = int(py_ - p['vy'] * 2)
        if 0<=trail_x<w_img and 0<=trail_y<h_img:
            cv2.line(layer, (px_,py_), (trail_x,trail_y), col, max(1,sz//2), cv2.LINE_AA)
