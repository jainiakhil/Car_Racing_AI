"""
Automated unit tests and headless simulation tests for Apex Drift Racing Game.
"""
import os
import sys
import unittest
import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import CAR_SPECS, START_POS, START_ANGLE, SURF_ROAD, SURF_OFFROAD, SURF_CURB
from src.physics import VehiclePhysics
from src.track import Track, line_segments_intersect
from src.car import Car
from src.timer import RaceTimer, format_time
from src.game import GameManager
from src.audio import SoundEngine

class TestPhysics(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.specs = CAR_SPECS[1]
        self.physics = VehiclePhysics(self.specs)
        self.physics.reset(START_POS, START_ANGLE)

    def test_initial_state(self):
        self.assertEqual(self.physics.pos.x, START_POS[0])
        self.assertEqual(self.physics.pos.y, START_POS[1])
        self.assertEqual(self.physics.angle, START_ANGLE)
        self.assertEqual(self.physics.velocity.length(), 0.0)

    def test_forward_acceleration(self):
        dt = 0.1
        for _ in range(10):
            self.physics.update(dt, throttle=1.0, steer=0.0, handbrake=False)
        self.assertGreater(self.physics.velocity.length(), 50.0)
        self.assertGreater(self.physics.forward_speed, 50.0)

    def test_offroad_physics(self):
        dt = 0.1
        # Test calibrated offroad grip & drag
        for _ in range(10):
            self.physics.update(dt, throttle=1.0, steer=0.5, handbrake=False, surface_type=SURF_OFFROAD)
        self.assertEqual(self.physics.current_surface["name"], SURF_OFFROAD["name"])
        self.assertEqual(self.physics.current_surface["grip"], 0.44)
        self.assertEqual(self.physics.current_surface["drag"], 3.8)

    def test_drifting_detection(self):
        dt = 0.1
        for _ in range(15):
            self.physics.update(dt, throttle=1.0, steer=0.0, handbrake=False)
        for _ in range(5):
            self.physics.update(dt, throttle=0.5, steer=1.0, handbrake=True)
        self.assertTrue(self.physics.is_drifting or self.physics.slip_angle > 5.0)

    def test_track_barrier_containment(self):
        track = Track()
        car = Car(1)
        # Place car near top edge facing North (into grass)
        car.reset((500.0, 85.0), start_angle=0.0) # Angle 0 = facing North (towards grass)
        
        # Drive forward into grass
        for _ in range(20):
            car.update(0.05, {"throttle": 1.0, "steer": 0.0, "handbrake": False}, track)
            
        # Car should be stopped at the track boundary
        self.assertTrue(track.is_within_track_bounds(car.physics.pos))
        self.assertEqual(car.physics.velocity.length(), 0.0)

class TestAllCars(unittest.TestCase):
    def test_all_11_cars_instantiation(self):
        self.assertEqual(len(CAR_SPECS), 11)
        for car_id in range(1, 12):
            car = Car(car_id)
            self.assertEqual(car.car_id, car_id)
            self.assertIsNotNone(car.base_image)
            self.assertGreater(car.width, 10)
            self.assertGreater(car.length, 20)

class TestTrack(unittest.TestCase):
    def setUp(self):
        self.track = Track()

    def test_surface_sampling(self):
        surf_road = self.track.get_surface_at(575, 114)
        self.assertIn(surf_road["name"], [SURF_ROAD["name"], SURF_CURB["name"]])
        
        surf_grass = self.track.get_surface_at(20, 20)
        self.assertEqual(surf_grass["name"], SURF_OFFROAD["name"])

    def test_start_finish_at_top(self):
        sf = self.track.checkpoints[0]["line"]
        self.assertEqual(sf[0][0], 575)
        self.assertEqual(sf[1][0], 575)

class TestTimer(unittest.TestCase):
    def setUp(self):
        self.timer = RaceTimer(total_laps=3)

    def test_countdown(self):
        self.assertTrue(self.timer.is_countdown_active)
        self.timer.update_countdown(4.0)
        self.assertFalse(self.timer.is_countdown_active)
        self.assertTrue(self.timer.is_race_started)

    def test_lap_progression(self):
        self.timer.update_countdown(4.0)
        self.timer.update_race_time(10.0)
        self.assertEqual(self.timer.current_lap, 1)
        
        total_cp = 4
        for cp in range(1, total_cp):
            res = self.timer.on_checkpoint_passed(cp, total_cp)
            self.assertTrue(res)
            
        res = self.timer.on_checkpoint_passed(0, total_cp)
        self.assertTrue(res)
        self.assertEqual(self.timer.current_lap, 2)
        self.assertIsNotNone(self.timer.best_lap_time)

    def test_one_lap_sprint_mode(self):
        timer_1lap = RaceTimer(total_laps=1)
        timer_1lap.update_countdown(4.0)
        timer_1lap.update_race_time(25.0)
        
        # Pass 3 sectors
        for cp in range(1, 4):
            timer_1lap.on_checkpoint_passed(cp, 4)
            
        # Cross Start/Finish
        timer_1lap.on_checkpoint_passed(0, 4)
        self.assertTrue(timer_1lap.is_race_finished)
        self.assertEqual(len(timer_1lap.lap_times), 1)

class TestAudio(unittest.TestCase):
    def test_sound_engine_volume_controls(self):
        audio = SoundEngine()
        self.assertAlmostEqual(audio.master_volume, 0.50)
        audio.set_master_volume(0.8)
        self.assertAlmostEqual(audio.master_volume, 0.8)
        
        audio.toggle_mute()
        self.assertTrue(audio.muted)
        self.assertEqual(audio.get_effective_volume(0.5), 0.0)
        
        audio.toggle_mute()
        self.assertFalse(audio.muted)
        self.assertGreater(audio.get_effective_volume(0.5), 0.0)
        
        # Verify new audio assets
        if audio.enabled:
            self.assertIsNotNone(audio.snd_crash_heavy)
            self.assertIsNotNone(audio.snd_crash_light)
            self.assertIsNotNone(audio.snd_stuck)

class TestHeadlessSimulation(unittest.TestCase):
    def test_run_frames(self):
        game = GameManager(headless=True)
        game.start_race(car_id=5, laps=3)
        for _ in range(120):
            game.update(1.0 / 60.0)
            game.draw()
            
        self.assertIsNotNone(game.car)
        self.assertIsNotNone(game.timer)
        pygame.quit()

class TestMultiMap(unittest.TestCase):
    def test_emerald_circuit(self):
        track = Track("emerald")
        self.assertEqual(track.map_key, "emerald")
        self.assertEqual(track.name, "Emerald Circuit")
        self.assertEqual(len(track.checkpoints), 4)
        self.assertTrue(track.config["ai_training_allowed"])

    def test_dust_devil_speedway(self):
        track = Track("dust_devil")
        self.assertEqual(track.map_key, "dust_devil")
        self.assertEqual(track.name, "Dust Devil Speedway")
        self.assertEqual(len(track.checkpoints), 8)
        self.assertFalse(track.config["ai_training_allowed"])

    def test_game_manager_dust_devil_race(self):
        game = GameManager(headless=True)
        game.start_race(car_id=2, laps=1, vs_ai=True, map_key="dust_devil")
        self.assertEqual(game.map_key, "dust_devil")
        self.assertEqual(game.track.name, "Dust Devil Speedway")
        self.assertEqual(game.car.physics.pos.x, 695.0)
        self.assertEqual(game.ai_opponent.car.physics.pos.x, 635.0)
        
        # Step simulation
        game.timer.is_countdown_active = False
        game.timer.is_race_started = True
        for _ in range(60):
            game.update(0.016)
            game.draw()
            
        self.assertGreater(game.ai_opponent.car.physics.forward_speed, 0.0)

if __name__ == "__main__":
    unittest.main()
