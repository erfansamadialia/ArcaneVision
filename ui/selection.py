import numpy as np
import time
import tkinter as tk
from tkinter import Canvas
from collections import deque
import math

def show_selection_ui():
    """پنجره انتخاب مود — مقدار برگشتی: نام مود انتخاب‌شده یا None"""
    selected_mode = [None]

    root = tk.Tk()
    root.title("ArcaneVision — Hand FX")
    root.geometry("1300x640")
    root.resizable(False, False)
    root.configure(bg="#0a0a0f")

    W, H = 1300, 640
    anim_angle = [0.0]
    gold_angle = [0.0]

    particles = []
    for _ in range(25):
        particles.append({
            'x': np.random.uniform(0, W),
            'y': np.random.uniform(0, H),
            'vx': np.random.uniform(-0.4, 0.4),
            'vy': np.random.uniform(-0.6, -0.1),
            'r':  np.random.uniform(1, 3),
            'hue': np.random.randint(0, 360)
        })

    gold_sparks = []
    for _ in range(10):
        gold_sparks.append({
            'angle': np.random.uniform(0, 360),
            'r':     np.random.uniform(44, 56),
            'speed': np.random.uniform(0.8, 2.2) * np.random.choice([-1, 1]),
            'size':  np.random.uniform(1.5, 3.5),
            'hue':   np.random.uniform(30, 55),
        })

    canvas = Canvas(root, width=W, height=H, bg="#0a0a0f",
                    highlightthickness=0, bd=0)
    canvas.pack(fill="both", expand=True)

    hover = {k: False for k in ('rainbow','black','strange','earth','energy',
                                 'airpaint','music','fire','repulsor','dragonball',
                                 'multiplayer','magicwand','mirror')}

    _R1Y = 175; _R2Y = 310; _BW = 170; _BH = 105
    BTN = {
        'rainbow': (  10, 175, 170, 105),
        'black': ( 195, 175, 170, 105),
        'strange': ( 380, 175, 170, 105),
        'earth': ( 565, 175, 170, 105),
        'energy': ( 750, 175, 170, 105),
        'airpaint': ( 935, 175, 170, 105),
        'music': (1120, 175, 170, 105),
        'fire': (  90, 310, 170, 105),
        'repulsor': ( 280, 310, 170, 105),
        'dragonball': ( 470, 310, 170, 105),
        'multiplayer': ( 660, 310, 170, 105),
        'magicwand': ( 850, 310, 170, 105),
        'mirror': (1040, 310, 170, 105),
    }

    def in_btn(mx, my, key):
        x, y, w, h = BTN[key]
        return x <= mx <= x+w and y <= my <= y+h

    def hsv_hex(h, s, v):
        h = h % 360
        c = v * s
        x = c * (1 - abs((h / 60) % 2 - 1))
        m = v - c
        if h < 60:    r, g, b = c, x, 0
        elif h < 120: r, g, b = x, c, 0
        elif h < 180: r, g, b = 0, c, x
        elif h < 240: r, g, b = 0, x, c
        elif h < 300: r, g, b = x, 0, c
        else:         r, g, b = c, 0, x
        return f"#{int((r+m)*255):02x}{int((g+m)*255):02x}{int((b+m)*255):02x}"

    def draw_btn(bx, by, bw, bh, hov, draw_fn):
        sc = 1.06 if hov else 1.0
        pw, ph = int(bw*sc), int(bh*sc)
        ox = bx + (bw-pw)//2
        oy = by + (bh-ph)//2
        draw_fn(ox, oy, pw, ph, hov)
        canvas.addtag_enclosed("animated", ox-4, oy-4, ox+pw+4, oy+ph+4)

    def draw_rainbow_btn(ox, oy, pw, ph, hov):
        for si in range(24):
            ratio = si / 24
            sy1 = oy + int(ratio * ph)
            sy2 = oy + int((ratio + 1/24) * ph) + 1
            hue = (ratio * 300 + anim_angle[0] * 0.5) % 360
            col = hsv_hex(hue, 0.85, 0.78 if not hov else 0.98)
            canvas.create_rectangle(ox, sy1, ox+pw, sy2, fill=col, outline="")
        bord = hsv_hex(anim_angle[0] % 360, 1.0, 1.0)
        bsz  = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bord, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph//2-10, text="🌈  رنگی‌رنگی",
                            font=("Courier New", 14, "bold"), fill="#ffffff")
        canvas.create_text(ox+pw//2, oy+ph//2+14, text="Rainbow Mode",
                            font=("Courier New", 9), fill="#cccccc")
        canvas.create_text(ox+pw//2, oy+ph//2+30, text="طناب‌های رنگارنگ",
                            font=("Courier New", 8), fill="#999999")

    def draw_dark_btn(ox, oy, pw, ph, hov):
        t = time.time()
        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#0d0d18", outline="")
        for si in range(6):
            lx = ox + si*(pw//6) + int(math.sin(t*2+si)*7)
            canvas.create_line(lx, oy, lx, oy+ph, fill="#1e1e2e", width=2)
        bc  = "#6666aa" if not hov else "#bbbbff"
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bc, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph//2-10, text="⬜  روشن",
                            font=("Courier New", 14, "bold"), fill="#ffffff" if hov else "#ddddee")
        canvas.create_text(ox+pw//2, oy+ph//2+14, text="Dark Mode",
                            font=("Courier New", 9), fill="#ccccee" if hov else "#aaaacc")
        canvas.create_text(ox+pw//2, oy+ph//2+30, text="طناب‌های سفید",
                            font=("Courier New", 8), fill="#aaaacc" if hov else "#8888aa")

    def draw_strange_btn(ox, oy, pw, ph, hov):
        t = time.time()

        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#0f0a00", outline="")

        for si in range(8):
            ratio = si / 8
            sy1 = oy + int(ratio * ph)
            sy2 = oy + int((ratio + 1/8) * ph) + 1
            v = 0.12 + 0.06 * math.sin(t*1.5 + ratio*6)
            col = hsv_hex(42, 0.9, v)
            canvas.create_rectangle(ox, sy1, ox+pw, sy2, fill=col, outline="")

        cr  = 48
        ccx = ox + pw//2
        ccy = oy + ph//2
        n_seg = 22
        for i in range(n_seg):
            if i % 5 == 4:
                continue
            a1 = math.radians((i/n_seg)*360 + gold_angle[0])
            a2 = math.radians(((i+0.8)/n_seg)*360 + gold_angle[0])
            pts = []
            for s in range(6):
                a = a1 + (a2-a1)*s/5
                pts.append((ccx + cr*math.cos(a), ccy + cr*math.sin(a)))
            bright = 0.85 + 0.15*math.sin(t*3 + i*0.5)
            col = hsv_hex(42 + i*0.5, 1.0, bright if hov else bright*0.65)
            for j in range(len(pts)-1):
                canvas.create_line(pts[j][0], pts[j][1],
                                    pts[j+1][0], pts[j+1][1],
                                    fill=col, width=3 if hov else 2)

        cr2 = 30
        for i in range(14):
            if i % 4 == 3:
                continue
            a1 = math.radians((i/14)*360 - gold_angle[0]*1.4)
            a2 = math.radians(((i+0.75)/14)*360 - gold_angle[0]*1.4)
            x1 = ccx + cr2*math.cos(a1)
            y1 = ccy + cr2*math.sin(a1)
            x2 = ccx + cr2*math.cos(a2)
            y2 = ccy + cr2*math.sin(a2)
            col = hsv_hex(38, 0.8, 0.7 if hov else 0.45)
            canvas.create_line(x1, y1, x2, y2, fill=col, width=2)

        for gs in gold_sparks:
            gs['angle'] = (gs['angle'] + gs['speed']) % 360
            gx = ccx + gs['r'] * math.cos(math.radians(gs['angle']))
            gy = ccy + gs['r'] * math.sin(math.radians(gs['angle']))
            bright = 0.7 + 0.3*math.sin(t*4 + gs['angle'])
            col = hsv_hex(gs['hue'], 1.0, bright if hov else bright*0.55)
            sz = gs['size'] * (1.3 if hov else 1.0)
            canvas.create_oval(gx-sz, gy-sz, gx+sz, gy+sz, fill=col, outline="")

        bv  = 0.9 + 0.1*math.sin(t*3)
        bord = hsv_hex(42, 1.0, bv if hov else bv*0.5)
        bsz  = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bord, width=bsz)

        canvas.create_text(ox+pw//2, oy+ph//2-10,
                            text="✦  استرنج",
                            font=("Courier New", 14, "bold"),
                            fill="#ffd060" if hov else "#cc9a20")
        canvas.create_text(ox+pw//2, oy+ph//2+14, text="Strange Mode",
                            font=("Courier New", 9),
                            fill="#ffbb30" if hov else "#886600")
        canvas.create_text(ox+pw//2, oy+ph//2+30, text="حلقه جادویی",
                            font=("Courier New", 8),
                            fill="#cc8800" if hov else "#554400")

    def draw_earth_btn(ox, oy, pw, ph, hov):
        t = time.time()

        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#020a14", outline="")

        rng = np.random.RandomState(42)
        for _ in range(22):
            sx = ox + rng.randint(5, pw-5)
            sy = oy + rng.randint(5, ph-5)
            br = rng.uniform(0.3, 0.9)
            sc = int(br * 220)
            canvas.create_oval(sx-1, sy-1, sx+1, sy+1,
                                fill=f"#{sc:02x}{sc:02x}{sc:02x}", outline="")

        ccx = ox + pw//2
        ccy = oy + ph//2 - 5
        cr  = min(pw, ph) // 2 - 14

        gv = 0.35 + 0.1*math.sin(t*1.5) if hov else 0.18
        canvas.create_oval(ccx-cr-6, ccy-cr-6, ccx+cr+6, ccy+cr+6,
                            fill=f"#{'%02x'%int(gv*30)}{'%02x'%int(gv*80)}{'%02x'%int(gv*180)}",
                            outline="")

        ocean_v = 0.75 if hov else 0.5
        canvas.create_oval(ccx-cr, ccy-cr, ccx+cr, ccy+cr,
                            fill=hsv_hex(210, 0.85, ocean_v), outline="")

        spin = (t * 25) % 360
        for lng in range(0, 360, 30):
            a = math.radians(lng + spin)
            x_proj = math.cos(a)
            if abs(x_proj) < 0.15:
                continue
            x_screen = int(ccx + cr * math.sin(a))
            ry = int(cr * abs(math.cos(a)) * 0.3 + 2)
            col_lng = hsv_hex(210, 0.4, 0.3 if x_proj > 0 else 0.15)
            canvas.create_oval(x_screen-ry, ccy-cr, x_screen+ry, ccy+cr,
                                outline=col_lng, width=1)

        for lat_deg in range(-60, 90, 30):
            lat = math.radians(lat_deg)
            cy_lat = int(ccy - cr * math.sin(lat))
            rx_lat = int(cr * math.cos(lat))
            if rx_lat < 2:
                continue
            col_lat = hsv_hex(210, 0.3, 0.28 if hov else 0.18)
            canvas.create_oval(ccx-rx_lat, cy_lat-3, ccx+rx_lat, cy_lat+3,
                                outline=col_lat, width=1)

        continent_v = 0.65 if hov else 0.42

        _draw_continent(canvas, ccx, ccy, cr, spin,
                        [(-130,50),(-80,50),(-70,30),(-100,20),(-120,30)],
                        hsv_hex(120, 0.7, continent_v))

        _draw_continent(canvas, ccx, ccy, cr, spin,
                        [(0,60),(30,60),(40,10),(20,-35),(-10,-20),(-15,30)],
                        hsv_hex(120, 0.65, continent_v))

        _draw_continent(canvas, ccx, ccy, cr, spin,
                        [(40,70),(140,70),(145,40),(100,10),(60,10),(35,40)],
                        hsv_hex(115, 0.7, continent_v))

        _draw_continent(canvas, ccx, ccy, cr, spin,
                        [(115,-15),(155,-15),(150,-40),(120,-40)],
                        hsv_hex(118, 0.6, continent_v))

        hl_r = int(cr * 0.45)
        canvas.create_oval(ccx-cr+8, ccy-cr+8,
                            ccx-cr+8+hl_r, ccy-cr+8+hl_r,
                            fill="#ffffff" if hov else "#aaccee",
                            outline="", stipple="gray25")

        bc  = "#3399ff" if hov else "#1a4466"
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bc, width=bsz)

        canvas.create_text(ox+pw//2, oy+ph-28,
                            text="🌍  کره زمین",
                            font=("Courier New", 13, "bold"),
                            fill="#55ccff" if hov else "#2266aa")
        canvas.create_text(ox+pw//2, oy+ph-12,
                            text="Earth Mode",
                            font=("Courier New", 8),
                            fill="#3399cc" if hov else "#114455")

    def _draw_continent(canvas, ccx, ccy, cr, spin, coords_lng_lat, color):
        """رسم چندضلعی قاره روی کره با projection ساده"""
        pts = []
        for lng_deg, lat_deg in coords_lng_lat:
            lng = math.radians(lng_deg + spin)
            lat = math.radians(lat_deg)

            x_proj = math.cos(lat) * math.sin(lng)
            if math.cos(lng) < -0.1:
                return
            sx = int(ccx + cr * x_proj)
            sy = int(ccy - cr * math.sin(lat))
            pts.append((sx, sy))
        if len(pts) >= 3:
            flat = [c for p in pts for c in p]
            try:
                canvas.create_polygon(flat, fill=color, outline="", smooth=True)
            except Exception:
                pass
    def draw_energy_btn(ox, oy, pw, ph, hov):
        t = time.time()

        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#050010", outline="")

        for si in range(10):
            ratio = si / 10
            sy1 = oy + int(ratio * ph)
            sy2 = oy + int((ratio + 0.1) * ph) + 1
            h_hue = int(240 + ratio * 60) % 360
            v_val = 0.15 + ratio * 0.1
            col = hsv_hex(h_hue, 0.9, v_val if not hov else v_val * 1.6)
            canvas.create_rectangle(ox, sy1, ox+pw, sy2, fill=col, outline="")

        ccx = ox + pw//2
        ccy = oy + ph//2 - 5
        p1x, p1y = ox + 22, ccy
        p2x, p2y = ox + pw - 22, ccy

        n_bolts = 3 if hov else 2
        for bi in range(n_bolts):
            pts = [(p1x, p1y)]
            segs = 8
            for si in range(1, segs):
                tx = p1x + (p2x - p1x) * si / segs
                jitter = int(18 * math.sin(t * 4 + bi * 2.1 + si)) + np.random.randint(-8, 9)
                pts.append((int(tx), ccy + jitter))
            pts.append((p2x, p2y))

            dist_ratio = (p2x - p1x) / pw
            hue_bolt = int(200 + bi * 30 + t * 20) % 360
            bright = 0.9 if hov else 0.65
            col_b = hsv_hex(hue_bolt, 1.0, bright)
            for j in range(len(pts)-1):
                canvas.create_line(pts[j][0], pts[j][1],
                                    pts[j+1][0], pts[j+1][1],
                                    fill=col_b, width=2 if hov else 1)

        for px_, py_ in [(p1x, p1y), (p2x, p2y)]:
            r_anim = int(8 + 4 * math.sin(t * 5))
            canvas.create_oval(px_-r_anim, py_-r_anim, px_+r_anim, py_+r_anim,
                                outline=hsv_hex(220, 1.0, 1.0 if hov else 0.7), width=2)
            canvas.create_oval(px_-3, py_-3, px_+3, py_+3,
                                fill="#ffffff" if hov else "#aaaaff", outline="")

        rng2 = np.random.RandomState(int(t*3) % 100)
        for _ in range(6 if hov else 3):
            px_ = ox + rng2.randint(10, pw-10)
            py_ = oy + rng2.randint(10, ph-10)
            sz  = rng2.randint(1, 3)
            hue_p = rng2.randint(200, 300)
            canvas.create_oval(px_-sz, py_-sz, px_+sz, py_+sz,
                                fill=hsv_hex(hue_p, 1.0, 1.0), outline="")

        bc  = hsv_hex(int(220 + t*30)%360, 1.0, 1.0) if hov else "#222266"
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bc, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph-28,
                            text="⚡  انرژی",
                            font=("Courier New", 13, "bold"),
                            fill="#88aaff" if hov else "#334488")
        canvas.create_text(ox+pw//2, oy+ph-12,
                            text="Energy Mode",
                            font=("Courier New", 8),
                            fill="#5566cc" if hov else "#222244")

    def draw_airpaint_btn(ox, oy, pw, ph, hov):
        t = time.time()

        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#05000a", outline="")

        for si in range(12):
            ratio = si / 12
            sy1 = oy + int(ratio * ph)
            sy2 = oy + int((ratio + 1/12) * ph) + 1
            hue_p = int((ratio * 360 + t * 25) % 360)
            v_val = 0.08 + 0.05 * math.sin(t*1.5 + ratio*5)
            col = hsv_hex(hue_p, 1.0, v_val * (2.0 if hov else 1.0))
            canvas.create_rectangle(ox, sy1, ox+pw, sy2, fill=col, outline="")

        ccx = ox + pw // 2
        ccy = oy + ph // 2 - 10
        trail_pts = []
        n_trail = 18
        for i in range(n_trail):
            angle = math.radians(i * (360 / n_trail) * 0.35 + t * 60)
            r_ = 28 + 12 * math.sin(t * 2 + i * 0.5)
            tx_ = int(ccx + r_ * math.cos(angle))
            ty_ = int(ccy + r_ * math.sin(angle) * 0.5)
            trail_pts.append((tx_, ty_, i))

        for i, (tx_, ty_, idx) in enumerate(trail_pts[:-1]):
            nx_, ny_, _ = trail_pts[i+1]
            hue_t = (idx * 20 + t * 40) % 360
            bright_t = 0.95 if hov else 0.75
            col_t = hsv_hex(int(hue_t), 1.0, bright_t)
            w_t = 3 if hov else 2
            canvas.create_line(tx_, ty_, nx_, ny_, fill=col_t, width=w_t,
                               capstyle="round", joinstyle="round")

        wheel_r = 14 if hov else 11
        n_arc = 36
        for i in range(n_arc):
            a1 = math.radians(i * (360/n_arc) + t*20)
            a2 = math.radians((i+1) * (360/n_arc) + t*20)
            wx1 = int(ccx + wheel_r * math.cos(a1))
            wy1 = int(ccy + wheel_r * math.sin(a1))
            wx2 = int(ccx + wheel_r * math.cos(a2))
            wy2 = int(ccy + wheel_r * math.sin(a2))
            hue_w = int(i * (360/n_arc))
            col_w = hsv_hex(hue_w, 1.0, 1.0 if hov else 0.8)
            canvas.create_line(wx1, wy1, wx2, wy2, fill=col_w,
                               width=4 if hov else 3)

        canvas.create_oval(ccx-4, ccy-4, ccx+4, ccy+4,
                           fill="#ffffff", outline="")

        rng3 = np.random.RandomState(int(t * 4) % 80)
        for _ in range(8 if hov else 4):
            px_ = ox + rng3.randint(8, pw-8)
            py_ = oy + rng3.randint(8, ph-8)
            sz_ = rng3.randint(1, 4)
            hue_d = rng3.randint(0, 360)
            canvas.create_oval(px_-sz_, py_-sz_, px_+sz_, py_+sz_,
                               fill=hsv_hex(hue_d, 1.0, 1.0), outline="")

        bord_hue = int(t * 50) % 360
        bord_col = hsv_hex(bord_hue, 1.0, 1.0) if hov else "#332244"
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                 outline=bord_col, width=bsz)

        canvas.create_text(ox+pw//2, oy+ph-28,
                           text="✍️  هوانقاشی",
                           font=("Courier New", 12, "bold"),
                           fill="#ee88ff" if hov else "#662288")
        canvas.create_text(ox+pw//2, oy+ph-12,
                           text="Air Paint Mode",
                           font=("Courier New", 8),
                           fill="#cc66ee" if hov else "#331144")

    def draw_music_btn(ox, oy, pw, ph, hov):
        t = time.time()
        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#000810", outline="")

        ccx = ox + pw//2
        ccy = oy + ph//2 - 5
        n_waves = 5
        for wi in range(n_waves):
            amp  = int((10 + wi*6) * (1.3 if hov else 1.0))
            freq = 1.5 + wi * 0.5
            hue_w = (wi * 35 + int(t*60)) % 360
            col_w = hsv_hex(hue_w, 1.0, 0.85 if hov else 0.5)
            pts_wave = []
            for xi in range(0, pw-4, 3):
                xp = ox + 2 + xi
                yp = int(ccy + amp * math.sin(freq * xi * 0.08 + t * 3 + wi))
                pts_wave.append((xp, yp))
            for j in range(len(pts_wave)-1):
                canvas.create_line(pts_wave[j][0], pts_wave[j][1],
                                    pts_wave[j+1][0], pts_wave[j+1][1],
                                    fill=col_w, width=2 if hov else 1)

        notes = ['♩','♪','♫','♬']
        rng_m = np.random.RandomState(int(t*2) % 50)
        for ni, note in enumerate(notes):
            nx = ox + 20 + ni * (pw//4)
            ny = oy + 20 + int(12 * math.sin(t*2 + ni*1.5))
            canvas.create_text(nx, ny, text=note,
                                font=("Courier New", 14 if hov else 11),
                                fill=hsv_hex((ni*60+int(t*40))%360, 1.0,
                                             1.0 if hov else 0.6))

        n_bars = 8
        for bi in range(n_bars):
            bh_ = int(abs(math.sin(t*3 + bi*0.7)) * 28 * (1.3 if hov else 1.0)) + 4
            bx_ = ox + 10 + bi * ((pw-20)//n_bars)
            by_ = oy + ph - 30 - bh_
            hue_b = (bi * 30 + int(t*50)) % 360
            col_b = hsv_hex(hue_b, 1.0, 0.9 if hov else 0.55)
            canvas.create_rectangle(bx_, by_, bx_+14, oy+ph-30,
                                     fill=col_b, outline="")

        py0 = oy + ph - 52
        white_keys = 7
        kw  = (pw - 10) // white_keys
        kh  = 18
        kx0 = ox + 5
        for wki in range(white_keys):
            kx1 = kx0 + wki * kw
            pressed_w = (int(t * 3 + wki) % 7 == 0) and hov
            fill_w = hsv_hex((wki*40+int(t*60))%360, 1.0, 0.9) if pressed_w else "#e8e8e8"
            canvas.create_rectangle(kx1, py0, kx1+kw-1, py0+kh, fill=fill_w, outline="#555")
        black_offsets = [0, 1, -1, 3, 4, 5, -1]
        for bki, bo in enumerate(black_offsets):
            if bo < 0: continue
            bx1 = kx0 + bo * kw + int(kw * 0.6)
            canvas.create_rectangle(bx1, py0, bx1+int(kw*0.55), py0+kh-6,
                                     fill="#111", outline="#333")

        bc  = hsv_hex(int(t*60)%360, 1.0, 1.0) if hov else "#113322"
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bc, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph-28,
                            text="🎹  پیانو",
                            font=("Courier New", 13, "bold"),
                            fill="#44ffaa" if hov else "#115533")
        canvas.create_text(ox+pw//2, oy+ph-12,
                            text="Piano Mode",
                            font=("Courier New", 8),
                            fill="#22cc77" if hov else "#0a3322")

    def draw_fire_btn(ox, oy, pw, ph, hov):
        t = time.time()
        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#080200", outline="")

        ccx = ox + pw//2
        n_flames = 7
        for fi in range(n_flames):
            fx   = ox + 15 + fi * ((pw-30) // (n_flames-1))
            fh   = int(30 + 25 * abs(math.sin(t*3 + fi*0.9))) * (1.3 if hov else 1.0)

            for layer_i, (col, radius) in enumerate([
                (hsv_hex(int(t*20+fi*5)%30, 1.0, 0.9 if hov else 0.6), int(fh*0.5)),
                (hsv_hex(20, 1.0, 0.95 if hov else 0.65), int(fh*0.35)),
                (hsv_hex(45, 0.8, 1.0 if hov else 0.7),  int(fh*0.18)),
            ]):
                canvas.create_oval(
                    fx - radius//2, int(oy+ph-30 - fh*0.6) - radius//2,
                    fx + radius//2, int(oy+ph-30 - fh*0.6) + radius//2,
                    fill=col, outline="")
                canvas.create_line(
                    fx, oy+ph-30,
                    fx + int(6*math.sin(t*4+fi)), int(oy+ph-30-fh),
                    fill=col, width=max(1, radius//3))

        rng_f = np.random.RandomState(int(t*5) % 100)
        for _ in range(8 if hov else 4):
            sx = ox + rng_f.randint(15, pw-15)
            sy = oy + rng_f.randint(10, ph-35)
            canvas.create_oval(sx-2, sy-2, sx+2, sy+2,
                                fill=hsv_hex(rng_f.randint(0,40), 1.0, 1.0),
                                outline="")

        bc  = hsv_hex(int(t*30+15)%40, 1.0, 1.0) if hov else "#331100"
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bc, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph-28,
                            text="🔥  آتش",
                            font=("Courier New", 13, "bold"),
                            fill="#ff8822" if hov else "#882200")
        canvas.create_text(ox+pw//2, oy+ph-12,
                            text="Fire Mode",
                            font=("Courier New", 8),
                            fill="#ff5500" if hov else "#441100")

    def draw_repulsor_btn(ox, oy, pw, ph, hov):
        t = time.time()
        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#000814", outline="")
        ccx = ox + pw//2
        ccy = oy + ph//2 - 8

        n_rings = 5
        for ri in range(n_rings):
            r_  = 12 + ri*9 + int(4*math.sin(t*3+ri))
            brt = 0.9 - ri*0.15
            hue_r = (200 + ri*15 + int(t*40)) % 360
            col_r = hsv_hex(hue_r, 1.0, brt if hov else brt*0.55)
            canvas.create_oval(ccx-r_, ccy-r_, ccx+r_, ccy+r_,
                                outline=col_r, width=2 if hov else 1)

        cr = int(10 + 3*math.sin(t*5))
        canvas.create_oval(ccx-cr, ccy-cr, ccx+cr, ccy+cr,
                            fill=hsv_hex(200, 0.5, 1.0 if hov else 0.6),
                            outline=hsv_hex(210, 1.0, 1.0), width=2)
        canvas.create_oval(ccx-4, ccy-4, ccx+4, ccy+4,
                            fill="#ffffff", outline="")

        for ai in range(6):
            ang = math.radians(ai*60 + t*45)
            x1_ = ccx + int(18*math.cos(ang))
            y1_ = ccy + int(18*math.sin(ang))
            x2_ = ccx + int((38+ri*4)*math.cos(ang))
            y2_ = ccy + int((38+ri*4)*math.sin(ang))
            canvas.create_line(x1_, y1_, x2_, y2_,
                                fill=hsv_hex(190, 1.0, 0.9 if hov else 0.5),
                                width=2 if hov else 1)

        bc  = hsv_hex(int(200+t*30)%360, 1.0, 1.0) if hov else "#001133"
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bc, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph-28,
                            text="✋  Repulsor",
                            font=("Courier New", 13, "bold"),
                            fill="#44ddff" if hov else "#003355")
        canvas.create_text(ox+pw//2, oy+ph-12,
                            text="Iron Man Mode",
                            font=("Courier New", 8),
                            fill="#22aacc" if hov else "#001122")

    def draw_dragonball_btn(ox, oy, pw, ph, hov):
        t = time.time()

        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#000510", outline="")

        for si in range(10):
            ratio = si / 10
            sy1 = oy + int(ratio * ph)
            sy2 = oy + int((ratio + 0.1) * ph) + 1
            v_val = 0.08 + ratio * 0.07 * (1.8 if hov else 1.0)
            col = hsv_hex(200, 0.9, v_val)
            canvas.create_rectangle(ox, sy1, ox+pw, sy2, fill=col, outline="")

        ccx = ox + pw // 2
        ccy = oy + ph // 2 - 8
        max_r = 28 if hov else 20

        for layer_i in range(5):
            lr = int(max_r * (1.0 + layer_i * 0.4))
            v_g = 0.15 - layer_i * 0.025
            if v_g > 0:
                col_g = hsv_hex(195, 1.0, v_g * (2.0 if hov else 1.0))
                canvas.create_oval(ccx - lr, ccy - lr, ccx + lr, ccy + lr,
                                   fill=col_g, outline="")

        core_r = max_r
        col_core = hsv_hex(195, 0.6, 0.95 if hov else 0.75)
        canvas.create_oval(ccx - core_r, ccy - core_r, ccx + core_r, ccy + core_r,
                           fill=col_core, outline="")

        hl = max_r // 3
        canvas.create_oval(ccx - hl - 4, ccy - hl - 4, ccx - 2, ccy - 2,
                           fill="#ddf8ff" if hov else "#aaeeff", outline="")

        for ri in range(3):
            r_ring = max_r + 6 + ri * 7
            phase_r = t * (2.5 + ri * 0.8) + ri * 1.2
            n_arc = 12 + ri * 4
            for i in range(n_arc):
                if i % 4 == 3: continue
                a1 = math.radians((i / n_arc) * 360 + math.degrees(phase_r))
                a2 = math.radians(((i + 0.7) / n_arc) * 360 + math.degrees(phase_r))
                x1 = ccx + int(r_ring * math.cos(a1))
                y1 = ccy + int(r_ring * math.sin(a1) * 0.4)
                x2 = ccx + int(r_ring * math.cos(a2))
                y2 = ccy + int(r_ring * math.sin(a2) * 0.4)
                bright_r = 0.7 + 0.3 * math.sin(t * 4 + ri + i * 0.3)
                col_ring = hsv_hex(190 + ri * 10, 1.0, bright_r if hov else bright_r * 0.6)
                canvas.create_line(x1, y1, x2, y2, fill=col_ring,
                                   width=2 if hov else 1)

        lx = ox + 18; rx = ox + pw - 18
        for bi in range(2 if hov else 1):

            pts_l = [(lx, ccy)]
            for si in range(4):
                tx = lx + (ccx - core_r - lx) * (si + 1) / 5
                jit = int(6 * math.sin(t * 5 + bi * 1.7 + si))
                pts_l.append((int(tx), ccy + jit))
            pts_l.append((ccx - core_r, ccy))

            pts_r = [(rx, ccy)]
            for si in range(4):
                tx = rx + (ccx + core_r - rx) * (si + 1) / 5
                jit = int(6 * math.sin(t * 5 + bi * 1.7 + si + 3))
                pts_r.append((int(tx), ccy + jit))
            pts_r.append((ccx + core_r, ccy))
            col_b = hsv_hex(int(190 + t * 20) % 360, 1.0, 0.9 if hov else 0.6)
            for j in range(len(pts_l) - 1):
                canvas.create_line(pts_l[j][0], pts_l[j][1],
                                   pts_l[j+1][0], pts_l[j+1][1],
                                   fill=col_b, width=2 if hov else 1)
                canvas.create_line(pts_r[j][0], pts_r[j][1],
                                   pts_r[j+1][0], pts_r[j+1][1],
                                   fill=col_b, width=2 if hov else 1)

        bv = 0.8 + 0.2 * math.sin(t * 3)
        bc = hsv_hex(195, 1.0, bv if hov else bv * 0.45)
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox - bsz, oy - bsz, ox + pw + bsz, oy + ph + bsz,
                                 outline=bc, width=bsz)
        canvas.create_text(ox + pw // 2, oy + ph - 28,
                           text="🔵  Dragon Ball",
                           font=("Courier New", 12, "bold"),
                           fill="#44eeff" if hov else "#0055aa")
        canvas.create_text(ox + pw // 2, oy + ph - 12,
                           text="Energy Ball Mode",
                           font=("Courier New", 8),
                           fill="#22ccdd" if hov else "#003344")

    def draw_multiplayer_btn(ox, oy, pw, ph, hov):
        t = time.time()

        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#080510", outline="")
        for si in range(10):
            ratio = si / 10
            sy1 = oy + int(ratio * ph); sy2 = oy + int((ratio+0.1)*ph)+1
            v_v = 0.06 + ratio*0.06*(1.8 if hov else 1.0)
            col = hsv_hex(270, 0.7, v_v)
            canvas.create_rectangle(ox, sy1, ox+pw, sy2, fill=col, outline="")

        cx = ox + pw // 2; cy = oy + ph // 2 - 10

        p1x = cx - 28; ball_r = 18 if hov else 13
        for gi in range(4):
            gr = ball_r + gi*5
            col_g1 = hsv_hex(195, 1.0, max(0.0, 0.25-gi*0.05)*(2.0 if hov else 1.0))
            canvas.create_oval(p1x-gr, cy-gr, p1x+gr, cy+gr, fill=col_g1, outline="")
        canvas.create_oval(p1x-ball_r, cy-ball_r, p1x+ball_r, cy+ball_r,
                           fill=hsv_hex(195, 0.5, 0.95 if hov else 0.7), outline="")

        p2x = cx + 28
        for gi in range(4):
            gr = ball_r + gi*5
            col_g2 = hsv_hex(10, 1.0, max(0.0, 0.25-gi*0.05)*(2.0 if hov else 1.0))
            canvas.create_oval(p2x-gr, cy-gr, p2x+gr, cy+gr, fill=col_g2, outline="")
        canvas.create_oval(p2x-ball_r, cy-ball_r, p2x+ball_r, cy+ball_r,
                           fill=hsv_hex(10, 0.5, 0.95 if hov else 0.7), outline="")

        n_sparks = 5
        for i in range(n_sparks):
            tx = int(p1x + ball_r + (p2x-ball_r-p1x-ball_r)*(i+1)/(n_sparks+1))
            jit = int(7*math.sin(t*6+i*1.3))
            col_sp = hsv_hex(int(195+(10-195)*i/n_sparks), 1.0, 0.9 if hov else 0.5)
            if i > 0:
                tx_prev = int(p1x+ball_r+(p2x-ball_r-p1x-ball_r)*i/(n_sparks+1))
                jit_prev = int(7*math.sin(t*6+(i-1)*1.3))
                canvas.create_line(tx_prev, cy+jit_prev, tx, cy+jit,
                                   fill=col_sp, width=2 if hov else 1)

        canvas.create_text(p1x, cy+ball_r+10, text="P1", font=("Courier New", 8, "bold"),
                           fill="#00ccff" if hov else "#004466")
        canvas.create_text(p2x, cy+ball_r+10, text="P2", font=("Courier New", 8, "bold"),
                           fill="#ff4444" if hov else "#441111")

        bv = 0.7+0.3*math.sin(t*3)
        bc_col = hsv_hex(270, 0.8, bv if hov else bv*0.4)
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz, outline=bc_col, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph-28, text="👥  Multiplayer",
                           font=("Courier New", 12, "bold"),
                           fill="#cc88ff" if hov else "#442266")
        canvas.create_text(ox+pw//2, oy+ph-12, text="1v1 Energy Battle",
                           font=("Courier New", 8),
                           fill="#aa66dd" if hov else "#221133")

    def draw_magicwand_btn(ox, oy, pw, ph, hov):
        t = time.time()
        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#050005", outline="")
        for si in range(12):
            ratio = si / 12
            sy1 = oy + int(ratio * ph); sy2 = oy + int((ratio+1/12)*ph)+1
            v_v = 0.07 + ratio*0.05*(1.8 if hov else 1.0)
            col = hsv_hex(int(270+ratio*30), 0.8, v_v)
            canvas.create_rectangle(ox, sy1, ox+pw, sy2, fill=col, outline="")

        wand_x1 = ox + int(pw*0.35); wand_y1 = oy + ph - 15
        wand_x2 = ox + int(pw*0.62); wand_y2 = oy + 22
        canvas.create_line(wand_x1, wand_y1, wand_x2, wand_y2,
                           fill="#c8a050" if hov else "#7a5520", width=4 if hov else 3)
        canvas.create_line(wand_x1-1, wand_y1-1, wand_x2-1, wand_y2-1,
                           fill="#ffd080" if hov else "#a07030", width=1)

        star_cx = wand_x2; star_cy = wand_y2
        star_pulse = 1.0 + 0.3*math.sin(t*5)
        star_outer = int((9 if hov else 6) * star_pulse)
        star_inner = int((4 if hov else 3) * star_pulse)
        n_points = 5
        star_pts = []
        for i in range(n_points*2):
            r_s = star_outer if i%2==0 else star_inner
            a_s = math.radians(i*180/n_points - 90 + t*40)
            star_pts.append((int(star_cx + r_s*math.cos(a_s)),
                             int(star_cy + r_s*math.sin(a_s))))
        for i in range(len(star_pts)):
            p1s = star_pts[i]; p2s = star_pts[(i+1)%len(star_pts)]
            hue_s = (int(t*60 + i*20)) % 360
            canvas.create_line(p1s[0], p1s[1], p2s[0], p2s[1],
                                fill=hsv_hex(hue_s, 1.0, 1.0 if hov else 0.7),
                                width=2 if hov else 1)

        rng_w = np.random.RandomState(int(t*4) % 80)
        n_sparks = 14 if hov else 7
        for _ in range(n_sparks):
            px_ = wand_x2 + rng_w.randint(-28, 28)
            py_ = wand_y2 + rng_w.randint(-22, 22)
            pr_ = rng_w.randint(1, 4)
            hue_p = rng_w.randint(0, 360)
            canvas.create_oval(px_-pr_, py_-pr_, px_+pr_, py_+pr_,
                                fill=hsv_hex(hue_p, 1.0, 1.0 if hov else 0.6),
                                outline="")

        shape_cx = ox + int(pw*0.78); shape_cy = oy + int(ph*0.38)
        shape_r  = int((12 if hov else 8) * (1+0.2*math.sin(t*3)))
        shape_idx = int(t*0.7) % 3
        if shape_idx == 0:
            canvas.create_oval(shape_cx-shape_r, shape_cy-shape_r,
                                shape_cx+shape_r, shape_cy+shape_r,
                                outline=hsv_hex(int(t*60)%360, 1.0, 0.9 if hov else 0.55),
                                width=2)
        elif shape_idx == 1:
            pts_t = []
            for i in range(3):
                a_t = math.radians(i*120 + t*60)
                pts_t.append((int(shape_cx+shape_r*math.cos(a_t)),
                              int(shape_cy+shape_r*math.sin(a_t))))
            for i in range(3):
                canvas.create_line(pts_t[i][0], pts_t[i][1],
                                   pts_t[(i+1)%3][0], pts_t[(i+1)%3][1],
                                   fill=hsv_hex(int(120+t*60)%360, 1.0, 0.9 if hov else 0.55),
                                   width=2)
        else:
            for i in range(6):
                a_h = math.radians(i*60 + t*45)
                x_h = int(shape_cx+shape_r*math.cos(a_h))
                y_h = int(shape_cy+shape_r*math.sin(a_h))
                canvas.create_line(shape_cx, shape_cy, x_h, y_h,
                                   fill=hsv_hex(int(240+t*60)%360, 1.0, 0.9 if hov else 0.55),
                                   width=2)

        bv_w = 0.75 + 0.25*math.sin(t*4)
        bc_w = hsv_hex(int(270+t*30)%360, 1.0, bv_w if hov else bv_w*0.4)
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                  outline=bc_w, width=bsz)
        canvas.create_text(ox+pw//2, oy+ph-28, text="🪄  Magic Wand",
                           font=("Courier New", 12, "bold"),
                           fill="#ddaaff" if hov else "#441166")
        canvas.create_text(ox+pw//2, oy+ph-12, text="Harry Potter Mode",
                           font=("Courier New", 8),
                           fill="#bb88ee" if hov else "#220033")

    def draw_mirror_btn(ox, oy, pw, ph, hov):
        t = time.time()
        canvas.create_rectangle(ox, oy, ox+pw, oy+ph, fill="#030508", outline="")
        for si in range(10):
            ratio = si / 10
            sy1 = oy + int(ratio*ph); sy2 = oy + int((ratio+0.1)*ph)+1
            canvas.create_rectangle(ox, sy1, ox+pw, sy2,
                                    fill=hsv_hex(200, 0.6, 0.04+ratio*0.07*(1.9 if hov else 1.0)),
                                    outline="")
        cx = ox+pw//2; cy = oy+ph//2 - 6
        canvas.create_line(cx, oy+8, cx, oy+ph-40,
                           fill=hsv_hex(200, 0.4, 0.4 if hov else 0.15), width=2)
        layers = [
            (cx-32, cy,   180, 0.9 if hov else 0.5),
            (cx+32, cy,    20, 0.9 if hov else 0.5),
            (cx-22, cy+6, 185, 0.5 if hov else 0.25),
            (cx+22, cy+6,  15, 0.5 if hov else 0.25),
            (cx-12, cy+12,190, 0.2 if hov else 0.1),
            (cx+12, cy+12, 10, 0.2 if hov else 0.1),
        ]
        for lx, ly, hue_l, alpha_l in layers:
            r_hand = 10 if alpha_l > 0.6 else (7 if alpha_l > 0.3 else 4)
            col_fill = hsv_hex(hue_l, 0.7, alpha_l)
            canvas.create_oval(lx-r_hand, ly-r_hand+2, lx+r_hand, ly+r_hand+2,
                               fill=col_fill, outline="")
            for fi in range(5):
                angle_f = math.radians(-60 + fi*30 + math.sin(t*1.2+fi)*4)
                fx = lx + int(math.cos(angle_f)*14)
                fy = ly + int(math.sin(angle_f)*14) - 4
                fr = max(2, r_hand//2 - 1)
                canvas.create_oval(fx-fr, fy-fr, fx+fr, fy+fr,
                                   fill=col_fill, outline="")
        pulse = 0.5 + 0.5*math.sin(t*2.5)
        canvas.create_oval(cx-18, cy-14, cx+18, cy+14,
                           fill="",
                           outline=hsv_hex(200, 0.8, 0.6*pulse*(1.5 if hov else 0.7)),
                           width=2 if hov else 1)
        bv = 0.7 + 0.3*math.sin(t*2)
        bsz = 3 if hov else 2
        canvas.create_rectangle(ox-bsz, oy-bsz, ox+pw+bsz, oy+ph+bsz,
                                outline=hsv_hex(200, 0.7, bv if hov else bv*0.35),
                                width=bsz)
        canvas.create_text(ox+pw//2, oy+ph-28, text="🪞  Mirror",
                           font=("Courier New", 12, "bold"),
                           fill="#88ddff" if hov else "#113344")
        canvas.create_text(ox+pw//2, oy+ph-12, text="Ghost Clone Mode",
                           font=("Courier New", 8),
                           fill="#66bbdd" if hov else "#0a1f28")

    from PIL import Image as _PILImage, ImageTk as _PILImageTk
    import io as _io

    _bg_img = None
    _bg_photo = None

    def _build_bg():
        nonlocal _bg_img, _bg_photo
        img = _PILImage.new("RGB", (W, H))
        px = img.load()
        for y in range(H):
            ratio = y / H
            r_ = int(10 + ratio*8); g_ = int(10+ratio*5); b_ = int(15+ratio*20)
            for x in range(W):
                px[x, y] = (r_, g_, b_)
        _bg_photo = _PILImageTk.PhotoImage(img)
        _bg_img = canvas.create_image(0, 0, anchor="nw", image=_bg_photo)

    _bottom_bar_items = []

    def _build_bottom_bar():
        nonlocal _bottom_bar_items
        for i in range(int(W/10)):
            item = canvas.create_rectangle(i*10, H-18, i*10+10, H-15,
                                           fill="#000000", outline="")
            _bottom_bar_items.append(item)
        canvas.create_text(W//2, H-30, text="Press ESC to exit",
                           font=("Courier New", 9), fill="#444466")

    _running = [True]

    def draw_frame():
        if not _running[0]:
            return
        try:
            canvas.delete("animated")
        except Exception:
            return

        if _bg_img is None:
            _build_bg()
        if not _bottom_bar_items:
            _build_bottom_bar()

        for p in particles:
            p['x'] += p['vx']; p['y'] += p['vy']
            p['hue'] = (p['hue'] + 0.5) % 360
            if p['y'] < -5:  p['y'] = H+5;  p['x'] = np.random.uniform(0, W)
            if p['x'] < -5 or p['x'] > W+5: p['x'] = np.random.uniform(0, W)
            col = hsv_hex(p['hue'], 0.8, 0.9)
            x_, y_, r_ = p['x'], p['y'], p['r']
            canvas.create_oval(x_-r_, y_-r_, x_+r_, y_+r_,
                               fill=col, outline="", tags="animated")

        cx_, cy_, ring_r_ = W//2, 90, 55
        for i in range(0, 60, 2):
            a1 = math.radians(i*6 + anim_angle[0])
            a2 = math.radians((i+2)*6 + anim_angle[0])
            canvas.create_line(
                cx_ + ring_r_*math.cos(a1), cy_ + ring_r_*math.sin(a1),
                cx_ + ring_r_*math.cos(a2), cy_ + ring_r_*math.sin(a2),
                fill=hsv_hex(i*6, 1.0, 1.0), width=4, tags="animated")

        anim_angle[0] = (anim_angle[0] + 1.2) % 360
        gold_angle[0] = (gold_angle[0] + 2.8) % 360

        canvas.create_text(W//2, 90, text="✦    ✦",
                           font=("Courier New", 26, "bold"),
                           fill="#ffffff", tags="animated")
        canvas.create_text(W//2, 155, text="حالت نمایش دست رو انتخاب کن",
                           font=("Courier New", 13),
                           fill="#8888bb", tags="animated")

        for key, fn in [('rainbow', draw_rainbow_btn), ('black', draw_dark_btn),
                        ('strange', draw_strange_btn), ('earth', draw_earth_btn),
                        ('energy', draw_energy_btn), ('airpaint', draw_airpaint_btn),
                        ('music', draw_music_btn)]:
            bx_, by_, bw_, bh_ = BTN[key]
            draw_btn(bx_, by_, bw_, bh_, hover[key], fn)

        canvas.create_text(W//2, _R2Y - 14, text="── حالت‌های جدید ──",
                           font=("Courier New", 9), fill="#555577", tags="animated")
        for key, fn in [('fire', draw_fire_btn), ('repulsor', draw_repulsor_btn),
                        ('dragonball', draw_dragonball_btn), ('multiplayer', draw_multiplayer_btn),
                        ('magicwand', draw_magicwand_btn), ('mirror', draw_mirror_btn)]:
            bx_, by_, bw_, bh_ = BTN[key]
            draw_btn(bx_, by_, bw_, bh_, hover[key], fn)

        for i, item in enumerate(_bottom_bar_items):
            hue = (i*5 + anim_angle[0]) % 360
            canvas.itemconfig(item, fill=hsv_hex(hue, 1.0, 0.9))


        if _running[0]:
            root.after(33, draw_frame)

    def on_click(event):
        x, y = event.x, event.y
        for key in ('rainbow', 'black', 'strange', 'earth', 'energy',
                    'airpaint', 'music', 'fire', 'repulsor', 'dragonball',
                    'multiplayer', 'magicwand', 'mirror'):
            if in_btn(x, y, key):
                selected_mode[0] = key
                _running[0] = False
                root.quit()
                return

    def on_motion(event):
        x, y = event.x, event.y
        any_hov = False
        for key in hover:
            hover[key] = in_btn(x, y, key)
            if hover[key]: any_hov = True
        root.config(cursor="hand2" if any_hov else "")

    def on_escape(event):
        _running[0] = False
        root.quit()

    canvas.bind("<Button-1>", on_click)
    canvas.bind("<Motion>", on_motion)
    root.bind("<Escape>", on_escape)

    draw_frame()
    root.mainloop()
    root.destroy()

    return selected_mode[0]