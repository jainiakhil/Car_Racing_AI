"""
Configuration and constants for the 2D Top-Down Racing Game.
Supports 11 racecars, top checkered start/finish line, balanced off-road physics, and real sound assets.
"""
import os
import pygame

# --- Window & Display ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Apex Drift: 2D Racing Championship"

# --- Asset Paths ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
TRACK_IMG_PATH = os.path.join(ASSETS_DIR, "racetrack.png")
TRACK_MASK_PATH = os.path.join(ASSETS_DIR, "track_mask.png")

# --- Color Palette ---
COLOR_BG_DARK = (18, 22, 30)
COLOR_PANEL_BG = (24, 30, 42, 190)
COLOR_ACCENT = (0, 210, 255)
COLOR_ACCENT_HOVER = (80, 230, 255)
COLOR_ACCENT_RED = (255, 60, 80)
COLOR_ACCENT_GOLD = (255, 200, 40)
COLOR_ACCENT_GREEN = (40, 220, 120)
COLOR_WHITE = (245, 248, 255)
COLOR_GRAY = (140, 150, 165)
COLOR_DARK_GRAY = (45, 52, 65)

# --- Surface Physics Multipliers ---
# Grip: lateral friction multiplier
# Drag: rolling resistance deceleration factor
SURF_ROAD = {"grip": 1.0, "drag": 1.0, "max_speed_ratio": 1.0, "name": "Asphalt"}
SURF_CURB = {"grip": 0.88, "drag": 1.15, "max_speed_ratio": 0.95, "name": "Curb"}
# Offroad tuned: 15% easier than original (punishes cutting/leaving track but allows controlled exit)
SURF_OFFROAD = {"grip": 0.44, "drag": 3.8, "max_speed_ratio": 0.48, "name": "Grass / Off-road"}

