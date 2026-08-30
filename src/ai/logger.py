"""
AI Evolution Logger and Telemetry Tracker.
Records detailed generational logs, death cause distributions, sector checkpoints,
fitness milestones, and exports structured CSV / JSON training reports.
"""
import os
import csv
import json
import time

LOGS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "training_logs")
os.makedirs(LOGS_DIR, exist_ok=True)

CSV_FILE = os.path.join(LOGS_DIR, "generation_history.csv")
MILESTONES_FILE = os.path.join(LOGS_DIR, "milestones.json")

class EvolutionLogger:
    def __init__(self):
        self.csv_path = CSV_FILE
        self.milestones_path = MILESTONES_FILE
        self.milestones = []
        self._init_csv()
        self._init_milestones()

    def _init_csv(self):
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "timestamp",
                    "generation",
                    "pop_size",
                    "best_fitness",
                    "avg_fitness",
                    "worst_fitness",
                    "laps_completed",
                    "best_lap_time",
                    "deaths_barrier",
                    "deaths_idle",
                    "deaths_wrong_way",
                    "max_sector_reached",
                    "leader_top_speed_kmh"
                ])

    def _init_milestones(self):
        if os.path.exists(self.milestones_path):
            try:
                with open(self.milestones_path, "r", encoding="utf-8") as f:
                    self.milestones = json.load(f)
            except Exception:
                self.milestones = []
        else:
            self.milestones = []
            with open(self.milestones_path, "w", encoding="utf-8") as f:
                json.dump(self.milestones, f, indent=2)

    def log_generation(self, ga, agents):
        """Logs comprehensive generational telemetry."""
        gen = ga.generation
        pop_size = ga.pop_size
        
        fitnesses = [a.fitness for a in agents]
        best_fit = max(fitnesses) if fitnesses else 0.0
        avg_fit = sum(fitnesses) / max(1, len(fitnesses))
        worst_fit = min(fitnesses) if fitnesses else 0.0
        
        completed_laps = [a for a in agents if a.lap_completed]
        best_lap = min([a.lap_time for a in completed_laps]) if completed_laps else None
        
        # Categorize death reasons
        barrier_deaths = sum(1 for a in agents if a.death_reason == "barrier_collision")
        idle_deaths = sum(1 for a in agents if a.death_reason == "idle_timeout")
        wrong_way_deaths = sum(1 for a in agents if a.death_reason == "wrong_way")
        
        max_sector = max([a.total_checkpoints_passed for a in agents]) if agents else 0
        best_agent = max(agents, key=lambda a: a.fitness) if agents else None
        leader_speed = int(best_agent.top_speed_reached) if (best_agent and hasattr(best_agent, 'top_speed_reached')) else (int(best_agent.car.physics.get_speed_kmh()) if best_agent else 0)
        
        # 1. Append to CSV
        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp_str,
                gen,
                pop_size,
                f"{best_fit:.2f}",
                f"{avg_fit:.2f}",
                f"{worst_fit:.2f}",
                len(completed_laps),
                f"{best_lap:.3f}" if best_lap is not None else "",
                barrier_deaths,
                idle_deaths,
                wrong_way_deaths,
                max_sector,
                leader_speed
            ])
            
        # 2. Check for milestones
        new_milestones = []
        
        if max_sector >= 1 and not any(m["type"] == "SECTOR_1_CLEARED" for m in self.milestones):
            new_milestones.append({
                "type": "SECTOR_1_CLEARED",
                "generation": gen,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} successfully cleared Sector 1 (East corner gate)."
            })
            
        if avg_fit >= 100.0 and not any(m["type"] == "AVG_FITNESS_100" for m in self.milestones):
            new_milestones.append({
                "type": "AVG_FITNESS_100",
                "generation": gen,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} population achieved triple-digit average fitness ({avg_fit:.1f})."
            })

        if avg_fit >= 500.0 and not any(m["type"] == "AVG_FITNESS_500" for m in self.milestones):
            new_milestones.append({
                "type": "AVG_FITNESS_500",
                "generation": gen,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} population broke 500+ average fitness barrier ({avg_fit:.1f})."
            })

        if avg_fit >= 1000.0 and not any(m["type"] == "AVG_FITNESS_1000" for m in self.milestones):
            new_milestones.append({
                "type": "AVG_FITNESS_1000",
                "generation": gen,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} achieved 1000+ elite population average fitness ({avg_fit:.1f})."
            })

        if leader_speed >= 100 and not any(m["type"] == "SPEED_100KMH" for m in self.milestones):
            new_milestones.append({
                "type": "SPEED_100KMH",
                "generation": gen,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} top speed exceeded 100 km/h milestone ({leader_speed} km/h)."
            })

        if max_sector >= 2 and not any(m["type"] == "SECTOR_2_CLEARED" for m in self.milestones):
            new_milestones.append({
                "type": "SECTOR_2_CLEARED",
                "generation": gen,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} navigated past Sector 2 (South straight)."
            })

        if max_sector >= 4 and not any(m["type"] == "CIRCUIT_SECTORS_CLEARED" for m in self.milestones):
            new_milestones.append({
                "type": "CIRCUIT_SECTORS_CLEARED",
                "generation": gen,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} navigated through all 4 major circuit sectors."
            })
            
        if len(completed_laps) > 0 and not any(m["type"] == "FIRST_LAP_COMPLETED" for m in self.milestones):
            new_milestones.append({
                "type": "FIRST_LAP_COMPLETED",
                "generation": gen,
                "lap_time": best_lap,
                "timestamp": timestamp_str,
                "description": f"Generation {gen} achieved the first autonomous full circuit completion in {best_lap:.3f}s!"
            })

        if new_milestones:
            self.milestones.extend(new_milestones)
            with open(self.milestones_path, "w", encoding="utf-8") as f:
                json.dump(self.milestones, f, indent=2)
                
        return {
            "gen": gen,
            "best_fit": best_fit,
            "avg_fit": avg_fit,
            "laps_completed": len(completed_laps),
            "best_lap": best_lap,
            "milestones": new_milestones
        }
