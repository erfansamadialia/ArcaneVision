from collections import deque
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

WAND_SHAPES = ['circle', 'star5', 'triangle', 'square', 'hexagon', 'star6', 'spiral']

def _hsv_to_bgr(h, s, v):
    h = h % 360
    c = v * s; x = c*(1-abs((h/60)%2-1)); m = v-c
    if h<60:   r,g,b=c,x,0
    elif h<120:r,g,b=x,c,0
    elif h<180:r,g,b=0,c,x
    elif h<240:r,g,b=0,x,c
    elif h<300:r,g,b=x,0,c
    else:      r,g,b=c,0,x
    return (int((b+m)*255), int((g+m)*255), int((r+m)*255))

class WandSpell:
    """یک شکل جادویی با سه حالت: ثابت / زنده+متحرک / در حال محو شدن"""
    HIT_RADIUS = 70

    def __init__(self, shape, cx, cy, size, hue):
        self.shape   = shape
        self.cx      = float(cx)
        self.cy      = float(cy)
        self.size    = size
        self.hue     = hue
        self.life    = 1.0
        self.angle   = np.random.uniform(0, 360)
        self.spin    = np.random.uniform(-1.5, 1.5)

        self.state   = 'idle'
        self.decay   = 0.0

        self.vx      = 0.0
        self.vy      = 0.0

        self.pulse   = 0.0
        self.trail_pts = deque(maxlen=18)

        self.particles = []

    def _spawn_death_particles(self):
        cx, cy, sz = int(self.cx), int(self.cy), self.size
        for _ in range(60 + sz):
            a = np.random.uniform(0, 2*math.pi)
            r_p = np.random.uniform(sz*0.2, sz*1.2)
            self.particles.append({
                'x': float(cx + r_p*math.cos(a)),
                'y': float(cy + r_p*math.sin(a)),
                'vx': math.cos(a)*np.random.uniform(1.5, 5.0),
                'vy': math.sin(a)*np.random.uniform(1.5, 5.0) - np.random.uniform(1, 3),
                'life': np.random.uniform(0.7, 1.0),
                'size': np.random.randint(3, 8),
                'hue':  self.hue + np.random.uniform(-40, 40),
            })

    def activate(self, h_img, w_img):
        """ضربه چپ — جون بده"""
        if self.state != 'idle':
            return
        self.state = 'alive'
        self.decay = 0.0
        self.spin  = np.random.uniform(-3.5, 3.5)

        angle_v = np.random.uniform(0, 2*math.pi)
        speed   = np.random.uniform(3.0, 6.5)
        self.vx = math.cos(angle_v) * speed
        self.vy = math.sin(angle_v) * speed
        self.pulse = 1.0

    def kill(self):
        """ضربه راست روی شکل زنده — بکشش"""
        if self.state != 'alive':
            return
        self.state = 'dying'
        self.decay = 0.022
        self._spawn_death_particles()

        self.vx *= 2.2
        self.vy *= 2.2

    def update(self, h_img, w_img):
        self.angle = (self.angle + self.spin) % 360
        self.pulse = max(0.0, self.pulse - 0.06)

        if self.state == 'alive':

            self.trail_pts.append((int(self.cx), int(self.cy)))

            self.cx += self.vx
            self.cy += self.vy

            if self.cx < self.size:
                self.cx = self.size; self.vx = abs(self.vx)
            elif self.cx > w_img - self.size:
                self.cx = w_img - self.size; self.vx = -abs(self.vx)
            if self.cy < self.size:
                self.cy = self.size; self.vy = abs(self.vy)
            elif self.cy > h_img - self.size:
                self.cy = h_img - self.size; self.vy = -abs(self.vy)

            self.vx *= 0.998
            self.vy *= 0.998

        elif self.state == 'dying':
            self.life = max(0.0, self.life - self.decay)
            self.cx  += self.vx * 0.6
            self.cy  += self.vy * 0.6
            self.vx  *= 0.92
            self.vy  *= 0.92

        alive_p = []
        for p in self.particles:
            p['x']   += p['vx']
            p['y']   += p['vy']
            p['vy']  -= 0.06
            p['life'] = max(0.0, p['life'] - 0.02)
            if p['life'] > 0:
                alive_p.append(p)
        self.particles = alive_p

    def is_dead(self):
        return self.state == 'dying' and self.life <= 0.01 and not self.particles

    def hit_test(self, tx, ty):
        """آیا نوک عصا به این شکل نزدیکه؟"""
        d = math.hypot(tx - self.cx, ty - self.cy)
        return d < self.HIT_RADIUS

    def draw(self, layer, light_layer):
        cx, cy = int(self.cx), int(self.cy)
        sz  = self.size
        ang = math.radians(self.angle)

        if self.state == 'idle':
            a = 0.85
        elif self.state == 'alive':
            a = 1.0
        else:
            a = self.life

        if a < 0.02:

            self._draw_particles(layer)
            return

        if self.state == 'alive':
            draw_hue = (self.hue + 60 + self.pulse*40) % 360
        elif self.state == 'dying':
            draw_hue = (self.hue - 40) % 360
        else:
            draw_hue = self.hue

        col      = _hsv_to_bgr(draw_hue, 1.0, 1.0)
        col_dim  = tuple(int(c*a) for c in col)
        glow_col = tuple(int(c*a*0.5) for c in col)
        thick    = max(1, int((3 + self.pulse*3)*a))

        if self.pulse > 0.05:
            pr = int(sz + self.pulse * sz * 0.8)
            pc = _hsv_to_bgr((draw_hue+30)%360, 1.0, self.pulse)
            cv2.circle(layer,      (cx, cy), pr, pc, max(1,int(3*self.pulse)), cv2.LINE_AA)
            cv2.circle(light_layer, (cx, cy), pr+10, tuple(int(c*0.4) for c in pc),
                       max(1,int(6*self.pulse)), cv2.LINE_AA)

        if self.state == 'alive' and len(self.trail_pts) >= 2:
            pts_list = list(self.trail_pts)
            for ti in range(len(pts_list)-1):
                alpha_t = (ti+1)/len(pts_list)
                hue_t   = (draw_hue + ti*5) % 360
                ct      = _hsv_to_bgr(hue_t, 1.0, alpha_t*0.7)
                cv2.line(layer, pts_list[ti], pts_list[ti+1], ct,
                         max(1, int(thick*alpha_t*0.7)), cv2.LINE_AA)

        def pt(dist, offset_ang):
            aa = ang + offset_ang
            return (int(cx + dist*math.cos(aa)), int(cy + dist*math.sin(aa)))

        if self.shape == 'circle':
            cv2.circle(layer, (cx, cy), sz, col_dim, thick, cv2.LINE_AA)
            cv2.circle(light_layer, (cx, cy), sz+6, glow_col, thick+4, cv2.LINE_AA)

        elif self.shape == 'triangle':
            pts = [pt(sz, math.radians(i*120)) for i in range(3)]
            for i in range(3):
                cv2.line(layer, pts[i], pts[(i+1)%3], col_dim, thick, cv2.LINE_AA)
                cv2.line(light_layer, pts[i], pts[(i+1)%3], glow_col, thick+4, cv2.LINE_AA)

        elif self.shape == 'square':
            pts = [pt(sz, math.radians(i*90+45)) for i in range(4)]
            for i in range(4):
                cv2.line(layer, pts[i], pts[(i+1)%4], col_dim, thick, cv2.LINE_AA)
                cv2.line(light_layer, pts[i], pts[(i+1)%4], glow_col, thick+4, cv2.LINE_AA)

        elif self.shape == 'hexagon':
            pts = [pt(sz, math.radians(i*60)) for i in range(6)]
            for i in range(6):
                cv2.line(layer, pts[i], pts[(i+1)%6], col_dim, thick, cv2.LINE_AA)
                cv2.line(light_layer, pts[i], pts[(i+1)%6], glow_col, thick+4, cv2.LINE_AA)

        elif self.shape == 'star5':
            outer = [pt(sz,    math.radians(i*72-90))    for i in range(5)]
            inner = [pt(sz//2, math.radians(i*72-90+36)) for i in range(5)]
            pts2  = []
            for i in range(5): pts2 += [outer[i], inner[i]]
            for i in range(10):
                cv2.line(layer, pts2[i], pts2[(i+1)%10], col_dim, thick, cv2.LINE_AA)
                cv2.line(light_layer, pts2[i], pts2[(i+1)%10], glow_col, thick+4, cv2.LINE_AA)

        elif self.shape == 'star6':
            for flip in [0, 60]:
                pts6 = [pt(sz, math.radians(i*60+flip)) for i in range(3)]
                for i in range(3):
                    cv2.line(layer, pts6[i], pts6[(i+1)%3], col_dim, thick, cv2.LINE_AA)
                    cv2.line(light_layer, pts6[i], pts6[(i+1)%3], glow_col, thick+4, cv2.LINE_AA)

        elif self.shape == 'spiral':
            prev = None
            for i in range(60):
                r_s = sz * i / 60
                a_s = ang + math.radians(i*22)
                p_s = (int(cx + r_s*math.cos(a_s)), int(cy + r_s*math.sin(a_s)))
                if prev:
                    hue_s = (draw_hue + i*3) % 360
                    c_s   = _hsv_to_bgr(hue_s, 1.0, a)
                    cv2.line(layer, prev, p_s, c_s, thick, cv2.LINE_AA)
                    cv2.line(light_layer, prev, p_s,
                             tuple(int(c*0.4) for c in c_s), thick+3, cv2.LINE_AA)
                prev = p_s

        if self.state == 'alive':
            pulse_r2 = int(6 + 4*math.sin(time.time()*6))
            cv2.circle(layer, (cx, cy), pulse_r2,
                       _hsv_to_bgr((draw_hue+90)%360, 0.5, 1.0), -1, cv2.LINE_AA)

        self._draw_particles(layer)

    def _draw_particles(self, layer):
        for p in self.particles:
            if p['life'] < 0.05: continue
            px_, py_ = int(p['x']), int(p['y'])
            pr_      = max(1, int(p['size'] * p['life']))
            pc_      = _hsv_to_bgr(p['hue']%360, 1.0, p['life'])
            cv2.circle(layer, (px_, py_), pr_, pc_, -1, cv2.LINE_AA)

class MagicWandSystem:
    """سیستم عصای جادویی دو دست:
       دست چپ   → رسم شکل  +  جون دادن (idle→alive)  +  کشتن (alive→dying)
       دست راست → فقط کشتن (alive→dying)
    """
    GESTURE_WINDOW = 0.55
    MIN_MOVE       = 15
    COOLDOWN       = 0.35
    HIT_COOLDOWN   = 0.18
    HIT_RADIUS_MULTI = 120

    def __init__(self):
        self.trails      = {'right': deque(maxlen=25), 'left': deque(maxlen=25)}
        self.trail_times = {'right': deque(maxlen=25), 'left': deque(maxlen=25)}
        self.spells      = []
        self.last_spell  = 0.0
        self.last_hit    = 0.0

        self.wand_tips   = {'right': None, 'left': None}
        self.wand_glows  = {'right': 0.0,  'left':  0.0}
        self._shape_idx  = 0

        self.wand_hues   = {'right': 0.0, 'left': 45.0}

    def _next_shape(self):
        s = WAND_SHAPES[self._shape_idx % len(WAND_SHAPES)]
        self._shape_idx += 1
        return s

    def _wand_tip_pos(self, pos):
        if 8 not in pos or 5 not in pos: return None
        tip  = pos[8]; base = pos[5]
        dx   = tip[0]-base[0]; dy = tip[1]-base[1]
        lng  = math.hypot(dx, dy)
        if lng < 1: return tip
        return (int(tip[0]+dx*0.45), int(tip[1]+dy*0.45))

    def _is_wand_gesture(self, pos):
        if 8 not in pos or 6 not in pos:
            return False
        return pos[8][1] < pos[6][1]

    def _classify_hands(self, positions, w_img, hand_labels=None):
        """تشخیص دست چپ/راست:
           اول از mediapipe handedness استفاده میکنه (دقیق)،
           اگه نبود از موقعیت X fallback میکنه.
           توجه: تصویر mirror شده — mediapipe 'Right' = دست چپ فیزیکی کاربر"""
        right_pos = None; left_pos = None

        if hand_labels:
            for hidx, pos in positions.items():
                label = hand_labels.get(hidx, '')

                if label == 'Left':
                    right_pos = pos
                elif label == 'Right':
                    left_pos = pos
        else:

            for hidx, pos in positions.items():
                if 0 not in pos: continue
                if pos[0][0] > w_img // 2:
                    left_pos = pos
                else:
                    right_pos = pos

        return right_pos, left_pos

    def update(self, positions, h_img, w_img, hand_labels=None):
        now = time.time()
        right_pos, left_pos = self._classify_hands(positions, w_img, hand_labels)


        if left_pos and 8 in left_pos:
            tip_l = left_pos[8]
            self.wand_tips['left']  = self._wand_tip_pos(left_pos)
            self.wand_glows['left'] = min(1.0, self.wand_glows['left'] + 0.15)
            self.trails['left'].append(tip_l)
            self.trail_times['left'].append(now)

            if self._is_wand_gesture(left_pos):
                if now - self.last_spell >= self.COOLDOWN and len(self.trails['left']) >= 3:
                    recent = [(p,t) for p,t in zip(self.trails['left'], self.trail_times['left'])
                              if now - t < self.GESTURE_WINDOW]
                    if len(recent) >= 3:
                        xs = [p[0] for p,_ in recent]; ys = [p[1] for p,_ in recent]
                        span = max(max(xs)-min(xs), max(ys)-min(ys))
                        if span >= self.MIN_MOVE:
                            cx  = (min(xs)+max(xs))//2
                            cy  = (min(ys)+max(ys))//2
                            sz  = max(25, min(90, int(span * 0.55)))
                            hue = (now*45) % 360
                            self.spells.append(WandSpell(self._next_shape(), cx, cy, sz, hue))
                            self.last_spell = now
                            self.trails['left'].clear()
                            self.trail_times['left'].clear()
        else:
            self.wand_tips['left']  = None
            self.wand_glows['left'] = max(0.0, self.wand_glows['left'] - 0.08)


        if right_pos and 8 in right_pos:
            self.wand_tips['right']  = self._wand_tip_pos(right_pos)
            self.wand_glows['right'] = min(1.0, self.wand_glows['right'] + 0.15)
            self.trails['right'].append(right_pos[8])
            self.trail_times['right'].append(now)

            if self._is_wand_gesture(right_pos):
                wt = self.wand_tips['right']
                if wt and now - self.last_hit >= self.HIT_COOLDOWN:
                    hit_any = False

                    for sp in self.spells:
                        if sp.state == 'alive':
                            d = math.hypot(wt[0]-sp.cx, wt[1]-sp.cy)
                            if d < sp.HIT_RADIUS:
                                sp.kill()
                                hit_any = True

                    if not hit_any:
                        for sp in self.spells:
                            if sp.state == 'idle':
                                d = math.hypot(wt[0]-sp.cx, wt[1]-sp.cy)
                                if d < self.HIT_RADIUS_MULTI:
                                    sp.activate(h_img, w_img)
                                    hit_any = True
                    if hit_any:
                        self.last_hit = now
        else:
            self.wand_tips['right']  = None
            self.wand_glows['right'] = max(0.0, self.wand_glows['right'] - 0.08)

    def tick_spells(self, h_img, w_img):
        for sp in self.spells:
            sp.update(h_img, w_img)
        self.spells = [sp for sp in self.spells if not sp.is_dead()]

    def draw_wand(self, frame, light_layer, pos, side):
        """رسم عصا برای یک دست (side='right'/'left')"""
        if 8 not in pos or 5 not in pos: return
        tip  = pos[8]; base = pos[5]
        dx   = tip[0]-base[0]; dy = tip[1]-base[1]
        lng  = math.hypot(dx, dy)
        if lng < 1: return
        wt_x = int(tip[0]+dx*0.45); wt_y = int(tip[1]+dy*0.45)
        wb_x = int(base[0]-dx*0.3); wb_y = int(base[1]-dy*0.3)

        body_dark  = (20, 80, 20)   if side=='right' else (20, 60, 100)
        body_light = (60, 200, 80)  if side=='right' else (60, 160, 220)
        cv2.line(frame, (wb_x,wb_y), (wt_x,wt_y), body_dark,  5, cv2.LINE_AA)
        cv2.line(frame, (wb_x,wb_y), (wt_x,wt_y), body_light, 2, cv2.LINE_AA)

        g     = self.wand_glows[side]
        t_now = time.time()
        base_hue = self.wand_hues[side]
        pulse_r  = int((8 + 5*math.sin(t_now*8)) * g)
        hue_tip  = (base_hue + t_now*60) % 360
        c_tip    = _hsv_to_bgr(hue_tip, 1.0, 1.0)
        c_glow   = tuple(int(c*g*0.45) for c in c_tip)

        cv2.circle(frame,      (wt_x, wt_y), max(2, pulse_r),    c_tip,  -1, cv2.LINE_AA)
        cv2.circle(light_layer, (wt_x, wt_y), max(4, pulse_r+14), c_glow, -1, cv2.LINE_AA)
        cv2.circle(frame,      (wt_x, wt_y), max(2, pulse_r//2), (255,255,255), -1, cv2.LINE_AA)

        for _ in range(int(4*g)):
            jx = wt_x + np.random.randint(-14, 15)
            jy = wt_y + np.random.randint(-14, 15)
            cv2.circle(frame, (jx, jy), np.random.randint(1,4),
                       _hsv_to_bgr((hue_tip+np.random.randint(-40,40))%360, 1.0, 1.0), -1, cv2.LINE_AA)

    def draw_all_wands(self, frame, light_layer, positions, w_img):
        for hidx, pos in positions.items():
            if 0 not in pos: continue
            side = 'left' if pos[0][0] > w_img//2 else 'right'
            self.draw_wand(frame, light_layer, pos, side)

    def draw_spells(self, layer, light_layer):
        for sp in self.spells:
            sp.draw(layer, light_layer)

wand_controller = MagicWandSystem()