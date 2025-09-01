import pygame
import random
import sys

# -----------------------------
# Config
# -----------------------------
WIDTH, HEIGHT = 800, 600
FPS = 60

PLAYER_W, PLAYER_H = 60, 20
PLAYER_SPEED = 7

COIN_SIZE = 18
SPIKE_W, SPIKE_H = 24, 24

SPAWN_INTERVAL_MS = 650        # time between spawns
DIFFICULTY_STEP_MS = 7000      # how often to increase difficulty
MAX_FALL_SPEED = 13

START_LIVES = 3

# Colors
WHITE = (240, 240, 240)
BLACK = (10, 10, 10)
BG = (18, 18, 22)
GOLD = (255, 210, 60)
RED = (235, 70, 70)
GREEN = (80, 220, 120)
GRAY = (110, 110, 120)
CYAN = (80, 200, 255)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Catch Coins, Dodge Spikes")
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 24)
big_font = pygame.font.SysFont("consolas", 48, bold=True)

# -----------------------------
# Helpers
# -----------------------------
def clamp(x, lo, hi):
    return max(lo, min(hi, x))

def draw_text(surf, text, size_font, color, x, y, center=False):
    f = big_font if size_font == "big" else font
    img = f.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surf.blit(img, rect)

# -----------------------------
# Game objects
# -----------------------------
class Player:
    def __init__(self):
        self.w, self.h = PLAYER_W, PLAYER_H
        self.x = WIDTH // 2 - self.w // 2
        self.y = HEIGHT - 60
        self.speed = PLAYER_SPEED
        self.rect = pygame.Rect(self.x, self.y, self.w, self.h)

    def update(self, keys):
        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += self.speed
        self.x = clamp(self.x + dx, 0, WIDTH - self.w)
        self.rect.topleft = (self.x, self.y)

    def draw(self, surf):
        # a simple rounded paddle
        pygame.draw.rect(surf, CYAN, self.rect, border_radius=10)

class Falling:
    def __init__(self, kind, speed):
        self.kind = kind  # "coin" or "spike"
        self.speed = speed
        self.x = random.randint(20, WIDTH - 20)
        self.y = -30
        if kind == "coin":
            self.size = COIN_SIZE
            self.rect = pygame.Rect(self.x - self.size // 2,
                                    self.y - self.size // 2,
                                    self.size, self.size)
        else:
            self.w, self.h = SPIKE_W, SPIKE_H
            self.rect = pygame.Rect(self.x - self.w // 2,
                                    self.y - self.h // 2,
                                    self.w, self.h)

    def update(self):
        self.y += self.speed
        self.rect.centery = int(self.y)

    def draw(self, surf):
        if self.kind == "coin":
            pygame.draw.circle(surf, GOLD, (self.rect.centerx, self.rect.centery), self.size // 2)
            # simple shine
            pygame.draw.circle(surf, WHITE, (self.rect.centerx - 3, self.rect.centery - 3), self.size // 6, 2)
        else:
            # draw a downward triangle (spike)
            cx, cy = self.rect.centerx, self.rect.centery
            points = [(cx, cy + self.h // 2),
                      (cx - self.w // 2, cy - self.h // 2),
                      (cx + self.w // 2, cy - self.h // 2)]
            pygame.draw.polygon(surf, RED, points)

    def offscreen(self):
        return self.y > HEIGHT + 40

# -----------------------------
# Main game state
# -----------------------------
def new_game():
    return {
        "player": Player(),
        "objects": [],
        "score": 0,
        "lives": START_LIVES,
        "paused": False,
        "game_over": False,
        "fall_speed": 4.0,
        "spawn_timer": 0,
        "last_difficulty_up": 0,
        "elapsed_ms": 0,
    }

state = new_game()

SPAWN_EVENT = pygame.USEREVENT + 1
pygame.time.set_timer(SPAWN_EVENT, SPAWN_INTERVAL_MS)

# -----------------------------
# Core loop
# -----------------------------
while True:
    dt = clock.tick(FPS)
    state["elapsed_ms"] += dt

    # --- Input ---
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if event.key == pygame.K_p and not state["game_over"]:
                state["paused"] = not state["paused"]
            if event.key == pygame.K_r and state["game_over"]:
                state = new_game()

        if event.type == SPAWN_EVENT and not state["paused"] and not state["game_over"]:
            # Spawn more coins than spikes, but add spikes as difficulty rises
            if random.random() < 0.65:
                kind = "coin"
            else:
                kind = "spike"
            spd = min(MAX_FALL_SPEED, state["fall_speed"] + random.uniform(-0.5, 1.5))
            state["objects"].append(Falling(kind, spd))

    keys = pygame.key.get_pressed()

    # --- Update ---
    if not state["paused"] and not state["game_over"]:
        # difficulty ramp
        if state["elapsed_ms"] - state["last_difficulty_up"] > DIFFICULTY_STEP_MS:
            state["last_difficulty_up"] = state["elapsed_ms"]
            state["fall_speed"] = min(MAX_FALL_SPEED, state["fall_speed"] + 0.7)

        state["player"].update(keys)

        for obj in list(state["objects"]):
            obj.update()

            # collisions
            if obj.rect.colliderect(state["player"].rect):
                if obj.kind == "coin":
                    state["score"] += 10
                else:
                    state["lives"] -= 1
                state["objects"].remove(obj)
                if state["lives"] <= 0:
                    state["game_over"] = True

            elif obj.offscreen():
                # missed coin: tiny penalty, missed spike: tiny reward
                if obj.kind == "coin":
                    state["score"] = max(0, state["score"] - 2)
                else:
                    state["score"] += 1
                state["objects"].remove(obj)

    # --- Draw ---
    screen.fill(BG)

    # HUD
    draw_text(screen, f"Score: {state['score']}", "small", WHITE, 16, 14)
    draw_text(screen, f"Lives: {state['lives']}", "small", WHITE, WIDTH - 140, 14)
    draw_text(screen, "P = Pause  |  R = Restart  |  Esc = Quit", "small", GRAY, 16, 46)

    # floor line
    pygame.draw.line(screen, (35, 35, 40), (0, HEIGHT - 30), (WIDTH, HEIGHT - 30), 2)

    state["player"].draw(screen)

    for obj in state["objects"]:
        obj.draw(screen)

    # Pause or Game Over overlays
    if state["paused"] and not state["game_over"]:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "PAUSED", "big", WHITE, WIDTH // 2, HEIGHT // 2 - 20, center=True)

    if state["game_over"]:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "GAME OVER", "big", RED, WIDTH // 2, HEIGHT // 2 - 30, center=True)
        draw_text(screen, f"Final Score: {state['score']}", "small", WHITE, WIDTH // 2, HEIGHT // 2 + 20, center=True)
        draw_text(screen, "Press R to Restart", "small", GREEN, WIDTH // 2, HEIGHT // 2 + 60, center=True)

    pygame.display.flip()
