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

class AirPaintSystem:
    def __init__(self):
        self.strokes       = []
        self.current_stroke= []
        self.color_hue     = 0
        self.brush_size    = 8
        self.is_drawing    = False
        self.canvas_layer  = None
        self.wrist_angle_prev = None
        self.color_smooth  = 0.0
        self.wheel_angle   = 0.0
        self.color_locked  = False
        self.locked_draw_hand = None
        self.locked_draw_wrist = None

    def init_canvas(self, h, w):
        if self.canvas_layer is None:
            self.canvas_layer = np.zeros((h, w, 3), dtype=np.uint8)

    def get_current_bgr(self):
        r, g, b = hsv_to_rgb(self.color_hue % 360, 1.0, 1.0)
        return (b, g, r)

    def get_wrist_angle(self, pos):
        """زاویه مچ دست (landmark 0 → 9)"""
        if 0 not in pos or 9 not in pos:
            return None
        dx = pos[9][0] - pos[0][0]
        dy = pos[9][1] - pos[0][1]
        return math.degrees(math.atan2(dy, dx))

    def is_two_fingers_up(self, pos):
        """اشاره + وسط هر دو بالا = قفل رنگ"""
        idx_up = 8 in pos and 5 in pos and pos[8][1] < pos[5][1] - 15
        mid_up = 12 in pos and 9 in pos and pos[12][1] < pos[9][1] - 15
        ring_down = 16 in pos and 13 in pos and pos[16][1] > pos[13][1]
        return idx_up and mid_up and ring_down

    def update_color_from_wrist(self, pos_control):
        """چرخش مچ دست کنترل → تغییر رنگ (فقط اگه قفل نباشه)"""
        if self.color_locked:
            self.wrist_angle_prev = None
            return
        angle = self.get_wrist_angle(pos_control)
        if angle is None:
            self.wrist_angle_prev = None
            return
        if self.wrist_angle_prev is not None:
            delta = angle - self.wrist_angle_prev

            if delta > 180:  delta -= 360
            if delta < -180: delta += 360

            if abs(delta) < 45:
                self.color_hue = (self.color_hue + delta * 2.5) % 360
        self.wrist_angle_prev = angle

    def update_brush_from_middle_finger(self, pos_draw, h_img):
        """فاصله نوک انگشت وسط از مچ → ضخامت قلم"""
        if 12 not in pos_draw or 0 not in pos_draw:
            return
        tip_y   = pos_draw[12][1]
        wrist_y = pos_draw[0][1]
        dist    = wrist_y - tip_y
        rel     = max(0.0, min(1.0, (dist - 20) / 180.0))
        new_size = max(3, min(30, int(3 + rel * 27)))
        self.brush_size = int(self.brush_size * 0.75 + new_size * 0.25)

    def add_point(self, pt):
        self.current_stroke.append(pt)

    def end_stroke(self):
        if len(self.current_stroke) > 1:
            self.strokes.append({
                'pts':  self.current_stroke.copy(),
                'hue':  self.color_hue,
                'size': self.brush_size,
            })
        self.current_stroke = []

    def clear_canvas(self):
        if self.canvas_layer is not None:
            self.canvas_layer[:] = 0
        self.strokes = []
        self.current_stroke = []

paint_canvas = AirPaintSystem()

def is_index_pointing(pos):
    """انگشت اشاره بالا = حالت نقاشی — ساده و مطمئن"""
    if 8 not in pos or 6 not in pos or 5 not in pos:
        return False
    return pos[8][1] < pos[6][1] and pos[8][1] < pos[5][1]

