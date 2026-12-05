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


class Player:
    """Represent Daryn and manage his movement, health, and damage."""

    def __init__(self):
        self.position = pygame.Vector2(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self.radius = 20
        self.base_speed = 320
        self.health = 3
        self.invincible_time = 0.0
        self.riot_time = 0.0
        self.riot_cooldown = 0.0
        self.pure_time = 0.0
        self.pure_cooldown = 0.0
        self.beam_cooldown = 0.0
        self.is_moving = False

        self.riot_cooldown_max = 7.0
        self.pure_cooldown_max = 10.0
        self.beam_cooldown_max = 8.0

    def update(self, delta_time):
        """Move the player using WASD or arrow-key input."""
        keys = pygame.key.get_pressed()
        direction = pygame.Vector2(
            keys[pygame.K_d] + keys[pygame.K_RIGHT]
            - keys[pygame.K_a] - keys[pygame.K_LEFT],
            keys[pygame.K_s] + keys[pygame.K_DOWN]
            - keys[pygame.K_w] - keys[pygame.K_UP],
        )

        self.is_moving = direction.length_squared() > 0
        if self.is_moving:
            direction = direction.normalize()
            speed = self.base_speed * (1.7 if self.riot_time > 0 else 1)
            self.position += direction * speed * delta_time

        self.position.x = max(self.radius, min(SCREEN_WIDTH - self.radius,
                                               self.position.x))
        self.position.y = max(self.radius, min(SCREEN_HEIGHT - self.radius,
                                               self.position.y))
        self.invincible_time = max(0.0, self.invincible_time - delta_time)
        self.riot_time = max(0.0, self.riot_time - delta_time)
        self.riot_cooldown = max(0.0, self.riot_cooldown - delta_time)
        self.pure_time = max(0.0, self.pure_time - delta_time)
        self.pure_cooldown = max(0.0, self.pure_cooldown - delta_time)
        self.beam_cooldown = max(0.0, self.beam_cooldown - delta_time)

    def activate_riot(self):
        """Activate a temporary Riot District speed boost."""
        if self.riot_cooldown <= 0:
            self.riot_time = 2.5
            self.riot_cooldown = self.riot_cooldown_max
            return True
        return False

    def activate_pure(self):
        """Activate a Pure District shield that blocks all damage."""
        if self.pure_cooldown <= 0:
            self.pure_time = 3.0
            self.pure_cooldown = self.pure_cooldown_max
            return True
        return False

    def activate_beam(self):
        """Start the Beam District pulse when its cooldown is ready."""
        if self.beam_cooldown <= 0:
            self.beam_cooldown = self.beam_cooldown_max
            return True
        return False

    def take_damage(self):
        """Remove one health point unless temporary immunity is active."""
        if self.pure_time > 0:
            return False
        if self.invincible_time <= 0:
            self.health -= 1
            self.invincible_time = 1.25
            return True
        return False

    def draw(self, surface):
        """Draw Daryn as a glowing Riot District runner."""
        center = (round(self.position.x), round(self.position.y))
        glow = pygame.Surface((70, 70), pygame.SRCALPHA)
        glow_color = CORE_YELLOW if self.riot_time > 0 else RIOT_RED
        pygame.draw.circle(glow, (*glow_color, 65), (35, 35), 31)
        surface.blit(glow, (center[0] - 35, center[1] - 35))

        if self.pure_time > 0:
            shield_radius = self.radius + 12 + int(math.sin(
                pygame.time.get_ticks() * 0.012) * 3)
            pygame.draw.circle(surface, PURE_BLUE, center, shield_radius, 4)

        visible = self.invincible_time <= 0 or int(self.invincible_time * 12) % 2
        if visible:
            pygame.draw.circle(surface, RIOT_RED, center, self.radius)
            pygame.draw.circle(surface, WHITE, center, self.radius, 3)
            pygame.draw.polygon(
                surface,
                WHITE,
                [(center[0] + 8, center[1]),
                 (center[0] - 6, center[1] - 8),
                 (center[0] - 6, center[1] + 8)],
            )


class Particle:
    """Represent a short-lived colored visual-effect particle."""

    def __init__(self, position, color, speed=160):
        self.position = pygame.Vector2(position)
        angle = random.uniform(0, math.tau)
        self.velocity = pygame.Vector2(math.cos(angle), math.sin(angle)) * speed
        self.color = color
        self.life = random.uniform(0.35, 0.75)
        self.max_life = self.life
        self.radius = random.randint(3, 7)

    def update(self, delta_time):
        """Move, slow, and age the particle."""
        self.position += self.velocity * delta_time
        self.velocity *= 0.94
        self.life -= delta_time

    def draw(self, surface):
        """Draw the particle with opacity based on its remaining life."""
        if self.life <= 0:
            return
        alpha = int(255 * self.life / self.max_life)
        size = self.radius * 2
        particle_surface = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(
            particle_surface,
            (*self.color, alpha),
            (self.radius, self.radius),
            self.radius,
        )
        surface.blit(particle_surface,
                     (self.position.x - self.radius,
                      self.position.y - self.radius))


class EnergyCore:
    """Represent a collectible core that increases the player's score."""

    def __init__(self):
        self.position = random_position(70)
        self.radius = 14
        self.pulse = random.uniform(0, math.tau)

    def update(self, delta_time):
        """Advance the core's pulsing animation."""
        self.pulse += delta_time * 4

    def draw(self, surface):
        """Draw a rotating, pulsing energy core."""
        center = (round(self.position.x), round(self.position.y))
        pulse_radius = self.radius + 5 + int(math.sin(self.pulse) * 3)
        pygame.draw.circle(surface, CORE_YELLOW, center, pulse_radius, 2)
        pygame.draw.rect(
            surface,
            WHITE,
            (center[0] - 9, center[1] - 9, 18, 18),
            2,
            border_radius=3,
        )
        pygame.draw.circle(surface, CORE_YELLOW, center, 5)

