"""
Apex Drift 2D Racing Game - Entry Point.
Run with: python main.py
"""
import sys
import os

# Ensure package directory is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.game import GameManager

def main():
    game = GameManager(headless=False)
    game.run()

if __name__ == "__main__":
    main()
