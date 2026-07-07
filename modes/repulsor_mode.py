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

class RepulsorHand:
    def __init__(self):
        self.charge      = 0.0
        self.fired       = False
        self.blast_life  = 0.0
        self.particles   = []
        self.rings       = []
        self.was_fist    = False

    def spawn_blast(self, cx, cy, palm_normal_x, palm_normal_y):
        """شلیک — موج + ذرات + پرتو"""
        n = int(60 + self.charge * 80)
        for _ in range(n):
            ang = np.random.uniform(0, 2*math.pi)
            spd = np.random.uniform(5, 18 + self.charge*12)
            self.particles.append({
                'x': float(cx), 'y': float(cy),
                'vx': math.cos(ang)*spd,
                'vy': math.sin(ang)*spd,
                'life': 1.0,
                'decay': np.random.uniform(0.02, 0.045),
                'size': np.random.randint(3, 9),
                'type': 'blast',
                'charge': self.charge,
            })

        for wi in range(3):
            self.rings.append({
                'x': cx, 'y': cy,
                'r': 5.0 + wi*15,
                'max_r': 250 + self.charge*180 + wi*60,
                'life': 1.0 - wi*0.12,
                'speed': 10 + self.charge*8 - wi*2,
                'charge': self.charge,
            })
        self.blast_life = 1.0
        self.charge = 0.0

    def update(self, is_open, is_fist_now, cx, cy):

        if is_open and not is_fist_now:
            self.charge = min(1.0, self.charge + 0.018)
        elif not is_open and not is_fist_now:
            self.charge = max(0.0, self.charge - 0.04)

        if is_fist_now and not self.was_fist and self.charge > 0.1:
            self.spawn_blast(cx, cy, 0, -1)
        self.was_fist = is_fist_now

        self.blast_life = max(0.0, self.blast_life - 0.055)

        alive_r = []
        for r in self.rings:
            r['r'] += r['speed']; r['life'] -= 0.04
            if r['life'] > 0 and r['r'] < r['max_r']:
                alive_r.append(r)
        self.rings = alive_r

        alive_p = []
        for p in self.particles:
            p['x'] += p['vx']; p['y'] += p['vy']
            p['vy'] += 0.2
            p['vx'] *= 0.96; p['vy'] *= 0.96
            p['life'] -= p['decay']
            if p['life'] > 0: alive_p.append(p)
        self.particles = alive_p

class RepulsorSystem:
    def __init__(self):
        self.hands = {0: RepulsorHand(), 1: RepulsorHand()}

    def update(self, current_positions, h_img, w_img):
        for hidx in range(2):
            if hidx not in current_positions:
                self.hands[hidx].charge = max(0, self.hands[hidx].charge - 0.06)
                self.hands[hidx].was_fist = False
                continue
            pos = current_positions[hidx]
            pc  = get_palm_center(pos)
            if pc is None: continue
            cx, cy = pc
            open_h = is_open_hand(pos, h_img, w_img)
            fist_h = is_fist(pos, h_img, w_img)
            self.hands[hidx].update(open_h, fist_h, cx, cy)

