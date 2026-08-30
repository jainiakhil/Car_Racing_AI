"""
Compact, non-intrusive HUD overlay positioned strictly outside the racetrack corners.
Features top status ribbon, bottom dashboard dock, and clean telemetry.
"""
import math
import pygame
from .config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_ACCENT, COLOR_ACCENT_RED, COLOR_ACCENT_GOLD,
    COLOR_ACCENT_GREEN, COLOR_WHITE, COLOR_GRAY, COLOR_DARK_GRAY, COLOR_PANEL_BG,
    SURF_ROAD, SURF_CURB, SURF_OFFROAD
)
from .timer import format_time

class HUD:
    def __init__(self):
        pygame.font.init()
        self.font_large = pygame.font.SysFont("Arial", 40, bold=True)
        self.font_mid = pygame.font.SysFont("Arial", 20, bold=True)
        self.font_regular = pygame.font.SysFont("Arial", 15, bold=True)
        self.font_small = pygame.font.SysFont("Arial", 12, bold=False)
        self.font_digital = pygame.font.SysFont("Consolas", 24, bold=True)
        self.font_digital_large = pygame.font.SysFont("Consolas", 38, bold=True)
        
        # Compact Minimap Surface
        self.minimap_w = 120
        self.minimap_h = 55
        self.minimap_surface = pygame.Surface((self.minimap_w, self.minimap_h), pygame.SRCALPHA)
        self.minimap_scale_x = self.minimap_w / 1280.0
        self.minimap_scale_y = self.minimap_h / 720.0

    def draw(self, surface, car, timer, track, vs_ai=False, winner=None, ai_car=None):
        # 1. Top Ribbon
        self._draw_top_ribbon(surface, timer, car)
        
        # 2. Bottom Dashboard
        self._draw_bottom_dock(surface, car, timer, track, ai_car=ai_car)
        
        # 3. Sector / Lap Notification Banner
        if timer.banner_text and not timer.is_countdown_active and not timer.is_race_finished:
            self._draw_sector_banner(surface, timer)
        
        # 4. Countdown overlay
        if timer.is_countdown_active:
            self._draw_countdown(surface, timer.countdown_remaining)
            
        # 5. Finish overlay
        if timer.is_race_finished:
            self._draw_finish_summary(surface, timer, car, vs_ai=vs_ai, winner=winner, ai_car=ai_car)

    def _draw_sector_banner(self, surface, timer):
        txt_surf = self.font_mid.render(timer.banner_text, True, timer.banner_color)
        rect = txt_surf.get_rect(center=(SCREEN_WIDTH // 2, 60))
        bg_rect = rect.inflate(28, 10)
        bg = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
        bg.fill((12, 16, 25, 230))
        pygame.draw.rect(bg, timer.banner_color, (0, 0, bg_rect.width, bg_rect.height), width=1, border_radius=6)
        surface.blit(bg, bg_rect.topleft)
        surface.blit(txt_surf, rect.topleft)

    def _draw_top_ribbon(self, surface, timer, car):
        # Sleek top-center telemetry bar placed in the top infield grass (y=175..225)
        # or top edge (y=6..42)
        ribbon_w = 640
        ribbon_h = 36
        ribbon_x = (SCREEN_WIDTH - ribbon_w) // 2
        ribbon_y = 8
        
        ribbon = pygame.Surface((ribbon_w, ribbon_h), pygame.SRCALPHA)
        ribbon.fill((14, 18, 26, 210))
        pygame.draw.rect(ribbon, (50, 65, 85), (0, 0, ribbon_w, ribbon_h), width=1, border_radius=6)
        
        # Lap badge
        lap_txt = f"LAP {min(timer.current_lap, timer.total_laps)}/{timer.total_laps}"
        lbl_lap = self.font_regular.render(lap_txt, True, COLOR_ACCENT_GOLD)
        ribbon.blit(lbl_lap, (14, 8))
        
        # Current Lap Time
        lbl_cur = self.font_digital.render(format_time(timer.current_lap_time), True, COLOR_WHITE)
        ribbon.blit(lbl_cur, (115, 6))
        
        # Best Lap
        best_str = f"BEST: {format_time(timer.best_lap_time) if timer.best_lap_time else '--:--.---'}"
        lbl_best = self.font_regular.render(best_str, True, COLOR_ACCENT_GREEN)
        ribbon.blit(lbl_best, (275, 9))
        
        # Surface status
        surf_name = car.physics.current_surface["name"]
        surf_color = COLOR_ACCENT_GREEN if surf_name == SURF_ROAD["name"] else (COLOR_ACCENT_GOLD if surf_name == SURF_CURB["name"] else COLOR_ACCENT_RED)
        lbl_surf = self.font_small.render(surf_name.upper(), True, surf_color)
        ribbon.blit(lbl_surf, (445, 11))
        
        # Drift Score
        drift_txt = f"DRIFT {int(car.physics.drift_score)}"
        lbl_drift = self.font_regular.render(drift_txt, True, COLOR_ACCENT)
        ribbon.blit(lbl_drift, (540, 8))
        
        surface.blit(ribbon, (ribbon_x, ribbon_y))

    def _draw_bottom_dock(self, surface, car, timer, track, ai_car=None):
        # Bottom dock placed in the safe clear band y=662..718 (no track exists here)
        dock_w = 980
        dock_h = 52
        dock_x = (SCREEN_WIDTH - dock_w) // 2
        dock_y = SCREEN_HEIGHT - dock_h - 6
        
        dock = pygame.Surface((dock_w, dock_h), pygame.SRCALPHA)
        dock.fill((14, 18, 26, 220))
        pygame.draw.rect(dock, (50, 65, 85), (0, 0, dock_w, dock_h), width=1, border_radius=8)
        
        # 1. Mini-map inside dock left
        self.minimap_surface.fill((10, 14, 20, 200))
        pygame.draw.rect(self.minimap_surface, (40, 50, 70), (0, 0, self.minimap_w, self.minimap_h), width=1, border_radius=4)
        for cp in track.checkpoints:
            p1, _ = cp["line"]
            mx = int(p1[0] * self.minimap_scale_x)
            my = int(p1[1] * self.minimap_scale_y)
            pygame.draw.circle(self.minimap_surface, (70, 90, 115), (mx, my), 2)
            
        # Draw AI car on minimap if present
        if ai_car:
            ai_mx = int(ai_car.car.physics.pos.x * self.minimap_scale_x)
            ai_my = int(ai_car.car.physics.pos.y * self.minimap_scale_y)
            pygame.draw.circle(self.minimap_surface, (255, 215, 0), (ai_mx, ai_my), 3)
            
        # Draw Player car on minimap
        car_mx = int(car.physics.pos.x * self.minimap_scale_x)
        car_my = int(car.physics.pos.y * self.minimap_scale_y)
        pygame.draw.circle(self.minimap_surface, COLOR_ACCENT, (car_mx, car_my), 3)
        dock.blit(self.minimap_surface, (8, (dock_h - self.minimap_h) // 2))
        
        # 2. Controls reminder in dock center-left
        ctrl_text = "[W/↑] Gas  [S/↓] Brake  [A/D/←/→] Steer  [SPACE] Drift  [R] Restart  [ESC] Menu"
        lbl_ctrl = self.font_small.render(ctrl_text, True, (130, 145, 165))
        dock.blit(lbl_ctrl, (145, 18))
        
        # 3. Tachometer RPM bar in center-right
        bar_x = 620
        bar_y = 20
        bar_w = 150
        bar_h = 10
        pygame.draw.rect(dock, (35, 42, 55), (bar_x, bar_y, bar_w, bar_h), border_radius=4)
        rpm_pct = min(1.0, max(0.0, (car.rpm - 1000) / 7500.0))
        fill_w = int(bar_w * rpm_pct)
        fill_color = COLOR_ACCENT_GREEN if rpm_pct < 0.7 else (COLOR_ACCENT_GOLD if rpm_pct < 0.88 else COLOR_ACCENT_RED)
        if fill_w > 0:
            pygame.draw.rect(dock, fill_color, (bar_x, bar_y, fill_w, bar_h), border_radius=4)
        lbl_rpm = self.font_small.render(f"{car.rpm} RPM", True, COLOR_GRAY)
        dock.blit(lbl_rpm, (bar_x + 45, 5))
        
        # 4. Gear indicator
        gear_text = "R" if car.physics.forward_speed < -5 else f"G{car.gear}"
        lbl_gear = self.font_mid.render(gear_text, True, COLOR_ACCENT_GOLD)
        dock.blit(lbl_gear, (790, 14))
        
        # 5. Digital Speedometer
        speed_kmh = int(car.physics.get_speed_kmh())
        lbl_speed = self.font_digital_large.render(f"{speed_kmh:03d}", True, COLOR_WHITE)
        lbl_unit = self.font_small.render("KM/H", True, COLOR_ACCENT)
        dock.blit(lbl_speed, (840, 6))
        dock.blit(lbl_unit, (925, 20))
        
        surface.blit(dock, (dock_x, dock_y))

    def _draw_countdown(self, surface, remaining):
        count_int = int(math.ceil(remaining))
        if count_int > 3:
            text = "READY..."
            color = COLOR_ACCENT
        elif count_int == 3:
            text = "3"
            color = COLOR_ACCENT_RED
        elif count_int == 2:
            text = "2"
            color = COLOR_ACCENT_GOLD
        elif count_int == 1:
            text = "1"
            color = COLOR_ACCENT_GREEN
        elif count_int == 0 or remaining > -0.5:
            text = "GO!"
            color = (60, 255, 120)
        else:
            return

        txt_surf = self.font_digital_large.render(text, True, color)
        rect = txt_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
        
        bg = pygame.Surface((rect.width + 40, rect.height + 20), pygame.SRCALPHA)
        bg.fill((10, 15, 25, 230))
        pygame.draw.rect(bg, color, (0, 0, bg.get_width(), bg.get_height()), width=2, border_radius=12)
        surface.blit(bg, (rect.x - 20, rect.y - 10))
        surface.blit(txt_surf, rect.topleft)

    def _draw_finish_summary(self, surface, timer, car, vs_ai=False, winner=None, ai_car=None):
        box_w, box_h = 580, 400
        box_x = (SCREEN_WIDTH - box_w) // 2
        box_y = (SCREEN_HEIGHT - box_h) // 2
        
        modal = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        modal.fill((15, 22, 35, 245))
        
        if vs_ai:
            if winner == "PLAYER":
                border_col = (40, 240, 120)
                title_txt = "VICTORY! YOU WON!"
                title_col = (40, 240, 120)
            else:
                border_col = (255, 75, 75)
                title_txt = "DEFEATED! AI WON!"
                title_col = (255, 80, 80)
        else:
            border_col = COLOR_ACCENT_GOLD
            title_txt = "RACE FINISHED!"
            title_col = COLOR_ACCENT_GOLD
            
        pygame.draw.rect(modal, border_col, (0, 0, box_w, box_h), width=2, border_radius=16)
        
        title = self.font_large.render(title_txt, True, title_col)
        modal.blit(title, title.get_rect(center=(box_w // 2, 45)))
        
        rows = [
            ("Vehicle", f"{car.specs['name']} ({car.specs['class']})", COLOR_WHITE),
            ("Total Race Time", format_time(timer.total_race_time), COLOR_ACCENT),
            ("Player Best Lap", format_time(timer.best_lap_time), COLOR_ACCENT_GREEN),
        ]
        
        if vs_ai and ai_car:
            ai_best = getattr(ai_car, "best_lap_time", None)
            ai_name = getattr(ai_car, "generation_tag", "AI Champion")
            rows.append((f"{ai_name} Best Lap", format_time(ai_best), COLOR_ACCENT_GOLD if winner == "AI" else (180, 190, 210)))
            
        rows.append(("Drift Score", f"{int(car.physics.drift_score):,} pts", COLOR_ACCENT_GOLD))
        
        for idx, (lbl, val, col) in enumerate(rows):
            y_pos = 100 + idx * 36
            l_surf = self.font_mid.render(lbl, True, COLOR_GRAY)
            v_surf = self.font_mid.render(val, True, col)
            modal.blit(l_surf, (40, y_pos))
            modal.blit(v_surf, (box_w - 40 - v_surf.get_width(), y_pos))
            
        prompt = self.font_regular.render("Press [R] to Race Again   |   Press [ESC] for Menu", True, COLOR_WHITE)
        modal.blit(prompt, prompt.get_rect(center=(box_w // 2, box_h - 35)))
        
        surface.blit(modal, (box_x, box_y))
