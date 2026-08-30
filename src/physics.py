"""
Physics engine and vehicle dynamics for 2D top-down racing.
Implements acceleration, braking, speed-dependent steering, lateral friction, slip angles, and drifting.
"""
import math
import pygame
from .config import SURF_ROAD, SURF_CURB, SURF_OFFROAD, SCREEN_WIDTH, SCREEN_HEIGHT

class VehiclePhysics:
    def __init__(self, specs):
        self.specs = specs
        
        # Current State
        self.pos = pygame.math.Vector2(0, 0)
        self.velocity = pygame.math.Vector2(0, 0)
        self.angle = 0.0          # Degrees. 0 = North (Up), 90 = East (Right), 180 = South, 270 = West
        self.angular_velocity = 0.0
        
        # Vehicle characteristics
        self.top_speed = specs["top_speed"]
        self.reverse_speed = specs["reverse_speed"]
        self.acceleration = specs["acceleration"]
        self.braking = specs["braking"]
        self.base_steering_speed = specs["steering_speed"]
        self.base_grip = specs["grip"]
        self.drift_recovery = specs["drift_recovery"]
        self.drift_slide = specs["drift_slide"]
        
        # Dynamic telemetry
        self.forward_speed = 0.0
        self.lateral_speed = 0.0
        self.slip_angle = 0.0
        self.is_drifting = False
        self.drift_score = 0.0
        self.current_surface = SURF_ROAD
        self.throttle_input = 0.0
        self.steer_input = 0.0
        self.handbrake_input = False

    def reset(self, start_pos, start_angle):
        self.pos = pygame.math.Vector2(start_pos)
        self.velocity = pygame.math.Vector2(0, 0)
        self.angle = float(start_angle)
        self.angular_velocity = 0.0
        self.forward_speed = 0.0
        self.lateral_speed = 0.0
        self.slip_angle = 0.0
        self.is_drifting = False
        self.drift_score = 0.0
        self.current_surface = SURF_ROAD

    def get_heading_vector(self):
        rad = math.radians(self.angle)
        return pygame.math.Vector2(math.sin(rad), -math.cos(rad))

    def get_right_vector(self):
        rad = math.radians(self.angle)
        return pygame.math.Vector2(math.cos(rad), math.sin(rad))

    def get_normalized_speed(self):
        return max(-0.5, min(1.0, self.forward_speed / max(1.0, self.top_speed)))

    def get_speed_kmh(self):
        return int(self.velocity.length() * 0.6)

    def update(self, dt, throttle, steer, handbrake, surface_type=SURF_ROAD):
        """
        Updates the vehicle physics step for delta time dt (seconds).
        throttle: float in [-1.0, 1.0] (1.0 = full forward, -1.0 = brake/reverse)
        steer: float in [-1.0, 1.0] (-1.0 = left, 1.0 = right)
        handbrake: bool (spacebar)
        surface_type: dict with surface grip & drag multipliers
        """
        self.current_surface = surface_type
        self.throttle_input = throttle
        self.steer_input = steer
        self.handbrake_input = handbrake
        
        heading = self.get_heading_vector()
        right = self.get_right_vector()
        
        # Current local velocity projections
        self.forward_speed = self.velocity.dot(heading)
        self.lateral_speed = self.velocity.dot(right)
        total_speed = self.velocity.length()
        
        # 1. Steering dynamics (Speed-dependent responsiveness)
        if abs(self.forward_speed) > 10.0 or abs(self.lateral_speed) > 20.0:
            # Steering is highest at medium speeds and smoothly scales at high speeds
            speed_factor = min(1.0, total_speed / (self.top_speed * 0.4))
            high_speed_damp = max(0.65, 1.0 - (total_speed / self.top_speed) * 0.35)
            
            # If moving in reverse, invert steering direction
            reverse_mult = -1.0 if self.forward_speed < -10.0 else 1.0
            
            turn_rate = self.base_steering_speed * speed_factor * high_speed_damp * reverse_mult
            # Handbrake boosts rotational agility for initiating sharp drift
            if handbrake:
                turn_rate *= 1.35
            
            self.angle = (self.angle + steer * turn_rate * dt) % 360.0
            # Recalculate heading vectors after steering
            heading = self.get_heading_vector()
            right = self.get_right_vector()
            self.forward_speed = self.velocity.dot(heading)
            self.lateral_speed = self.velocity.dot(right)
        
        # 2. Longitudinal Forces (Throttle, Braking, Drag)
        effective_max_speed = self.top_speed * surface_type["max_speed_ratio"]
        f_long = 0.0
        
        if throttle > 0:
            # Accelerating forward
            if self.forward_speed < effective_max_speed:
                accel_mult = max(0.2, 1.0 - (self.forward_speed / effective_max_speed) * 0.7)
                f_long += self.acceleration * throttle * accel_mult
        elif throttle < 0:
            # Braking or Reversing
            if self.forward_speed > 10.0:
                # Active Braking
                f_long -= self.braking * abs(throttle)
            else:
                # Reverse gear
                if self.forward_speed > -self.reverse_speed:
                    f_long -= self.acceleration * 0.55 * abs(throttle)
        
        # Rolling resistance & aerodynamic drag
        drag_coeff = 0.0018 * surface_type["drag"]
        rolling_resistance = 180.0 * surface_type["drag"]
        
        if abs(self.forward_speed) > 1.0:
            drag_force = (self.forward_speed ** 2) * drag_coeff * (1 if self.forward_speed > 0 else -1)
            drag_force += rolling_resistance * (1 if self.forward_speed > 0 else -1)
            f_long -= drag_force
        else:
            if abs(throttle) < 0.05:
                self.forward_speed = 0.0
        
        # 3. Lateral Grip & Drifting Dynamics
        effective_grip = self.base_grip * surface_type["grip"]
        grip_threshold = 120.0 * effective_grip
        
        # Slip angle calculation (angle between heading and velocity)
        if total_speed > 30.0:
            self.slip_angle = math.degrees(math.atan2(abs(self.lateral_speed), abs(self.forward_speed) + 1.0))
        else:
            self.slip_angle = 0.0
        
        # Check if car is drifting
        is_slide_condition = (abs(self.lateral_speed) > grip_threshold) or (handbrake and total_speed > 60.0)
        self.is_drifting = is_slide_condition and (total_speed > 70.0)
        
        if self.is_drifting:
            # Dynamic sliding friction - lateral slide preserved
            slide_retention = self.drift_slide
            lateral_decay = max(0.1, (1.0 - slide_retention) * 8.0)
            self.lateral_speed -= self.lateral_speed * lateral_decay * dt
            
            # Accumulate drift score if in a healthy drift angle
            if 15.0 < self.slip_angle < 75.0 and total_speed > 100.0:
                score_gain = (self.slip_angle * (total_speed / 100.0)) * dt * 10.0
                self.drift_score += score_gain
        else:
            # High static grip restores lateral speed quickly
            grip_restoration = 14.0 * effective_grip * self.drift_recovery
            self.lateral_speed -= self.lateral_speed * min(1.0, grip_restoration * dt)
        
        # Handbrake extra deceleration
        if handbrake:
            self.forward_speed -= self.forward_speed * 1.8 * dt
        
        # 4. Integrate Velocity & Position
        self.forward_speed += f_long * dt
        self.velocity = (heading * self.forward_speed) + (right * self.lateral_speed)
        self.pos += self.velocity * dt
        
        # 5. Boundary Wall Elastic Collision (Keep car on screen)
        margin = 25
        self.crash_event = None
        hit_speed = self.velocity.length()
        hit_wall = False
        
        if self.pos.x < margin:
            self.pos.x = margin
            self.velocity.x = abs(self.velocity.x) * 0.4
            hit_wall = True
        elif self.pos.x > SCREEN_WIDTH - margin:
            self.pos.x = SCREEN_WIDTH - margin
            self.velocity.x = -abs(self.velocity.x) * 0.4
            hit_wall = True
            
        if self.pos.y < margin:
            self.pos.y = margin
            self.velocity.y = abs(self.velocity.y) * 0.4
            hit_wall = True
        elif self.pos.y > SCREEN_HEIGHT - margin:
            self.pos.y = SCREEN_HEIGHT - margin
            self.velocity.y = -abs(self.velocity.y) * 0.4
            hit_wall = True
            
        if hit_wall:
            if hit_speed >= 180.0:
                self.crash_event = "heavy"
            elif hit_speed >= 30.0:
                self.crash_event = "light"

    def get_speed_kmh(self):
        # Convert pixels/s to simulated km/h
        return self.velocity.length() * 0.48
