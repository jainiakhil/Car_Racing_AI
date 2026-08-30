import os
import sys
import pygame
from .config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, START_POS, START_ANGLE,
    TOTAL_LAPS, SURF_CURB
)
from .track import Track
from .car import Car
from .timer import RaceTimer
from .ui import HUD
from .menu import StartMenu, AudioSettingsModal
from .audio import SoundEngine
from .ai.evolution_manager import EvolutionManager
from .ai.agent import CarAgent

STATE_MENU = "MENU"
STATE_RACING = "RACING"
STATE_PAUSED = "PAUSED"
STATE_AI_TRAINING = "AI_TRAINING"

class GameManager:
    def __init__(self, headless=False):
        self.headless = headless
        pygame.init()
        
        if not self.headless:
            pygame.display.set_caption(TITLE)
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        else:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.HIDDEN)
            
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = STATE_MENU
        
        # Subsystems
        self.audio = SoundEngine()
        self.menu = StartMenu()
        self.in_game_audio_modal = AudioSettingsModal()
        self.hud = HUD()
        self.track = Track()
        self.evolution_manager = None
        
        self.car = None
        self.ai_opponent = None
        self.vs_ai = False
        self.timer = None
        self.selected_car_id = 1
        self.total_laps = TOTAL_LAPS

    def start_race(self, car_id, laps=TOTAL_LAPS, vs_ai=False, model_meta=None, map_key="emerald"):
        self.selected_car_id = car_id
        self.total_laps = laps
        self.vs_ai = vs_ai
        self.winner = None
        self.map_key = map_key
        self.current_model_meta = model_meta
        self.track = Track(map_key=map_key)
        car_scale = self.track.config.get("car_scale", 1.0)
        self.car = Car(car_id, scale=car_scale)
        self.timer = RaceTimer(total_laps=laps)
        
        # Position player car on top straight behind the checkered line
        start_angle = self.track.config.get("start_angle", 90.0)
        if vs_ai:
            player_start = self.track.config.get("start_pos_player_duel", (505.0, 114.0))
        else:
            player_start = self.track.config.get("start_pos_solo", (490.0, 114.0))
            
        self.car.reset(player_start, start_angle)
        self.timer.reset()
        
        # AI Opponent Setup for Duel Mode
        if vs_ai:
            from .ai.network import DrivingPolicyNN
            from .ai.model_vault import ModelVault
            dummy_brain = DrivingPolicyNN()
            ai_car_model = 1
            brain_loaded = None
            gen_label = "CHAMPION"
            
            target_fname = model_meta.get("filename") if model_meta else "best_ai_model.pth"
            meta = ModelVault.load_model_by_filename(target_fname, dummy_brain)
            if meta:
                ai_car_model = meta.get("car_model_id", 1)
                brain_loaded = dummy_brain
                gen_label = f"GEN {meta.get('generation', '?')}"
            else:
                meta = ModelVault.load_champion_model(dummy_brain)
                if meta:
                    ai_car_model = meta.get("car_model_id", 1)
                    brain_loaded = dummy_brain
                    gen_label = f"GEN {meta.get('generation', '?')}"
                    
            self.ai_opponent = CarAgent(agent_id=999, car_model_id=ai_car_model, brain=brain_loaded, scale=car_scale)
            # Position AI opponent on grid position 2 right behind player along track centerline
            ai_start = self.track.config.get("start_pos_ai_duel", (445.0, 114.0))
            self.ai_opponent.reset(ai_start, start_angle)
            self.ai_opponent.generation_tag = gen_label
        else:
            self.ai_opponent = None
            
        self.state = STATE_RACING
        
        # Trigger real 3-2-1-GO recorded sound sequence
        self.audio.play_countdown_sequence()

    def start_ai_evolution(self, pop_size=100, map_key="emerald"):
        self.track = Track(map_key)
        self.evolution_manager = EvolutionManager(pop_size=pop_size, track=self.track)
        self.audio.stop_all()
        self.state = STATE_AI_TRAINING

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
                
            if self.state == STATE_MENU:
                res = self.menu.handle_event(event, self.audio)
                if res:
                    if res[0] == "START_RACE":
                        _, car_id, laps, map_key = res
                        self.start_race(car_id, laps, vs_ai=False, map_key=map_key)
                    elif res[0] == "START_DUEL":
                        _, car_id, laps, model_meta, map_key = res
                        self.start_race(car_id, laps, vs_ai=True, model_meta=model_meta, map_key=map_key)
                    elif res[0] == "START_AI":
                        _, pop_size, map_key = res
                        self.start_ai_evolution(pop_size, map_key=map_key)
                        
            elif self.state == STATE_AI_TRAINING:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.audio.stop_all()
                    self.menu.refresh_saved_models(force_reset_to_champion=True)
                    self.state = STATE_MENU
                else:
                    if self.evolution_manager:
                        self.evolution_manager.handle_event(event)
                        
            elif self.state in (STATE_RACING, STATE_PAUSED):
                if self.in_game_audio_modal.active:
                    self.in_game_audio_modal.handle_event(event, self.audio)
                    continue

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.audio.stop_all()
                        self.menu.refresh_saved_models(force_reset_to_champion=False)
                        self.state = STATE_MENU
                    elif event.key == pygame.K_r:
                        self.start_race(self.selected_car_id, self.total_laps, vs_ai=self.vs_ai, model_meta=getattr(self, "current_model_meta", None), map_key=getattr(self, "map_key", "emerald"))
                    elif event.key == pygame.K_p:
                        self.state = STATE_PAUSED if self.state == STATE_RACING else STATE_RACING
                        if self.state == STATE_PAUSED:
                            self.audio.stop_all()
                    elif event.key == pygame.K_o:
                        self.in_game_audio_modal.active = True
                    elif event.key == pygame.K_m:
                        self.audio.toggle_mute()
                    elif self.state == STATE_PAUSED and event.key == pygame.K_SPACE:
                        self.state = STATE_RACING

    def get_player_inputs(self):
        keys = pygame.key.get_pressed()
        
        throttle = 0.0
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            throttle += 1.0
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            throttle -= 1.0
            
        steer = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            steer -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            steer += 1.0
            
        handbrake = keys[pygame.K_SPACE]
        return {"throttle": throttle, "steer": steer, "handbrake": handbrake}

    def update(self, dt):
        if self.state == STATE_AI_TRAINING:
            if self.evolution_manager:
                self.evolution_manager.update(dt, self.track, self.audio)
            return

        if self.state != STATE_RACING:
            return
            
        # 1. Countdown update
        if self.timer.is_countdown_active:
            self.timer.update_countdown(dt)
            inputs = {"throttle": 0.0, "steer": 0.0, "handbrake": False}
        else:
            inputs = self.get_player_inputs()
            self.timer.update_race_time(dt)
            
        # 2. Update car physics & particles
        self.car.update(dt, inputs, self.track)
        
        # 2b. Update AI Opponent if in Duel Mode (Persistent racer)
        if self.ai_opponent and not self.timer.is_countdown_active:
            self.ai_opponent.update(dt, self.track, is_evolution_training=False)
        
        # 3. Checkpoint gate crossings
        next_cp = self.timer.next_checkpoint
        if self.track.check_checkpoint_cross(self.car.prev_pos, self.car.physics.pos, next_cp):
            self.timer.on_checkpoint_passed(next_cp, self.track.num_checkpoints, self.audio)
            if self.timer.is_race_finished and self.winner is None:
                self.winner = "PLAYER"
                
        # 3b. Check AI Victory in Duel Mode (Race ends immediately when AI finishes required laps)
        if self.vs_ai and self.ai_opponent and not self.timer.is_race_finished:
            if self.ai_opponent.total_laps_completed >= self.total_laps:
                if self.winner is None:
                    self.winner = "AI"
                    self.timer.is_race_finished = True
                    self.audio.play_race_finish()
                    self.timer.banner_text = "AI CHAMPION WON THE RACE!"
                    self.timer.banner_timer = 5.0
                    self.timer.banner_color = (255, 75, 75)
            
        # 4. Audio management
        if not self.timer.is_race_finished:
            speed_ratio = self.car.physics.velocity.length() / max(1.0, self.car.physics.top_speed)
            is_accel = inputs["throttle"] > 0
            
            # Engine & Drift audio
            self.audio.update_engine(speed_ratio, is_accel, is_race_started=self.timer.is_race_started)
            self.audio.update_drift(self.car.physics.is_drifting, self.car.physics.slip_angle / 40.0)
            
            # Offroad stuck wheelspin audio
            is_offroad = self.car.physics.current_surface["name"] == "Grass / Off-road"
            self.audio.update_offroad_stuck(is_offroad, is_throttling=abs(inputs["throttle"]) > 0.1, speed=self.car.physics.velocity.length())
            
            # Crash audio on barrier impact (heavy for high speed, light for slow speed)
            crash_type = getattr(self.car.physics, "crash_event", None)
            if crash_type:
                self.audio.play_crash(is_heavy=(crash_type == "heavy"))
                self.car.physics.crash_event = None
            
            # Braking audio
            if inputs["throttle"] < -0.3 and self.car.physics.forward_speed > 120.0:
                self.audio.trigger_brake(is_hard=True)
            elif inputs["throttle"] < -0.1 and self.car.physics.forward_speed > 60.0:
                self.audio.trigger_brake(is_hard=False)
        else:
            self.audio.update_drift(False)
            self.audio.update_offroad_stuck(False, False, 0)

    def draw(self):
        if self.state == STATE_MENU:
            self.menu.draw(self.screen, self.audio)
        elif self.state == STATE_AI_TRAINING:
            if self.evolution_manager:
                self.evolution_manager.draw(self.screen, self.track)
        elif self.state in (STATE_RACING, STATE_PAUSED):
            # 1. Track background
            self.track.draw(self.screen)
            
            # 2. Tire skid marks
            self.car.draw_skids(self.screen)
            
            # 3. AI Opponent (Duel Mode) - Persistently rendered on track
            if self.ai_opponent:
                self.ai_opponent.car.draw_shadow(self.screen)
                self.ai_opponent.car.draw(self.screen)
                # Floating AI badge
                ax, ay = int(self.ai_opponent.car.physics.pos.x), int(self.ai_opponent.car.physics.pos.y) - 34
                tag = getattr(self.ai_opponent, "generation_tag", "CHAMPION")
                badge = self.hud.font_small.render(f"AI {tag}", True, (255, 215, 0))
                self.screen.blit(badge, badge.get_rect(center=(ax, ay)))
            
            # 4. Player Car shadow & body
            self.car.draw_shadow(self.screen)
            self.car.draw(self.screen)
            
            # 5. HUD overlay with Duel mode finish stats
            self.hud.draw(self.screen, self.car, self.timer, self.track, vs_ai=self.vs_ai, winner=self.winner, ai_car=self.ai_opponent)
            
            # 6. Paused overlay
            if self.state == STATE_PAUSED:
                self._draw_paused_overlay()
                
            # 7. Audio settings modal overlay if active
            if self.in_game_audio_modal.active:
                self.in_game_audio_modal.draw(self.screen, self.audio)
                
        if not self.headless:
            pygame.display.flip()

    def _draw_paused_overlay(self):
        pause_s = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pause_s.fill((10, 15, 25, 190))
        txt = self.hud.font_large.render("PAUSED", True, (255, 255, 255))
        sub = self.hud.font_regular.render("Press [P] or [SPACE] to Resume  |  [O] Sound Settings  |  [M] Mute  |  [ESC] Menu", True, (180, 200, 220))
        pause_s.blit(txt, txt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 25)))
        pause_s.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30)))
        self.screen.blit(pause_s, (0, 0))

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            dt = min(dt, 0.05)
            
            self.handle_events()
            self.update(dt)
            self.draw()
            
        self.audio.stop_all()
        pygame.quit()
