"""
Live Neural Network Architecture Visualizer and Real-time Training Telemetry Dashboard.
Renders node activations, weight connection maps, and evolutionary stats.
"""
import pygame
from ..config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_ACCENT, COLOR_ACCENT_GOLD,
    COLOR_ACCENT_GREEN, COLOR_ACCENT_RED, COLOR_WHITE, COLOR_GRAY
)
from ..timer import format_time

class NeuralNetVisualizer:
    def __init__(self):
        pygame.font.init()
        self.font_title = pygame.font.SysFont("Arial", 16, bold=True)
        self.font_node = pygame.font.SysFont("Consolas", 10, bold=True)
        self.font_stat = pygame.font.SysFont("Arial", 14, bold=True)
        self.font_small = pygame.font.SysFont("Arial", 12, bold=False)
        self.font_digital = pygame.font.SysFont("Consolas", 20, bold=True)
        
        # Diagram layout in the open center grass zone (x: 430..850, y: 175..290)
        self.diag_w = 420
        self.diag_h = 135
        self.diag_x = (SCREEN_WIDTH - self.diag_w) // 2
        self.diag_y = 175

        # Node labels
        self.input_labels = ["-90°", "-60°", "-30°", "FWD", "+30°", "+60°", "+90°", "SPD"]
        self.output_labels = ["STR", "THR"]
        
        # Precompute node positions
        self.layer_sizes = [8, 16, 16, 2]
        self.node_coords = self._compute_node_coords()

    def _compute_node_coords(self):
        layer_x = [
            self.diag_x + 35,
            self.diag_x + 135,
            self.diag_x + 255,
            self.diag_x + 380
        ]
        coords = []
        for l_idx, count in enumerate(self.layer_sizes):
            layer_pts = []
            y_start = self.diag_y + 24
            y_spacing = (self.diag_h - 36) / max(1, count - 1)
            for n_idx in range(count):
                ny = y_start + n_idx * y_spacing
                layer_pts.append((layer_x[l_idx], int(ny)))
            coords.append(layer_pts)
        return coords

    def draw(self, surface, ga, leader_agent, sim_speed=1, draw_rays=True):
        self._draw_stats_ribbon(surface, ga, leader_agent, sim_speed, draw_rays)
        self._draw_network_graph(surface, leader_agent)

    def _draw_stats_ribbon(self, surface, ga, leader_agent, sim_speed, draw_rays):
        # Top-center glass stats ribbon
        ribbon_w = 780
        ribbon_h = 42
        rx = (SCREEN_WIDTH - ribbon_w) // 2
        ry = 8
        
        panel = pygame.Surface((ribbon_w, ribbon_h), pygame.SRCALPHA)
        panel.fill((14, 18, 26, 225))
        pygame.draw.rect(panel, COLOR_ACCENT, (0, 0, ribbon_w, ribbon_h), width=1, border_radius=8)
        
        # Generation badge
        gen_txt = f"GEN {ga.generation}"
        lbl_gen = self.font_digital.render(gen_txt, True, COLOR_ACCENT_GOLD)
        panel.blit(lbl_gen, (15, 9))
        
        # Alive count
        alive_count = ga.get_alive_count()
        alive_color = COLOR_ACCENT_GREEN if alive_count > 20 else (COLOR_ACCENT_GOLD if alive_count > 5 else COLOR_ACCENT_RED)
        lbl_alive = self.font_stat.render(f"ALIVE: {alive_count}/{ga.pop_size}", True, alive_color)
        panel.blit(lbl_alive, (135, 12))
        
        # Best Fitness
        lbl_fit = self.font_stat.render(f"BEST FIT: {int(ga.best_ever_fitness):,}", True, COLOR_WHITE)
        panel.blit(lbl_fit, (285, 12))
        
        # Leader Speed
        ldr_spd = int(leader_agent.car.physics.get_speed_kmh()) if leader_agent else 0
        lbl_spd = self.font_stat.render(f"LEADER: {ldr_spd} KM/H", True, COLOR_ACCENT)
        panel.blit(lbl_spd, (460, 12))
        
        # Sim Speed
        spd_str = f"{sim_speed}x" if sim_speed <= 10 else "MAX"
        lbl_sim = self.font_stat.render(f"SPEED: {spd_str}", True, COLOR_ACCENT_GOLD)
        panel.blit(lbl_sim, (635, 12))
        
        surface.blit(panel, (rx, ry))

    def _draw_network_graph(self, surface, leader_agent):
        if not leader_agent or not leader_agent.activations:
            return
            
        activations = leader_agent.activations
        
        # Diagram background panel
        diag_surf = pygame.Surface((self.diag_w, self.diag_h), pygame.SRCALPHA)
        diag_surf.fill((12, 16, 24, 215))
        pygame.draw.rect(diag_surf, (50, 65, 85), (0, 0, self.diag_w, self.diag_h), width=1, border_radius=10)
        
        # Title
        t_surf = self.font_title.render("LEADER NEURAL NETWORK (8 -> 16 -> 16 -> 2)", True, COLOR_WHITE)
        diag_surf.blit(t_surf, (15, 6))
        
        surface.blit(diag_surf, (self.diag_x, self.diag_y))
        
        # Draw weight connection lines (sample weights from leader model)
        with_weights = False
        try:
            w1 = leader_agent.brain.fc1.weight.data
            w2 = leader_agent.brain.fc2.weight.data
            w3 = leader_agent.brain.fc3.weight.data
            with_weights = True
        except Exception:
            pass

        if with_weights:
            # Layer 1 -> Layer 2 connections
            for i, p1 in enumerate(self.node_coords[0]):
                for j, p2 in enumerate(self.node_coords[1]):
                    # Subsample connections for visual clarity
                    if (i + j) % 2 == 0:
                        w_val = float(w1[j, i])
                        col = (0, 190, 255, int(min(140, abs(w_val) * 60))) if w_val > 0 else (255, 70, 70, int(min(140, abs(w_val) * 60)))
                        pygame.draw.line(surface, col[:3], p1, p2, 1)
                        
            # Layer 2 -> Layer 3 connections
            for i, p1 in enumerate(self.node_coords[1]):
                for j, p2 in enumerate(self.node_coords[2]):
                    if (i + j) % 3 == 0:
                        w_val = float(w2[j, i])
                        col = (0, 190, 255) if w_val > 0 else (255, 70, 70)
                        pygame.draw.line(surface, col, p1, p2, 1)

            # Layer 3 -> Output connections
            for i, p1 in enumerate(self.node_coords[2]):
                for j, p2 in enumerate(self.node_coords[3]):
                    w_val = float(w3[j, i])
                    col = (0, 220, 255) if w_val > 0 else (255, 60, 80)
                    pygame.draw.line(surface, col, p1, p2, 1)

        # Draw Node circles with live activation glowing colors
        layer_acts = [
            activations["inputs"],
            activations["hidden1"],
            activations["hidden2"],
            activations["outputs"]
        ]
        
        for l_idx, pts in enumerate(self.node_coords):
            acts = layer_acts[l_idx]
            for n_idx, (nx, ny) in enumerate(pts):
                act_val = acts[n_idx] if n_idx < len(acts) else 0.0
                
                # Color intensity based on activation
                val_norm = max(-1.0, min(1.0, act_val))
                if val_norm >= 0:
                    node_col = (int(40 + val_norm * 200), int(160 + val_norm * 90), int(220 + val_norm * 35))
                else:
                    node_col = (int(220 + abs(val_norm) * 35), int(60 * (1 - abs(val_norm))), int(60 * (1 - abs(val_norm))))
                    
                radius = 5 if l_idx in (1, 2) else 7
                pygame.draw.circle(surface, node_col, (nx, ny), radius)
                pygame.draw.circle(surface, COLOR_WHITE, (nx, ny), radius, width=1)
                
                # Output Labels
                if l_idx == 3:
                    lbl_txt = self.output_labels[n_idx]
                    val_txt = f"{act_val:+.2f}"
                    lbl = self.font_node.render(f"{lbl_txt}: {val_txt}", True, COLOR_ACCENT_GOLD)
                    surface.blit(lbl, (nx + 12, ny - 6))
