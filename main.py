import cv2
import mediapipe as mp
import numpy as np
import time
import math
from collections import deque

from ui import show_selection_ui
from core import (
    hsv_to_rgb, get_rainbow_color, darken_color, lighten_color,
    draw_thick_rope, draw_electric_arc, draw_neon_joint,
    add_sparkle, update_sparkles,
    is_fist, is_open_hand, palms_facing,
    get_palm_center, get_palm_radius, is_index_pointing,
)
from modes.music_mode     import MusicSystem, draw_music_overlay
from modes.fire_mode      import FireSystem, draw_fire
from modes.repulsor_mode  import RepulsorSystem, draw_repulsor
from modes.earth_mode     import EarthGlobe, draw_earth
from modes.energy_mode    import EnergySystem, draw_energy_effects, draw_energy_bolt
from modes.airpaint_mode  import AirPaintSystem, draw_airpaint_overlay, bake_stroke_to_canvas
from modes.strange_mode   import StrangeRing, draw_strange_ring, strange_ring
from modes.dragon_ball_mode  import DragonBallSystem, draw_dragonball_overlay
from modes.multiplayer_mode  import (
    PlayerBall, GameState, mp_draw_hud, draw_player_ball,
)
from modes.magic_wand_mode   import MagicWandSystem
from modes.mirror_mode        import MirrorSystem, draw_mirror_overlay

selected_mode = show_selection_ui()
if selected_mode is None:
    raise SystemExit

mp_hands = mp.solutions.hands
cap      = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT,  720)

hands = mp_hands.Hands(max_num_hands=2,
                        min_detection_confidence=0.7,
                        min_tracking_confidence=0.7)

