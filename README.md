<div align="center">

# 🪄 ArcaneVision

**Real-time hand-tracking visual effects — powered by MediaPipe & OpenCV**

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=flat-square&logo=python)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8%2B-green?style=flat-square&logo=opencv)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.13-orange?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey?style=flat-square&logo=windows)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat-square)

</div>

---

ArcaneVision turns your webcam into a real-time magic show.
No controllers, no markers — just your hands.

---

## ✨ Modes

| Mode | Description |
|------|-------------|
| 🌈 **Rainbow** | Neon colored skeleton with electric arcs |
| 🖤 **Dark** | Minimal dark style with glowing joints |
| 🔮 **Strange** | Doctor Strange rotating energy rings |
| 🌍 **Earth** | 3D rotating globe held between your palms |
| ⚡ **Energy** | Electric bolts between fingertips |
| 🎨 **Air Paint** | Draw in the air with your index finger |
| 🎵 **Music** | Each finger plays a chromatic note |
| 🔥 **Fire** | Particle fire system from your hands |
| 🚀 **Repulsor** | Iron Man-style energy blasts |
| 🔵 **Dragon Ball** | Charge and fire a ki ball |
| 👥 **Multiplayer** | 1v1 battle with HP, shield, and projectiles |
| 🪄 **Magic Wand** | Draw shapes in the air, bring them to life |
| 🪞 **Mirror** | Ghost clone trail with layered delay |

---

## 🎮 Magic Wand — How It Works

1. **Left hand** (index finger only) → swipe to **draw** a spell shape
2. **Right hand** (index finger only) → touch a shape to **bring it to life** — it glows and bounces around the screen
3. **Right hand again** → touch a living shape to **destroy** it with a particle explosion

---

## 🚀 Getting Started

### Option A — Quick Start (Recommended)

Double-click `setup.bat`. It installs all dependencies and launches the app automatically.

### Option B — Manual Setup with venv

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/ArcaneVision.git
cd ArcaneVision

# 2. Create virtual environment
python -m venv .venv

# 3. Activate it
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run
python main.py
```

### ⚠️ Important: mediapipe version

This project requires **exactly** `mediapipe==0.10.13`.
Newer versions (0.10.14+) removed the `solutions` API and will crash on startup.
The `requirements.txt` already pins the correct version — just run `pip install -r requirements.txt` and you're set.

---

## 🖥️ IDE Setup (PyCharm / VS Code)

If your IDE shows *"No module named cv2"* or *"No module named mediapipe"*, it's using the wrong Python interpreter — not a code issue.

**PyCharm:**
`File → Settings → Project → Python Interpreter → ⚙ → Add → Existing Environment`
→ point to `.venv\Scripts\python.exe`

**VS Code:**
`Ctrl+Shift+P → Python: Select Interpreter → Enter interpreter path`
→ point to `.venv\Scripts\python.exe`

After this the warnings disappear. The app itself always works fine from terminal.

---

## 📋 Requirements

- Python 3.9–3.12
- Webcam
- Windows (Music mode uses `winsound` — other modes work cross-platform)

---

## 📁 Project Structure

```
ArcaneVision/
├── main.py                  # Entry point and render loop
├── requirements.txt
├── setup.bat                # One-click install + run (Windows)
│
├── core/
│   ├── utils.py             # Color helpers, drawing primitives, sparkles
│   └── tracker.py           # Gesture detection (fist, open hand, palm center...)
│
├── modes/
│   ├── strange_mode.py
│   ├── earth_mode.py
│   ├── energy_mode.py
│   ├── fire_mode.py
│   ├── repulsor_mode.py
│   ├── dragon_ball_mode.py
│   ├── multiplayer_mode.py
│   ├── airpaint_mode.py
│   ├── music_mode.py
│   ├── magic_wand_mode.py
│   └── mirror_mode.py
│
├── ui/
│   └── selection.py         # Animated mode selection window (Tkinter)
│
└── assets/                  # Future: sounds, icons, demo GIFs
```

---

## 🗺️ Roadmap

- [ ] Cross-platform audio (replace `winsound`)
- [ ] Config file for sensitivity/threshold tuning per mode
- [ ] Session recording (export as video)
- [ ] macOS & Linux full support

---

## 📄 License

MIT — free to use, modify, and share.

---

<div align="center">
Made with 🖐️ and too much caffeine
</div>
