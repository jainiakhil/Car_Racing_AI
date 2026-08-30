"""
Race timer, lap tracker, countdown sequence, and sector split timing.
Includes live sector and lap completion banner notifications.
"""
import time

def format_time(seconds):
    """Formats float seconds to MM:SS.mmm string."""
    if seconds is None or seconds <= 0:
        return "--:--.---"
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{mins:02d}:{secs:02d}.{millis:03d}"

class RaceTimer:
    def __init__(self, total_laps=3):
        self.total_laps = total_laps
        self.current_lap = 1
        self.lap_times = []
        self.best_lap_time = None
        self.last_lap_time = None
        self.current_lap_time = 0.0
        self.total_race_time = 0.0
        
        # Checkpoint navigation state (0: Start/Finish, 1: Sector 1, 2: Sector 2, 3: Sector 3)
        self.next_checkpoint = 1
        self.is_lap_valid = True
        
        # Countdown state
        self.countdown_remaining = 3.5
        self.is_countdown_active = True
        self.is_race_started = False
        self.is_race_finished = False
        
        # In-game notification banner (e.g. "SECTOR 1", "LAP 1 COMPLETE")
        self.banner_text = None
        self.banner_timer = 0.0
        self.banner_color = (0, 210, 255)

    def reset(self):
        self.current_lap = 1
        self.lap_times.clear()
        self.best_lap_time = None
        self.last_lap_time = None
        self.current_lap_time = 0.0
        self.total_race_time = 0.0
        self.next_checkpoint = 1
        self.is_lap_valid = True
        self.countdown_remaining = 3.5
        self.is_countdown_active = True
        self.is_race_started = False
        self.is_race_finished = False
        self.banner_text = None
        self.banner_timer = 0.0

    def update_countdown(self, dt):
        if not self.is_countdown_active:
            return
            
        self.countdown_remaining -= dt
        if self.countdown_remaining <= 0:
            self.is_countdown_active = False
            self.is_race_started = True

    def update_race_time(self, dt):
        if not self.is_race_started or self.is_race_finished:
            return
            
        self.current_lap_time += dt
        self.total_race_time += dt
        
        # Update banner decay
        if self.banner_timer > 0:
            self.banner_timer -= dt
            if self.banner_timer <= 0:
                self.banner_text = None

    def on_checkpoint_passed(self, cp_index, total_checkpoints, audio_engine=None):
        """
        Called when car crosses a valid checkpoint.
        """
        if self.is_race_finished:
            return False

        if cp_index == self.next_checkpoint:
            if cp_index == 0:
                # Finished a full lap!
                lap_recorded = self.current_lap_time
                self.lap_times.append(lap_recorded)
                self.last_lap_time = lap_recorded
                
                is_new_best = False
                if self.best_lap_time is None or lap_recorded < self.best_lap_time:
                    self.best_lap_time = lap_recorded
                    is_new_best = True
                    
                if audio_engine:
                    audio_engine.play_lap_complete()
                    
                # Show celebratory lap banner
                best_suffix = " (NEW BEST!)" if is_new_best else ""
                self.banner_text = f"LAP {self.current_lap} COMPLETED: {format_time(lap_recorded)}{best_suffix}"
                self.banner_timer = 3.0
                self.banner_color = (40, 220, 120) if is_new_best else (255, 200, 40)
                    
                if self.current_lap >= self.total_laps:
                    self.is_race_finished = True
                else:
                    self.current_lap += 1
                    self.current_lap_time = 0.0
                    self.next_checkpoint = 1
                return True
            else:
                # Sector checkpoint reached
                self.banner_text = f"SECTOR {cp_index} / {total_checkpoints - 1}"
                self.banner_timer = 1.6
                self.banner_color = (0, 210, 255)
                self.next_checkpoint = (cp_index + 1) % total_checkpoints
                return True
        return False
