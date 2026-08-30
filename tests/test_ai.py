"""
Unit and Simulation Tests for the PyTorch AI Genetic Algorithm Self-Driving System.
"""
import os
import sys
import unittest
import torch
import pygame

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ai.sensors import RaycastSensor
from src.ai.network import DrivingPolicyNN
from src.ai.agent import CarAgent
from src.ai.genetic import GeneticAlgorithm
from src.ai.evolution_manager import EvolutionManager
from src.track import Track
from src.config import START_POS, START_ANGLE

class TestRaycastSensors(unittest.TestCase):
    def setUp(self):
        self.track = Track()
        self.sensor = RaycastSensor()

    def test_raycast_outputs(self):
        pos = pygame.math.Vector2(START_POS)
        angle = START_ANGLE
        length = 58.0
        
        distances = self.sensor.update(pos, angle, length, self.track)
        self.assertEqual(len(distances), 7)
        for d in distances:
            self.assertGreaterEqual(d, 0.0)
            self.assertLessEqual(d, 1.0)
            
        self.assertEqual(len(self.sensor.hit_points), 7)

class TestNeuralNetwork(unittest.TestCase):
    def test_forward_pass(self):
        model = DrivingPolicyNN()
        dummy_inputs = [0.8, 0.9, 0.7, 0.95, 0.6, 0.5, 0.4, 0.5]
        steer, throttle, acts = model.forward_with_activations(dummy_inputs)
        
        self.assertGreaterEqual(steer, -1.0)
        self.assertLessEqual(steer, 1.0)
        self.assertGreaterEqual(throttle, 0.0)
        self.assertLessEqual(throttle, 1.0)
        
        # Verify activations capture for visualizer
        self.assertIn("inputs", acts)
        self.assertIn("hidden1", acts)
        self.assertIn("hidden2", acts)
        self.assertIn("outputs", acts)
        self.assertEqual(len(acts["hidden1"]), 16)
        self.assertEqual(len(acts["hidden2"]), 16)

    def test_mutation_and_cloning(self):
        model1 = DrivingPolicyNN()
        model2 = model1.clone()
        
        # Cloned model has equal weights
        p1 = list(model1.parameters())[0]
        p2 = list(model2.parameters())[0]
        self.assertTrue(torch.equal(p1, p2))
        
        # Mutate model2
        model2.mutate(mutation_rate=0.5, mutation_power=0.5)
        p2_mut = list(model2.parameters())[0]
        self.assertFalse(torch.equal(p1, p2_mut))

    def test_crossover(self):
        p1 = DrivingPolicyNN()
        p2 = DrivingPolicyNN()
        child = DrivingPolicyNN.crossover(p1, p2)
        self.assertIsNotNone(child)

class TestAgentAndEvolution(unittest.TestCase):
    def setUp(self):
        self.track = Track()

    def test_agent_step(self):
        agent = CarAgent(agent_id=1, car_model_id=1)
        self.assertTrue(agent.alive)
        
        # Step agent 10 frames
        for _ in range(10):
            agent.update(0.05, self.track)
            
        self.assertGreater(agent.time_alive, 0.0)
        self.assertIsNotNone(agent.activations)

    def test_drifting_fitness_bonus(self):
        agent = CarAgent(agent_id=1, car_model_id=1)
        initial_fitness = agent.fitness
        
        # Set high forward speed and lateral velocity to produce real drift physics
        agent.car.physics.velocity = pygame.math.Vector2(100.0, 50.0)
        agent.car.physics.forward_speed = 100.0
        agent.car.physics.lateral_speed = 50.0
        
        agent.update(0.1, self.track, is_evolution_training=True)
        self.assertGreater(agent.fitness, initial_fitness)
        self.assertGreater(agent.total_drift_points, 0.0)

    def test_duel_race_ai_victory_finish(self):
        from src.game import GameManager
        game = GameManager(headless=True)
        game.start_race(car_id=1, laps=1, vs_ai=True)
        self.assertFalse(game.timer.is_race_finished)
        self.assertIsNone(game.winner)
        
        # Fast-forward countdown
        game.timer.is_countdown_active = False
        game.timer.is_race_started = True
        
        # Simulate AI completing the required lap
        game.ai_opponent.total_laps_completed = 1
        game.update(0.016)
        
        self.assertTrue(game.timer.is_race_finished)
        self.assertEqual(game.winner, "AI")

    def test_genetic_algorithm_evolution(self):
        # Test 10-population quick evolution step
        ga = GeneticAlgorithm(pop_size=10, elitism=2)
        self.assertEqual(len(ga.agents), 10)
        self.assertEqual(ga.generation, 1)
        
        # Simulate all agents finishing/crashing
        for a in ga.agents:
            a.fitness = float(a.id * 100)
            a.alive = False
            
        stats = ga.evolve()
        self.assertEqual(ga.generation, 2)
        self.assertEqual(stats["generation"], 1)
        self.assertGreater(stats["best_fitness"], 0.0)

class TestHeadlessEvolutionLoop(unittest.TestCase):
    def test_run_evolution_generations(self):
        mgr = EvolutionManager(pop_size=20)
        mgr.sim_speed = 5
        track = Track()
        
        # Simulate 60 update steps
        for _ in range(60):
            mgr.update(0.05, track)
            
        self.assertIsNotNone(mgr.ga.get_current_leader())

class TestModelVault(unittest.TestCase):
    def test_save_and_list_models(self):
        from src.ai.model_vault import ModelVault
        brain = DrivingPolicyNN()
        meta = ModelVault.save_model(
            brain=brain,
            car_model_id=3,
            generation=25,
            fitness=4500.0,
            lap_time=27.85,
            custom_name="test_gen_25_model",
            make_champion=False
        )
        self.assertEqual(meta["generation"], 25)
        self.assertEqual(meta["car_model_id"], 3)
        
        models = ModelVault.list_models()
        self.assertGreaterEqual(len(models), 1)
        found = any(m["filename"] == "test_gen_25_model.pth" for m in models)
        self.assertTrue(found)
        
        # Test loading
        brain2 = DrivingPolicyNN()
        loaded_meta = ModelVault.load_model_by_filename("test_gen_25_model.pth", brain2)
        self.assertIsNotNone(loaded_meta)
        self.assertEqual(loaded_meta.get("generation"), 25)

if __name__ == "__main__":
    unittest.main()
