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
from collections import deque

class MirrorSystem:
    LAYERS = [
        {'delay': 0.00, 'alpha': 1.00, 'hue': 200, 'sat': 0.0, 'thickness': 3},
        {'delay': 0.10, 'alpha': 0.75, 'hue': 200, 'sat': 0.8, 'thickness': 2},
        {'delay': 0.22, 'alpha': 0.50, 'hue': 220, 'sat': 1.0, 'thickness': 2},
        {'delay': 0.38, 'alpha': 0.30, 'hue': 240, 'sat': 1.0, 'thickness': 1},
        {'delay': 0.58, 'alpha': 0.15, 'hue': 260, 'sat': 1.0, 'thickness': 1},
    ]
    HISTORY_LEN = 120

    def __init__(self):
        import collections as _c
        self._deque = _c.deque
        self.history = {}

    def push(self, positions):
        now = time.time()
        for hidx, pos in positions.items():
            if hidx not in self.history:
                self.history[hidx] = self._deque(maxlen=self.HISTORY_LEN)
            self.history[hidx].append((now, dict(pos)))

    def get_delayed(self, hand_idx, delay_sec):
        if hand_idx not in self.history or not self.history[hand_idx]:
            return None
        target_t = time.time() - delay_sec
        best, best_diff = None, float('inf')
        for ts, pos in self.history[hand_idx]:
            diff = abs(ts - target_t)
            if diff < best_diff:
                best_diff = diff
                best = pos
        return best

    def get_mirror(self, hand_idx, w):
        if hand_idx not in self.history or not self.history[hand_idx]:
            return None
        _, pos = self.history[hand_idx][-1]
        return {lm: (w - px, py) for lm, (px, py) in pos.items()}

def draw_mirror_overlay(frame, sys_ref, positions, h_img, w_img, mp_hands=None):
    if not sys_ref.history:
        return

    def draw_ghost(pos, alpha, hue, sat, thickness):
        if not pos:
            return
        if sat < 0.1:
            rc = gc = bc = 255
        else:
            rc, gc, bc = hsv_to_rgb(hue, sat, 1.0)
        color  = (int(bc*alpha), int(gc*alpha), int(rc*alpha))
        glow_c = (int(bc*alpha*0.35), int(gc*alpha*0.35), int(rc*alpha*0.35))
        connections = mp_hands.HAND_CONNECTIONS if mp_hands else []
        for s, e in connections:
            if s in pos and e in pos:
                x1, y1 = pos[s]; x2, y2 = pos[e]
                if 0<=x1<w_img and 0<=y1<h_img and 0<=x2<w_img and 0<=y2<h_img:
                    cv2.line(frame, (x1,y1), (x2,y2), glow_c, thickness+3, cv2.LINE_AA)
                    cv2.line(frame, (x1,y1), (x2,y2), color,  thickness,   cv2.LINE_AA)
        for lm, (px, py) in pos.items():
            if 0<=px<w_img and 0<=py<h_img:
                r = 4 if lm==0 else (3 if lm in [4,8,12,16,20] else 2)
                cv2.circle(frame, (px,py), r+3, glow_c, -1, cv2.LINE_AA)
                cv2.circle(frame, (px,py), r,   color,  -1, cv2.LINE_AA)
                if lm in [4,8,12,16,20]:
                    cv2.circle(frame, (px,py), max(1,r-1),
                               (int(255*alpha),int(255*alpha),int(255*alpha)), -1, cv2.LINE_AA)

    for hidx in positions:
        mirror_pos = sys_ref.get_mirror(hidx, w_img)
        if mirror_pos:
            draw_ghost(mirror_pos, 0.5, 20, 0.9, 2)

    for hidx in positions:
        for layer in MirrorSystem.LAYERS:
            delayed = sys_ref.get_delayed(hidx, layer['delay'])
            if delayed:
                draw_ghost(delayed, layer['alpha'], layer['hue'],
                           layer['sat'], layer['thickness'])

    t_now = time.time()
    pulse = int(80 + 60*math.sin(t_now*2.0))
    for yy in range(0, h_img, 4):
        bright = int(pulse*(0.5 + 0.5*math.sin(yy*0.05 + t_now*3)))
        if bright > 0:
            cv2.circle(frame, (w_img//2, yy), 1, (bright, bright//2, 0), -1)

clone_system = MirrorSystem()

FINGER_TIPS  = [4, 8, 12, 16, 20]