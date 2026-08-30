"""
Car entity containing sprite rendering, physics binding, tire skid marks, and smoke particle emitter.
"""
import math
import os
import random
import pygame
from .config import ASSETS_DIR, CAR_SPECS, SCREEN_WIDTH, SCREEN_HEIGHT, SURF_ROAD, SURF_CURB, SURF_OFFROAD
from .physics import VehiclePhysics

class SmokeParticle:
    def __init__(self, pos, velocity):
        self.pos = pygame.math.Vector2(pos)
        self.vel = pygame.math.Vector2(velocity) + pygame.math.Vector2(random.uniform(-10, 10), random.uniform(-10, 10))
        self.radius = random.uniform(4.0, 9.0)
        self.max_radius = self.radius + random.uniform(12.0, 20.0)
        self.life = 1.0  # 1.0 down to 0.0
        self.decay = random.uniform(1.8, 2.5)  # decay per second
        self.gray = random.randint(210, 245)

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= 0.92  # air drag on smoke
        self.life -= self.decay * dt
        self.radius += (self.max_radius - self.radius) * 3.5 * dt

    def draw(self, surface):
        if self.life > 0:
            alpha = int(self.life * 140)
            s = pygame.Surface((int(self.radius * 2), int(self.radius * 2)), pygame.SRCALPHA)
            color = (self.gray, self.gray, self.gray, alpha)
            pygame.draw.circle(s, color, (int(self.radius), int(self.radius)), int(self.radius))
            surface.blit(s, (self.pos.x - self.radius, self.pos.y - self.radius))

