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
import threading, struct
try:
    import winsound
    _HAS_WINSOUND = True
except ImportError:
    _HAS_WINSOUND = False

try:
    _HAS_WINSOUND = True
except ImportError:
    _HAS_WINSOUND = False

CHROMATIC_NOTES = [
    ('C3',130.81),('C#3',138.59),('D3',146.83),('D#3',155.56),
    ('E3',164.81),('F3',174.61),('F#3',185.00),('G3',196.00),
    ('G#3',207.65),('A3',220.00),('A#3',233.08),('B3',246.94),
    ('C4',261.63),('C#4',277.18),('D4',293.66),('D#4',311.13),
    ('E4',329.63),('F4',349.23),('F#4',369.99),('G4',392.00),
    ('G#4',415.30),('A4',440.00),('A#4',466.16),('B4',493.88),
]

FINGER_NOTE_MAP = {
    4:  0,
    8:  4,
    12: 7,
    16: 11,
    20: 14,
}
FINGER_NOTE_MAP_R = {
    4:  12,
    8:  16,
    12: 19,
    16: 21,
    20: 23,
}

NOTE_COLORS = [
    (255,60,60),(255,100,0),(255,180,0),(200,255,0),
    (0,255,60),(0,255,200),(0,180,255),(0,60,255),
    (100,0,255),(200,0,255),(255,0,180),(255,0,60),
    (255,80,80),(255,140,0),(255,220,0),(160,255,0),
    (0,255,100),(0,255,220),(0,200,255),(0,80,255),
    (120,0,255),(220,0,255),(255,0,200),(255,0,80),
]

def _piano_wave_pcm(freq, duration=0.4, sample_rate=44100):
    n    = int(sample_rate * duration)
    t    = np.linspace(0, duration, n, False)
    wave  = 0.50 * np.sin(2*np.pi * freq   * t)
    wave += 0.25 * np.sin(2*np.pi * freq*2 * t)
    wave += 0.12 * np.sin(2*np.pi * freq*3 * t)
    wave += 0.06 * np.sin(2*np.pi * freq*4 * t)
    wave += 0.03 * np.sin(2*np.pi * freq*5 * t)
    attack  = int(sample_rate * 0.008)
    release = int(sample_rate * 0.25)
    env = np.ones(n)
    env[:attack]    = np.linspace(0, 1, attack)
    env[n-release:] = np.linspace(1, 0, release)
    wave *= env
    mx = np.max(np.abs(wave))
    if mx > 0: wave = wave / mx * 0.7
    pcm = (wave * 32767).astype(np.int16)

    channels    = 1; bits = 16
    byte_rate   = sample_rate * channels * bits // 8
    block_align = channels * bits // 8
    data_size   = len(pcm) * block_align
    header = struct.pack('<4sI4s4sIHHIIHH4sI',
        b'RIFF', 36+data_size, b'WAVE',
        b'fmt ', 16, 1, channels, sample_rate,
        byte_rate, block_align, bits,
        b'data', data_size)
    return header + pcm.tobytes()

def _play_note_thread(freq):
    try:
        wav = _piano_wave_pcm(freq)
        if _HAS_WINSOUND:
            winsound.PlaySound(wav, winsound.SND_MEMORY)
    except: pass

def play_note(freq):
    t = threading.Thread(target=_play_note_thread, args=(freq,), daemon=True)
    t.start()

class MusicSystem:
    def __init__(self):

        self.prev_bent   = {}

        self.active_notes = {}

        self.bar_levels  = [0.0] * 24
        self.particles   = []
        self.ripples     = []

    def finger_bent(self, pos, tip_id, mid_id):
        """آیا انگشت خم شده؟ نوک پایین‌تر از بند میانیه"""
        if tip_id not in pos or mid_id not in pos: return False
        return pos[tip_id][1] > pos[mid_id][1] + 8

    def update(self, current_positions):

        MID_MAP = {4:3, 8:7, 12:11, 16:15, 20:19}

        for hand_idx, pos in current_positions.items():
            note_map = FINGER_NOTE_MAP if hand_idx == 0 else FINGER_NOTE_MAP_R
            for tip_id, note_idx in note_map.items():
                mid_id  = MID_MAP[tip_id]
                bent    = self.finger_bent(pos, tip_id, mid_id)
                key     = (hand_idx, tip_id)
                was_bent = self.prev_bent.get(key, False)

                if bent and not was_bent:

                    name, freq = CHROMATIC_NOTES[note_idx]
                    color = NOTE_COLORS[note_idx]
                    play_note(freq)
                    self.active_notes[key] = {
                        'note': name, 'color': color,
                        'life': 1.0,  'freq': freq,
                        'pos': pos[tip_id],
                    }
                    self.bar_levels[note_idx] = 1.0

                    if tip_id in pos:
                        self.ripples.append({
                            'x': pos[tip_id][0], 'y': pos[tip_id][1],
                            'r': 8.0, 'max_r': 90.0,
                            'life': 1.0, 'color': color, 'speed': 5.0,
                        })

                    if tip_id in pos:
                        for _ in range(10):
                            ang = np.random.uniform(0, 2*math.pi)
                            spd = np.random.uniform(2.0, 8.0)
                            self.particles.append({
                                'x': float(pos[tip_id][0]),
                                'y': float(pos[tip_id][1]),
                                'vx': math.cos(ang)*spd,
                                'vy': math.sin(ang)*spd,
                                'life': 1.0, 'decay': 0.04,
                                'size': np.random.randint(3,7),
                                'color': color,
                            })
                elif not bent:
                    self.active_notes.pop(key, None)

                self.prev_bent[key] = bent

        for k in list(self.active_notes):
            self.active_notes[k]['life'] = max(0, self.active_notes[k]['life'] - 0.015)

        self.bar_levels = [max(0.0, b - 0.04) for b in self.bar_levels]

        alive_r = []
        for r in self.ripples:
            r['r'] += r['speed']; r['life'] -= 0.045
            if r['life'] > 0 and r['r'] < r['max_r']:
                alive_r.append(r)
        self.ripples = alive_r

        alive_p = []
        for p in self.particles:
            p['x'] += p['vx']; p['y'] += p['vy']
            p['vy'] += 0.15; p['life'] -= p['decay']
            p['vx'] *= 0.95; p['vy'] *= 0.95
            if p['life'] > 0: alive_p.append(p)
        self.particles = alive_p


