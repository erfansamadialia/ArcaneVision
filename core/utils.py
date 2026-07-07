import cv2
import numpy as np
import math

def hsv_to_rgb(h, s, v):
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c
    if h < 60:    r, g, b = c, x, 0
    elif h < 120: r, g, b = x, c, 0
    elif h < 180: r, g, b = 0, c, x
    elif h < 240: r, g, b = 0, x, c
    elif h < 300: r, g, b = x, 0, c
    else:         r, g, b = c, 0, x
    return (int((r+m)*255), int((g+m)*255), int((b+m)*255))

def get_rainbow_color(index, total, offset=0):
    hue = ((index / total) * 360 + offset) % 360
    return hsv_to_rgb(hue, 1.0, 1.0)

def darken_color(color, factor=0.5):
    return tuple(int(c * factor) for c in color)

def lighten_color(color, factor=1.3):
    return tuple(min(255, int(c * factor)) for c in color)

def draw_thick_rope(base_layer, light_layer, p1, p2, color1, color2,
                    thickness=16, rainbow=False):
    if p1 == p2:
        return
    outer_thick = thickness
    mid_thick   = int(thickness * 0.7)
    inner_thick = int(thickness * 0.35)
    core_thick  = int(thickness * 0.15)

    dark1  = darken_color(color1, 0.4)
    dark2  = darken_color(color2, 0.4)
    light1 = lighten_color(color1, 1.4)
    light2 = lighten_color(color2, 1.4)

    for i, t in enumerate([0, 0.5, 1]):
        color  = dark1 if t < 0.5 else dark2
        offset = (i - 1) * 2
        cv2.line(base_layer, (p1[0]+offset, p1[1]+offset),
                 (p2[0]+offset, p2[1]+offset), color, outer_thick, cv2.LINE_AA)

    steps = 3
    for i in range(steps):
        t = i / (steps - 1)
        r = int(color1[0]*(1-t) + color2[0]*t)
        g = int(color1[1]*(1-t) + color2[1]*t)
        b = int(color1[2]*(1-t) + color2[2]*t)
        for off in range(-2, 3, 2):
            alpha = 1 - abs(off) * 0.15
            cv2.line(base_layer, (p1[0]+off, p1[1]), (p2[0]+off, p2[1]),
                     (int(r*alpha), int(g*alpha), int(b*alpha)),
                     mid_thick, cv2.LINE_AA)

    for i in range(steps):
        t = i / (steps - 1)
        r = int(light1[0]*(1-t) + light2[0]*t)
        g = int(light1[1]*(1-t) + light2[1]*t)
        b = int(light1[2]*(1-t) + light2[2]*t)
        cv2.line(base_layer, p1, p2, (r, g, b), inner_thick, cv2.LINE_AA)

    cv2.line(base_layer, p1, p2,
             (255, 255, 255),
             core_thick, cv2.LINE_AA)

    glow_avg   = tuple((color1[i]+color2[i])//2 for i in range(3))
    glow_color = tuple(int(c * 0.6) for c in glow_avg)
    cv2.line(light_layer, p1, p2, glow_color, thickness + 8, cv2.LINE_AA)

def draw_electric_arc(overlay, p1, p2, color, intensity=1.0):
    if p1 == p2:
        return
    points  = [p1]
    segments = 5
    for i in range(1, segments):
        t      = i / segments
        base_x = int(p1[0] + (p2[0]-p1[0]) * t)
        base_y = int(p1[1] + (p2[1]-p1[1]) * t)
        offset = int(15 * intensity * (1 - abs(2*t - 1)))
        if offset > 0:
            base_x += np.random.randint(-offset, offset)
            base_y += np.random.randint(-offset, offset)
        points.append((base_x, base_y))
    points.append(p2)
    for i in range(len(points)-1):
        thick = max(1, int(6 * intensity * (1 - abs(2*(i/segments) - 1))))
        cv2.line(overlay, points[i], points[i+1], color, thick)

def draw_neon_joint(overlay, center, color, radius=12, rainbow=False):
    if radius <= 0:
        return
    cv2.circle(overlay, center, radius+4, darken_color(color, 0.3), -1)
    cv2.circle(overlay, center, radius, color, -1)
    cv2.circle(overlay, (center[0]-3, center[1]-3), radius//2,
               lighten_color(color, 1.5), -1)
    cv2.circle(overlay, center, max(2, radius//4),
               (255, 255, 255), -1)

_sparkle_particles = []

def add_sparkle(x, y, color):
    for _ in range(2):
        angle = np.random.uniform(0, 2*np.pi)
        speed = np.random.uniform(2, 5)
        _sparkle_particles.append({
            'x': float(x), 'y': float(y),
            'vx': np.cos(angle)*speed,
            'vy': np.sin(angle)*speed,
            'life': 1.0,
            'color': color,
            'size': np.random.randint(3, 6)
        })

def update_sparkles(overlay):
    global _sparkle_particles
    alive = []
    h, w  = overlay.shape[:2]
    for p in _sparkle_particles:
        p['x'] += p['vx']
        p['y'] += p['vy']
        p['life'] -= 0.025
        px, py = int(p['x']), int(p['y'])
        if 0 <= px < w and 0 <= py < h and p['life'] > 0:
            sz    = max(1, int(p['size'] * p['life']))
            color = tuple(int(c * p['life']) for c in p['color'])
            cv2.circle(overlay, (px, py), sz, color, -1)
            alive.append(p)
    _sparkle_particles = alive

def hsv_hex(h, s, v):
    r, g, b = hsv_to_rgb(h, s, v)
    return f"#{r:02x}{g:02x}{b:02x}"