class Car:
    def __init__(self, car_id=1, scale=1.0):
        self.car_id = car_id
        self.scale = scale
        self.specs = CAR_SPECS.get(car_id, CAR_SPECS[1])
        self.physics = VehiclePhysics(self.specs)
        
        # Load and scale sprite
        sprite_name = self.specs["sprite"]
        sprite_path = os.path.join(ASSETS_DIR, sprite_name)
        if os.path.exists(sprite_path):
            raw_img = pygame.image.load(sprite_path)
            if pygame.display.get_surface():
                self.base_image = raw_img.convert_alpha()
            else:
                self.base_image = raw_img
        else:
            # Fallback procedural car surface
            self.base_image = pygame.Surface((28, 58), pygame.SRCALPHA)
            pygame.draw.rect(self.base_image, self.specs["color_theme"], (0, 0, 28, 58), border_radius=6)
            pygame.draw.rect(self.base_image, (30, 30, 30), (4, 18, 20, 16), border_radius=3)
            
        if self.scale != 1.0:
            sw = max(6, int(self.base_image.get_width() * self.scale))
            sh = max(10, int(self.base_image.get_height() * self.scale))
            self.base_image = pygame.transform.smoothscale(self.base_image, (sw, sh))
            
        self.width = self.base_image.get_width()
        self.length = self.base_image.get_height()
        
        # Visual effects
        self.particles = []
        self.skid_canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.prev_wheel_positions = None
        
        # Previous physics pos for crossing calculation
        self.prev_pos = pygame.math.Vector2(0, 0)
        
        # Simulated gearbox for tachometer / RPM
        self.gear = 1
        self.rpm = 1000
        self.crashed_barrier = False

    def reset(self, start_pos, start_angle):
        self.physics.reset(start_pos, start_angle)
        self.prev_pos = pygame.math.Vector2(start_pos)
        self.particles.clear()
        self.skid_canvas.fill((0, 0, 0, 0))
        self.prev_wheel_positions = None
        self.gear = 1
        self.rpm = 1000
        self.crashed_barrier = False

    def get_wheel_positions(self):
        """Returns world positions of the 4 tires."""
        rad = math.radians(self.physics.angle)
        fwd = pygame.math.Vector2(math.sin(rad), -math.cos(rad))
        right = pygame.math.Vector2(math.cos(rad), math.sin(rad))
        
        half_w = self.width * 0.42
        half_l = self.length * 0.38
        
        pos = self.physics.pos
        fl = pos + fwd * half_l - right * half_w
        fr = pos + fwd * half_l + right * half_w
        rl = pos - fwd * half_l - right * half_w
        rr = pos - fwd * half_l + right * half_w
        return {"FL": fl, "FR": fr, "RL": rl, "RR": rr}

    def update(self, dt, inputs, track):
        """
        inputs: dict with {"throttle": float, "steer": float, "handbrake": bool}
        """
        self.prev_pos = pygame.math.Vector2(self.physics.pos)
        self.crashed_barrier = False
        
        # Determine surface under wheels
        surface = track.get_wheel_surfaces(self.physics.pos, self.physics.angle, self.width * 0.4, self.length * 0.4)
        
        # Physics update
        self.physics.update(
            dt,
            throttle=inputs.get("throttle", 0.0),
            steer=inputs.get("steer", 0.0),
            handbrake=inputs.get("handbrake", False),
            surface_type=surface
        )
        
        # Hard track bounds barrier constraint:
        # As soon as car leaves track bounds (>20% into grass/mud), completely stop the car
        if not track.is_within_track_bounds(self.physics.pos):
            self.crashed_barrier = True
            speed = self.physics.velocity.length()
            if speed >= 180.0:
                self.physics.crash_event = "heavy"
            elif speed >= 30.0:
                self.physics.crash_event = "light"
                
            self.physics.pos = pygame.math.Vector2(self.prev_pos)
            self.physics.velocity = pygame.math.Vector2(0, 0)
            self.physics.forward_speed = 0.0
            self.physics.lateral_speed = 0.0
        
        # Wheels & Skid Marks
        wheel_pos = self.get_wheel_positions()
        speed = self.physics.velocity.length()
        
        is_hard_braking = inputs.get("throttle", 0.0) < -0.4 and self.physics.forward_speed > 100.0
        should_skid = (self.physics.is_drifting or inputs.get("handbrake", False) or is_hard_braking) and (speed > 60.0)
        
        if should_skid:
            # Draw skid lines on skid_canvas from prev rear wheel positions to current
            if self.prev_wheel_positions is not None:
                skid_alpha = int(min(255, 60 + self.physics.slip_angle * 3.5))
                skid_color = (25, 25, 25, skid_alpha)
                pygame.draw.line(self.skid_canvas, skid_color, self.prev_wheel_positions["RL"], wheel_pos["RL"], 4)
                pygame.draw.line(self.skid_canvas, skid_color, self.prev_wheel_positions["RR"], wheel_pos["RR"], 4)
            
            # Emit smoke particles from rear wheels
            if random.random() < 0.85:
                rear_vel = self.physics.velocity * 0.15
                self.particles.append(SmokeParticle(wheel_pos["RL"], rear_vel))
                self.particles.append(SmokeParticle(wheel_pos["RR"], rear_vel))
        
        self.prev_wheel_positions = wheel_pos
        
        # Update particles
        for p in self.particles[:]:
            p.update(dt)
            if p.life <= 0:
                self.particles.remove(p)
        
        # Update simulated RPM & Gearbox
        self._update_transmission()

    def _update_transmission(self):
        speed_ratio = min(1.0, max(0.0, self.physics.forward_speed / self.physics.top_speed))
        # 5 gear ratios
        gear_ranges = [0.22, 0.44, 0.68, 0.88, 1.0]
        current_gear = 1
        for i, g_max in enumerate(gear_ranges):
            if speed_ratio <= g_max:
                current_gear = i + 1
                break
        self.gear = current_gear
        
        # Compute RPM within gear (1000 - 8500 RPM)
        prev_range = 0.0 if current_gear == 1 else gear_ranges[current_gear - 2]
        curr_range = gear_ranges[current_gear - 1]
        gear_pct = (speed_ratio - prev_range) / max(0.01, curr_range - prev_range)
        self.rpm = int(1200 + gear_pct * 7000 + (random.randint(-50, 50) if self.physics.throttle_input > 0 else 0))

    def draw_skids(self, surface):
        surface.blit(self.skid_canvas, (0, 0))

    def draw(self, surface):
        # Draw tire smoke particles
        for p in self.particles:
            p.draw(surface)
            
        # Draw car sprite rotated by -angle (Pygame rotates counter-clockwise)
        rotated_image = pygame.transform.rotate(self.base_image, -self.physics.angle)
        rect = rotated_image.get_rect(center=(int(self.physics.pos.x), int(self.physics.pos.y)))
        surface.blit(rotated_image, rect.topleft)

    def draw_shadow(self, surface):
        """Draws subtle dynamic shadow underneath the car."""
        shadow = pygame.Surface((self.width, self.length), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (10, 10, 15, 80), (0, 0, self.width, self.length))
        rotated_shadow = pygame.transform.rotate(shadow, -self.physics.angle)
        offset_pos = self.physics.pos + pygame.math.Vector2(5, 7)
        rect = rotated_shadow.get_rect(center=(int(offset_pos.x), int(offset_pos.y)))
        surface.blit(rotated_shadow, rect.topleft)
