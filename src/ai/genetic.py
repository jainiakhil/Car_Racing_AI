"""
Genetic Algorithm Population Manager.
Implements Tournament Selection, Elitism, Neural Network Tensor Crossover, and Gaussian Mutation.
"""
import random
from .agent import CarAgent
from .network import DrivingPolicyNN
from .model_vault import ModelVault
from ..config import START_POS, START_ANGLE

POPULATION_SIZE = 100
ELITISM_COUNT = 5
MUTATION_RATE = 0.12
MUTATION_POWER = 0.18

class GeneticAlgorithm:
    def __init__(self, pop_size=POPULATION_SIZE, elitism=ELITISM_COUNT, mut_rate=MUTATION_RATE, mut_power=MUTATION_POWER,
                 start_pos=START_POS, start_angle=START_ANGLE, scale=1.0):
        self.pop_size = pop_size
        self.elitism_count = elitism
        self.mutation_rate = mut_rate
        self.mutation_power = mut_power
        self.start_pos = start_pos
        self.start_angle = start_angle
        self.scale = scale
        
        self.generation = 1
        self.agents = []
        
        # Historical best records
        self.best_fitness_history = []
        self.avg_fitness_history = []
        self.best_ever_fitness = 0.0
        self.best_ever_brain = None
        self.best_ever_lap_time = None
        
        self._init_population()

    def _init_population(self):
        self.agents = []
        for i in range(self.pop_size):
            # Give cars diverse models (1 to 11) for vibrant visual variety
            car_model = (i % 11) + 1
            agent = CarAgent(agent_id=i + 1, car_model_id=car_model, scale=self.scale)
            agent.reset(self.start_pos, self.start_angle, scale=self.scale)
            self.agents.append(agent)

    def get_alive_count(self):
        return sum(1 for a in self.agents if a.alive)

    def is_generation_complete(self):
        """Returns True when all 100 cars have either crashed or completed the lap."""
        return self.get_alive_count() == 0

    def get_current_leader(self):
        """Returns the currently active agent with highest score or most progress."""
        alive_agents = [a for a in self.agents if a.alive]
        if alive_agents:
            return max(alive_agents, key=lambda a: (a.total_checkpoints_passed, a.fitness))
        return max(self.agents, key=lambda a: a.fitness)

    def get_best_champion_candidate(self):
        """
        Returns (brain, car_model_id, generation, fitness, lap_time) for the true best champion.
        Guarantees we save the highest verified fitness model, never an in-progress 60-fitness agent.
        """
        if self.best_ever_brain is not None and self.best_ever_fitness > 100.0:
            return (
                self.best_ever_brain,
                getattr(self, "best_ever_car_id", 1),
                getattr(self, "best_ever_generation", self.generation),
                self.best_ever_fitness,
                self.best_ever_lap_time
            )
            
        sorted_agents = sorted(self.agents, key=lambda a: a.fitness, reverse=True)
        if sorted_agents:
            top = sorted_agents[0]
            return (
                top.brain.clone(),
                top.car.car_id,
                self.generation,
                top.fitness,
                top.lap_time if top.lap_completed else None
            )
        return None

    def evolve(self):
        """
        Executes evolutionary step: Selection -> Elitism -> Crossover -> Mutation -> Next Gen.
        """
        # Sort agents by fitness descending
        self.agents.sort(key=lambda a: a.fitness, reverse=True)
        
        best_agent = self.agents[0]
        gen_best_fitness = best_agent.fitness
        gen_avg_fitness = sum(a.fitness for a in self.agents) / self.pop_size
        
        self.best_fitness_history.append(gen_best_fitness)
        self.avg_fitness_history.append(gen_avg_fitness)
        
        # Check if new all-time record
        is_new_best = gen_best_fitness > self.best_ever_fitness
        if is_new_best:
            self.best_ever_fitness = gen_best_fitness
            self.best_ever_generation = self.generation
            self.best_ever_car_id = best_agent.car.car_id
            self.best_ever_brain = best_agent.brain.clone()
                
        # Check lap records
        completed_laps = [a for a in self.agents if a.lap_completed]
        is_new_lap_record = False
        if completed_laps:
            best_lap = min(completed_laps, key=lambda a: a.lap_time)
            if self.best_ever_lap_time is None or best_lap.lap_time < self.best_ever_lap_time:
                self.best_ever_lap_time = best_lap.lap_time
                self.best_ever_generation = self.generation
                self.best_ever_car_id = best_lap.car.car_id
                self.best_ever_brain = best_lap.brain.clone()
                is_new_lap_record = True
                
        # Save snapshot into ModelVault every 5 generations, or when new records are set
        if is_new_best or is_new_lap_record or (self.generation % 5 == 0):
            try:
                ModelVault.save_model(
                    brain=best_agent.brain,
                    car_model_id=best_agent.car.car_id,
                    generation=self.generation,
                    fitness=gen_best_fitness,
                    lap_time=best_agent.lap_time if best_agent.lap_completed else None,
                    make_champion=(is_new_best or is_new_lap_record)
                )
            except Exception as e:
                print(f"[GeneticAlgorithm] Error saving to ModelVault: {e}")
                    
        # Parent pool (top 20% tournament pool)
        parent_pool_size = max(5, int(self.pop_size * 0.20))
        parent_pool = self.agents[:parent_pool_size]
        
        # Next generation brains
        new_brains = []
        
        # 1. Elitism: Keep top K performing networks unchanged
        for i in range(self.elitism_count):
            new_brains.append(self.agents[i].brain.clone())
            
        # 2. Crossover & Mutation for remaining population
        while len(new_brains) < self.pop_size:
            # Tournament selection of parents
            p1 = random.choice(parent_pool)
            p2 = random.choice(parent_pool)
            
            # Crossover
            if random.random() < 0.75:
                child_brain = DrivingPolicyNN.crossover(p1.brain, p2.brain)
            else:
                child_brain = p1.brain.clone()
                
            # Mutation
            child_brain.mutate(self.mutation_rate, self.mutation_power)
            new_brains.append(child_brain)
            
        # Reconstruct population with evolved brains
        for i in range(self.pop_size):
            car_model = (i % 11) + 1
            self.agents[i] = CarAgent(agent_id=i + 1, car_model_id=car_model, brain=new_brains[i], scale=self.scale)
            self.agents[i].reset(self.start_pos, self.start_angle, scale=self.scale)
            
        self.generation += 1
        
        stats = {
            "generation": self.generation - 1,
            "best_fitness": gen_best_fitness,
            "avg_fitness": gen_avg_fitness,
            "laps_completed": len(completed_laps),
            "best_lap_time": self.best_ever_lap_time
        }
        return stats