def draw_airpaint_overlay(frame, ap: AirPaintSystem):
    """رسم نقاشی روی فریم + UI گردونه رنگ"""
    h_img, w_img = frame.shape[:2]

    if ap.canvas_layer is not None:
        mask = np.any(ap.canvas_layer > 0, axis=2)
        frame[mask] = cv2.addWeighted(
            frame, 0.15, ap.canvas_layer, 0.85, 0)[mask]

    pts = ap.current_stroke
    bgr = ap.get_current_bgr()
    if len(pts) >= 2:
        p1, p2 = pts[-2], pts[-1]

        cv2.line(frame, p1, p2,
                 tuple(int(c*0.35) for c in bgr),
                 ap.brush_size + 12, cv2.LINE_AA)

        cv2.line(frame, p1, p2, bgr, ap.brush_size, cv2.LINE_AA)

        cv2.line(frame, p1, p2, (255,255,255),
                 max(1, ap.brush_size//4), cv2.LINE_AA)

    if len(pts) >= 1:
        cx_tip, cy_tip = pts[-1]
        cv2.circle(frame, (cx_tip, cy_tip),
                   ap.brush_size//2 + 4,
                   tuple(int(c*0.5) for c in bgr), 2, cv2.LINE_AA)
        cv2.circle(frame, (cx_tip, cy_tip), 3, (255,255,255), -1)

    cx_w, cy_w = w_img - 80, 80
    wheel_r = 45
    n_seg = 72
    for i in range(n_seg):
        a1 = math.radians(i * (360/n_seg))
        a2 = math.radians((i+1) * (360/n_seg))
        hue_i = int(i * (360/n_seg))
        r_, g_, b_ = hsv_to_rgb(hue_i, 1.0, 1.0)
        col_seg = (b_, g_, r_)
        x1_w = int(cx_w + wheel_r * math.cos(a1))
        y1_w = int(cy_w + wheel_r * math.sin(a1))
        x2_w = int(cx_w + wheel_r * math.cos(a2))
        y2_w = int(cy_w + wheel_r * math.sin(a2))
        cv2.line(frame, (x1_w, y1_w), (x2_w, y2_w), col_seg, 5, cv2.LINE_AA)

    cur_hue_rad = math.radians(ap.color_hue)
    ind_x = int(cx_w + (wheel_r+8) * math.cos(cur_hue_rad))
    ind_y = int(cy_w + (wheel_r+8) * math.sin(cur_hue_rad))
    cv2.circle(frame, (ind_x, ind_y), 6, (255,255,255), -1)
    cv2.circle(frame, (ind_x, ind_y), 8, (0,0,0), 2)

    bgr_cur = ap.get_current_bgr()
    cv2.circle(frame, (cx_w, cy_w), 22, bgr_cur, -1)
    cv2.circle(frame, (cx_w, cy_w), 22, (255,255,255), 2)

    bar_x, bar_y = 30, 50
    bar_h = 150
    bar_w = 18

    cv2.rectangle(frame, (bar_x, bar_y), (bar_x+bar_w, bar_y+bar_h),
                  (30,30,30), -1)
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x+bar_w, bar_y+bar_h),
                  (100,100,100), 1)

    fill_h = int((ap.brush_size / 30) * bar_h)
    cv2.rectangle(frame,
                  (bar_x, bar_y + bar_h - fill_h),
                  (bar_x+bar_w, bar_y+bar_h),
                  bgr_cur, -1)
    cv2.putText(frame, f"{ap.brush_size}px",
                (bar_x - 2, bar_y + bar_h + 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200,200,200), 1, cv2.LINE_AA)
    cv2.putText(frame, "SIZE",
                (bar_x, bar_y - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180,180,180), 1, cv2.LINE_AA)

    guides = [
        "✍ اشاره = نقاشی",
        "↺ مچ دست چپ = رنگ",
        "✌ دو انگشت = قفل رنگ",
        "↕ انگشت وسط = ضخامت",
        "✊ مشت = پاک کردن",
    ]
    for gi, gtxt in enumerate(guides):
        cv2.putText(frame, gtxt,
                    (w_img//2 - 130, h_img - 110 + gi*22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.46,
                    (180, 120, 255), 1, cv2.LINE_AA)

    if ap.color_locked:
        lock_col = ap.get_current_bgr()
        cv2.putText(frame, "LOCK", (cx_w - 18, cy_w + wheel_r + 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (255, 255, 255), 2, cv2.LINE_AA)
        cv2.circle(frame, (cx_w, cy_w), wheel_r + 5,
                   lock_col, 3, cv2.LINE_AA)

def bake_stroke_to_canvas(ap: AirPaintSystem, stroke):
    """رسم stroke روی canvas دائمی"""
    if ap.canvas_layer is None:
        return
    pts  = stroke['pts']
    hue  = stroke['hue']
    size = stroke['size']
    r_, g_, b_ = hsv_to_rgb(hue % 360, 1.0, 1.0)
    bgr = (b_, g_, r_)
    for i in range(len(pts)-1):

        cv2.line(ap.canvas_layer, pts[i], pts[i+1],
                 tuple(int(c*0.35) for c in bgr),
                 size + 12, cv2.LINE_AA)

        cv2.line(ap.canvas_layer, pts[i], pts[i+1], bgr, size, cv2.LINE_AA)

        cv2.line(ap.canvas_layer, pts[i], pts[i+1],
                 (255,255,255), max(1, size//4), cv2.LINE_AA)
