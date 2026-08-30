"""
CarAgent Entity managing individual AI driver lifecycle, sensor polling, neural inference,
and continuous fitness evaluation.
"""
import math
import pygame
from .sensors import RaycastSensor
from .network import DrivingPolicyNN
from ..car import Car
from ..config import START_POS, START_ANGLE

class CarAgent:
    def __init__(self, agent_id, car_model_id=1, brain=None, scale=1.0):
        self.id = agent_id
        self.scale = scale
        self.car = Car(car_model_id, scale=scale)
        self.brain = brain if brain is not None else DrivingPolicyNN()
        self.sensor = RaycastSensor()
        
        # State & Fitness
        self.alive = True
        self.fitness = 0.0
        self.time_alive = 0.0
        self.death_reason = None
        self.lap_completed = False
        self.lap_time = 0.0
        self.current_lap = 1
        self.total_laps_completed = 0
        self.lap_times = []
        self.best_lap_time = None
        self.total_drift_points = 0.0
        self.next_checkpoint = 1
        self.total_checkpoints_passed = 0
        
        # Inactivity & Reverse watchdogs
        self.idle_timer = 0.0
        self.reverse_timer = 0.0
        self.time_since_checkpoint = 0.0
        self.top_speed_reached = 0.0
        
        # Visuals
        self.activations = None
        self.is_leader = False
        
        self.reset()

    def reset(self, start_pos=START_POS, start_angle=START_ANGLE, scale=None):
        if scale is not None:
            self.scale = scale
            self.car.scale = scale
        self.car.reset(start_pos, start_angle)
        self.alive = True
        self.fitness = 0.0
        self.time_alive = 0.0
        self.death_reason = None
        self.lap_completed = False
        self.lap_time = 0.0
        self.current_lap = 1
        self.total_laps_completed = 0
        self.lap_times = []
        self.best_lap_time = None
        self.total_drift_points = 0.0
        self.next_checkpoint = 1
        self.total_checkpoints_passed = 0
        self.idle_timer = 0.0
        self.reverse_timer = 0.0
        self.time_since_checkpoint = 0.0
        self.top_speed_reached = 0.0
        self.activations = None
        self.is_leader = False

    def update(self, dt, track, is_evolution_training=True):
        if not self.alive and is_evolution_training:
            return
            
        self.time_alive += dt
        self.time_since_checkpoint += dt
        
        # 1. Sense: Raycast 7 distances to track barriers
        distances = self.sensor.update(
            self.car.physics.pos,
            self.car.physics.angle,
            self.car.length,
            track,
            scale=self.scale
        )
        
        # 2. Prepare 8-feature Network Input Vector
        speed_norm = self.car.physics.get_normalized_speed()
        speed_kmh = self.car.physics.get_speed_kmh()
        inputs = distances + [speed_norm]
        
        # 3. Predict Driving Actions (Steer & Throttle)
        steer_out, throttle_out, self.activations = self.brain.forward_with_activations(inputs)
        
        # Trail-braking into sharp corners (allows high-speed AI models to corner tight hairpins safely)
        front_dist = distances[3]
        side_diff = abs(sum(distances[:3]) - sum(distances[4:]))
        if front_dist < 0.20 and speed_kmh > 100.0:
            throttle_out = max(-0.4, throttle_out - 0.7)
        elif front_dist < 0.32 and side_diff > 0.35 and speed_kmh > 140.0:
            throttle_out = min(0.35, throttle_out)
        
        # 4. Actuate Car Controls
        control_inputs = {
            "steer": steer_out,
            "throttle": throttle_out,
            "handbrake": False
        }
        
        prev_p = pygame.math.Vector2(self.car.physics.pos)
        self.car.update(dt, control_inputs, track)
        curr_p = self.car.physics.pos
        
        spd = self.car.physics.get_speed_kmh()
        if spd > self.top_speed_reached:
            self.top_speed_reached = spd
        
        # 5. Check Track Barrier Collision
        if self.car.crashed_barrier or not track.is_within_track_bounds(curr_p):
            if is_evolution_training:
                self.alive = False
                self.death_reason = "barrier_collision"
                return
            else:
                # Active Race/Duel Barrier Slide Reflex:
                # Steer towards open track side to slide off the barrier
                left_space = sum(distances[:3])
                right_space = sum(distances[4:])
                recovery_steer = -0.85 if left_space > right_space else 0.85
                self.car.physics.angle += recovery_steer * 45.0 * dt
                rad = math.radians(self.car.physics.angle)
                fwd = pygame.math.Vector2(math.sin(rad), -math.cos(rad))
                self.car.physics.velocity = fwd * 40.0
                self.car.physics.forward_speed = 40.0
            
        # 6. Check Sector Gates & Lap Completion
        if track.check_checkpoint_cross(prev_p, curr_p, self.next_checkpoint):
            self.total_checkpoints_passed += 1
            self.time_since_checkpoint = 0.0
            
            if self.next_checkpoint == 0:
                # Finished a full lap!
                self.lap_completed = True
                lap_time_recorded = self.time_alive if not self.lap_times else (self.time_alive - sum(self.lap_times))
                self.lap_times.append(lap_time_recorded)
                self.lap_time = lap_time_recorded
                self.total_laps_completed += 1
                
                if self.best_lap_time is None or lap_time_recorded < self.best_lap_time:
                    self.best_lap_time = lap_time_recorded
                    
                self.fitness += 5000.0 + max(0.0, (60.0 - lap_time_recorded) * 100.0)
                
                if is_evolution_training:
                    self.alive = False
                    self.death_reason = "lap_completed"
                    return
                else:
                    self.current_lap += 1
                    self.next_checkpoint = 1
            else:
                # Passed intermediate sector checkpoint
                self.fitness += 1200.0
                self.next_checkpoint = (self.next_checkpoint + 1) % track.num_checkpoints
                # Reset idle watchdog on checkpoint progress
                self.idle_timer = 0.0
        
        # 7. Incremental Fitness Rewards
        # Reward survival + forward velocity
        speed = self.car.physics.forward_speed
        if speed > 0:
            self.fitness += (speed * 0.15) * dt + 1.0 * dt
        else:
            self.fitness -= 2.0 * dt
            
        # Drifting Fitness Bonus:
        # Heavily reward controlled slip angle drifting at high cornering velocity
        slip = self.car.physics.slip_angle
        if (self.car.physics.is_drifting or slip > 10.0) and speed > 70.0:
            drift_bonus = (slip / 20.0) * (speed / 100.0) * 12.0 * dt
            self.fitness += drift_bonus
            self.total_drift_points += drift_bonus
            
        # 8. Elimination Watchdogs (Only active during GA training)
        if is_evolution_training:
            # Elimination A: Stuck / Low speed timeout
            if abs(speed) < 15.0:
                self.idle_timer += dt
                if self.idle_timer >= 2.0:
                    self.alive = False
                    self.death_reason = "idle_timeout"
                    return
            else:
                self.idle_timer = max(0.0, self.idle_timer - dt * 2.0)
                
            # Elimination B: Reverse / Wrong way driving timeout
            if speed < -15.0:
                self.reverse_timer += dt
                if self.reverse_timer >= 1.0:
                    self.alive = False
                    self.death_reason = "wrong_way"
                    return
            else:
                self.reverse_timer = 0.0
                
            # Elimination C: Sector stagnation timeout
            if self.time_since_checkpoint >= 10.0:
                self.alive = False
                self.death_reason = "sector_timeout"
                return

    def draw(self, surface, is_leader=False, draw_rays=False):
        if not self.alive and not self.lap_completed:
            return
            
        self.is_leader = is_leader
        
        # Leader car draws glowing rays and bright highlight
        if is_leader:
            if draw_rays:
                self.sensor.draw(surface, color=(0, 240, 255))
            self.car.draw_shadow(surface)
            self.car.draw(surface)
            
            # Gold halo around leader
            cx, cy = int(self.car.physics.pos.x), int(self.car.physics.pos.y)
            pygame.draw.circle(surface, (255, 215, 0), (cx, cy), 22, width=2)
        else:
            # Ghost rendering for non-leader active population
            self.car.draw(surface)
