"""
PyTorch Neural Network Driving Policy.
Multi-Layer Perceptron (MLP) mapping 8 sensor & vehicle inputs to Steering & Throttle controls.
"""
import copy
import random
import torch
import torch.nn as nn

# Default to CPU for ultra-low latency single-agent per-frame inference
DEVICE = torch.device("cpu")

class DrivingPolicyNN(nn.Module):
    def __init__(self, input_size=8, hidden_size=16, output_size=2):
        super().__init__()
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.output_size = output_size
        
        # Layer definitions
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.fc2 = nn.Linear(hidden_size, hidden_size)
        self.fc3 = nn.Linear(hidden_size, output_size)
        
        # Activations
        self.act1 = nn.Tanh()
        self.act2 = nn.Tanh()
        
        # Initialize weights with orthogonal variance
        self._init_weights()
        self.to(DEVICE)

    def _init_weights(self):
        with torch.no_grad():
            for m in [self.fc1, self.fc2, self.fc3]:
                nn.init.orthogonal_(m.weight, gain=1.2)
                nn.init.constant_(m.bias, 0.0)

    def forward(self, x):
        """
        x: Tensor of shape (batch_size, 8) or (8,)
        Returns: Tensor of shape (batch_size, 2) where:
                 [0] = Steering in [-1.0, 1.0] (Tanh)
                 [1] = Throttle in [0.0, 1.0] (Sigmoid)
        """
        if x.dim() == 1:
            x = x.unsqueeze(0)
            
        h1 = self.act1(self.fc1(x))
        h2 = self.act2(self.fc2(h1))
        out = self.fc3(h2)
        
        # Separate steer and throttle activations
        steer = torch.tanh(out[:, 0:1])
        throttle = torch.sigmoid(out[:, 1:2])
        return torch.cat([steer, throttle], dim=1)

    def forward_with_activations(self, input_list):
        """
        Evaluates a single 8-element list on CPU/GPU and captures intermediate activations
        for live visualizer HUD rendering.
        """
        self.eval()
        with torch.no_grad():
            x = torch.tensor(input_list, dtype=torch.float32, device=DEVICE).unsqueeze(0)
            h1 = self.act1(self.fc1(x))
            h2 = self.act2(self.fc2(h1))
            out = self.fc3(h2)
            steer = torch.tanh(out[:, 0:1])
            throttle = torch.sigmoid(out[:, 1:2])
            res = torch.cat([steer, throttle], dim=1)
            
            activations = {
                "inputs": input_list,
                "hidden1": h1.squeeze(0).cpu().numpy().tolist(),
                "hidden2": h2.squeeze(0).cpu().numpy().tolist(),
                "outputs": [steer.item(), throttle.item()]
            }
            return steer.item(), throttle.item(), activations

    def clone(self):
        """Returns an identical deep copy of this network."""
        cloned = DrivingPolicyNN(self.input_size, self.hidden_size, self.output_size)
        cloned.load_state_dict(copy.deepcopy(self.state_dict()))
        return cloned

    def mutate(self, mutation_rate=0.12, mutation_power=0.18):
        """
        In-place Gaussian mutation on all PyTorch weight and bias tensors using torch.no_grad().
        """
        with torch.no_grad():
            for param in self.parameters():
                mask = torch.rand_like(param) < mutation_rate
                noise = torch.randn_like(param) * mutation_power
                param.add_(mask * noise)
                # Clamp weights to prevent explosive instability
                param.clamp_(-3.5, 3.5)

    @staticmethod
    def crossover(parent1, parent2):
        """
        Performs uniform crossover between two parent networks and returns a new child network.
        """
        child = parent1.clone()
        with torch.no_grad():
            p1_state = parent1.state_dict()
            p2_state = parent2.state_dict()
            child_state = child.state_dict()
            
            for key in p1_state:
                # Random uniform blend mask per tensor
                mask = torch.rand_like(p1_state[key]) > 0.5
                child_state[key] = torch.where(mask, p1_state[key], p2_state[key])
                
            child.load_state_dict(child_state)
        return child

    def save(self, filepath, extra_data=None):
        """Saves model weights and metadata to file."""
        if extra_data:
            save_payload = {"state_dict": self.state_dict(), **extra_data}
        else:
            save_payload = self.state_dict()
        torch.save(save_payload, filepath)

    def load(self, filepath):
        """Loads model weights and returns extra metadata if present."""
        data = torch.load(filepath, map_location=DEVICE, weights_only=False)
        meta = {}
        if isinstance(data, dict) and "state_dict" in data:
            self.load_state_dict(data["state_dict"])
            meta = {k: v for k, v in data.items() if k != "state_dict"}
        else:
            self.load_state_dict(data)
        self.eval()
        return meta
