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

def project_sphere(lng_deg, lat_deg, rot_y, rot_x, cx, cy, r):
    """تبدیل مختصات کروی به پیکسل با چرخش کامل روی هر دو محور"""
    lng = math.radians(lng_deg + rot_y)
    lat = math.radians(lat_deg)

    x3 = math.cos(lat) * math.sin(lng)
    y3 = math.sin(lat)
    z3 = math.cos(lat) * math.cos(lng)

    rx = math.radians(rot_x)
    cos_rx = math.cos(rx)
    sin_rx = math.sin(rx)
    y3_new =  y3 * cos_rx - z3 * sin_rx
    z3_new =  y3 * sin_rx + z3 * cos_rx

    sx = int(cx + r * x3)
    sy = int(cy - r * y3_new)
    visible = z3_new > -0.1
    return sx, sy, z3_new, visible

class EarthGlobe:
    def __init__(self):
        self.alpha       = 0.0
        self.rot_y       = 0.0
        self.rot_x       = 0.0
        self.auto_spin   = 0.18
        self.radius      = 120
        self.cx          = 0
        self.cy          = 0
        self.atm_angle   = 0.0
        self.cloud_angle = 0.0

        self.vel_y       = 0.0
        self.vel_x       = 0.0

    def update(self, active, cx, cy, target_radius, delta_x, delta_y):
        target_alpha = 1.0 if active else 0.0
        fade_speed   = 0.07 if active else 0.35
        self.alpha  += (target_alpha - self.alpha) * fade_speed

        if self.alpha > 0.01:
            self.cx     = int(self.cx     * 0.82 + cx            * 0.18) if self.cx else cx
            self.cy     = int(self.cy     * 0.82 + cy            * 0.18) if self.cy else cy
            self.radius = int(self.radius * 0.82 + target_radius * 0.18)
            self.atm_angle   = (self.atm_angle   + 0.4) % 360
            self.cloud_angle = (self.cloud_angle  + 0.7) % 360

            if active:
                self.vel_y += delta_x * 0.65
                self.vel_x += delta_y * 0.65
                self.vel_y = max(-14.0, min(14.0, self.vel_y))
                self.vel_x = max(-14.0, min(14.0, self.vel_x))

            self.rot_y += self.vel_y + self.auto_spin
            self.rot_x += self.vel_x

            friction = 0.88 if active else 0.92
            self.vel_y *= friction
            self.vel_x *= friction

            self.rot_y = self.rot_y % 360
            self.rot_x = self.rot_x % 360

