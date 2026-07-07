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

class PlayerBall:
    """گوی انرژی یه بازیکن — یه دست"""
    def __init__(self, player_id):
        self.pid         = player_id
        self.radius      = 0.0
        self.pos         = None
        self.charge      = 0.0
        self.phase       = 0.0
        self.ring_angle  = 0.0
        self.particles   = []
        self.shockwaves  = []
        self.fired       = False
        self.fire_vel    = (0.0, 0.0)
        self.fire_life   = 0.0

        self.hue         = 195.0 if player_id == 0 else 10.0

    def update_charge(self, palm_center, h, w):
        """شارژ — دست باز نگه داشتن"""
        if palm_center is None:
            self._fade()
            return
        px, py = palm_center
        if self.pos is None:
            self.pos = (px, py)
        else:
            self.pos = (int(self.pos[0]*0.75 + px*0.25),
                        int(self.pos[1]*0.75 + py*0.25))

        self.charge = min(1.0, self.charge + 0.018)
        target_r    = 18 + int(self.charge * 80)
        self.radius = self.radius * 0.88 + target_r * 0.12
        self.phase      += 0.1
        self.ring_angle  = (self.ring_angle + 4.0) % 360

        if np.random.random() < 0.25 + self.charge * 0.5:
            a = np.random.uniform(0, 2*math.pi)
            self.particles.append({
                'angle':   a,
                'orbit_r': self.radius * np.random.uniform(0.9, 1.4),
                'orbit_v': np.random.uniform(0.03, 0.09) * np.random.choice([-1,1]),
                'tilt':    np.random.uniform(-0.5, 0.5),
                'life':    1.0,
                'decay':   np.random.uniform(0.014, 0.028),
                'size':    np.random.randint(2, 5),
            })
        self._tick_particles()

    def fire_ball(self, target_x):
        """شلیک — مشت زدن"""
        if self.pos is None or self.radius < 8:
            return
        direction = 1 if self.pid == 0 else -1
        spd = 12 + self.charge * 10
        self.fired     = True
        self.fire_vel  = (direction * spd, 0.0)
        self.fire_life = 1.0

    def update_flight(self, h, w):
        """حرکت گوی بعد از شلیک"""
        if not self.fired or self.pos is None:
            return
        px, py = self.pos
        px += self.fire_vel[0]
        py += self.fire_vel[1]
        self.pos = (int(px), int(py))
        self.fire_life -= 0.012
        self.phase     += 0.1
        self.ring_angle = (self.ring_angle + 5.0) % 360
        self._tick_particles()

        if self.fire_life <= 0 or not (-50 <= py < h+50):
            self._explode()

    def _explode(self):
        if self.pos is None:
            self.fired = False
            return
        bx, by = self.pos
        for _ in range(80 + int(self.charge * 60)):
            angle = np.random.uniform(0, 2*math.pi)
            speed = np.random.uniform(4, 18) * (0.8 + self.charge*0.4)
            self.particles.append({
                '_free': True,
                '_x': float(bx), '_y': float(by),
                '_vx': math.cos(angle)*speed,
                '_vy': math.sin(angle)*speed,
                'life': 1.0,
                'decay': np.random.uniform(0.018, 0.04),
                'size':  np.random.randint(3, 10),
            })
        for wi in range(3):
            self.shockwaves.append({
                'x': bx, 'y': by,
                'r': 5.0 + wi*15, 'max_r': 280.0,
                'life': 1.0 - wi*0.15, 'speed': 9.0 + wi*2.5,
            })
        self.pos    = None
        self.radius = 0.0
        self.charge = 0.0
        self.fired  = False

    def check_hit(self, other):
        """تشخیص برخورد با گوی دیگه — برگشت True اگه hit شد"""
        if self.pos is None or other.pos is None:
            return False
        dist = math.hypot(self.pos[0]-other.pos[0], self.pos[1]-other.pos[1])
        return dist < (self.radius + other.radius) * 0.85

    def _fade(self):
        self.radius = max(0.0, self.radius - 5.0)
        self.charge = max(0.0, self.charge - 0.04)
        self.phase += 0.08
        self._tick_particles()

    def _tick_particles(self):
        alive = []
        for p in self.particles:
            if p.get('_free'):
                p['_x'] += p['_vx']; p['_y'] += p['_vy']
                p['_vx'] *= 0.93;    p['_vy'] = p['_vy']*0.93 + 0.12
            else:
                p['angle'] += p['orbit_v']
            p['life'] -= p['decay']
            if p['life'] > 0:
                alive.append(p)
        self.particles = alive
        alive_w = []
        for sw in self.shockwaves:
            sw['r']    += sw['speed']
            sw['life'] -= 0.045
            if sw['life'] > 0 and sw['r'] < sw['max_r']:
                alive_w.append(sw)
        self.shockwaves = alive_w