# --- Car Profiles (11 Distinct Racecars) ---
CAR_SPECS = {
    1: {
        "name": "Apex GT",
        "class": "Balanced GT",
        "description": "Well-balanced all-rounder with predictable handling and solid top speed.",
        "sprite": "racecar_1.png",
        "preview": "racecar_1_preview.png",
        "color_theme": (220, 40, 40),
        "top_speed": 540.0,
        "reverse_speed": 180.0,
        "acceleration": 520.0,
        "braking": 800.0,
        "steering_speed": 170.0,
        "grip": 1.0,
        "drift_recovery": 3.8,
        "drift_slide": 0.84,
        "weight": 1150,
        "stats": {"Speed": 78, "Accel": 76, "Handling": 82, "Drift": 74}
    },
    2: {
        "name": "Veloce RS",
        "class": "Speed Demon",
        "description": "Blistering top speed and straight-line acceleration with twin-turbo power.",
        "sprite": "racecar_2.png",
        "preview": "racecar_2_preview.png",
        "color_theme": (35, 110, 210),
        "top_speed": 620.0,
        "reverse_speed": 190.0,
        "acceleration": 610.0,
        "braking": 820.0,
        "steering_speed": 150.0,
        "grip": 0.88,
        "drift_recovery": 3.2,
        "drift_slide": 0.88,
        "weight": 1220,
        "stats": {"Speed": 96, "Accel": 92, "Handling": 68, "Drift": 65}
    },
    3: {
        "name": "Solar Flare",
        "class": "Sprint Specialist",
        "description": "Rapid acceleration and quick corner exit power with lightweight chassis.",
        "sprite": "racecar_3.png",
        "preview": "racecar_3_preview.png",
        "color_theme": (235, 180, 25),
        "top_speed": 530.0,
        "reverse_speed": 175.0,
        "acceleration": 580.0,
        "braking": 810.0,
        "steering_speed": 175.0,
        "grip": 0.95,
        "drift_recovery": 4.0,
        "drift_slide": 0.82,
        "weight": 1120,
        "stats": {"Speed": 76, "Accel": 88, "Handling": 84, "Drift": 72}
    },
    4: {
        "name": "Emerald Ghost",
        "class": "Downforce Grip",
        "description": "Extreme aerodynamic downforce. Corners razor-sharp with minimal slip.",
        "sprite": "racecar_4.png",
        "preview": "racecar_4_preview.png",
        "color_theme": (45, 185, 95),
        "top_speed": 525.0,
        "reverse_speed": 180.0,
        "acceleration": 530.0,
        "braking": 870.0,
        "steering_speed": 185.0,
        "grip": 1.25,
        "drift_recovery": 5.0,
        "drift_slide": 0.68,
        "weight": 1100,
        "stats": {"Speed": 75, "Accel": 80, "Handling": 98, "Drift": 55}
    },
    5: {
        "name": "Midnight Surge",
        "class": "Drift King",
        "description": "High steering agility and smooth lateral breakaway for massive power slides.",
        "sprite": "racecar_5.png",
        "preview": "racecar_5_preview.png",
        "color_theme": (120, 75, 190),
        "top_speed": 515.0,
        "reverse_speed": 170.0,
        "acceleration": 500.0,
        "braking": 760.0,
        "steering_speed": 195.0,
        "grip": 0.78,
        "drift_recovery": 4.6,
        "drift_slide": 0.95,
        "weight": 1070,
        "stats": {"Speed": 72, "Accel": 74, "Handling": 86, "Drift": 99}
    },
    6: {
        "name": "Inferno Turbo",
        "class": "Supercharged V8",
        "description": "Explosive torque and thunderous horsepower with aggressive tail kicks.",
        "sprite": "racecar_6.png",
        "preview": "racecar_6_preview.png",
        "color_theme": (230, 95, 30),
        "top_speed": 590.0,
        "reverse_speed": 185.0,
        "acceleration": 590.0,
        "braking": 790.0,
        "steering_speed": 160.0,
        "grip": 0.85,
        "drift_recovery": 3.4,
        "drift_slide": 0.90,
        "weight": 1250,
        "stats": {"Speed": 90, "Accel": 90, "Handling": 72, "Drift": 84}
    },
    7: {
        "name": "Cyber Teal",
        "class": "Aero Prototype",
        "description": "Futuristic race engineering with ultra-stable high-speed lane transitions.",
        "sprite": "racecar_7.png",
        "preview": "racecar_7_preview.png",
        "color_theme": (30, 190, 185),
        "top_speed": 560.0,
        "reverse_speed": 180.0,
        "acceleration": 540.0,
        "braking": 840.0,
        "steering_speed": 175.0,
        "grip": 1.10,
        "drift_recovery": 4.2,
        "drift_slide": 0.76,
        "weight": 1140,
        "stats": {"Speed": 82, "Accel": 82, "Handling": 90, "Drift": 68}
    },
    8: {
        "name": "Desert Dune",
        "class": "Rally Spec",
        "description": "Reinforced suspension and enhanced traction on track edges and curbs.",
        "sprite": "racecar_8.png",
        "preview": "racecar_8_preview.png",
        "color_theme": (200, 155, 80),
        "top_speed": 510.0,
        "reverse_speed": 175.0,
        "acceleration": 510.0,
        "braking": 800.0,
        "steering_speed": 170.0,
        "grip": 1.05,
        "drift_recovery": 4.0,
        "drift_slide": 0.80,
        "weight": 1180,
        "stats": {"Speed": 70, "Accel": 76, "Handling": 85, "Drift": 75}
    },
    9: {
        "name": "Crimson Pulse",
        "class": "Agile Clubsport",
        "description": "Ultra-responsive steering and snappy braking for tight technical chicanes.",
        "sprite": "racecar_9.png",
        "preview": "racecar_9_preview.png",
        "color_theme": (195, 45, 60),
        "top_speed": 535.0,
        "reverse_speed": 180.0,
        "acceleration": 535.0,
        "braking": 880.0,
        "steering_speed": 190.0,
        "grip": 1.08,
        "drift_recovery": 4.4,
        "drift_slide": 0.78,
        "weight": 1090,
        "stats": {"Speed": 77, "Accel": 81, "Handling": 92, "Drift": 76}
    },
    10: {
        "name": "Stealth Mirage",
        "class": "Featherweight",
        "description": "Sub-ton lightweight body with instant turn-in response and sharp acceleration.",
        "sprite": "racecar_10.png",
        "preview": "racecar_10_preview.png",
        "color_theme": (85, 125, 155),
        "top_speed": 545.0,
        "reverse_speed": 180.0,
        "acceleration": 570.0,
        "braking": 850.0,
        "steering_speed": 195.0,
        "grip": 1.02,
        "drift_recovery": 4.3,
        "drift_slide": 0.82,
        "weight": 1040,
        "stats": {"Speed": 80, "Accel": 87, "Handling": 94, "Drift": 80}
    },
    11: {
        "name": "Titan Carbon",
        "class": "Hypercar Concept",
        "description": "Massive hybrid powertrain delivering relentless top-end speed and grip.",
        "sprite": "racecar_11.png",
        "preview": "racecar_11_preview.png",
        "color_theme": (135, 95, 105),
        "top_speed": 605.0,
        "reverse_speed": 190.0,
        "acceleration": 595.0,
        "braking": 860.0,
        "steering_speed": 165.0,
        "grip": 1.05,
        "drift_recovery": 3.9,
        "drift_slide": 0.82,
        "weight": 1200,
        "stats": {"Speed": 94, "Accel": 91, "Handling": 86, "Drift": 78}
    }
}