def draw_earth(layer, light_layer, globe: EarthGlobe):
    alpha = globe.alpha
    if alpha < 0.01:
        return

    cx, cy, r = globe.cx, globe.cy, globe.radius
    rot_y = globe.rot_y
    rot_x = globe.rot_x
    h_img, w_img = layer.shape[:2]

    atm_r = int(r * 1.25)
    overlay_atm = layer.copy()
    cv2.circle(overlay_atm, (cx, cy), atm_r,
               (int(180*alpha), int(100*alpha), int(20*alpha)), -1)
    cv2.addWeighted(layer, 1.0, overlay_atm, 0.0, 0, layer)
    cv2.circle(light_layer, (cx, cy), atm_r,
               (int(120*alpha), int(60*alpha), int(10*alpha)),
               int(20 * alpha))

    ocean_color = (int(139*alpha), int(69*alpha), int(19*alpha))
    cv2.circle(layer, (cx, cy), r, ocean_color, -1)

    grid_color = (int(100*alpha), int(50*alpha), int(15*alpha))

    for lat_deg in range(-75, 90, 15):
        lat = math.radians(lat_deg)
        cy_lat = int(cy - r * math.sin(lat))
        rx_lat = int(r * math.cos(lat))
        if rx_lat > 2 and 0 < cy_lat < h_img:
            cv2.ellipse(layer, (cx, cy_lat), (rx_lat, max(1, int(rx_lat*0.08))),
                        0, 0, 360, grid_color, 1, cv2.LINE_AA)

    for lng_offset in range(0, 360, 20):
        pts_front = []
        for lat_deg in range(-90, 91, 5):
            sx, sy, z3, vis = project_sphere(lng_offset, lat_deg, rot_y, rot_x, cx, cy, r)
            if vis and 0 <= sx < w_img and 0 <= sy < h_img:
                pts_front.append((sx, sy))
        if len(pts_front) >= 2:
            for i in range(len(pts_front)-1):
                cv2.line(layer, pts_front[i], pts_front[i+1], grid_color, 1, cv2.LINE_AA)

    land_colors = {
        'north_america': (int(60*alpha),  int(120*alpha), int(40*alpha)),
        'south_america': (int(45*alpha),  int(130*alpha), int(35*alpha)),
        'europe':        (int(55*alpha),  int(115*alpha), int(38*alpha)),
        'africa':        (int(50*alpha),  int(125*alpha), int(30*alpha)),
        'asia':          (int(58*alpha),  int(118*alpha), int(42*alpha)),
        'australia':     (int(48*alpha),  int(112*alpha), int(36*alpha)),
        'antarctica':    (int(200*alpha), int(200*alpha), int(200*alpha)),
    }

    for cont_name, coords in CONTINENTS.items():
        poly_pts = []
        all_visible = True
        for lng_deg, lat_deg in coords:
            sx, sy, z3, vis = project_sphere(lng_deg, lat_deg, rot_y, rot_x, cx, cy, r)
            poly_pts.append((sx, sy))
            if not vis:
                all_visible = False

        vis_count = sum(1 for lg, lt in coords
                        if project_sphere(lg, lt, rot_y, rot_x, cx, cy, r)[3])
        if vis_count < len(coords) * 0.55:
            continue

        color = land_colors.get(cont_name, (int(55*alpha), int(120*alpha), int(38*alpha)))
        pts_arr = np.array(poly_pts, dtype=np.int32)

        mask = np.zeros(layer.shape[:2], dtype=np.uint8)
        cv2.circle(mask, (cx, cy), r-1, 255, -1)
        tmp = np.zeros_like(layer)
        cv2.fillPoly(tmp, [pts_arr], color)
        tmp = cv2.bitwise_and(tmp, tmp, mask=mask)
        cv2.addWeighted(layer, 1.0, tmp, 1.0, 0, layer)

    cloud_color = (int(220*alpha), int(220*alpha), int(220*alpha))
    for c_lng in range(0, 360, 45):
        for c_lat in [-30, 0, 30, 55]:
            sx, sy, z3, vis = project_sphere(
                c_lng + globe.cloud_angle, c_lat, rot_y, rot_x, cx, cy, r)
            if vis and 0 < sx < w_img and 0 < sy < h_img:
                cr_ = max(4, int(18 * alpha * max(0, z3)))
                cv2.ellipse(layer, (sx, sy), (cr_, max(1, cr_//3)),
                            0, 0, 360, cloud_color, -1, cv2.LINE_AA)

    hl_x = cx - int(r * 0.35)
    hl_y = cy - int(r * 0.35)
    hl_r = int(r * 0.3)
    overlay_hl = layer.copy()
    cv2.circle(overlay_hl, (hl_x, hl_y), hl_r,
               (int(255*alpha), int(255*alpha), int(255*alpha)), -1)
    cv2.addWeighted(layer, 1.0, overlay_hl, 0.12 * alpha, 0, layer)

    cv2.circle(layer, (cx, cy), r,
               (int(200*alpha), int(120*alpha), int(30*alpha)), 2, cv2.LINE_AA)
    cv2.circle(layer, (cx, cy), r+3,
               (int(150*alpha), int(80*alpha), int(20*alpha)), 1, cv2.LINE_AA)

    cv2.circle(light_layer, (cx, cy), r+15,
               (int(100*alpha), int(50*alpha), int(10*alpha)),
               int(12 * alpha))

earth_globe = EarthGlobe()

globe_mid_prev   = [None]
globe_dist_prev  = [None]

earth_globe = EarthGlobe()

globe_mid_prev   = [None]
globe_dist_prev  = [None]