def draw_player_ball(frame, pb: PlayerBall):
    """رسم گوی یه بازیکن روی frame"""
    h_img, w_img = frame.shape[:2]

    for sw in pb.shockwaves:
        ri = int(sw['r']); lf = sw['life']
        bx_s, by_s = int(sw['x']), int(sw['y'])
        rc, gc, bc = hsv_to_rgb(pb.hue, 1.0, 1.0)
        cv2.circle(frame, (bx_s, by_s), ri,
                   (int(bc*lf), int(gc*lf), int(rc*lf)),
                   max(1, int(3*lf)), cv2.LINE_AA)
        if ri > 10:
            cv2.circle(frame, (bx_s, by_s), ri+5,
                       (int(bc*lf*0.4), int(gc*lf*0.4), int(rc*lf*0.4)),
                       max(1, int(2*lf)), cv2.LINE_AA)

    for p in pb.particles:
        if pb.pos is None and not p.get('_free'):
            continue
        if p.get('_free'):
            px_, py_ = int(p['_x']), int(p['_y'])
        else:
            bx2, by2 = pb.pos
            px_ = int(bx2 + p['orbit_r'] * math.cos(p['angle']))
            py_ = int(by2 + p['orbit_r'] * math.sin(p['angle']) *
                      (0.38 + 0.22 * math.sin(p['tilt'] + pb.phase)))
        if not (0 <= px_ < w_img and 0 <= py_ < h_img):
            continue
        sz = max(1, int(p['size'] * p['life']))
        lf = p['life']
        rc, gc, bc = hsv_to_rgb(pb.hue, 1.0, 1.0)
        cv2.circle(frame, (px_, py_), sz+2,
                   (int(bc*lf*0.3), int(gc*lf*0.3), int(rc*lf*0.3)), -1)
        cv2.circle(frame, (px_, py_), sz,
                   (int(bc*lf), int(gc*lf), int(rc*lf)), -1)

    if pb.pos is None:
        return

    bx, by = pb.pos
    r = max(1, int(pb.radius))

    light_r = int(r * 3.5 + 60)
    light_layer = np.zeros((h_img, w_img), dtype=np.float32)
    cv2.circle(light_layer, (bx, by), light_r, 1.0, -1)
    k = min((light_r*2+1)|1, 121)
    light_blur = cv2.GaussianBlur(light_layer, (k, k), light_r//3)
    rc, gc, bc = hsv_to_rgb(pb.hue, 1.0, 1.0)
    str_a = pb.charge * 0.4
    lc_b = (light_blur * bc * str_a).astype(np.uint8)
    lc_g = (light_blur * gc * str_a).astype(np.uint8)
    lc_r = (light_blur * rc * str_a).astype(np.uint8)
    light_color = cv2.merge([lc_b, lc_g, lc_r])
    frame[:] = np.clip(frame.astype(np.int32) + light_color, 0, 255).astype(np.uint8)

    glow_l = np.zeros_like(frame)
    for gi in range(3):
        gr = int(r*(1.4+gi*0.5)); alp = max(0, 100-gi*30)
        cv2.circle(glow_l, (bx, by), gr, (int(bc*alp/255), int(gc*alp/255), int(rc*alp/255)), -1)
    k2 = min((r*3+1)|1, 101)
    glow_blur = cv2.GaussianBlur(glow_l, (k2, k2), r)
    cv2.addWeighted(frame, 1.0, glow_blur, 0.65, 0, frame)

    rc_i, gc_i, bc_i = hsv_to_rgb(pb.hue, 0.5, 1.0)
    cv2.circle(frame, (bx, by), r, (int(bc_i), int(gc_i), int(rc_i)), -1, cv2.LINE_AA)
    cv2.circle(frame, (bx-r//3, by-r//3), max(2, r//4), (255,255,255), -1, cv2.LINE_AA)
    cv2.circle(frame, (bx, by), r, (int(bc*0.6), int(gc*0.6), int(rc*0.6)), 2, cv2.LINE_AA)

    for ri_i in range(2):
        rr  = int(r*(1.2+ri_i*0.35))
        tlt = 0.35 + ri_i*0.18
        ao  = pb.ring_angle*(1+ri_i*0.4)
        n   = 16+ri_i*8
        for si in range(n):
            if si % 5 == 4: continue
            a1 = math.radians((si/n)*360+ao)
            a2 = math.radians(((si+0.7)/n)*360+ao)
            x1 = int(bx+rr*math.cos(a1)); y1 = int(by+rr*math.sin(a1)*tlt)
            x2 = int(bx+rr*math.cos(a2)); y2 = int(by+rr*math.sin(a2)*tlt)
            bright = 0.5+0.5*math.sin(pb.phase*2.5+ri_i+si*0.3)
            rc2, gc2, bc2 = hsv_to_rgb(pb.hue+ri_i*15, 1.0, bright)
            cv2.line(frame,(x1,y1),(x2,y2),(int(bc2),int(gc2),int(rc2)),1+ri_i,cv2.LINE_AA)

    cv2.putText(frame, f"{int(pb.charge*100)}%",
                (bx-18, by+5), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (int(bc), int(gc), int(rc)), 2, cv2.LINE_AA)

player_balls  = [PlayerBall(0), PlayerBall(1)]
player_scores = [0, 0]
ko_state     = [0.0, -1]

player_max_hp        = 100
shield_damage_factor    = 0.35
MAX_ULTIMATE  = 100.0

class GameState:
    def __init__(self):
        self.hp          = [player_max_hp, player_max_hp]
        self.shield      = [False, False]
        self.shield_alpha= [0.0, 0.0]

        self.cooldowns   = [0.0, 0.0]
        self.CD_TIME     = 2.5
        self.last_fire   = [0.0, 0.0]

        self.combo       = [0, 0]
        self.combo_timer = [0.0, 0.0]
        self.combo_type  = [[], []]
        self.COMBO_WINDOW= 1.8

        self.ultimate    = [0.0, 0.0]
        self.ult_ready   = [False, False]
        self.ult_active  = [False, False]
        self.ult_life    = [0.0, 0.0]
        self.ult_particles=[[], []]

        self.knockback   = [0.0, 0.0]
        self.shake_offset= [0, 0]
        self.hit_flash   = [0.0, 0.0]
        self.shockwaves  = []

    def can_fire(self, pid):
        return time.time() - self.last_fire[pid] >= self.CD_TIME

    def on_fire(self, pid, attack_label='ball'):
        self.last_fire[pid] = time.time()
        now = time.time()

        if now - self.combo_timer[pid] < self.COMBO_WINDOW:
            self.combo[pid] += 1
            self.combo_type[pid].append(attack_label)
        else:
            self.combo[pid] = 1
            self.combo_type[pid] = [attack_label]
        self.combo_timer[pid] = now

    def apply_hit(self, victim_pid, dmg_base, attacker_charge, cx, cy,
                  shield_centers=None):
        """اعمال ضربه — سپر فقط اگه گوی نزدیک کف دست قربانی باشه"""
        dmg = dmg_base * (0.5 + attacker_charge * 0.5)

        shield_active = False
        if self.shield[victim_pid] and shield_centers:
            palm = shield_centers.get(victim_pid)
            if palm:
                dist_to_palm = math.hypot(cx - palm[0], cy - palm[1])
                if dist_to_palm < 150:
                    shield_active = True
        if shield_active:
            dmg *= shield_damage_factor
        self.hp[victim_pid] = max(0, self.hp[victim_pid] - dmg)
        attacker = 1 - victim_pid
        self.ultimate[attacker] = min(MAX_ULTIMATE,
                                      self.ultimate[attacker] + dmg * 0.8)
        if self.ultimate[attacker] >= MAX_ULTIMATE:
            self.ult_ready[attacker] = True
        self.knockback[victim_pid]  = 1.0
        self.hit_flash[victim_pid]  = 1.0

        self.shockwaves.append({
            'x': cx, 'y': cy, 'r': 8.0, 'max_r': 200.0,
            'life': 1.0, 'speed': 9.0,
            'color': (0,80,255) if victim_pid==0 else (0,0,255),
        })

    def launch_ultimate(self, pid):
        if self.ult_ready[pid] and not self.ult_active[pid]:
            self.ult_active[pid]  = True
            self.ult_life[pid]    = 1.0
            self.ult_ready[pid]   = False
            self.ultimate[pid]    = 0.0
            self.ult_particles[pid] = []

    def update(self, dt, current_positions, h_img, w_img):

        for pid in range(2):
            self.shield[pid] = False

        for hidx, pos in current_positions.items():
            pc = get_palm_center(pos)
            if pc is None: continue
            pid = 0 if pc[0] < w_img//2 else 1

            if not is_open_hand(pos, h_img, w_img):
                idx_up  = pos.get(8,(0,999))[1] < pos.get(5,(0,0))[1] - 10
                mid_up  = pos.get(12,(0,999))[1] < pos.get(9,(0,0))[1] - 10

                ring_down = pos.get(16,(0,0))[1] > pos.get(13,(0,0))[1] - 5
                pinky_down= pos.get(20,(0,0))[1] > pos.get(17,(0,0))[1] - 5
                if idx_up and mid_up and ring_down and pinky_down:
                    self.shield[pid] = True

        for pid in range(2):
            target = 1.0 if self.shield[pid] else 0.0
            self.shield_alpha[pid] += (target - self.shield_alpha[pid]) * 0.15

        for pid in range(2):
            self.knockback[pid]  = max(0.0, self.knockback[pid]  - dt*3.0)
            self.hit_flash[pid]  = max(0.0, self.hit_flash[pid]  - dt*2.5)
            self.shake_offset[pid] = int(self.knockback[pid] * 12
                                         * np.random.choice([-1,1]))

        for pid in range(2):
            if self.ult_active[pid]:
                self.ult_life[pid] -= dt * 0.6
                if self.ult_life[pid] <= 0:
                    self.ult_active[pid] = False

        alive = []
        for sw in self.shockwaves:
            sw['r'] += sw['speed']; sw['life'] -= 0.045
            if sw['life'] > 0 and sw['r'] < sw['max_r']:
                alive.append(sw)
        self.shockwaves = alive

match = GameState()
_last_frame_time = time.time()

def mp_draw_hud(frame, gs: GameState, scores, ko_flash, ko_winner):
    h_img, w_img = frame.shape[:2]
    t_now = time.time()

    cv2.line(frame, (w_img//2,0), (w_img//2,h_img), (50,50,50), 1)

    for sw in gs.shockwaves:
        col = sw['color']
        cv2.circle(frame, (int(sw['x']),int(sw['y'])), int(sw['r']),
                   tuple(int(c*sw['life']) for c in col),
                   max(1,int(3*sw['life'])), cv2.LINE_AA)

    for pid in range(2):
        is_left = (pid == 0)
        x_base  = 20 if is_left else w_img-220
        p_col   = (255,200,50) if is_left else (80,80,255)
        p_name  = "P1" if is_left else "P2"

        hp_pct = gs.hp[pid] / player_max_hp
        bar_w  = 180; bar_h = 18
        bx     = x_base; by = 15

        cv2.rectangle(frame, (bx,by), (bx+bar_w,by+bar_h), (30,30,30), -1)

        if hp_pct > 0.5:
            hp_col = (0, int(200*hp_pct), 0)
        elif hp_pct > 0.25:
            hp_col = (0, 180, int(200*(1-hp_pct*2)))
        else:
            hp_col = (0, 0, min(255, int(255*(1-hp_pct*4))))
        cv2.rectangle(frame, (bx,by),
                      (bx+int(bar_w*hp_pct), by+bar_h), hp_col, -1)
        cv2.rectangle(frame, (bx,by), (bx+bar_w,by+bar_h), p_col, 1)
        cv2.putText(frame, f"{p_name} HP: {int(gs.hp[pid])}",
                    (bx, by-3), cv2.FONT_HERSHEY_SIMPLEX, 0.52, p_col, 2)

        ult_pct = gs.ultimate[pid] / MAX_ULTIMATE
        uy = by + bar_h + 6
        cv2.rectangle(frame, (bx,uy), (bx+bar_w,uy+10), (20,20,20), -1)
        ult_col = (0,int(200*ult_pct),int(255*ult_pct))
        cv2.rectangle(frame, (bx,uy),
                      (bx+int(bar_w*ult_pct),uy+10), ult_col, -1)
        cv2.rectangle(frame, (bx,uy), (bx+bar_w,uy+10), (0,100,150), 1)
        if gs.ult_ready[pid]:
            pulse = int(150+100*abs(math.sin(t_now*4)))
            cv2.putText(frame, "ULTIMATE READY!",
                        (bx, uy+25), cv2.FONT_HERSHEY_SIMPLEX, 0.52,
                        (0,pulse,255), 2)
        else:
            cv2.putText(frame, f"ULT {int(ult_pct*100)}%",
                        (bx+bar_w+4, uy+9),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0,150,200), 1)

        cd_left = max(0.0, gs.CD_TIME - (t_now - gs.last_fire[pid]))
        if cd_left > 0:
            cv2.putText(frame, f"CD: {cd_left:.1f}s",
                        (bx, uy+42), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                        (0,120,255), 1)
        else:
            cv2.putText(frame, "READY", (bx, uy+42),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0,220,80), 1)

        if gs.combo[pid] >= 2:
            c_alpha = min(1.0, (gs.COMBO_WINDOW - (t_now-gs.combo_timer[pid]))
                          / gs.COMBO_WINDOW)
            if c_alpha > 0:
                sz = 0.7 + gs.combo[pid]*0.12
                col_c = (0, int(180*c_alpha), int(255*c_alpha))
                cv2.putText(frame, f"COMBO x{gs.combo[pid]}!",
                            (bx, uy+62), cv2.FONT_HERSHEY_SIMPLEX,
                            sz, col_c, 2)

        sa = gs.shield_alpha[pid]
        if sa > 0.05:
            s_col = tuple(int(c*sa) for c in (200,240,255))
            cv2.putText(frame, "SHIELD", (bx, uy+80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.52, s_col, 2)

        cv2.putText(frame, f"Score: {scores[pid]}",
                    (bx, h_img-20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, p_col, 2)

        if gs.ult_active[pid]:
            ul = gs.ult_life[pid]
            beam_x  = 0 if not is_left else w_img
            beam_y  = h_img//2
            beam_w  = int(w_img * ul * 0.6)
            beam_h  = int(80 + ul*60)
            beam_col= (int(255*ul), int(180*ul), int(50*ul))
            glow_col= (int(100*ul), int(60*ul), int(10*ul))

            pts_b = np.array([
                [beam_x, beam_y-beam_h//2],
                [beam_x+(w_img//2 if is_left else -w_img//2), beam_y-beam_h//4],
                [beam_x+(w_img//2 if is_left else -w_img//2), beam_y+beam_h//4],
                [beam_x, beam_y+beam_h//2],
            ], dtype=np.int32)
            overlay_u = frame.copy()
            cv2.fillPoly(overlay_u, [pts_b], beam_col)
            cv2.addWeighted(frame, 1.0, overlay_u, ul*0.7, 0, frame)
            cv2.putText(frame, "KAMEHAMEHA!!!",
                        (w_img//4 - 80 if is_left else w_img*3//4 - 80,
                         h_img//2 - 60),
                        cv2.FONT_HERSHEY_DUPLEX, 1.5,
                        (int(255*ul),int(255*ul),int(255*ul)), 3)

    for pid in range(2):
        hf = gs.hit_flash[pid]
        if hf > 0.05:
            x0 = 0 if pid==0 else w_img//2
            x1 = w_img//2 if pid==0 else w_img
            overlay_f = frame.copy()
            cv2.rectangle(overlay_f, (x0,0),(x1,h_img),
                          (0,0,int(200*hf)), -1)
            cv2.addWeighted(frame, 1.0, overlay_f, hf*0.45, 0, frame)

            roi = frame[0:h_img, x0:x1]
            ks  = max(1, int(hf*12)) | 1
            frame[0:h_img, x0:x1] = cv2.GaussianBlur(roi, (ks,ks), 0)

    if ko_flash > 0.01:
        overlay_ko = frame.copy()
        ak = min(1.0, ko_flash*1.5)
        if ko_winner == 0:
            cv2.rectangle(overlay_ko, (0,0),(w_img//2,h_img),(200,180,0),-1)
            cv2.putText(frame,"P1 WINS!",(w_img//4-100,h_img//2),
                        cv2.FONT_HERSHEY_DUPLEX, 2.0,(0,240,255),4)
        elif ko_winner == 1:
            cv2.rectangle(overlay_ko,(w_img//2,0),(w_img,h_img),(0,0,180),-1)
            cv2.putText(frame,"P2 WINS!",(w_img*3//4-100,h_img//2),
                        cv2.FONT_HERSHEY_DUPLEX, 2.0,(80,80,255),4)
        cv2.addWeighted(frame, 1.0, overlay_ko, ak*0.35, 0, frame)

    cv2.putText(frame, "Open=charge | Fist=FIRE | Shield=2fingers",
                (w_img//2-200, h_img-12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (80,80,120), 1)

WAND_SHAPES = ['circle', 'star5', 'triangle', 'square', 'hexagon', 'star6', 'spiral']
