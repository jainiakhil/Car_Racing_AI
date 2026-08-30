"""
Start screen, multi-car selection carousel (11 racecars), stat visualizers, game mode selector,
and integrated Audio / Sound Settings modal.
"""
import os
import pygame
from .config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, ASSETS_DIR, CAR_SPECS, COLOR_BG_DARK,
    COLOR_PANEL_BG, COLOR_ACCENT, COLOR_ACCENT_HOVER, COLOR_ACCENT_GOLD,
    COLOR_ACCENT_GREEN, COLOR_ACCENT_RED, COLOR_WHITE, COLOR_GRAY, COLOR_DARK_GRAY
)

class AudioSettingsModal:
    def __init__(self):
        self.active = False
        pygame.font.init()
        self.font_title = pygame.font.SysFont("Arial", 28, bold=True)
        self.font_label = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_val = pygame.font.SysFont("Arial", 16, bold=True)
        self.font_btn = pygame.font.SysFont("Arial", 16, bold=True)
        
        # Modal bounds
        self.w, self.h = 500, 390
        self.x = (SCREEN_WIDTH - self.w) // 2
        self.y = (SCREEN_HEIGHT - self.h) // 2
        
        # Controls setup
        self.sliders = [
            {"id": "master", "label": "Master Volume", "val_fn": lambda a: a.master_volume, "set_fn": lambda a, v: a.set_master_volume(v)},
            {"id": "engine", "label": "Engine Revs", "val_fn": lambda a: a.engine_volume, "set_fn": lambda a, v: a.set_engine_volume(v)},
            {"id": "drift", "label": "Tire Drifting", "val_fn": lambda a: a.drift_volume, "set_fn": lambda a, v: a.set_drift_volume(v)},
            {"id": "sfx", "label": "SFX & Countdown", "val_fn": lambda a: a.sfx_volume, "set_fn": lambda a, v: a.set_sfx_volume(v)},
        ]
        
        self.btn_mute_rect = pygame.Rect(self.x + 40, self.y + 280, 180, 40)
        self.btn_close_rect = pygame.Rect(self.x + 280, self.y + 280, 180, 40)
        self.dragging_slider = None

    def handle_event(self, event, audio):
        if not self.active:
            return False
            
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_o):
                self.active = False
                return True
            elif event.key == pygame.K_m:
                audio.toggle_mute()
                return True
                
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.btn_mute_rect.collidepoint(mx, my):
                audio.toggle_mute()
                return True
            elif self.btn_close_rect.collidepoint(mx, my):
                self.active = False
                return True
                
            # Sliders collision
            for idx, s in enumerate(self.sliders):
                sy = self.y + 75 + idx * 48
                # Minus button
                minus_r = pygame.Rect(self.x + 210, sy, 26, 26)
                plus_r = pygame.Rect(self.x + 415, sy, 26, 26)
                track_r = pygame.Rect(self.x + 245, sy + 6, 160, 14)
                
                curr_v = s["val_fn"](audio)
                if minus_r.collidepoint(mx, my):
                    s["set_fn"](audio, max(0.0, curr_v - 0.05))
                    return True
                elif plus_r.collidepoint(mx, my):
                    s["set_fn"](audio, min(1.0, curr_v + 0.05))
                    return True
                elif track_r.collidepoint(mx, my):
                    self.dragging_slider = idx
                    ratio = (mx - track_r.x) / track_r.width
                    s["set_fn"](audio, max(0.0, min(1.0, ratio)))
                    return True
                    
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging_slider = None
            
        elif event.type == pygame.MOUSEMOTION and self.dragging_slider is not None:
            mx, my = event.pos
            idx = self.dragging_slider
            s = self.sliders[idx]
            sy = self.y + 75 + idx * 48
            track_r = pygame.Rect(self.x + 245, sy + 6, 160, 14)
            ratio = (mx - track_r.x) / track_r.width
            s["set_fn"](audio, max(0.0, min(1.0, ratio)))
            return True
            
        return True

    def draw(self, surface, audio):
        if not self.active:
            return
            
        # Dim background
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((10, 14, 20, 190))
        surface.blit(dim, (0, 0))
        
        # Modal Box
        modal = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        modal.fill((20, 26, 38, 250))
        pygame.draw.rect(modal, COLOR_ACCENT, (0, 0, self.w, self.h), width=2, border_radius=14)
        
        # Title
        t_surf = self.font_title.render("AUDIO & VOLUME SETTINGS", True, COLOR_WHITE)
        modal.blit(t_surf, t_surf.get_rect(center=(self.w // 2, 35)))
        
        surface.blit(modal, (self.x, self.y))
        
        # Sliders
        mouse_pos = pygame.mouse.get_pos()
        for idx, s in enumerate(self.sliders):
            sy = self.y + 75 + idx * 48
            
            # Label
            lbl = self.font_label.render(s["label"], True, COLOR_WHITE)
            surface.blit(lbl, (self.x + 35, sy + 3))
            
            val = s["val_fn"](audio)
            pct_str = f"{int(val * 100)}%"
            val_surf = self.font_val.render(pct_str, True, COLOR_ACCENT_GOLD)
            surface.blit(val_surf, (self.x + 165, sy + 4))
            
            # [-] Button
            minus_r = pygame.Rect(self.x + 210, sy, 26, 26)
            is_m_hov = minus_r.collidepoint(mouse_pos)
            pygame.draw.rect(surface, (50, 62, 80) if not is_m_hov else COLOR_ACCENT_HOVER, minus_r, border_radius=5)
            m_txt = self.font_btn.render("-", True, COLOR_WHITE)
            surface.blit(m_txt, m_txt.get_rect(center=minus_r.center))
            
            # Slider Track
            track_r = pygame.Rect(self.x + 245, sy + 6, 160, 14)
            pygame.draw.rect(surface, (35, 42, 55), track_r, border_radius=6)
            
            fill_w = int(track_r.width * val)
            if fill_w > 0:
                fill_col = COLOR_ACCENT if not audio.muted else COLOR_GRAY
                pygame.draw.rect(surface, fill_col, (track_r.x, track_r.y, fill_w, track_r.height), border_radius=6)
            
            # Handle knob
            knob_x = track_r.x + fill_w
            pygame.draw.circle(surface, COLOR_WHITE, (knob_x, track_r.centery), 9)
            
            # [+] Button
            plus_r = pygame.Rect(self.x + 415, sy, 26, 26)
            is_p_hov = plus_r.collidepoint(mouse_pos)
            pygame.draw.rect(surface, (50, 62, 80) if not is_p_hov else COLOR_ACCENT_HOVER, plus_r, border_radius=5)
            p_txt = self.font_btn.render("+", True, COLOR_WHITE)
            surface.blit(p_txt, p_txt.get_rect(center=plus_r.center))
            
        # Mute Button
        is_mute_hov = self.btn_mute_rect.collidepoint(mouse_pos)
        mute_col = (180, 50, 60) if audio.muted else ((45, 58, 78) if not is_mute_hov else (60, 78, 105))
        pygame.draw.rect(surface, mute_col, self.btn_mute_rect, border_radius=8)
        pygame.draw.rect(surface, COLOR_ACCENT_RED if audio.muted else COLOR_GRAY, self.btn_mute_rect, width=1, border_radius=8)
        mute_txt = "UNMUTE AUDIO" if audio.muted else "MUTE ALL (M)"
        m_lbl = self.font_btn.render(mute_txt, True, COLOR_WHITE)
        surface.blit(m_lbl, m_lbl.get_rect(center=self.btn_mute_rect.center))
        
        # Close Button
        is_close_hov = self.btn_close_rect.collidepoint(mouse_pos)
        close_col = COLOR_ACCENT_HOVER if is_close_hov else COLOR_ACCENT
        pygame.draw.rect(surface, close_col, self.btn_close_rect, border_radius=8)
        c_lbl = self.font_btn.render("SAVE & CLOSE", True, (15, 20, 30))
        surface.blit(c_lbl, c_lbl.get_rect(center=self.btn_close_rect.center))

class StartMenu:
    def __init__(self):
        pygame.font.init()
        self.font_title = pygame.font.SysFont("Arial", 46, bold=True)
        self.font_subtitle = pygame.font.SysFont("Arial", 20, bold=True)
        self.font_card_title = pygame.font.SysFont("Arial", 22, bold=True)
        self.font_card_desc = pygame.font.SysFont("Arial", 13)
        self.font_stat_label = pygame.font.SysFont("Arial", 13, bold=True)
        self.font_button = pygame.font.SysFont("Arial", 26, bold=True)
        self.font_small_btn = pygame.font.SysFont("Arial", 15, bold=True)
        
        self.selected_car_id = 1
        self.total_cars = len(CAR_SPECS)
        
        # Carousel window (4 cards visible)
        self.view_start_idx = 1
        self.cards_per_view = 4
        
        # Audio settings modal instance
        self.audio_modal = AudioSettingsModal()
        
        # Load high-res preview sprites
        self.car_previews = {}
        for car_id, specs in CAR_SPECS.items():
            preview_path = os.path.join(ASSETS_DIR, specs["preview"])
            if os.path.exists(preview_path):
                img = pygame.image.load(preview_path)
                if pygame.display.get_surface():
                    self.car_previews[car_id] = img.convert_alpha()
                else:
                    self.car_previews[car_id] = img
            else:
                surf = pygame.Surface((120, 250), pygame.SRCALPHA)
                surf.fill(specs["color_theme"])
                self.car_previews[car_id] = surf
                
        # Load logo asset
        logo_path = os.path.join(ASSETS_DIR, "logo_clean.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(ASSETS_DIR, "logo.png")
        if os.path.exists(logo_path):
            raw_logo = pygame.image.load(logo_path)
            orig_w, orig_h = raw_logo.get_size()
            target_h = 86
            target_w = int(orig_w * (target_h / orig_h))
            if pygame.display.get_surface():
                self.logo_surf = pygame.transform.smoothscale(raw_logo.convert_alpha(), (target_w, target_h))
            else:
                self.logo_surf = pygame.transform.smoothscale(raw_logo, (target_w, target_h))
        else:
            self.logo_surf = None
            
        # Maps
        from .config import MAP_CONFIGS, MAP_LIST
        self.map_keys = MAP_LIST
        self.selected_map_idx = 0
        
        # Game modes
        self.modes = [
            {"name": "1-LAP SPRINT", "laps": 1},
            {"name": "3-LAP GRAND PRIX", "laps": 3},
            {"name": "TIME ATTACK (ENDLESS)", "laps": 999},
        ]
        self.selected_mode_idx = 0
        
        # Model Vault models for Duel Mode
        self.saved_models = []
        self.selected_model_idx = 0
        self.refresh_saved_models()
        
        # Buttons
        self.btn_left_rect = pygame.Rect(45, 305, 45, 60)
        self.btn_right_rect = pygame.Rect(SCREEN_WIDTH - 90, 305, 45, 60)
        
        # Action Buttons on bottom row
        self.btn_start_rect = pygame.Rect(SCREEN_WIDTH // 2 - 420, SCREEN_HEIGHT - 75, 260, 52)
        self.btn_duel_rect = pygame.Rect(SCREEN_WIDTH // 2 - 130, SCREEN_HEIGHT - 75, 260, 52)
        self.btn_ai_rect = pygame.Rect(SCREEN_WIDTH // 2 + 160, SCREEN_HEIGHT - 75, 260, 52)
        
        # Map, Mode, and AI Opponent Selectors (Row above action buttons)
        self.btn_map_rect = pygame.Rect(SCREEN_WIDTH // 2 - 470, SCREEN_HEIGHT - 132, 290, 36)
        self.btn_mode_rect = pygame.Rect(SCREEN_WIDTH // 2 - 165, SCREEN_HEIGHT - 132, 280, 36)
        self.btn_ai_select_rect = pygame.Rect(SCREEN_WIDTH // 2 + 130, SCREEN_HEIGHT - 132, 340, 36)
        self.btn_audio_rect = pygame.Rect(SCREEN_WIDTH - 190, 25, 160, 36)

    def refresh_saved_models(self, force_reset_to_champion=False):
        from .ai.model_vault import ModelVault
        self.saved_models = ModelVault.list_models()
        if not self.saved_models:
            self.saved_models = [{
                "filename": "best_ai_model.pth",
                "display_name": "Active Champion AI",
                "generation": "?",
                "fitness": 0,
                "is_champion": True
            }]
        if force_reset_to_champion:
            self.selected_model_idx = 0
        else:
            self.selected_model_idx = max(0, min(self.selected_model_idx, len(self.saved_models) - 1))

    def get_selected_model(self):
        self.refresh_saved_models(force_reset_to_champion=False)
        if self.saved_models and self.selected_model_idx < len(self.saved_models):
            return self.saved_models[self.selected_model_idx]
        return None

    def _ensure_selected_in_view(self):
        if self.selected_car_id < self.view_start_idx:
            self.view_start_idx = self.selected_car_id
        elif self.selected_car_id >= self.view_start_idx + self.cards_per_view:
            self.view_start_idx = self.selected_car_id - self.cards_per_view + 1

    def handle_event(self, event, audio):
        # Forward to audio modal if active
        if self.audio_modal.active:
            self.audio_modal.handle_event(event, audio)
            return None

        current_map_key = self.map_keys[self.selected_map_idx]
        can_train_ai = (current_map_key == "emerald")

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT,):
                self.selected_car_id = 1 if self.selected_car_id <= 1 else self.selected_car_id - 1
                self._ensure_selected_in_view()
            elif event.key in (pygame.K_RIGHT,):
                self.selected_car_id = self.total_cars if self.selected_car_id >= self.total_cars else self.selected_car_id + 1
                self._ensure_selected_in_view()
            elif event.key == pygame.K_m:
                self.selected_map_idx = (self.selected_map_idx + 1) % len(self.map_keys)
            elif event.key in (pygame.K_TAB,):
                self.selected_mode_idx = (self.selected_mode_idx + 1) % len(self.modes)
            elif event.key == pygame.K_c:
                self.refresh_saved_models()
                self.selected_model_idx = (self.selected_model_idx + 1) % len(self.saved_models)
            elif event.key == pygame.K_o:
                self.audio_modal.active = True
            elif event.key == pygame.K_e:
                if can_train_ai:
                    return "START_AI", 100, 1
            elif event.key == pygame.K_d:
                laps = self.modes[self.selected_mode_idx]["laps"]
                model = self.get_selected_model()
                return "START_DUEL", self.selected_car_id, laps, model, current_map_key
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                laps = self.modes[self.selected_mode_idx]["laps"]
                return "START_RACE", self.selected_car_id, laps, current_map_key
                
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.btn_audio_rect.collidepoint(mx, my):
                self.audio_modal.active = True
                return None
            elif self.btn_left_rect.collidepoint(mx, my):
                if self.selected_car_id > 1:
                    self.selected_car_id -= 1
                    self._ensure_selected_in_view()
            elif self.btn_right_rect.collidepoint(mx, my):
                if self.selected_car_id < self.total_cars:
                    self.selected_car_id += 1
                    self._ensure_selected_in_view()
            elif self.btn_map_rect.collidepoint(mx, my):
                self.selected_map_idx = (self.selected_map_idx + 1) % len(self.map_keys)
            elif self.btn_mode_rect.collidepoint(mx, my):
                self.selected_mode_idx = (self.selected_mode_idx + 1) % len(self.modes)
            elif self.btn_ai_select_rect.collidepoint(mx, my):
                self.refresh_saved_models()
                self.selected_model_idx = (self.selected_model_idx + 1) % len(self.saved_models)
            elif self.btn_start_rect.collidepoint(mx, my):
                laps = self.modes[self.selected_mode_idx]["laps"]
                return "START_RACE", self.selected_car_id, laps, current_map_key
            elif self.btn_duel_rect.collidepoint(mx, my):
                laps = self.modes[self.selected_mode_idx]["laps"]
                model = self.get_selected_model()
                return "START_DUEL", self.selected_car_id, laps, model, current_map_key
            elif self.btn_ai_rect.collidepoint(mx, my):
                if can_train_ai:
                    return "START_AI", 100, 1
                
            # Direct card clicks
            for slot in range(self.cards_per_view):
                car_id = self.view_start_idx + slot
                if car_id <= self.total_cars:
                    card_x = 105 + slot * 270
                    card_rect = pygame.Rect(card_x, 110, 250, 390)
                    if card_rect.collidepoint(mx, my):
                        self.selected_car_id = car_id
                        
        return None

    def draw(self, surface, audio):
        surface.fill(COLOR_BG_DARK)
        self._draw_header(surface)
        self._draw_carousel(surface)
        self._draw_mode_selector(surface)
        self._draw_start_button(surface)
        self._draw_audio_button(surface, audio)
        
        # Audio Modal Overlay
        if self.audio_modal.active:
            self.audio_modal.draw(surface, audio)

    def _draw_header(self, surface):
        if self.logo_surf:
            logo_rect = self.logo_surf.get_rect(center=(SCREEN_WIDTH // 2, 48))
            surface.blit(self.logo_surf, logo_rect)
        else:
            title_surf = self.font_title.render("APEX DRIFT CHAMPIONSHIP", True, COLOR_WHITE)
            surface.blit(title_surf, title_surf.get_rect(center=(SCREEN_WIDTH // 2, 38)))
            
        sub_txt = f"Select Vehicle ({self.selected_car_id} of {self.total_cars}) - Use Arrows or A/D to Browse"
        sub_surf = self.font_subtitle.render(sub_txt, True, COLOR_ACCENT)
        surface.blit(sub_surf, sub_surf.get_rect(center=(SCREEN_WIDTH // 2, 94)))

    def _draw_carousel(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        
        for slot in range(self.cards_per_view):
            car_id = self.view_start_idx + slot
            if car_id > self.total_cars:
                break
                
            specs = CAR_SPECS[car_id]
            is_selected = (car_id == self.selected_car_id)
            
            card_x = 105 + slot * 270
            card_y = 110
            card_w = 250
            card_h = 390
            
            card_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
            
            if is_selected:
                card_surf.fill((28, 38, 56, 245))
                border_col = COLOR_ACCENT
                border_w = 3
            else:
                card_surf.fill((20, 25, 36, 185))
                border_col = (50, 60, 75)
                border_w = 1
                
            pygame.draw.rect(card_surf, border_col, (0, 0, card_w, card_h), width=border_w, border_radius=12)
            
            # Badge
            badge_color = specs["color_theme"]
            pygame.draw.rect(card_surf, badge_color, (14, 12, 8, 22), border_radius=3)
            
            # Car Name & Class
            name_txt = self.font_card_title.render(specs["name"], True, COLOR_WHITE)
            class_txt = self.font_stat_label.render(specs["class"], True, COLOR_ACCENT_GOLD if is_selected else COLOR_GRAY)
            card_surf.blit(name_txt, (28, 10))
            card_surf.blit(class_txt, (28, 36))
            
            # Preview image
            preview_img = self.car_previews.get(car_id)
            if preview_img:
                p_rect = preview_img.get_rect(center=(card_w // 2, 155))
                card_surf.blit(preview_img, p_rect.topleft)
                
            # Stats bars
            stats_y = 260
            for stat_name, stat_val in specs["stats"].items():
                s_lbl = self.font_stat_label.render(stat_name, True, COLOR_GRAY)
                card_surf.blit(s_lbl, (15, stats_y))
                
                bar_x = 95
                bar_w = 135
                bar_h = 7
                pygame.draw.rect(card_surf, (38, 46, 60), (bar_x, stats_y + 4, bar_w, bar_h), border_radius=3)
                
                fill_w = int(bar_w * (stat_val / 100.0))
                bar_color = COLOR_ACCENT_GREEN if stat_val >= 85 else (COLOR_ACCENT_GOLD if stat_val >= 75 else COLOR_ACCENT)
                pygame.draw.rect(card_surf, bar_color, (bar_x, stats_y + 4, fill_w, bar_h), border_radius=3)
                stats_y += 24
                
            surface.blit(card_surf, (card_x, card_y))
            
        # Left & Right buttons
        for btn_rect, symbol, can_click in [(self.btn_left_rect, "<", self.selected_car_id > 1), (self.btn_right_rect, ">", self.selected_car_id < self.total_cars)]:
            is_hover = btn_rect.collidepoint(mouse_pos) and can_click
            col = COLOR_ACCENT_HOVER if is_hover else (COLOR_DARK_GRAY if can_click else (30, 35, 45))
            pygame.draw.rect(surface, col, btn_rect, border_radius=8)
            arrow_lbl = self.font_button.render(symbol, True, COLOR_WHITE if can_click else (80, 90, 105))
            surface.blit(arrow_lbl, arrow_lbl.get_rect(center=btn_rect.center))

    def _draw_mode_selector(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        from .config import MAP_CONFIGS
        
        # 1. Map Selector
        current_map_key = self.map_keys[self.selected_map_idx]
        map_cfg = MAP_CONFIGS[current_map_key]
        is_hover_map = self.btn_map_rect.collidepoint(mouse_pos)
        
        map_color = (40, 220, 120) if current_map_key == "emerald" else (240, 150, 45)
        map_str = f"MAP: {map_cfg['name']} (M)"
        lbl_map = self.font_stat_label.render(map_str, True, COLOR_ACCENT_GOLD if is_hover_map else map_color)
        bg_col_map = (35, 45, 60) if is_hover_map else (20, 28, 38)
        pygame.draw.rect(surface, bg_col_map, self.btn_map_rect, border_radius=8)
        pygame.draw.rect(surface, map_color if is_hover_map else (50, 70, 90), self.btn_map_rect, width=1, border_radius=8)
        surface.blit(lbl_map, lbl_map.get_rect(center=self.btn_map_rect.center))
        
        # 2. Race Length Mode Selector
        is_hover_mode = self.btn_mode_rect.collidepoint(mouse_pos)
        mode_str = f"MODE: {self.modes[self.selected_mode_idx]['name']}"
        lbl_m = self.font_stat_label.render(mode_str + " (TAB)", True, COLOR_ACCENT_GOLD if is_hover_mode else COLOR_WHITE)
        bg_col_m = (35, 45, 65) if is_hover_mode else (22, 30, 42)
        pygame.draw.rect(surface, bg_col_m, self.btn_mode_rect, border_radius=8)
        pygame.draw.rect(surface, COLOR_ACCENT if is_hover_mode else (60, 75, 95), self.btn_mode_rect, width=1, border_radius=8)
        surface.blit(lbl_m, lbl_m.get_rect(center=self.btn_mode_rect.center))
        
        # 3. AI Opponent Model Selector
        is_hover_ai = self.btn_ai_select_rect.collidepoint(mouse_pos)
        sel_model = self.get_selected_model()
        model_name = sel_model.get("display_name", "Champion AI") if sel_model else "Active Champion"
        lbl_ai = self.font_stat_label.render(f"AI: {model_name} (C)", True, (255, 215, 0) if is_hover_ai else (220, 230, 245))
        bg_col_ai = (45, 38, 65) if is_hover_ai else (30, 25, 45)
        pygame.draw.rect(surface, bg_col_ai, self.btn_ai_select_rect, border_radius=8)
        pygame.draw.rect(surface, (215, 140, 255) if is_hover_ai else (95, 75, 120), self.btn_ai_select_rect, width=1, border_radius=8)
        surface.blit(lbl_ai, lbl_ai.get_rect(center=self.btn_ai_select_rect.center))

    def _draw_start_button(self, surface):
        mouse_pos = pygame.mouse.get_pos()
        current_map_key = self.map_keys[self.selected_map_idx]
        can_train_ai = (current_map_key == "emerald")
        
        # 1. Human Solo
        is_hover_race = self.btn_start_rect.collidepoint(mouse_pos)
        bg_race = (0, 230, 255) if is_hover_race else (0, 180, 220)
        pygame.draw.rect(surface, bg_race, self.btn_start_rect, border_radius=10)
        txt_race = self.font_button.render("HUMAN SOLO", True, (15, 20, 30))
        surface.blit(txt_race, txt_race.get_rect(center=self.btn_start_rect.center))
        
        # 2. Human vs Best AI Duel
        is_hover_duel = self.btn_duel_rect.collidepoint(mouse_pos)
        bg_duel = (255, 190, 40) if is_hover_duel else (210, 150, 25)
        pygame.draw.rect(surface, bg_duel, self.btn_duel_rect, border_radius=10)
        pygame.draw.rect(surface, (255, 230, 120), self.btn_duel_rect, width=1, border_radius=10)
        txt_duel = self.font_button.render("VS BEST AI (D)", True, (20, 25, 35))
        surface.blit(txt_duel, txt_duel.get_rect(center=self.btn_duel_rect.center))
        
        # 3. AI Evolution (100 Cars Neural Network) - Active on Emerald, Faded Out on other maps
        if can_train_ai:
            is_hover_ai = self.btn_ai_rect.collidepoint(mouse_pos)
            bg_ai = (175, 80, 255) if is_hover_ai else (135, 50, 225)
            pygame.draw.rect(surface, bg_ai, self.btn_ai_rect, border_radius=10)
            pygame.draw.rect(surface, (215, 140, 255), self.btn_ai_rect, width=1, border_radius=10)
            txt_ai = self.font_button.render("AI TRAIN (E)", True, (255, 255, 255))
            surface.blit(txt_ai, txt_ai.get_rect(center=self.btn_ai_rect.center))
        else:
            # Faded out / disabled state
            pygame.draw.rect(surface, (28, 34, 45), self.btn_ai_rect, border_radius=10)
            pygame.draw.rect(surface, (45, 52, 68), self.btn_ai_rect, width=1, border_radius=10)
            txt_ai = self.font_button.render("AI TRAIN (EMERALD ONLY)", True, (100, 110, 125))
            surface.blit(txt_ai, txt_ai.get_rect(center=self.btn_ai_rect.center))

    def _draw_audio_button(self, surface, audio):
        mouse_pos = pygame.mouse.get_pos()
        is_hover = self.btn_audio_rect.collidepoint(mouse_pos)
        
        bg_col = (38, 50, 70) if is_hover else (24, 32, 45)
        pygame.draw.rect(surface, bg_col, self.btn_audio_rect, border_radius=8)
        pygame.draw.rect(surface, COLOR_ACCENT if is_hover else (60, 75, 95), self.btn_audio_rect, width=1, border_radius=8)
        
        vol_pct = int(audio.master_volume * 100) if not audio.muted else "MUTED"
        txt = f"AUDIO: {vol_pct}"
        lbl = self.font_small_btn.render(txt, True, COLOR_WHITE if not audio.muted else COLOR_ACCENT_RED)
        surface.blit(lbl, lbl.get_rect(center=self.btn_audio_rect.center))