# --- Starting Grid & Track Checkpoints ---
# Starting on top straight behind the checkered line heading East (angle 90.0)
START_POS = (490.0, 114.0)
START_ANGLE = 90.0  # Facing right (+X)

# Default Track 1 Sequential checkpoints
CHECKPOINTS = [
    # 0: Checkered Start / Finish Line (top straight, x=575, y=60..165, heading East)
    {"line": ((575, 60), (575, 165)), "name": "Start/Finish", "target_heading": (1, 0)},
    # 1: Sector 1 (Right corridor, y=220, x=880..1120, heading South)
    {"line": ((880, 220), (1120, 220)), "name": "Sector 1 (East)", "target_heading": (0, 1)},
    # 2: Sector 2 (Bottom straight, x=600, y=550..670, heading West)
    {"line": ((600, 550), (600, 670)), "name": "Sector 2 (South)", "target_heading": (-1, 0)},
    # 3: Sector 3 (Left corridor, y=220, x=40..180, heading North)
    {"line": ((40, 220), (180, 220)), "name": "Sector 3 (West)", "target_heading": (0, -1)},
]

# --- Multi-Map Registry ---
MAP_CONFIGS = {
    "emerald": {
        "id": 1,
        "key": "emerald",
        "name": "Emerald Circuit",
        "theme": "Grass / Meadow",
        "description": "High-speed asphalt circuit winding through lush green meadows.",
        "image_path": TRACK_IMG_PATH,
        "mask_path": TRACK_MASK_PATH,
        "car_scale": 1.0,
        "surf_offroad": SURF_OFFROAD,
        "start_pos_solo": (490.0, 114.0),
        "start_pos_player_duel": (505.0, 114.0),
        "start_pos_ai_duel": (445.0, 114.0),
        "start_angle": 90.0,
        "ai_training_allowed": True,
        "checkpoints": CHECKPOINTS
    },
    "dust_devil": {
        "id": 2,
        "key": "dust_devil",
        "name": "Dust Devil Speedway",
        "theme": "Dirt / Canyon",
        "description": "Technical dirt circuit with hairpin peaks, chicanes, and dusty off-road.",
        "image_path": os.path.join(ASSETS_DIR, "racetrack_2.png"),
        "mask_path": os.path.join(ASSETS_DIR, "track_2_mask.png"),
        "car_scale": 0.5,
        "surf_offroad": {"grip": 0.40, "drag": 3.9, "max_speed_ratio": 0.45, "name": "Dirt / Off-road"},
        "start_pos_solo": (680.0, 87.0),
        "start_pos_player_duel": (695.0, 87.0),
        "start_pos_ai_duel": (635.0, 87.0),
        "start_angle": 90.0,
        "ai_training_allowed": False,
        "checkpoints": [
            {"name": "Start/Finish", "line": ((736, 60), (736, 115)), "target_heading": (1, 0)},
            {"name": "Sector 1 (East Descent)", "line": ((1115, 300), (1185, 300)), "target_heading": (0, 1)},
            {"name": "Sector 2 (Loop 1)", "line": ((850, 500), (920, 500)), "target_heading": (0, 1)},
            {"name": "Sector 3 (Ridge Peak 2)", "line": ((640, 160), (640, 220)), "target_heading": (1, 0)},
            {"name": "Sector 4 (South Chicanes)", "line": ((500, 515), (500, 580)), "target_heading": (-1, 0)},
            {"name": "Sector 5 (Ridge Peak 3)", "line": ((395, 160), (395, 220)), "target_heading": (-1, 0)},
            {"name": "Sector 6 (South-West Hairpin)", "line": ((105, 580), (175, 580)), "target_heading": (0, 1)},
            {"name": "Sector 7 (West Ascent)", "line": ((115, 260), (185, 260)), "target_heading": (0, -1)}
        ]
    }
}

MAP_LIST = ["emerald", "dust_devil"]

# Default total laps
TOTAL_LAPS = 3
