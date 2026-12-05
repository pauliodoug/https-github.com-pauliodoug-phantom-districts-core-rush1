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


class Vortek:
    """Represent one of three Vortek enemy types."""

    def __init__(self, speed, enemy_type="hunter"):
        self.position = spawn_at_edge()
        self.enemy_type = enemy_type
        self.phase = random.uniform(0, math.tau)

        if enemy_type == "brute":
            self.radius = 29
            self.speed = speed * 0.68
            self.color = BRUTE_ORANGE
        elif enemy_type == "glitch":
            self.radius = 14
            self.speed = speed * 1.35
            self.color = GLITCH_GREEN
        else:
            self.radius = 18
            self.speed = speed
            self.color = VORTEX_PURPLE

    def update(self, player_position, delta_time):
        """Move toward the player using behavior based on enemy type."""
        direction = player_position - self.position
        if direction.length_squared() <= 0:
            return

        direction = direction.normalize()
        if self.enemy_type == "glitch":
            self.phase += delta_time * 9
            sideways = pygame.Vector2(-direction.y, direction.x)
            direction = (direction + sideways * math.sin(self.phase) * 0.8)
            direction = direction.normalize()

        self.position += direction * self.speed * delta_time

    def draw(self, surface):
        """Draw a distinct shape and color for each Vortek type."""
        center = (round(self.position.x), round(self.position.y))
        points = []
        for index in range(8):
            angle = index * math.pi / 4
            radius = self.radius if index % 2 == 0 else self.radius * 0.6
            points.append((center[0] + math.cos(angle) * radius,
                           center[1] + math.sin(angle) * radius))
        pygame.draw.polygon(surface, self.color, points)
        inner_radius = 11 if self.enemy_type == "brute" else 7
        pygame.draw.circle(surface, BACKGROUND, center, inner_radius)
        pygame.draw.circle(surface, RIOT_RED, center, 3)

        if self.enemy_type == "brute":
            pygame.draw.circle(surface, self.color, center, self.radius + 5, 3)
        elif self.enemy_type == "glitch":
            pygame.draw.line(surface, WHITE,
                             (center[0] - 18, center[1] - 5),
                             (center[0] + 18, center[1] - 5), 2)


def random_position(margin):
    """Return a random position inside the playable screen area."""
    return pygame.Vector2(
        random.randint(margin, SCREEN_WIDTH - margin),
        random.randint(margin, SCREEN_HEIGHT - margin),
    )


def spawn_at_edge():
    """Return a random position just inside one edge of the screen."""
    edge = random.choice(("top", "bottom", "left", "right"))
    if edge == "top":
        return pygame.Vector2(random.randint(0, SCREEN_WIDTH), 20)
    if edge == "bottom":
        return pygame.Vector2(random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT - 20)
    if edge == "left":
        return pygame.Vector2(20, random.randint(0, SCREEN_HEIGHT))
    return pygame.Vector2(SCREEN_WIDTH - 20,
                          random.randint(0, SCREEN_HEIGHT))


def circles_collide(first_position, first_radius,
                    second_position, second_radius):
    """Return True when two circular game objects overlap."""
    combined_radius = first_radius + second_radius
    return first_position.distance_squared_to(second_position) <= combined_radius ** 2


def draw_background(surface):
    """Draw a dark neon grid behind the game objects."""
    surface.fill(BACKGROUND)
    for x_position in range(0, SCREEN_WIDTH, 40):
        pygame.draw.line(surface, GRID_COLOR,
                         (x_position, 0), (x_position, SCREEN_HEIGHT))
    for y_position in range(0, SCREEN_HEIGHT, 40):
        pygame.draw.line(surface, GRID_COLOR,
                         (0, y_position), (SCREEN_WIDTH, y_position))


def draw_text(surface, text, font, color, position, center=False):
    """Render text at a position, optionally centered on that position."""
    text_surface = font.render(text, True, color)
    text_rectangle = text_surface.get_rect()
    if center:
        text_rectangle.center = position
    else:
        text_rectangle.topleft = position
    surface.blit(text_surface, text_rectangle)


def create_particle_burst(particles, position, color, amount=18):
    """Add a colorful particle burst at the supplied position."""
    for _ in range(amount):
        particles.append(
            Particle(position, color, random.uniform(80, 260))
        )


def update_particles(particles, delta_time):
    """Update particles and remove every particle whose life has ended."""
    for particle in particles:
        particle.update(delta_time)
    particles[:] = [particle for particle in particles if particle.life > 0]


def draw_power_bar(surface, font, label, key, color,
                   cooldown, cooldown_max, y_position, active=False):
    """Draw one labeled district-power cooldown bar."""
    bar_x = SCREEN_WIDTH - 315
    bar_width = 280
    ready_amount = 1 - cooldown / cooldown_max
    ready_amount = max(0, min(1, ready_amount))

    status = "ACTIVE" if active else "READY" if cooldown <= 0 else "CHARGING"
    draw_text(surface, f"[{key}] {label} - {status}", font, color,
              (bar_x, y_position))
    pygame.draw.rect(surface, (45, 45, 65),
                     (bar_x, y_position + 27, bar_width, 10),
                     border_radius=5)
    pygame.draw.rect(surface, color,
                     (bar_x, y_position + 27,
                      int(bar_width * ready_amount), 10),
                     border_radius=5)