cv2.namedWindow("ArcaneVision", cv2.WND_PROP_FULLSCREEN)
cv2.setWindowProperty("ArcaneVision", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

trail_history = {0: deque(maxlen=20), 1: deque(maxlen=20)}
sparkle_particles  = []

mode_rainbow     = (selected_mode == 'rainbow')
mode_strange     = (selected_mode == 'strange')
mode_earth       = (selected_mode == 'earth')
mode_energy      = (selected_mode == 'energy')
mode_airpaint    = (selected_mode == 'airpaint')
mode_music       = (selected_mode == 'music')
mode_fire        = (selected_mode == 'fire')
mode_repulsor    = (selected_mode == 'repulsor')
mode_dragonball  = (selected_mode == 'dragonball')
mode_multiplayer = (selected_mode == 'multiplayer')
mode_magicwand   = (selected_mode == 'magicwand')
mode_mirror      = (selected_mode == 'mirror')
dark_color       = (40, 40, 40)

FINGER_TIPS  = [4, 8, 12, 16, 20]
BRIDGE_PAIRS = [(4,4),(8,8),(12,12),(16,16),(20,20),(0,0)]

def get_color(index, total, offset=0):
    if mode_rainbow:
        return get_rainbow_color(index, total, offset)
    return dark_color

music_sys    = MusicSystem()
fire_sys     = FireSystem()
repulsor     = RepulsorSystem()
earth_globe  = EarthGlobe()
energy_sys   = EnergySystem()
paint_canvas = AirPaintSystem()

energy_ball   = DragonBallSystem()
_db_was_active = False

player_balls  = [PlayerBall(0), PlayerBall(1)]
player_scores = [0, 0]
ko_state      = [0.0, -1]
match         = GameState()
player_max_hp = 100

wand_controller = MagicWandSystem()
clone_system    = MirrorSystem()

ring_cx  = [0]
ring_cy  = [0]
ring_rad = [100]

globe_mid_prev = [None]

_last_frame_time = 0.0
MULTIPLAYER_FPS_CAP = 1 / 60

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    rgb    = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    connection_layer     = np.zeros_like(frame)
    light_layer     = np.zeros_like(frame)
    joint_layer    = np.zeros_like(frame)
    sparkle_layer = np.zeros_like(frame)
    ring_layer     = np.zeros_like(frame)
    ring_light      = np.zeros_like(frame)

    current_time  = time.time() * 80
    color_offset  = current_time % 360
    current_positions = {}
    hand_labels   = {}

    fist_hand    = None
    open_hand    = None
    ring_active  = False
    earth_active = False

    if result.multi_hand_landmarks:

        hand_labels = {}
        if result.multi_handedness:
            for hidx, hd in enumerate(result.multi_handedness):
                hand_labels[hidx] = hd.classification[0].label

        for hand_idx, hand_landmarks in enumerate(result.multi_hand_landmarks):
            pos = {}
            for i, lm in enumerate(hand_landmarks.landmark):
                x, y = int(lm.x * w), int(lm.y * h)
                pos[i] = (x, y)
                if i in FINGER_TIPS and np.random.random() > 0.9:
                    color = get_color(i, 21, color_offset + hand_idx*180)
                    add_sparkle(x, y, color)
            current_positions[hand_idx] = pos
            if hand_idx in trail_history:
                trail_history[hand_idx].append(pos.copy())

            if is_fist(pos, h, w):
                fist_hand = hand_idx
            elif is_open_hand(pos, h, w):
                open_hand = hand_idx

        earth_active = False
        if mode_earth and len(current_positions) == 2:
            pos0 = current_positions[0]
            pos1 = current_positions[1]
            if palms_facing(pos0, pos1, w):
                earth_active = True
                c0 = get_palm_center(pos0)
                c1 = get_palm_center(pos1)
                if c0 and c1:
                    mid_x    = (c0[0] + c1[0]) // 2
                    mid_y    = (c0[1] + c1[1]) // 2
                    hand_dist = math.hypot(c0[0]-c1[0], c0[1]-c1[1])
                    target_r  = int(hand_dist * 0.42)
                    target_r  = max(60, min(220, target_r))

                    if globe_mid_prev[0] is not None:
                        prev_c0, prev_c1 = globe_mid_prev[0]

                        delta_x = ((c0[0] - prev_c0[0]) + (c1[0] - prev_c1[0])) * 0.5
                        delta_y = ((c0[1] - prev_c0[1]) + (c1[1] - prev_c1[1])) * 0.5
                    else:
                        delta_x = delta_y = 0.0

                    globe_mid_prev[0] = (c0, c1)

                    earth_globe.update(True, mid_x, mid_y, target_r, delta_x, delta_y)

        if not earth_active:
            globe_mid_prev[0] = None
            earth_globe.update(False, earth_globe.cx, earth_globe.cy,
                               earth_globe.radius, 0.0, 0.0)

        if mode_strange:
            if fist_hand is not None and open_hand is not None and fist_hand != open_hand:
                ring_active = True
                open_pos = current_positions[open_hand]
                palm_c   = get_palm_center(open_pos)
                palm_r   = get_palm_radius(open_pos, h)
                if palm_c:
                    ring_cx[0]  = int(ring_cx[0]  * 0.7 + palm_c[0] * 0.3)
                    ring_cy[0]  = int(ring_cy[0]  * 0.7 + palm_c[1] * 0.3)
                    ring_rad[0] = int(ring_rad[0] * 0.7 + palm_r     * 0.3)

        if not mode_strange and not mode_earth and not mode_energy and not mode_airpaint and not mode_music and not mode_fire and not mode_repulsor and not mode_dragonball and not mode_multiplayer and not mode_magicwand and not mode_mirror:
            for hand_idx, pos in current_positions.items():
                hand_color_offset = color_offset + (hand_idx * 180)
                for conn_idx, conn in enumerate(mp_hands.HAND_CONNECTIONS):
                    s, e = conn
                    if s in pos and e in pos:
                        uid    = conn_idx + (hand_idx * 100)
                        color1 = get_color(uid,     50, hand_color_offset)
                        color2 = get_color(uid + 1, 50, hand_color_offset)
                        draw_thick_rope(connection_layer, light_layer, pos[s], pos[e],
                                        color1, color2, thickness=14)

            for hand_idx, pos in current_positions.items():
                for lm_idx, point in pos.items():
                    if lm_idx in FINGER_TIPS:
                        color = get_color(lm_idx, 21, color_offset + hand_idx*180)
                        draw_neon_joint(joint_layer, point, color, radius=12)
                    else:
                        joint_color = get_color(lm_idx + hand_idx*50, 40, color_offset)
                        draw_neon_joint(joint_layer, point, joint_color, radius=8)

            if len(current_positions) == 2:
                pos0, pos1 = current_positions[0], current_positions[1]
                for i, (a, b) in enumerate(BRIDGE_PAIRS):
                    if a in pos0 and b in pos1:
                        bridge_color = get_color(i, len(BRIDGE_PAIRS), color_offset*3)
                        draw_electric_arc(light_layer, pos0[a], pos1[b],
                                          tuple(int(c*0.3) for c in bridge_color), 1.5)
                        draw_thick_rope(connection_layer, light_layer, pos0[a], pos1[b],
                                        bridge_color, bridge_color, thickness=10)
                        mid = ((pos0[a][0]+pos1[b][0])//2, (pos0[a][1]+pos1[b][1])//2)
                        draw_neon_joint(joint_layer, mid,
                                        (255,255,255) if mode_rainbow else (60,60,60),
                                        radius=14)
                        if np.random.random() > 0.6:
                            add_sparkle(mid[0], mid[1], bridge_color)

    strange_ring.update(ring_active, ring_cx[0], ring_cy[0], ring_rad[0])
    draw_strange_ring(ring_layer, ring_light,
                      ring_cx[0], ring_cy[0], ring_rad[0], strange_ring)

    earth_layer = np.zeros_like(frame)
    earth_glow  = np.zeros_like(frame)
    if mode_earth:
        draw_earth(earth_layer, earth_glow, earth_globe)

    energy_layer = np.zeros_like(frame)
    energy_glow  = np.zeros_like(frame)
    energy_active = False

    if mode_energy:
        energy_sys.update()

        if len(current_positions) == 2:
            pos0_e = current_positions[0]
            pos1_e = current_positions[1]
            c0_e   = get_palm_center(pos0_e)
            c1_e   = get_palm_center(pos1_e)

            if c0_e and c1_e:
                energy_active = True
                hand_dist_e   = math.hypot(c0_e[0]-c1_e[0], c0_e[1]-c1_e[1])

                intensity_e   = max(0.15, min(1.0, 1.0 - hand_dist_e/550.0))
                energy_sys.intensity = intensity_e

                tip_pairs = [(4,4),(8,8),(12,12),(16,16),(20,20)]
                for t0, t1 in tip_pairs:
                    if t0 in pos0_e and t1 in pos1_e:
                        draw_energy_bolt(energy_layer, energy_glow,
                                         pos0_e[t0], pos1_e[t1],
                                         intensity_e, energy_sys.bolt_phase,
                                         h, w)

                if 0 in pos0_e and 0 in pos1_e:
                    draw_energy_bolt(energy_layer, energy_glow,
                                     pos0_e[0], pos1_e[0],
                                     intensity_e * 1.2, energy_sys.bolt_phase + 1.0,
                                     h, w)

                mid_e = ((c0_e[0]+c1_e[0])//2, (c0_e[1]+c1_e[1])//2)

            any_fist_now = False
            for hidx, pos_e in current_positions.items():
                fist_now = is_fist(pos_e, h, w)
                if fist_now: any_fist_now = True
                energy_sys.last_fist[hidx] = fist_now

            if len(current_positions) == 2:
                prev_any = any(energy_sys.last_fist.get(i, False) for i in range(2))
                for hidx, pos_e in current_positions.items():
                    fist_now = is_fist(pos_e, h, w)
                    was_fist = getattr(energy_sys, f'_prev_fist_{hidx}', False)
                    if fist_now and not was_fist and c0_e and c1_e:

                        exp_hue = int(220 + np.random.randint(0, 60))
                        def hue2bgr(hh):
                            hh = hh % 360
                            c_ = 1.0; x_ = c_*(1-abs((hh/60)%2-1))
                            if hh<60:   r_,g_,b__ = c_,x_,0
                            elif hh<120:r_,g_,b__ = x_,c_,0
                            elif hh<180:r_,g_,b__ = 0,c_,x_
                            elif hh<240:r_,g_,b__ = 0,x_,c_
                            elif hh<300:r_,g_,b__ = x_,0,c_
                            else:       r_,g_,b__ = c_,0,x_
                            return (int(b__*255), int(g_*255), int(r_*255))
                        exp_col = hue2bgr(exp_hue)

                        energy_sys.spawn_explosion(mid_e[0], mid_e[1], exp_col, n=140)

                        for wave_i in range(3):
                            energy_sys.shockwaves.append({
                                'x': mid_e[0], 'y': mid_e[1],
                                'r': 10.0 + wave_i * 25,
                                'max_r': 280.0 + wave_i * 60,
                                'life': 1.0 - wave_i * 0.15,
                                'color': exp_col,
                                'speed': 7.0 + wave_i * 2,
                            })
                    setattr(energy_sys, f'_prev_fist_{hidx}', fist_now)
        else:
            energy_sys.last_fist = {0: False, 1: False}
            for hidx in range(2):
                setattr(energy_sys, f'_prev_fist_{hidx}', False)

        draw_energy_effects(energy_layer, energy_glow, energy_sys)

    if mode_airpaint:
        paint_canvas.init_canvas(h, w)

        draw_hand_idx    = None
        control_hand_idx = None

        if len(current_positions) == 1:
            hidx  = list(current_positions.keys())[0]
            pos_d = current_positions[hidx]
            if is_fist(pos_d, h, w):
                paint_canvas.clear_canvas()
                paint_canvas.wrist_angle_prev = None
                paint_canvas.locked_draw_wrist = None
                paint_canvas.locked_draw_hand  = None
            elif is_index_pointing(pos_d):
                draw_hand_idx = hidx
                paint_canvas.locked_draw_hand = hidx
                if 0 in pos_d:
                    paint_canvas.locked_draw_wrist = pos_d[0]
                paint_canvas.update_brush_from_middle_finger(pos_d, h)
            paint_canvas.color_locked = paint_canvas.is_two_fingers_up(pos_d)

        elif len(current_positions) == 2:

            if paint_canvas.locked_draw_wrist is not None:
                lx, ly = paint_canvas.locked_draw_wrist
                best_hidx, best_dist = None, 999999
                for hidx, pos_d in current_positions.items():
                    if 0 in pos_d:
                        wx, wy = pos_d[0]
                        d = (wx-lx)**2 + (wy-ly)**2
                        if d < best_dist:
                            best_dist = d
                            best_hidx = hidx

                if best_hidx is not None:
                    draw_hand_idx = best_hidx
                    wx, wy = current_positions[best_hidx][0]
                    paint_canvas.locked_draw_wrist = (
                        int(lx * 0.6 + wx * 0.4),
                        int(ly * 0.6 + wy * 0.4)
                    )

            if draw_hand_idx is None:
                for hidx, pos_d in current_positions.items():
                    if is_index_pointing(pos_d) and not is_fist(pos_d, h, w):
                        draw_hand_idx = hidx
                        paint_canvas.locked_draw_hand = hidx
                        if 0 in pos_d:
                            paint_canvas.locked_draw_wrist = pos_d[0]
                        break

            for hidx in current_positions:
                if hidx != draw_hand_idx:
                    control_hand_idx = hidx
                    break

            if control_hand_idx is not None:
                if is_fist(current_positions[control_hand_idx], h, w):
                    paint_canvas.clear_canvas()
                    paint_canvas.wrist_angle_prev = None

            if draw_hand_idx is not None:
                paint_canvas.update_brush_from_middle_finger(
                    current_positions[draw_hand_idx], h)

            if control_hand_idx is not None:
                pos_ctrl = current_positions[control_hand_idx]
                paint_canvas.color_locked = paint_canvas.is_two_fingers_up(pos_ctrl)
                if not paint_canvas.color_locked:
                    paint_canvas.update_color_from_wrist(pos_ctrl)
                else:
                    paint_canvas.wrist_angle_prev = None
            else:
                paint_canvas.color_locked = False
                paint_canvas.wrist_angle_prev = None

        if draw_hand_idx is not None:
            pos_d = current_positions[draw_hand_idx]
            if 8 in pos_d:
                tip = pos_d[8]

                if paint_canvas.is_drawing and len(paint_canvas.current_stroke) >= 1:
                    prev = paint_canvas.current_stroke[-1]
                    bgr  = paint_canvas.get_current_bgr()
                    sz   = paint_canvas.brush_size
                    cv2.line(paint_canvas.canvas_layer, prev, tip,
                             tuple(int(c * 0.4) for c in bgr), sz + 10, cv2.LINE_AA)
                    cv2.line(paint_canvas.canvas_layer, prev, tip,
                             bgr, sz, cv2.LINE_AA)
                    cv2.line(paint_canvas.canvas_layer, prev, tip,
                             (255, 255, 255), max(1, sz // 4), cv2.LINE_AA)
                paint_canvas.current_stroke = [tip]
                paint_canvas.is_drawing = True
            else:
                paint_canvas.current_stroke = []
                paint_canvas.is_drawing = False
        else:
            paint_canvas.current_stroke = []
            paint_canvas.is_drawing = False

    music_layer = np.zeros_like(frame)
    music_glow  = np.zeros_like(frame)
    if mode_music:
        music_sys.update(current_positions)
        draw_music_overlay(music_layer, music_glow,
                           music_sys, current_positions, h, w)

    fire_layer = np.zeros_like(frame)
    fire_glow  = np.zeros_like(frame)
    if mode_fire:
        fire_sys.update(current_positions, h, w)
        draw_fire(fire_layer, fire_glow, fire_sys)

    repulsor_layer = np.zeros_like(frame)
    repulsor_glow  = np.zeros_like(frame)
    if mode_repulsor:
        repulsor.update(current_positions, h, w)
        draw_repulsor(repulsor_layer, repulsor_glow, repulsor, current_positions, h, w)

    if mode_dragonball:
        db_active = False

        if len(current_positions) == 2:
            pos0_db = current_positions[0]
            pos1_db = current_positions[1]
            c0_db   = get_palm_center(pos0_db)
            c1_db   = get_palm_center(pos1_db)

            if c0_db and c1_db:

                open0_db = is_open_hand(pos0_db, h, w)
                open1_db = is_open_hand(pos1_db, h, w)

                if open0_db and open1_db:
                    db_active = True
                    dist_db = math.hypot(c0_db[0] - c1_db[0], c0_db[1] - c1_db[1])
                    energy_ball.update(pos0_db, pos1_db, c0_db, c1_db, dist_db, h, w)
                    _db_was_active = True
                else:

                    fist0_db = is_fist(pos0_db, h, w)
                    fist1_db = is_fist(pos1_db, h, w)
                    if (fist0_db or fist1_db) and _db_was_active and energy_ball.ball_pos:
                        energy_ball.trigger_explosion()
                        _db_was_active = False
                    energy_ball.fade_out()

        else:
            if _db_was_active and energy_ball.ball_pos:
                energy_ball.trigger_explosion()
                _db_was_active = False
            energy_ball.fade_out()

        draw_dragonball_overlay(frame, energy_ball)

    if mode_multiplayer:
        now_t = time.time()
        dt    = now_t - _last_frame_time

        left_hand  = None
        right_hand = None
        for hidx, pos in current_positions.items():
            pc = get_palm_center(pos)
            if pc is None: continue
            if pc[0] < w // 2:
                left_hand  = (pos, pc)
            else:
                right_hand = (pos, pc)

        match.update(dt, current_positions, h, w)

        pb0 = player_balls[0]
        if not pb0.fired:
            if left_hand:
                lpos, lpc = left_hand
                if is_open_hand(lpos, h, w) and not match.shield[0]:
                    pb0.update_charge(lpc, h, w)
                elif is_fist(lpos, h, w) and pb0.radius > 8:
                    if match.can_fire(0):
                        pb0.fire_ball(w)
                        match.on_fire(0, 'ball')

                    if match.ult_ready[0]:
                        match.launch_ultimate(0)
                else:
                    pb0._fade()
            else:
                pb0._fade()
        else:
            pb0.update_flight(h, w)

        pb1 = player_balls[1]
        if not pb1.fired:
            if right_hand:
                rpos, rpc = right_hand
                if is_open_hand(rpos, h, w) and not match.shield[1]:
                    pb1.update_charge(rpc, h, w)
                elif is_fist(rpos, h, w) and pb1.radius > 8:
                    if match.can_fire(1):
                        pb1.fire_ball(0)
                        match.on_fire(1, 'ball')
                    if match.ult_ready[1]:
                        match.launch_ultimate(1)
                else:
                    pb1._fade()
            else:
                pb1._fade()
        else:
            pb1.update_flight(h, w)

        shield_centers = {}
        if left_hand:
            shield_centers[0] = left_hand[1]
        if right_hand:
            shield_centers[1] = right_hand[1]

        if pb0.fired and pb1.fired and pb0.check_hit(pb1):
            mid_cx = (pb0.pos[0]+pb1.pos[0])//2 if pb0.pos and pb1.pos else w//2
            mid_cy = (pb0.pos[1]+pb1.pos[1])//2 if pb0.pos and pb1.pos else h//2
            if pb0.charge >= pb1.charge:
                player_scores[0] += 1; ko_state[1] = 0
                match.apply_hit(1, 25, pb0.charge, mid_cx, mid_cy, shield_centers)
            else:
                player_scores[1] += 1; ko_state[1] = 1
                match.apply_hit(0, 25, pb1.charge, mid_cx, mid_cy, shield_centers)
            ko_state[0] = 1.0
            pb0._explode(); pb1._explode()

        SHIELD_CATCH_R = 80

        def ball_touches_shield(ball_pos, ball_r, victim_pid):
            """True فقط اگه مرکز گوی در شعاع شیلد کف دست قربانی باشه"""
            if not match.shield[victim_pid]:
                return False
            palm = shield_centers.get(victim_pid)
            if palm is None:
                return False
            dist = math.hypot(ball_pos[0] - palm[0], ball_pos[1] - palm[1])
            return dist < (SHIELD_CATCH_R + ball_r)

        if pb0.fired and pb0.pos:
            bpos = pb0.pos
            brad = max(1, int(pb0.radius))

            if ball_touches_shield(bpos, brad, 1):

                match.hp[1] = max(0, match.hp[1] - 5)
                match.shockwaves.append({
                    'x': bpos[0], 'y': bpos[1], 'r': 5.0, 'max_r': 140.0,
                    'life': 1.0, 'speed': 7.0, 'color': (200, 200, 50),
                })
                pb0._explode()

            elif bpos[0] > w*0.75 and right_hand:

                dmg = 20 + int(pb0.charge * 20)
                match.apply_hit(1, dmg, pb0.charge, bpos[0], bpos[1], None)
                player_scores[0] += 1; ko_state[1] = 0; ko_state[0] = 1.0
                pb0._explode()

            elif bpos[0] >= w - 10:

                match.hp[1] = max(0, match.hp[1] - 15)
                match.hit_flash[1] = 1.0
                match.shockwaves.append({
                    'x': w-5, 'y': bpos[1], 'r': 5.0, 'max_r': 180.0,
                    'life': 1.0, 'speed': 8.0, 'color': (0, 80, 200),
                })
                pb0._explode()
                ko_state[0] = 0.4; ko_state[1] = -1

        if pb1.fired and pb1.pos:
            bpos = pb1.pos
            brad = max(1, int(pb1.radius))

            if ball_touches_shield(bpos, brad, 0):

                match.hp[0] = max(0, match.hp[0] - 5)
                match.shockwaves.append({
                    'x': bpos[0], 'y': bpos[1], 'r': 5.0, 'max_r': 140.0,
                    'life': 1.0, 'speed': 7.0, 'color': (200, 200, 50),
                })
                pb1._explode()

            elif bpos[0] < w*0.25 and left_hand:

                dmg = 20 + int(pb1.charge * 20)
                match.apply_hit(0, dmg, pb1.charge, bpos[0], bpos[1], None)
                player_scores[1] += 1; ko_state[1] = 1; ko_state[0] = 1.0
                pb1._explode()

            elif bpos[0] <= 10:

                match.hp[0] = max(0, match.hp[0] - 15)
                match.hit_flash[0] = 1.0
                match.shockwaves.append({
                    'x': 5, 'y': bpos[1], 'r': 5.0, 'max_r': 180.0,
                    'life': 1.0, 'speed': 8.0, 'color': (0, 80, 200),
                })
                pb1._explode()
                ko_state[0] = 0.4; ko_state[1] = -1

        for pid, other_pid in [(0,1),(1,0)]:
            if match.ult_active[pid] and match.ult_life[pid] > 0.3:

                ult_dmg_base = 35

                other_ball = player_balls[other_pid]
                ball_blocks = (not other_ball.fired and
                               other_ball.radius > 15 and
                               other_ball.charge > 0.3)
                if ball_blocks:

                    ult_dmg_base = int(ult_dmg_base * (0.55 - other_ball.charge * 0.2))
                    other_ball._explode()

                shield_ok = (match.shield[other_pid] and
                             shield_centers.get(other_pid) is not None)
                if shield_ok:

                    ult_dmg_base = int(ult_dmg_base * 0.6)

                match.hp[other_pid] = max(1, match.hp[other_pid] - ult_dmg_base)
                match.hit_flash[other_pid] = 1.0
                match.knockback[other_pid] = 1.0
                match.shockwaves.append({
                    'x': w//2, 'y': h//2, 'r': 10.0, 'max_r': 350.0,
                    'life': 1.0, 'speed': 12.0, 'color': (50,180,255),
                })

                match.ult_life[pid] = 0.0

        for pid in range(2):
            if match.hp[pid] <= 0 and ko_state[0] < 0.1:

                if match.hp[0] > match.hp[1]:
                    winner = 0
                elif match.hp[1] > match.hp[0]:
                    winner = 1
                else:
                    winner = 1 - pid
                player_scores[winner] += 1
                ko_state[1] = winner
                ko_state[0] = 1.0

                match.hp[0] = player_max_hp
                match.hp[1] = player_max_hp

        if ko_state[0] > 0:
            ko_state[0] = max(0.0, ko_state[0] - 0.02)

        for pid, hand_info in [(0, left_hand), (1, right_hand)]:
            sa = match.shield_alpha[pid]
            if sa > 0.05 and hand_info:
                _, pc_s = hand_info
                sx, sy = pc_s
                sr = int(55 + sa*20)
                s_col = tuple(int(c*sa) for c in (200,240,255))
                s_col2= tuple(int(c*sa*0.3) for c in (100,180,255))

                for ri_s in range(3):
                    cv2.circle(frame, (sx,sy), sr+ri_s*8,
                               s_col if ri_s==0 else s_col2,
                               max(1,3-ri_s), cv2.LINE_AA)

                overlay_s = frame.copy()
                cv2.circle(overlay_s, (sx,sy), sr, s_col2, -1)
                cv2.addWeighted(frame, 1.0, overlay_s, sa*0.18, 0, frame)

        draw_player_ball(frame, pb0)
        draw_player_ball(frame, pb1)
        mp_draw_hud(frame, match, player_scores, ko_state[0], int(ko_state[1]))

        _last_frame_time = now_t

    spell_layer = np.zeros_like(frame)
    spell_glow  = np.zeros_like(frame)
    if mode_magicwand:
        if current_positions:
            wand_controller.update(current_positions, h, w, hand_labels)
            wand_controller.draw_all_wands(frame, spell_glow, current_positions, w)
        else:
            wand_controller.wand_tips  = {'right': None, 'left': None}
            wand_controller.wand_glows['right'] = max(0.0, wand_controller.wand_glows['right'] - 0.08)
            wand_controller.wand_glows['left']  = max(0.0, wand_controller.wand_glows['left']  - 0.08)
        wand_controller.tick_spells(h, w)
        wand_controller.draw_spells(spell_layer, spell_glow)

    if mode_mirror:
        clone_system.push(current_positions)
        draw_mirror_overlay(frame, clone_system, current_positions, h, w, mp_hands)

    update_sparkles(sparkle_layer)

    glow_blur_heavy   = cv2.GaussianBlur(light_layer,   (51,51), 20)
    glow_blur_medium  = cv2.GaussianBlur(light_layer,   (25,25), 10)
    glow_blur_light   = cv2.GaussianBlur(light_layer,   (11,11),  3)
    rope_blur         = cv2.GaussianBlur(connection_layer,    (5,  5),  2)
    ring_glow_blur1   = cv2.GaussianBlur(ring_light,    (51,51), 22)
    ring_glow_blur2   = cv2.GaussianBlur(ring_light,    (21,21),  8)
    earth_glow_blur   = cv2.GaussianBlur(earth_glow,   (41,41), 18)
    energy_glow_blur1 = cv2.GaussianBlur(energy_glow,  (41,41), 18)
    energy_glow_blur2 = cv2.GaussianBlur(energy_glow,  (15,15),  6)

    final = frame.copy()
    final = cv2.addWeighted(final, 1.0, glow_blur_heavy,   0.15, 0)
    final = cv2.addWeighted(final, 1.0, glow_blur_medium,  0.25, 0)
    final = cv2.addWeighted(final, 1.0, glow_blur_light,   0.4,  0)
    final = cv2.addWeighted(final, 1.0, rope_blur,         0.9,  0)
    final = cv2.addWeighted(final, 1.0, connection_layer,        1.0,  0)
    final = cv2.addWeighted(final, 1.0, joint_layer,       1.0,  0)
    final = cv2.addWeighted(final, 1.0, sparkle_layer,    1.0,  0)
    final = cv2.addWeighted(final, 1.0, ring_glow_blur1,   0.9,  0)
    final = cv2.addWeighted(final, 1.0, ring_glow_blur2,   0.7,  0)
    final = cv2.addWeighted(final, 1.0, ring_layer,        1.0,  0)
    final = cv2.addWeighted(final, 1.0, earth_glow_blur,   0.8,  0)
    final = cv2.addWeighted(final, 1.0, earth_layer,       1.0,  0)
    final = cv2.addWeighted(final, 1.0, energy_glow_blur1, 0.85, 0)
    final = cv2.addWeighted(final, 1.0, energy_glow_blur2, 0.6,  0)
    final = cv2.addWeighted(final, 1.0, energy_layer,      1.0,  0)

    if mode_airpaint:
        draw_airpaint_overlay(final, paint_canvas)

    if mode_magicwand:
        wand_glow_blur1 = cv2.GaussianBlur(spell_glow, (41,41), 16)
        wand_glow_blur2 = cv2.GaussianBlur(spell_glow, (15,15),  5)
        final = cv2.addWeighted(final, 1.0, wand_glow_blur1, 0.85, 0)
        final = cv2.addWeighted(final, 1.0, wand_glow_blur2, 0.55, 0)
        final = cv2.addWeighted(final, 1.0, spell_layer,      1.0,  0)

    if mode_music:
        music_glow_blur = cv2.GaussianBlur(music_glow, (21,21), 8)
        final = cv2.addWeighted(final, 1.0, music_glow_blur, 0.7, 0)
        final = cv2.addWeighted(final, 1.0, music_layer,     1.0, 0)

    if mode_fire:
        fire_glow_blur1 = cv2.GaussianBlur(fire_glow, (45,45), 18)
        fire_glow_blur2 = cv2.GaussianBlur(fire_glow, (15,15),  6)
        final = cv2.addWeighted(final, 1.0, fire_glow_blur1, 0.85, 0)
        final = cv2.addWeighted(final, 1.0, fire_glow_blur2, 0.6,  0)
        final = cv2.addWeighted(final, 1.0, fire_layer,      1.0,  0)

    if mode_repulsor:
        rep_glow_blur1 = cv2.GaussianBlur(repulsor_glow, (45,45), 18)
        rep_glow_blur2 = cv2.GaussianBlur(repulsor_glow, (17,17),  7)
        final = cv2.addWeighted(final, 1.0, rep_glow_blur1, 0.9,  0)
        final = cv2.addWeighted(final, 1.0, rep_glow_blur2, 0.65, 0)
        final = cv2.addWeighted(final, 1.0, repulsor_layer,      1.0,  0)

    if mode_strange:
        mode_text  = "Strange Mode";   mode_color = (30,160,255)
    elif mode_rainbow:
        mode_text  = "Rainbow Mode";   mode_color = (0,200,255)
    elif mode_earth:
        mode_text  = "Earth Mode";     mode_color = (60,180,80)
    elif mode_energy:
        mode_text  = "Energy Mode";    mode_color = (200,100,255)
    elif mode_airpaint:
        mode_text  = "Air Paint Mode"; mode_color = (180,80,255)
    elif mode_music:
        mode_text  = "Music Mode";     mode_color = (0,220,120)
    elif mode_fire:
        mode_text  = "Fire Mode";      mode_color = (0,100,255)
    elif mode_repulsor:
        mode_text  = "Repulsor Mode";  mode_color = (255,200,50)
    elif mode_dragonball:
        mode_text  = "Dragon Ball Mode"; mode_color = (255,220,50)
    elif mode_multiplayer:
        mode_text  = "Multiplayer Mode"; mode_color = (180,100,255)
    elif mode_magicwand:
        mode_text  = "Magic Wand Mode";  mode_color = (220,120,255)
    elif mode_mirror:
        mode_text  = "Mirror Mode";      mode_color = (100,220,255)
    else:
        mode_text  = "Dark Mode";      mode_color = (150,150,200)

    cv2.putText(final, mode_text, (20,40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, mode_color, 2, cv2.LINE_AA)

    if mode_repulsor:
        charges = [rs.charge for rs in repulsor.hands.values() if rs.charge > 0.02]
        if charges:
            max_c = max(charges)
            status = "OVERCHARGE — FIRE!" if max_c >= 0.98 else f"Charging: {int(max_c*100)}%"
            col_s  = (0,50,255) if max_c >= 0.98 else (50,200,255)
            cv2.putText(final, status, (w//2-130, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, col_s, 2, cv2.LINE_AA)
        else:
            cv2.putText(final, "Open palm = charge  |  Fist = FIRE",
                        (w//2-185, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (100,150,200), 1, cv2.LINE_AA)

    if mode_fire:
        n_open = len(fire_sys.palm_centers)
        if n_open > 0:
            avg_i = sum(fire_sys.intensities.values()) / max(1, len(fire_sys.intensities))
            cv2.putText(final, f"Intensity: {int(avg_i*100)}%  |  Open hand = Fire",
                        (w//2-180, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.72, (0,120,255), 2, cv2.LINE_AA)
        else:
            cv2.putText(final, "Open your hand to summon fire", (w//2-175, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,80,200), 1, cv2.LINE_AA)

    if mode_music:
        if len(music_sys.active_notes) > 0:
            names = [v["note"] for v in music_sys.active_notes.values()]
            cv2.putText(final, "* " + " + ".join(names), (w//2-120, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0,255,140), 2, cv2.LINE_AA)
        else:
            cv2.putText(final, "Bend fingers to play notes", (w//2-165, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,150,80), 1, cv2.LINE_AA)

    if mode_dragonball:
        if energy_ball.ball_pos:
            charge_pct = int(energy_ball.charge * 100)
            radius_txt = int(energy_ball.ball_radius)
            col_db = (int(50 + 205 * energy_ball.charge), 220, 255)
            cv2.putText(final, f"Energy: {charge_pct}%  |  Radius: {radius_txt}px",
                        (w//2 - 160, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, col_db, 2, cv2.LINE_AA)
        elif energy_ball.shockwaves or energy_ball.particles:
            cv2.putText(final, "KAMEHAMEHA!!",
                        (w//2 - 140, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 240, 80), 3, cv2.LINE_AA)
        else:
            cv2.putText(final, "Both palms open = charge  |  Fist = RELEASE",
                        (w//2 - 210, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.68, (80, 180, 255), 1, cv2.LINE_AA)

    if mode_magicwand:
        alive_count = sum(1 for sp in wand_controller.spells if sp.state == 'alive')
        idle_count  = sum(1 for sp in wand_controller.spells if sp.state == 'idle')
        if alive_count > 0:
            cv2.putText(final, f"✨ {alive_count} alive  |  right wand = kill",
                        (w//2 - 195, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.72, (80, 200, 255), 2, cv2.LINE_AA)
        elif idle_count > 0:
            cv2.putText(final, "Left wand = activate (touch shapes)",
                        (w//2 - 185, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 210, 80), 1, cv2.LINE_AA)
        else:
            cv2.putText(final, "Left: swipe=draw / touch=activate+kill   Right: kill",
                        (w//2 - 265, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.60, (200, 180, 100), 1, cv2.LINE_AA)

    cv2.imshow("ArcaneVision", final)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()