PIANO_WHITE_NOTES = [0, 2, 4, 5, 7, 9, 11]
PIANO_BLACK_NOTES = [1, 3, -1, 6, 8, 10, -1]
PIANO_NOTE_NAMES  = ['C','D','E','F','G','A','B']

def draw_piano_keys(layer, ms: MusicSystem, w_img, h_img):
    octaves   = 2
    white_per = 7
    total_w   = white_per * octaves
    key_w     = max(20, (w_img - 60) // total_w)
    key_h_w   = 120
    key_h_b   = 76
    x0        = (w_img - total_w * key_w) // 2
    y0        = h_img - key_h_w - 10

    active_notes = set()
    for nd in ms.active_notes.values():
        active_notes.add(nd['note'])

    for octave in range(octaves):
        base_note_idx = octave * 12
        for wi, semitone in enumerate(PIANO_WHITE_NOTES):
            note_idx = base_note_idx + semitone
            if note_idx >= len(CHROMATIC_NOTES):
                continue
            name, freq = CHROMATIC_NOTES[note_idx]
            x1 = x0 + (octave * white_per + wi) * key_w
            x2 = x1 + key_w - 2
            pressed = name in active_notes

            if pressed:
                col = NOTE_COLORS[note_idx % len(NOTE_COLORS)]
                light = tuple(min(255, int(c * 0.55) + 180) for c in col)
                cv2.rectangle(layer, (x1, y0), (x2, y0 + key_h_w), light, -1)
                cv2.rectangle(layer, (x1, y0), (x2, y0 + key_h_w), col, 2)
                glow_col = tuple(int(c * 0.45) for c in col)
                for gi in range(1, 4):
                    cv2.rectangle(layer,
                                  (x1 - gi, y0 - gi),
                                  (x2 + gi, y0 + key_h_w + gi),
                                  glow_col, 1)
            else:
                cv2.rectangle(layer, (x1, y0), (x2, y0 + key_h_w), (230, 230, 230), -1)
                cv2.rectangle(layer, (x1, y0), (x2, y0 + key_h_w), (80, 80, 80), 1)

            short_name = name.replace('4','').replace('5','')
            cv2.putText(layer, short_name,
                        (x1 + key_w // 2 - 6, y0 + key_h_w - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                        (0, 0, 0) if not pressed else (255, 255, 255),
                        1, cv2.LINE_AA)

    for octave in range(octaves):
        base_note_idx = octave * 12
        for wi, semitone in enumerate(PIANO_BLACK_NOTES):
            if semitone < 0:
                continue
            note_idx = base_note_idx + semitone
            if note_idx >= len(CHROMATIC_NOTES):
                continue
            name, freq = CHROMATIC_NOTES[note_idx]
            white_x = x0 + (octave * white_per + wi) * key_w
            x1 = white_x + int(key_w * 0.62)
            x2 = x1 + int(key_w * 0.6)
            pressed = name in active_notes

            if pressed:
                col = NOTE_COLORS[note_idx % len(NOTE_COLORS)]
                cv2.rectangle(layer, (x1, y0), (x2, y0 + key_h_b), col, -1)
                glow_col = tuple(int(c * 0.5) for c in col)
                for gi in range(1, 3):
                    cv2.rectangle(layer,
                                  (x1 - gi, y0 - gi),
                                  (x2 + gi, y0 + key_h_b + gi),
                                  glow_col, 1)
            else:
                cv2.rectangle(layer, (x1, y0), (x2, y0 + key_h_b), (20, 20, 20), -1)
                cv2.rectangle(layer, (x1, y0), (x2, y0 + key_h_b), (60, 60, 60), 1)


def draw_music_overlay(layer, light_layer, ms: MusicSystem,
                        current_positions, h_img, w_img):
    """رسم ویژوالایزر موسیقی"""

    for r in ms.ripples:
        rx, ry = int(r['x']), int(r['y'])
        rr = int(r['r'])
        col  = tuple(int(c * r['life']) for c in r['color'])
        colg = tuple(int(c * r['life'] * 0.4) for c in r['color'])
        cv2.circle(layer,      (rx,ry), rr, col,  2, cv2.LINE_AA)
        cv2.circle(light_layer, (rx,ry), rr, colg, 8, cv2.LINE_AA)

    for p in ms.particles:
        px, py = int(p['x']), int(p['y'])
        if not (0<=px<w_img and 0<=py<h_img): continue
        sz  = max(1, int(p['size'] * p['life']))
        col = tuple(int(c * p['life']) for c in p['color'])
        cv2.circle(layer,      (px,py), sz,   col, -1)
        cv2.circle(light_layer, (px,py), sz+3, col, -1)

    MID_MAP = {4:3, 8:7, 12:11, 16:15, 20:19}
    for hand_idx, pos in current_positions.items():
        note_map = FINGER_NOTE_MAP if hand_idx == 0 else FINGER_NOTE_MAP_R
        for tip_id, note_idx in note_map.items():
            mid_id = MID_MAP[tip_id]
            if tip_id not in pos: continue
            bent = (mid_id in pos and pos[tip_id][1] > pos[mid_id][1] + 8)
            tip_pt = pos[tip_id]
            color  = NOTE_COLORS[note_idx]
            name   = CHROMATIC_NOTES[note_idx][0]
            if bent:

                cv2.circle(layer,      tip_pt, 14, color, -1)
                cv2.circle(layer,      tip_pt, 14, (255,255,255), 2, cv2.LINE_AA)
                cv2.circle(light_layer, tip_pt, 22, tuple(int(c*0.5) for c in color), -1)

                cv2.putText(layer, name,
                            (tip_pt[0]-18, tip_pt[1]-20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255,255,255), 2, cv2.LINE_AA)
            else:

                cv2.circle(layer, tip_pt, 7,
                           tuple(int(c*0.35) for c in color), 2, cv2.LINE_AA)

    bar_w   = 28
    bar_gap = 8
    total_w = 24 * (bar_w + bar_gap)
    x_start = (w_img - total_w) // 2
    y_base  = h_img - 25
    max_bar = 130

    for i, level in enumerate(ms.bar_levels):
        if level < 0.01: continue
        bh_  = int(level * max_bar)
        bx   = x_start + i * (bar_w + bar_gap)
        col  = NOTE_COLORS[i]
        draw_col  = tuple(int(c * level) for c in col)
        glow_col  = tuple(int(c * level * 0.4) for c in col)

        cv2.rectangle(light_layer,
                      (bx-3, y_base - bh_ - 3),
                      (bx + bar_w + 3, y_base + 3),
                      glow_col, -1)

        cv2.rectangle(layer,
                      (bx, y_base - bh_),
                      (bx + bar_w, y_base),
                      draw_col, -1)

        cv2.rectangle(layer,
                      (bx, y_base - bh_),
                      (bx + bar_w, y_base - bh_ + 4),
                      (255,255,255), -1)

        note_name = CHROMATIC_NOTES[i][0]
        cv2.putText(layer, note_name,
                    (bx - 2, y_base + 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.28,
                    tuple(int(c*0.8) for c in col), 1, cv2.LINE_AA)

    wave_y  = h_img // 2
    wave_amp = 0
    active_cols = []
    for k, nd in ms.active_notes.items():
        wave_amp += nd['life'] * 35
        active_cols.append(nd['color'])

    if wave_amp > 2 and active_cols:
        avg_col = tuple(
            int(sum(c[i] for c in active_cols) / len(active_cols))
            for i in range(3)
        )
        pts_wave = []
        t_now = time.time()
        for xi in range(0, w_img, 3):
            val = 0
            for nd in ms.active_notes.values():
                val += nd['life'] * 30 * math.sin(
                    xi * nd['freq'] * 0.0002 + t_now * 6)
            pts_wave.append((xi, int(wave_y + val)))
        for j in range(len(pts_wave)-1):
            cv2.line(layer, pts_wave[j], pts_wave[j+1],
                     tuple(int(c*0.7) for c in avg_col), 2, cv2.LINE_AA)
            cv2.line(light_layer, pts_wave[j], pts_wave[j+1],
                     tuple(int(c*0.3) for c in avg_col), 6, cv2.LINE_AA)

        draw_piano_keys(layer, ms, w_img, h_img)

    draw_piano_keys(layer, ms, w_img, h_img)

music_sys = MusicSystem()