def draw_beam_pulse(surface, position, effect_time):
    """Draw an expanding Beam District attack ring."""
    if effect_time <= 0:
        return
    progress = 1 - effect_time / 0.4
    radius = max(20, int(220 * progress))
    alpha = max(0, int(255 * effect_time / 0.4))
    pulse_surface = pygame.Surface((radius * 2 + 12, radius * 2 + 12),
                                   pygame.SRCALPHA)
    pygame.draw.circle(
        pulse_surface,
        (*CORE_YELLOW, alpha),
        (radius + 6, radius + 6),
        radius,
        6,
    )
    surface.blit(pulse_surface,
                 (position.x - radius - 6, position.y - radius - 6))


def create_vortek(score, elapsed_time):
    """Create an enemy appropriate for the current difficulty level."""
    level = 1 + int(elapsed_time // 20)
    base_speed = min(255, 120 + level * 7 + score * 2)

    if level >= 3:
        enemy_type = random.choices(
            ("hunter", "brute", "glitch"), weights=(55, 20, 25)
        )[0]
    elif level >= 2:
        enemy_type = random.choices(
            ("hunter", "brute"), weights=(75, 25)
        )[0]
    else:
        enemy_type = "hunter"

    return Vortek(base_speed, enemy_type)


def load_high_score():
    """Return the saved high score, or zero if no valid save exists."""
    try:
        with open(HIGH_SCORE_FILE, "r", newline="", encoding="utf-8") as file:
            scores = csv.DictReader(file)
            return max((int(row["score"]) for row in scores), default=0)
    except (FileNotFoundError, KeyError, TypeError, ValueError):
        return 0


def save_high_score(score):
    """Save the player's best score to the project data folder."""
    HIGH_SCORE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(HIGH_SCORE_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=("player", "score"))
        writer.writeheader()
        writer.writerow({"player": "Paul", "score": score})


def create_new_game():
    """Create and return all objects required for a fresh game."""
    return Player(), EnergyCore(), [create_vortek(0, 0)], 0


def main():
    """Initialize Pygame and run the main game loop."""
    pygame.init()
    pygame.display.set_caption("Phantom Districts: Core Rush")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()
    title_font = pygame.font.Font(None, 78)
    heading_font = pygame.font.Font(None, 46)
    body_font = pygame.font.Font(None, 30)

    player, core, enemies, score = create_new_game()
    particles = []
    beam_effect_time = 0.0
    elapsed_time = 0.0
    spawn_timer = 4.0
    high_score = load_high_score()
    game_state = "title"
    running = True

    while running:
        delta_time = clock.tick(FPS) / 1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_p and game_state == "playing":
                    game_state = "paused"
                elif event.key == pygame.K_p and game_state == "paused":
                    game_state = "playing"
                elif game_state == "title" and event.key in (
                        pygame.K_RETURN, pygame.K_SPACE):
                    game_state = "playing"
                elif game_state == "game_over" and event.key == pygame.K_r:
                    player, core, enemies, score = create_new_game()
                    particles = []
                    beam_effect_time = 0.0
                    elapsed_time = 0.0
                    spawn_timer = 4.0
                    game_state = "playing"
                elif game_state == "playing":
                    if event.key == pygame.K_1 and player.activate_riot():
                        create_particle_burst(
                            particles, player.position, RIOT_RED, 24
                        )
                    elif event.key == pygame.K_2 and player.activate_pure():
                        create_particle_burst(
                            particles, player.position, PURE_BLUE, 28
                        )
                    elif event.key == pygame.K_3 and player.activate_beam():
                        beam_effect_time = 0.4
                        survivors = []
                        defeated = 0
                        for enemy in enemies:
                            if player.position.distance_to(
                                    enemy.position) <= 220:
                                create_particle_burst(
                                    particles, enemy.position,
                                    CORE_YELLOW, 16
                                )
                                defeated += 1
                            else:
                                survivors.append(enemy)
                        enemies = survivors
                        score += defeated * 2

        if game_state == "playing":
            player.update(delta_time)
            core.update(delta_time)
            beam_effect_time = max(0.0, beam_effect_time - delta_time)
            elapsed_time += delta_time
            spawn_timer -= delta_time

            spawn_interval = max(1.35, 4.5 - elapsed_time * 0.035)
            if spawn_timer <= 0 and len(enemies) < 20:
                enemies.append(create_vortek(score, elapsed_time))
                spawn_timer = spawn_interval * random.uniform(0.85, 1.15)

            if player.is_moving and random.random() < delta_time * 35:
                trail_color = CORE_YELLOW if player.riot_time > 0 else RIOT_RED
                particles.append(
                    Particle(player.position, trail_color,
                             random.uniform(25, 70))
                )

            for enemy in enemies:
                enemy.update(player.position, delta_time)

            if circles_collide(player.position, player.radius,
                               core.position, core.radius):
                score += 1
                create_particle_burst(
                    particles, core.position, CORE_YELLOW, 26
                )
                core = EnergyCore()
                if score % 2 == 0:
                    enemies.append(create_vortek(score, elapsed_time))

            for enemy in enemies:
                if circles_collide(player.position, player.radius,
                                   enemy.position, enemy.radius):
                    if player.take_damage():
                        create_particle_burst(
                            particles, player.position, RIOT_RED, 22
                        )

            update_particles(particles, delta_time)

            if player.health <= 0:
                if score > high_score:
                    high_score = score
                    save_high_score(high_score)
                game_state = "game_over"

        draw_background(screen)

        if game_state == "title":
            draw_text(screen, "PHANTOM DISTRICTS", title_font, RIOT_RED,
                      (SCREEN_WIDTH // 2, 175), center=True)
            draw_text(screen, "CORE RUSH", heading_font, CORE_YELLOW,
                      (SCREEN_WIDTH // 2, 245), center=True)
            draw_text(screen, f"HIGH SCORE: {high_score}", body_font, WHITE,
                      (SCREEN_WIDTH // 2, 305), center=True)
            draw_text(screen, "Collect the cores. Survive the Vorteks.",
                      body_font, WHITE,
                      (SCREEN_WIDTH // 2, 355), center=True)
            draw_text(screen, "WASD / Arrow Keys to Move",
                      body_font, PURE_BLUE,
                      (SCREEN_WIDTH // 2, 395), center=True)
            draw_text(screen, "[1] Riot Speed   [2] Pure Shield   [3] Beam Pulse",
                      body_font, CORE_YELLOW,
                      (SCREEN_WIDTH // 2, 435), center=True)
            draw_text(
                screen,
                "Purple: Hunter   Orange: Brute   Green: Glitch",
                body_font, VORTEX_PURPLE,
                (SCREEN_WIDTH // 2, 480), center=True,
            )
            draw_text(screen, "Press P during the game to Pause",
                      body_font, PURE_BLUE,
                      (SCREEN_WIDTH // 2, 520), center=True)
            draw_text(screen, "Press ENTER or SPACE to Begin",
                      body_font, WHITE,
                      (SCREEN_WIDTH // 2, 575), center=True)
        else:
            core.draw(screen)
            for particle in particles:
                particle.draw(screen)
            draw_beam_pulse(screen, player.position, beam_effect_time)
            for enemy in enemies:
                enemy.draw(screen)
            player.draw(screen)

            draw_text(screen, f"CORES: {score}", heading_font,
                      CORE_YELLOW, (25, 22))
            draw_text(screen, f"HEALTH: {player.health}", body_font,
                      RIOT_RED, (27, 72))
            draw_text(screen, f"VORTEKS: {len(enemies)}", body_font,
                      VORTEX_PURPLE, (27, 104))
            level = 1 + int(elapsed_time // 20)
            draw_text(screen, f"LEVEL: {level}", body_font,
                      WHITE, (27, 136))
            draw_text(screen, f"TIME: {int(elapsed_time)}s", body_font,
                      PURE_BLUE, (27, 168))
            draw_text(screen, f"BEST: {high_score}", body_font,
                      WHITE, (27, 200))

            draw_power_bar(
                screen, body_font, "RIOT SPEED", "1", RIOT_RED,
                player.riot_cooldown, player.riot_cooldown_max, 22,
                player.riot_time > 0,
            )
            draw_power_bar(
                screen, body_font, "PURE SHIELD", "2", PURE_BLUE,
                player.pure_cooldown, player.pure_cooldown_max, 76,
                player.pure_time > 0,
            )
            draw_power_bar(
                screen, body_font, "BEAM PULSE", "3", CORE_YELLOW,
                player.beam_cooldown, player.beam_cooldown_max, 130,
                beam_effect_time > 0,
            )

            if game_state == "paused":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT),
                                         pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 185))
                screen.blit(overlay, (0, 0))
                draw_text(screen, "DISTRICT PAUSED", title_font,
                          PURE_BLUE,
                          (SCREEN_WIDTH // 2, 300), center=True)
                draw_text(screen, "Press P to Resume", body_font,
                          WHITE,
                          (SCREEN_WIDTH // 2, 390), center=True)

            if game_state == "game_over":
                overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT),
                                         pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))
                screen.blit(overlay, (0, 0))
                draw_text(screen, "DISTRICT OVERRUN", title_font,
                          RIOT_RED, (SCREEN_WIDTH // 2, 270), center=True)
                draw_text(screen, f"Final Core Score: {score}",
                          heading_font, CORE_YELLOW,
                          (SCREEN_WIDTH // 2, 345), center=True)
                draw_text(screen, f"Best Score: {high_score}",
                          body_font, WHITE,
                          (SCREEN_WIDTH // 2, 400), center=True)
                draw_text(screen, "Press R to Restart",
                          body_font, WHITE,
                          (SCREEN_WIDTH // 2, 455), center=True)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
