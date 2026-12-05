"""Phantom Districts: Core Rush.

A neon arcade survival game created with Python and Pygame.
"""

import csv
import math
import random
from pathlib import Path

import pygame


SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

BACKGROUND = (8, 8, 18)
GRID_COLOR = (25, 22, 48)
WHITE = (245, 245, 255)
RIOT_RED = (255, 55, 75)
CORE_YELLOW = (255, 220, 55)
PURE_BLUE = (65, 170, 255)
VORTEX_PURPLE = (150, 65, 220)
BRUTE_ORANGE = (255, 115, 55)
GLITCH_GREEN = (65, 255, 160)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
HIGH_SCORE_FILE = PROJECT_ROOT / "data" / "high_scores.csv"



