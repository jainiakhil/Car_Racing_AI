"""
AI Evolution Manager orchestrating 100-car population simulation,
fast-forward sub-stepping, rendering, and generational transitions.
"""
import pygame
from .genetic import GeneticAlgorithm
from .visualizer import NeuralNetVisualizer
from .logger import EvolutionLogger
from .model_vault import ModelVault
from ..config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_ACCENT, COLOR_WHITE, COLOR_GRAY,
    COLOR_ACCENT_GOLD, COLOR_ACCENT_GREEN, COLOR_ACCENT_RED
)

class EvolutionManager:
    def __init__(self, pop_size=100, track=None):
        t_pos = track.config.get("start_pos_solo", (480.0, 87.0)) if track else (480.0, 87.0)
        t_ang = track.config.get("start_angle", 90.0) if track else 90.0
        t_scale = track.config.get("car_scale", 1.0) if track else 1.0
        
        self.track = track
        self.ga = GeneticAlgorithm(
            pop_size=pop_size,
            start_pos=t_pos,
            start_angle=t_ang,
            scale=t_scale
        )
        self.visualizer = NeuralNetVisualizer()
        self.logger = EvolutionLogger()
        
        # Simulation speed multiplier: 1x, 2x, 5x, 10x, 25x
        self.sim_speeds = [1, 2, 5, 10, 25]
        self.speed_idx = 0
        self.sim_speed = 1
        
        self.draw_rays = True
        self.paused = False
        self.gen_transition_timer = 0.0
        self.last_gen_stats = None
        
        # On-screen banner notification
        self.banner_msg = None
        self.banner_timer = 0.0
        
        # UI Action Buttons (Cleanly positioned on Bottom Left)
        self.btn_save_champ_rect = pygame.Rect(15, SCREEN_HEIGHT - 46, 170, 36)
        self.btn_snapshot_rect = pygame.Rect(192, SCREEN_HEIGHT - 46, 160, 36)

    def save_current_as_champion(self):
        """Saves the highest verified fitness AI as the active champion model."""
        candidate = self.ga.get_best_champion_candidate()
        if not candidate:
            return
        brain, car_id, gen, fit, lap_time = candidate
            
        meta = ModelVault.save_model(
            brain=brain,
            car_model_id=car_id,
            generation=gen,
            fitness=fit,
            lap_time=lap_time,
            make_champion=True
        )
        l_str = f" - Lap: {lap_time:.2f}s" if lap_time else ""
        self.banner_msg = f"★ SET GEN {gen} AS ACTIVE CHAMPION (Fit: {int(fit):,}{l_str})! ★"
        self.banner_timer = 3.5

    def save_current_snapshot(self):
        """Saves a generational snapshot into the Model Vault without replacing champion."""
        candidate = self.ga.get_best_champion_candidate()
        if not candidate:
            return
        brain, car_id, gen, fit, lap_time = candidate
            
        meta = ModelVault.save_model(
            brain=brain,
            car_model_id=car_id,
            generation=gen,
            fitness=fit,
            lap_time=lap_time,
            make_champion=False
        )
        self.banner_msg = f"✓ SAVED GEN {gen} SNAPSHOT (Fit: {int(fit):,}) TO VAULT"
        self.banner_timer = 3.5

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_1, pygame.K_KP1):
                self.speed_idx = 0
                self.sim_speed = self.sim_speeds[self.speed_idx]
            elif event.key in (pygame.K_2, pygame.K_KP2):
                self.speed_idx = 1
                self.sim_speed = self.sim_speeds[self.speed_idx]
            elif event.key in (pygame.K_3, pygame.K_KP3):
                self.speed_idx = 2
                self.sim_speed = self.sim_speeds[self.speed_idx]
            elif event.key in (pygame.K_4, pygame.K_KP4):
                self.speed_idx = 3
                self.sim_speed = self.sim_speeds[self.speed_idx]
            elif event.key in (pygame.K_5, pygame.K_KP5, pygame.K_f):
                self.speed_idx = 4
                self.sim_speed = self.sim_speeds[self.speed_idx]
            elif event.key == pygame.K_v:
                self.draw_rays = not self.draw_rays
            elif event.key == pygame.K_SPACE:
                # Cycle speed with spacebar
                self.speed_idx = (self.speed_idx + 1) % len(self.sim_speeds)
                self.sim_speed = self.sim_speeds[self.speed_idx]
            elif event.key == pygame.K_s:
                self.save_current_as_champion()
            elif event.key == pygame.K_b:
                self.save_current_snapshot()
            elif event.key == pygame.K_p:
                self.paused = not self.paused
            elif event.key == pygame.K_r:
                self.ga = GeneticAlgorithm(pop_size=self.ga.pop_size)
                
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.btn_save_champ_rect.collidepoint(mx, my):
                self.save_current_as_champion()
            elif self.btn_snapshot_rect.collidepoint(mx, my):
                self.save_current_snapshot()

    def update(self, dt, track, audio=None):
        if self.banner_timer > 0:
            self.banner_timer -= dt
            if self.banner_timer <= 0:
                self.banner_msg = None

        if self.paused:
            return
            
        # Execute multiple physics sub-steps per frame based on simulation speed
        steps = self.sim_speed
        sub_dt = dt
        
        for _ in range(steps):
            # Update all active agents
            for agent in self.ga.agents:
                if agent.alive:
                    agent.update(sub_dt, track, is_evolution_training=True)
                    
            # Check if generation finished
            if self.ga.is_generation_complete():
                self.logger.log_generation(self.ga, self.ga.agents)
                self.last_gen_stats = self.ga.evolve()
                if audio:
                    audio.play_countdown_sequence()
                break

    def draw(self, surface, track):
        # 1. Track background
        track.draw(surface)
        
        # 2. Get current generation leader
        leader = self.ga.get_current_leader()
        
        # 3. Draw active population
        for agent in self.ga.agents:
            if agent != leader and agent.alive:
                agent.draw(surface, is_leader=False, draw_rays=False)
                
        # 4. Draw leader on top with active raycasts
        if leader:
            leader.draw(surface, is_leader=True, draw_rays=self.draw_rays)
            
        # 5. Neural Network Graph and Stats HUD
        self.visualizer.draw(surface, self.ga, leader, self.sim_speed, self.draw_rays)
        
        # 6. Save Action Buttons (Bottom Left)
        self._draw_action_buttons(surface)
        
        # 7. Notification Banner
        if self.banner_msg:
            self._draw_banner(surface)
        
        # 8. Bottom Dock Controls
        self._draw_bottom_bar(surface)

    def _draw_action_buttons(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        
        # [S] Make Champion Button (Bottom Left)
        is_champ_hov = self.btn_save_champ_rect.collidepoint(mouse_pos)
        champ_col = (255, 200, 30) if is_champ_hov else (210, 160, 20)
        pygame.draw.rect(surface, champ_col, self.btn_save_champ_rect, border_radius=8)
        pygame.draw.rect(surface, (255, 240, 150), self.btn_save_champ_rect, width=1, border_radius=8)
        txt_c = self.visualizer.font_stat.render("[S] SET CHAMPION", True, (15, 20, 30))
        surface.blit(txt_c, txt_c.get_rect(center=self.btn_save_champ_rect.center))
        
        # [B] Snapshot Button (Bottom Left)
        is_snap_hov = self.btn_snapshot_rect.collidepoint(mouse_pos)
        snap_col = (45, 60, 85) if is_snap_hov else (28, 38, 55)
        pygame.draw.rect(surface, snap_col, self.btn_snapshot_rect, border_radius=8)
        pygame.draw.rect(surface, (70, 95, 130), self.btn_snapshot_rect, width=1, border_radius=8)
        txt_s = self.visualizer.font_stat.render("[B] SAVE SNAPSHOT", True, COLOR_WHITE)
        surface.blit(txt_s, txt_s.get_rect(center=self.btn_snapshot_rect.center))

    def _draw_banner(self, surface):
        lbl = self.visualizer.font_stat.render(self.banner_msg, True, (255, 230, 80))
        rect = lbl.get_rect(center=(SCREEN_WIDTH // 2, 70))
        bg_rect = rect.inflate(30, 12)
        bg = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
        bg.fill((12, 16, 25, 235))
        pygame.draw.rect(bg, (255, 215, 0), (0, 0, bg_rect.width, bg_rect.height), width=1, border_radius=8)
        surface.blit(bg, bg_rect.topleft)
        surface.blit(lbl, rect.topleft)

    def _draw_bottom_bar(self, surface):
        bar_w = 890
        bar_h = 36
        bx = 370
        by = SCREEN_HEIGHT - 46
        
        dock = pygame.Surface((bar_w, bar_h), pygame.SRCALPHA)
        dock.fill((14, 18, 26, 220))
        pygame.draw.rect(dock, (50, 65, 85), (0, 0, bar_w, bar_h), width=1, border_radius=6)
        
        ctrl_txt = "[1-5 / SPACE] Speed (" + str(self.sim_speed) + "x)   [V] Rays   [P] Pause   [R] Reset   [ESC] Menu"
        lbl = self.visualizer.font_stat.render(ctrl_txt, True, (160, 180, 205))
        dock.blit(lbl, lbl.get_rect(center=(bar_w // 2, bar_h // 2)))
        
        surface.blit(dock, (bx, by))
