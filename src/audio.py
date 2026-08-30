"""
Audio Engine supporting real recorded sound assets (3-2-1-GO, engine idling, driving, drifting, braking,
car crashes, and off-road stuck wheelspin) with volume controls and sound settings modal.
"""
import os
import pygame
from .config import SOUNDS_DIR

class SoundEngine:
    def __init__(self):
        self.enabled = False
        
        # Volume Levels (0.0 to 1.0)
        self.master_volume = 0.50
        self.engine_volume = 0.50
        self.drift_volume = 0.40
        self.sfx_volume = 0.55
        self.muted = False
        
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(10)
            self.enabled = True
            
            # Dedicated Audio Channels
            self.chan_engine_idle = pygame.mixer.Channel(0)
            self.chan_engine_drive = pygame.mixer.Channel(1)
            self.chan_drift = pygame.mixer.Channel(2)
            self.chan_brake = pygame.mixer.Channel(3)
            self.chan_crash = pygame.mixer.Channel(4)
            self.chan_stuck = pygame.mixer.Channel(5)
            self.chan_sfx = pygame.mixer.Channel(6)
            
            self._load_sound_assets()
        except Exception as e:
            print(f"[SoundEngine] Audio initialization notice: {e}")
            self.enabled = False

    def _load_sound_assets(self):
        if not self.enabled:
            return
            
        def load_sound(filename):
            path = os.path.join(SOUNDS_DIR, filename)
            if os.path.exists(path):
                try:
                    return pygame.mixer.Sound(path)
                except Exception as ex:
                    print(f"[SoundEngine] Could not load {filename}: {ex}")
            return None

        # Real MP3 assets
        self.snd_countdown = load_sound("sound_321_go.mp3")
        self.snd_idle = load_sound("sound_car_idling.mp3")
        self.snd_driving = load_sound("sound_car_driving.mp3")
        self.snd_drift = load_sound("sound_car_drifting.mp3")
        self.snd_brake_long = load_sound("sound_car_braking_long.mp3")
        self.snd_brake_short = load_sound("sound_car_braking_short.mp3")
        self.snd_crash_heavy = load_sound("sound_car_crash.mp3")
        self.snd_crash_light = load_sound("sound_car_crash_short.mp3")
        self.snd_stuck = load_sound("sound_car_stuck.mp3")

    def get_effective_volume(self, category_vol):
        if self.muted:
            return 0.0
        return self.master_volume * category_vol

    def set_master_volume(self, val):
        self.master_volume = max(0.0, min(1.0, val))

    def set_engine_volume(self, val):
        self.engine_volume = max(0.0, min(1.0, val))

    def set_drift_volume(self, val):
        self.drift_volume = max(0.0, min(1.0, val))

    def set_sfx_volume(self, val):
        self.sfx_volume = max(0.0, min(1.0, val))

    def toggle_mute(self):
        self.muted = not self.muted
        if self.muted:
            for ch_id in range(8):
                ch = pygame.mixer.Channel(ch_id)
                if ch:
                    ch.set_volume(0.0)

    def play_countdown_sequence(self):
        if not self.enabled or self.muted:
            return
        if self.snd_countdown:
            self.chan_sfx.play(self.snd_countdown)
            self.chan_sfx.set_volume(self.get_effective_volume(self.sfx_volume))

    def play_lap_complete(self):
        if not self.enabled or self.muted:
            return
        if self.snd_countdown:
            pass

    def play_race_finish(self):
        """Plays finish sound effect."""
        if not self.enabled or self.muted:
            return
        if self.snd_countdown and not self.chan_sfx.get_busy():
            self.chan_sfx.play(self.snd_countdown)
            self.chan_sfx.set_volume(self.get_effective_volume(self.sfx_volume))

    def play_crash(self, is_heavy=False):
        """Plays car crash sound effect (heavy for high speed, short/light for slow speed)."""
        if not self.enabled or self.muted:
            return
        snd = self.snd_crash_heavy if is_heavy else self.snd_crash_light
        if snd and not self.chan_crash.get_busy():
            self.chan_crash.play(snd)
            vol = 0.90 if is_heavy else 0.70
            self.chan_crash.set_volume(self.get_effective_volume(self.sfx_volume) * vol)

    def update_engine(self, speed_ratio, is_accelerating, is_race_started=True):
        if not self.enabled:
            return
            
        eff_vol = self.get_effective_volume(self.engine_volume)
        if eff_vol <= 0.001:
            self.chan_engine_idle.set_volume(0.0)
            self.chan_engine_drive.set_volume(0.0)
            return
            
        if not is_race_started or (speed_ratio < 0.05 and not is_accelerating):
            if not self.chan_engine_idle.get_busy() and self.snd_idle:
                self.chan_engine_idle.play(self.snd_idle, loops=-1)
            self.chan_engine_idle.set_volume(eff_vol * 0.65)
            
            if self.chan_engine_drive.get_busy():
                self.chan_engine_drive.fadeout(150)
        else:
            if not self.chan_engine_drive.get_busy() and self.snd_driving:
                self.chan_engine_drive.play(self.snd_driving, loops=-1)
                
            drive_vol = eff_vol * (0.35 + 0.45 * speed_ratio + (0.20 if is_accelerating else 0.0))
            self.chan_engine_drive.set_volume(drive_vol)
            
            idle_vol = eff_vol * max(0.0, 0.35 * (1.0 - speed_ratio * 2.0))
            self.chan_engine_idle.set_volume(idle_vol)

    def update_drift(self, is_drifting, drift_intensity=1.0):
        if not self.enabled:
            return
            
        eff_vol = self.get_effective_volume(self.drift_volume)
        if eff_vol <= 0.001 or not is_drifting:
            if self.chan_drift.get_busy():
                self.chan_drift.fadeout(100)
            return
            
        if self.snd_drift:
            if not self.chan_drift.get_busy():
                self.chan_drift.play(self.snd_drift, loops=-1)
            vol = eff_vol * (0.35 + 0.65 * min(1.0, drift_intensity))
            self.chan_drift.set_volume(vol)

    def update_offroad_stuck(self, is_offroad, is_throttling, speed):
        """Plays wheelspin / struggle audio when driving off-road."""
        if not self.enabled:
            return
            
        eff_vol = self.get_effective_volume(self.sfx_volume)
        should_play_stuck = is_offroad and is_throttling and (eff_vol > 0.001)
        
        if should_play_stuck and self.snd_stuck:
            if not self.chan_stuck.get_busy():
                self.chan_stuck.play(self.snd_stuck, loops=-1)
            stuck_vol = eff_vol * (0.4 + 0.4 * min(1.0, speed / 150.0))
            self.chan_stuck.set_volume(stuck_vol)
        else:
            if self.chan_stuck.get_busy():
                self.chan_stuck.fadeout(150)

    def trigger_brake(self, is_hard=False):
        if not self.enabled or self.muted:
            return
        if not self.chan_brake.get_busy():
            snd = self.snd_brake_long if is_hard else self.snd_brake_short
            if snd:
                self.chan_brake.play(snd)
                self.chan_brake.set_volume(self.get_effective_volume(self.sfx_volume) * 0.75)

    def stop_all(self):
        if not self.enabled:
            return
        self.chan_engine_idle.stop()
        self.chan_engine_drive.stop()
        self.chan_drift.stop()
        self.chan_brake.stop()
        self.chan_crash.stop()
        self.chan_stuck.stop()
        self.chan_sfx.stop()
