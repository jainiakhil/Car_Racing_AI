"""
Track management, surface collision detection, checkpoint gates, and hard boundary barrier containment.
Uses the natural checkered start/finish line at the top straight and enforces hard barrier arrest at track bounds.
"""
import math
import os
import pygame
import numpy as np
from PIL import Image, ImageFilter
from .config import (
    TRACK_IMG_PATH, TRACK_MASK_PATH, CHECKPOINTS, START_POS, START_ANGLE,
    SURF_ROAD, SURF_CURB, SURF_OFFROAD, COLOR_ACCENT, COLOR_WHITE, COLOR_ACCENT_RED,
    MAP_CONFIGS
)

def ccw(A, B, C):
    return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])

def line_segments_intersect(A, B, C, D):
    """Returns True if line segment AB intersects line segment CD."""
    return ccw(A, C, D) != ccw(B, C, D) and ccw(A, B, C) != ccw(A, B, D)

class Track:
    def __init__(self, map_key="emerald"):
        self.map_key = map_key if map_key in MAP_CONFIGS else "emerald"
        self.config = MAP_CONFIGS[self.map_key]
        self.name = self.config["name"]
        self.theme = self.config["theme"]
        self.description = self.config["description"]
        
        # Load visual track background
        img_path = self.config["image_path"]
        if os.path.exists(img_path):
            raw_img = pygame.image.load(img_path)
            if pygame.display.get_surface():
                self.track_surface = raw_img.convert()
            else:
                self.track_surface = raw_img
        else:
            self.track_surface = pygame.Surface((1280, 720))
            self.track_surface.fill((30, 80, 40))

        # Load precision surface mask array
        mask_path = self.config["mask_path"]
        if os.path.exists(mask_path):
            mask_pil = Image.open(mask_path).convert("L")
            self.mask_arr = np.array(mask_pil)
        else:
            self.mask_arr = np.ones((720, 1280), dtype=np.uint8) * 255
            
        self.width = self.mask_arr.shape[1]
        self.height = self.mask_arr.shape[0]
        
        # Precompute allowed track containment barrier mask (~20% margin into mud/grass)
        drivable_binary = (self.mask_arr >= 120).astype(np.uint8) * 255
        pil_drivable = Image.fromarray(drivable_binary)
        # 7px dilation allows riding curbs and slight 20% edge overhang before stopping dead
        buffered = pil_drivable.filter(ImageFilter.MaxFilter(size=7))
        self.barrier_mask = np.array(buffered) > 0
        
        # Checkpoints setup
        self.checkpoints = self.config["checkpoints"]
        self.num_checkpoints = len(self.checkpoints)
        
        # Surface definitions
        self.surf_offroad = self.config.get("surf_offroad", SURF_OFFROAD)

    def is_within_track_bounds(self, pos):
        """Returns True if pos is within the allowed track & curb boundary."""
        ix = int(np.clip(pos.x, 0, self.width - 1))
        iy = int(np.clip(pos.y, 0, self.height - 1))
        return bool(self.barrier_mask[iy, ix])

    def get_surface_at(self, x, y):
        ix = int(np.clip(x, 0, self.width - 1))
        iy = int(np.clip(y, 0, self.height - 1))
        val = self.mask_arr[iy, ix]
        if val >= 220:
            return SURF_ROAD
        elif val >= 120:
            return SURF_CURB
        else:
            return self.surf_offroad

    def get_wheel_surfaces(self, car_pos, car_angle, half_w=14, half_l=26):
        """
        Samples the 4 wheel contact points of the car to determine blended surface grip.
        """
        rad = math.radians(car_angle)
        fwd = pygame.math.Vector2(math.sin(rad), -math.cos(rad))
        right = pygame.math.Vector2(math.cos(rad), math.sin(rad))
        
        fl = car_pos + fwd * half_l - right * half_w
        fr = car_pos + fwd * half_l + right * half_w
        rl = car_pos - fwd * half_l - right * half_w
        rr = car_pos - fwd * half_l + right * half_w
        
        surfaces = [
            self.get_surface_at(fl.x, fl.y),
            self.get_surface_at(fr.x, fr.y),
            self.get_surface_at(rl.x, rl.y),
            self.get_surface_at(rr.x, rr.y),
        ]
        
        offroad_count = sum(1 for s in surfaces if s["name"] == SURF_OFFROAD["name"])
        curb_count = sum(1 for s in surfaces if s["name"] == SURF_CURB["name"])
        
        if offroad_count >= 3:
            return SURF_OFFROAD
        elif curb_count >= 1:
            return SURF_CURB
        else:
            return SURF_ROAD

    def check_checkpoint_cross(self, prev_pos, curr_pos, expected_cp_index):
        """
        Tests if the vehicle crossed the expected checkpoint gate between prev_pos and curr_pos.
        """
        if expected_cp_index < 0 or expected_cp_index >= self.num_checkpoints:
            return False
            
        cp = self.checkpoints[expected_cp_index]
        cp_p1, cp_p2 = cp["line"]
        
        # 1. Direct segment intersection check
        crossed = line_segments_intersect((prev_pos.x, prev_pos.y), (curr_pos.x, curr_pos.y), cp_p1, cp_p2)
        
        # 2. Proximity boundary check (if car is very close to gate mid-line)
        if not crossed:
            # Check if car position is between p1 and p2 with small orthogonal distance
            min_x = min(cp_p1[0], cp_p2[0]) - 25
            max_x = max(cp_p1[0], cp_p2[0]) + 25
            min_y = min(cp_p1[1], cp_p2[1]) - 25
            max_y = max(cp_p1[1], cp_p2[1]) + 25
            if min_x <= curr_pos.x <= max_x and min_y <= curr_pos.y <= max_y:
                crossed = True
                
        if crossed:
            travel_vec = curr_pos - prev_pos
            if travel_vec.length() > 0.1 and "target_heading" in cp and cp["target_heading"] is not None:
                t_heading = pygame.math.Vector2(cp["target_heading"])
                if travel_vec.dot(t_heading) >= -0.5:
                    return True
                return False
            return True
        return False

    def draw(self, surface):
        surface.blit(self.track_surface, (0, 0))

    def draw_debug_checkpoints(self, surface, current_cp_index):
        for i, cp in enumerate(self.checkpoints):
            p1, p2 = cp["line"]
            color = COLOR_ACCENT if i == current_cp_index else (100, 100, 100)
            pygame.draw.line(surface, color, p1, p2, 2)
            mid = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2)
            pygame.draw.circle(surface, color, mid, 4)
