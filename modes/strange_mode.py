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

class StrangeRing:
    def __init__(self):
        self.alpha      = 0.0
        self.angle      = 0.0
        self.spark_angle = 0.0
        self.active     = False
        self.sparks     = []
        self.inner_rings = [
            {'angle': 0.0, 'speed': 5.0,  'radius_factor': 0.55, 'width': 2},
            {'angle': 0.0, 'speed': -3.8, 'radius_factor': 0.72, 'width': 1},
        ]
        self.ring_segments = self._gen_segments(28)

    def _gen_segments(self, n):

        segs = []
        for i in range(n):
            segs.append({'gap': np.random.random() > 0.85,
                         'width': np.random.randint(2, 5)})
        return segs

    def spawn_spark(self, cx, cy, radius):
        angle = np.random.uniform(0, 2 * math.pi)
        speed = np.random.uniform(1.5, 4.0)
        r = radius * np.random.uniform(0.85, 1.15)
        self.sparks.append({
            'x': cx + r * math.cos(angle),
            'y': cy + r * math.sin(angle),
            'vx': math.cos(angle) * speed * np.random.choice([-1, 1]) * 0.3
                  + np.random.uniform(-1, 1),
            'vy': math.sin(angle) * speed * np.random.choice([-1, 1]) * 0.3
                  + np.random.uniform(-1, 1),
            'life': 1.0,
            'decay': np.random.uniform(0.03, 0.07),
            'size': np.random.randint(2, 5),
            'orbit': np.random.random() > 0.5,
            'orbit_r': r,
            'orbit_angle': angle,
            'orbit_speed': np.random.uniform(2, 5) * np.random.choice([-1, 1]),
        })

    def update(self, active, cx, cy, radius):
        self.active = active
        target = 1.0 if active else 0.0

        speed = 0.08 if active else 0.22
        self.alpha += (target - self.alpha) * speed

        if self.alpha > 0.01:
            self.angle      = (self.angle      + 3.5) % 360
            self.spark_angle = (self.spark_angle + 2.2) % 360
            for ir in self.inner_rings:
                ir['angle'] = (ir['angle'] + ir['speed'] * 2.2) % 360

            if active and np.random.random() > 0.3:
                self.spawn_spark(cx, cy, radius)
            elif not active and np.random.random() > 0.7:
                self.spawn_spark(cx, cy, radius)

        alive = []
        for s in self.sparks:
            s['life'] -= s['decay']
            if s['orbit']:
                s['orbit_angle'] += math.radians(s['orbit_speed'])
                s['x'] = cx + s['orbit_r'] * math.cos(s['orbit_angle'])
                s['y'] = cy + s['orbit_r'] * math.sin(s['orbit_angle'])
            else:
                s['x'] += s['vx']
                s['y'] += s['vy']
                s['vy'] += 0.05
            if s['life'] > 0:
                alive.append(s)
        self.sparks = alive

strange_ring = StrangeRing()

