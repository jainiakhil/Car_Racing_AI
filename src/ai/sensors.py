"""
Multi-Raycast Distance Sensor System for AI Vehicle Perception.
Casts 7 radiating rays from the front of the car and measures distance to track bounds.
"""
import math
import pygame
import numpy as np

# 7 Sensor Ray Angles relative to vehicle forward heading (degrees)
SENSOR_ANGLES = [-90.0, -60.0, -30.0, 0.0, 30.0, 60.0, 90.0]
MAX_RAY_DISTANCE = 320.0  # Max sight distance in pixels
RAY_STEP = 4.0            # Precision ray marching step size

class RaycastSensor:
    def __init__(self, angles=SENSOR_ANGLES, max_dist=MAX_RAY_DISTANCE, step=RAY_STEP):
        self.angles = angles
        self.max_dist = max_dist
        self.step = step
        self.num_rays = len(angles)
        
        # Telemetry
        self.distances = [1.0] * self.num_rays  # Normalized in [0.0, 1.0]
        self.hit_points = [(0, 0)] * self.num_rays
        self.origin = pygame.math.Vector2(0, 0)

    def update(self, car_pos, car_angle, car_length, track, scale=1.0):
        """
        Casts all 7 rays from the front nose of the car against track barrier bounds.
        Returns: list of 7 normalized distance floats in [0.0, 1.0].
        """
        rad = math.radians(car_angle)
        fwd = pygame.math.Vector2(math.sin(rad), -math.cos(rad))
        
        # Origin at car front nose
        self.origin = car_pos + fwd * (car_length * 0.45)
        
        ox = self.origin.x
        oy = self.origin.y
        w, h = track.width, track.height
        barrier_mask = track.barrier_mask
        eff_max_dist = max(50.0, self.max_dist * scale)
        
        for i, angle_offset in enumerate(self.angles):
            ray_angle = car_angle + angle_offset
            ray_rad = math.radians(ray_angle)
            ray_dir = pygame.math.Vector2(math.sin(ray_rad), -math.cos(ray_rad))
            
            # Step along ray
            dist = 0.0
            hit_x, hit_y = ox, oy
            
            while dist < eff_max_dist:
                dist += self.step
                cx = int(ox + ray_dir.x * dist)
                cy = int(oy + ray_dir.y * dist)
                
                # Check if outside screen or outside allowed track barrier mask
                if cx < 0 or cx >= w or cy < 0 or cy >= h:
                    hit_x, hit_y = cx, cy
                    break
                    
                if not barrier_mask[cy, cx]:
                    hit_x, hit_y = cx, cy
                    break
            else:
                # Reached max sight distance without hitting a wall
                hit_x = int(ox + ray_dir.x * eff_max_dist)
                hit_y = int(oy + ray_dir.y * eff_max_dist)
                dist = eff_max_dist
                
            self.distances[i] = dist / eff_max_dist
            self.hit_points[i] = (hit_x, hit_y)
            
        return self.distances

    def draw(self, surface, color=(0, 240, 255), alpha=140):
        """Draws glowing sensor ray lines and terminal impact dots."""
        if not self.hit_points:
            return
            
        ox, oy = int(self.origin.x), int(self.origin.y)
        
        for i, (hx, hy) in enumerate(self.hit_points):
            dist_norm = self.distances[i]
            # Color gradient: Red (close danger) -> Yellow -> Cyan (open road)
            if dist_norm < 0.25:
                r_col = (255, 60, 80)
            elif dist_norm < 0.55:
                r_col = (255, 200, 40)
            else:
                r_col = color
                
            # Ray line
            pygame.draw.line(surface, r_col, (ox, oy), (hx, hy), 1)
            # Impact dot
            pygame.draw.circle(surface, r_col, (hx, hy), 3)