def draw_repulsor(layer, light_layer, rs: RepulsorSystem,
                  current_positions, h_img, w_img):
    t_now = time.time()

    for hidx, hand in rs.hands.items():
        if hidx not in current_positions: continue
        pos = current_positions[hidx]
        pc  = get_palm_center(pos)
        if pc is None: continue
        cx, cy = pc
        charge = hand.charge

        if charge > 0.02:
            n_rings = 4
            for ri in range(n_rings):
                r_ = int(15 + ri*12 + charge*20
                         + 4*math.sin(t_now*6 + ri*1.5 + hidx))

                hue_r = max(0, 200 - int(charge * 40))
                bright = 0.5 + charge*0.5
                col   = tuple(int(c*charge*bright)
                              for c in (int(50+charge*205),
                                        int(180+charge*75),
                                        255))
                colg  = tuple(int(c*0.35) for c in col)
                thick = max(1, int(1 + charge*2 + ri*0.5))
                cv2.circle(layer,      (cx,cy), r_,   col,  thick, cv2.LINE_AA)
                cv2.circle(light_layer, (cx,cy), r_+8, colg, int(8+charge*12))

            core_r = int(8 + charge*12 + 3*math.sin(t_now*8))
            core_col  = (int(200+charge*55), int(220+charge*35), 255)
            core_colg = (int(50*charge), int(120*charge), int(200*charge))
            cv2.circle(layer,      (cx,cy), core_r,   core_col,  -1)
            cv2.circle(layer,      (cx,cy), core_r//2,(255,255,255), -1)
            cv2.circle(light_layer, (cx,cy), core_r+20, core_colg, -1)

            n_beams = int(6 + charge*6)
            for bi in range(n_beams):
                ang  = math.radians(bi*360/n_beams + t_now*60)
                len_ = int(20 + charge*35)
                x1_  = cx + int(core_r*math.cos(ang))
                y1_  = cy + int(core_r*math.sin(ang))
                x2_  = cx + int((core_r+len_)*math.cos(ang))
                y2_  = cy + int((core_r+len_)*math.sin(ang))
                cv2.line(layer,      (x1_,y1_),(x2_,y2_), core_col,
                         max(1,int(charge*2)), cv2.LINE_AA)
                cv2.line(light_layer, (x1_,y1_),(x2_,y2_), core_colg,
                         max(2,int(charge*5)), cv2.LINE_AA)

            bar_w  = 80
            bar_h  = 8
            bx     = cx - bar_w//2
            by     = cy + int(45 + charge*10)
            filled = int(bar_w * charge)
            cv2.rectangle(layer, (bx,by), (bx+bar_w, by+bar_h), (30,30,60), -1)
            if filled > 0:
                col_bar = (int(50+charge*205), int(180+charge*75), 255)
                cv2.rectangle(layer, (bx,by), (bx+filled, by+bar_h), col_bar, -1)
            cv2.rectangle(layer, (bx,by), (bx+bar_w,by+bar_h), (80,80,160), 1)
            pct_txt = f"{int(charge*100)}%"
            cv2.putText(layer, pct_txt, (bx+bar_w+5, by+bar_h),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150,200,255), 1, cv2.LINE_AA)

        for r in hand.rings:
            rx, ry = int(r['x']), int(r['y'])
            rr   = int(r['r'])
            life = r['life']
            chg  = r['charge']
            col  = (int(min(255,50+chg*205)*life),
                    int(min(255,180+chg*75)*life),
                    int(255*life))
            colg = tuple(int(c*0.4*life) for c in col)
            cv2.circle(layer,      (rx,ry), rr, col,  max(1,int(2+chg*2)), cv2.LINE_AA)
            cv2.circle(light_layer, (rx,ry), rr, colg, int(10+chg*8))

            if rr > 15:
                col2 = tuple(int(c*0.5*life) for c in col)
                cv2.circle(layer, (rx,ry), rr-8, col2, 1, cv2.LINE_AA)

        for p in hand.particles:
            px_, py_ = int(p['x']), int(p['y'])
            if not (0<=px_<w_img and 0<=py_<h_img): continue
            sz   = max(1, int(p['size']*p['life']))
            life = p['life']
            chg  = p['charge']
            col  = (int(min(255,50+chg*205)*life),
                    int(min(255,180+chg*75)*life),
                    int(255*life))
            colg = tuple(int(c*0.4) for c in col)
            cv2.circle(layer,      (px_,py_), sz,   col,  -1)
            cv2.circle(light_layer, (px_,py_), sz+4, colg, -1)
            tx = int(px_ - p['vx']*2)
            ty = int(py_ - p['vy']*2)
            if 0<=tx<w_img and 0<=ty<h_img:
                cv2.line(layer, (px_,py_),(tx,ty), col, max(1,sz//2), cv2.LINE_AA)

        if hand.blast_life > 0.6:
            fl = int((hand.blast_life-0.6)/0.4 * 80)
            flash = np.zeros_like(layer)
            cv2.circle(flash, (cx,cy), int(hand.blast_life*120),
                       (fl,fl,fl), -1)
            cv2.addWeighted(layer, 1.0, flash, 1.0, 0, layer)

repulsor = RepulsorSystem()

CONTINENTS = {
    'north_america': [
        (-168,72),(-140,72),(-95,74),(-80,73),(-65,60),(-52,47),
        (-55,45),(-67,44),(-70,42),(-75,35),(-80,25),(-85,22),
        (-90,16),(-85,10),(-77,8),(-78,12),(-72,18),(-65,18),
        (-60,15),(-63,18),(-60,22),(-68,25),(-80,30),(-82,28),
        (-90,30),(-95,29),(-97,26),(-105,22),(-109,24),(-116,30),
        (-118,34),(-122,38),(-124,42),(-124,48),(-130,54),
        (-138,59),(-145,60),(-153,58),(-158,58),(-165,62),(-168,66),
    ],
    'south_america': [
        (-78,12),(-77,8),(-80,0),(-78,-5),(-73,-10),(-68,-18),
        (-66,-22),(-70,-30),(-72,-38),(-68,-43),(-66,-50),(-68,-55),
        (-64,-55),(-58,-52),(-55,-45),(-48,-28),(-40,-20),(-35,-8),
        (-35,-5),(-38,0),(-50,2),(-60,5),(-65,10),(-72,12),(-78,12),
    ],
    'europe': [
        (-10,36),(-8,38),(-9,44),(-2,44),(3,44),(5,46),(10,44),
        (14,44),(18,42),(24,38),(28,38),(30,42),(28,46),(24,48),
        (22,52),(18,55),(14,56),(10,58),(5,58),(0,54),(-5,52),
        (-8,48),(-5,44),(-3,44),(-10,44),(-10,36),
    ],
    'africa': [
        (-18,16),(-16,20),(-17,25),(-13,28),(-8,30),(0,30),
        (10,30),(24,30),(36,22),(42,12),(44,8),(42,2),(40,-4),
        (36,-10),(34,-18),(30,-24),(26,-34),(18,-34),(16,-28),
        (12,-18),(8,-5),(0,4),(-8,4),(-16,8),(-18,12),(-18,16),
    ],
    'asia': [
        (26,42),(36,42),(42,38),(50,30),(58,22),(60,22),(68,24),
        (72,20),(80,10),(80,6),(84,14),(90,22),(100,12),(105,10),
        (110,4),(115,2),(120,4),(125,8),(130,12),(135,34),
        (140,38),(142,46),(135,48),(130,50),(125,52),(120,54),
        (115,58),(105,62),(95,66),(80,72),(68,72),(55,72),
        (45,72),(35,70),(28,68),(22,64),(18,62),(20,56),
        (24,52),(26,48),(26,42),
    ],
    'australia': [
        (114,-22),(118,-18),(124,-14),(130,-12),(136,-12),(140,-16),
        (142,-12),(146,-18),(150,-22),(154,-26),(152,-30),(150,-36),
        (146,-38),(142,-38),(136,-36),(130,-34),(124,-32),(120,-26),
        (114,-26),(114,-22),
    ],
    'antarctica': [
        (-180,-70),(-120,-68),(-60,-70),(0,-68),(60,-70),
        (120,-68),(180,-70),(180,-90),(-180,-90),
    ],
}