def draw_strange_ring(layer, light_layer, cx, cy, radius, ring: StrangeRing):
    """رسم حلقه جادویی دکتر استرنج با جرقه‌های طلایی"""
    alpha = ring.alpha
    if alpha < 0.01:
        return

    gold      = (int(0*alpha),   int(200*alpha), int(255*alpha))
    gold_mid  = (int(0*alpha),   int(160*alpha), int(255*alpha))
    gold_dark = (int(20*alpha),  int(100*alpha), int(220*alpha))
    white_g   = (int(180*alpha), int(240*alpha), int(255*alpha))
    orange_h  = (int(0*alpha),   int(120*alpha), int(255*alpha))

    glow_r = int(radius * 1.4)
    cv2.circle(light_layer, (cx, cy), glow_r,
               (int(0*alpha), int(80*alpha), int(200*alpha)), int(25 * alpha))

    n_seg = len(ring.ring_segments)
    for i, seg in enumerate(ring.ring_segments):
        if seg['gap']:
            continue
        a_start = math.radians((i / n_seg) * 360 + ring.angle)
        a_end   = math.radians(((i + 0.85) / n_seg) * 360 + ring.angle)

        pts = []
        steps = 8
        for s in range(steps + 1):
            a = a_start + (a_end - a_start) * s / steps
            pts.append((int(cx + radius * math.cos(a)),
                        int(cy + radius * math.sin(a))))

        for j in range(len(pts) - 1):
            t = j / len(pts)

            r_c = int(gold_dark[0]*(1-t) + gold[0]*t)
            g_c = int(gold_dark[1]*(1-t) + gold[1]*t)
            b_c = int(gold_dark[2]*(1-t) + gold[2]*t)
            thickness = max(2, int((seg['width'] + 2) * alpha))
            cv2.line(layer, pts[j], pts[j+1], (r_c, g_c, b_c),
                     thickness, cv2.LINE_AA)

            cv2.line(light_layer, pts[j], pts[j+1], gold,
                     thickness + 8, cv2.LINE_AA)

            cv2.line(layer, pts[j], pts[j+1], white_g,
                     max(1, thickness - 1), cv2.LINE_AA)

    n_outer = 64
    for i in range(n_outer):
        a = math.radians((i / n_outer) * 360 - ring.angle * 1.5)
        if np.random.random() > 0.85 * alpha:
            continue
        r_jitter = radius + np.random.randint(-5, 6)
        px = int(cx + r_jitter * math.cos(a))
        py = int(cy + r_jitter * math.sin(a))
        size = np.random.randint(2, 5)
        brightness = np.random.uniform(0.8, 1.0) * alpha
        col = tuple(int(c * brightness) for c in orange_h)
        cv2.circle(layer, (px, py), size, col, -1)
        cv2.circle(light_layer, (px, py), size + 3, gold, -1)

    for ir in ring.inner_rings:
        ir_radius = int(radius * ir['radius_factor'])
        ir_alpha  = alpha
        n_ir = 48
        for i in range(n_ir):
            a1 = math.radians((i / n_ir) * 360 + ir['angle'])
            a2 = math.radians(((i + 0.75) / n_ir) * 360 + ir['angle'])
            x1 = int(cx + ir_radius * math.cos(a1))
            y1 = int(cy + ir_radius * math.sin(a1))
            x2 = int(cx + ir_radius * math.cos(a2))
            y2 = int(cy + ir_radius * math.sin(a2))
            w_ir = max(2, int((ir['width'] + 1) * ir_alpha))
            cv2.line(layer,      (x1,y1), (x2,y2), gold,     w_ir,     cv2.LINE_AA)
            cv2.line(light_layer, (x1,y1), (x2,y2), gold_mid, w_ir + 4, cv2.LINE_AA)

    n_sparks_ring = 20
    for i in range(n_sparks_ring):
        a = math.radians((i / n_sparks_ring) * 360 + ring.spark_angle * 3.0)
        jitter = np.random.randint(-10, 11)
        px2 = int(cx + (radius + jitter) * math.cos(a))
        py2 = int(cy + (radius + jitter) * math.sin(a))
        sz = np.random.randint(3, 7)
        bright = np.random.uniform(0.85, 1.0) * alpha
        col2 = tuple(int(c * bright) for c in white_g)
        cv2.circle(layer,      (px2, py2), sz,   col2, -1)
        cv2.circle(light_layer, (px2, py2), sz+5, gold, -1)

    for s in ring.sparks:
        if s['life'] <= 0:
            continue
        px3, py3 = int(s['x']), int(s['y'])
        sz3 = max(1, int(s['size'] * s['life'] * alpha))
        bright3 = s['life'] * alpha
        col3 = tuple(int(c * bright3) for c in gold)
        col3_w = tuple(int(c * bright3) for c in white_g)
        cv2.circle(layer,      (px3, py3), sz3,   col3,   -1)
        cv2.circle(layer,      (px3, py3), sz3+1, col3_w,  1)
        cv2.circle(light_layer, (px3, py3), sz3+4, col3,   -1)

    RUNES = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ✦⊕⊗◈❋✧⟆⟇"
    n_runes = 16
    rune_radius = radius + 18
    for i in range(n_runes):
        angle_r = math.radians((i / n_runes) * 360 + ring.angle * 0.4)
        rx = int(cx + rune_radius * math.cos(angle_r))
        ry = int(cy + rune_radius * math.sin(angle_r))
        rune_char = RUNES[i % len(RUNES)]
        bright_r = (0.6 + 0.4 * math.sin(ring.angle * 0.05 + i)) * alpha
        col_rune = tuple(int(c * bright_r) for c in gold)
        font_scale = 0.38 * alpha
        thickness_r = max(1, int(alpha))
        cv2.putText(layer, rune_char, (rx - 6, ry + 5),
                    cv2.FONT_HERSHEY_COMPLEX, font_scale,
                    col_rune, thickness_r, cv2.LINE_AA)
        cv2.putText(light_layer, rune_char, (rx - 6, ry + 5),
                    cv2.FONT_HERSHEY_COMPLEX, font_scale + 0.05,
                    tuple(int(c * bright_r * 0.5) for c in gold),
                    thickness_r + 1, cv2.LINE_AA)

    r3 = int(radius * 0.38)
    n3 = 20
    for i in range(n3):
        if i % 3 == 2:
            continue
        a3 = math.radians((i / n3) * 360 + ring.angle * 2.1)
        px3_ = int(cx + r3 * math.cos(a3))
        py3_ = int(cy + r3 * math.sin(a3))
        bright3_ = (0.7 + 0.3 * math.sin(ring.angle * 0.1 + i)) * alpha
        col3_ = tuple(int(c * bright3_) for c in gold_mid)
        cv2.circle(layer, (px3_, py3_), max(1, int(2 * alpha)), col3_, -1)

    center_r = max(3, int(12 * alpha))
    cv2.circle(layer,      (cx, cy), center_r,    white_g, -1)
    cv2.circle(layer,      (cx, cy), center_r+3,  gold,     2)
    cv2.circle(light_layer, (cx, cy), center_r+12, gold,    -1)
