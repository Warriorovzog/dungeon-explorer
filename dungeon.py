import pygame
import random
import math
import sys

# ============================================================
# Initialize
# ============================================================
pygame.init()

SCREEN_W, SCREEN_H = 800, 600
TILE = 40
FPS = 60

# Colors
BLACK      = (0, 0, 0)
WHITE      = (255, 255, 255)
DARK_GRAY  = (30, 30, 30)
GRAY       = (60, 60, 60)
LIGHT_GRAY = (100, 100, 100)
BROWN      = (101, 67, 33)
DARK_BROWN = (60, 40, 20)
RED        = (200, 50, 50)
DARK_RED   = (139, 0, 0)
GREEN      = (50, 200, 50)
DARK_GREEN = (0, 100, 0)
BLUE       = (50, 100, 220)
YELLOW     = (255, 215, 0)
ORANGE     = (255, 140, 0)
PURPLE     = (150, 50, 200)
CYAN       = (0, 200, 200)

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("🗡️ Dungeon Explorer")
clock = pygame.time.Clock()

font_large  = pygame.font.SysFont("monospace", 48, bold=True)
font_medium = pygame.font.SysFont("monospace", 28, bold=True)
font_small  = pygame.font.SysFont("monospace", 18)

# ============================================================
# Dungeon map (0=floor, 1=wall, 2=door, 3=stairs)
# ============================================================
MAP_W, MAP_H = 20, 15

def generate_dungeon():
    grid = [[1] * MAP_W for _ in range(MAP_H)]

    rooms = []
    for _ in range(8):
        rw = random.randint(3, 7)
        rh = random.randint(3, 6)
        rx = random.randint(1, MAP_W - rw - 1)
        ry = random.randint(1, MAP_H - rh - 1)
        # Check overlap
        overlap = False
        for (ox, oy, ow, oh) in rooms:
            if rx < ox + ow + 1 and rx + rw + 1 > ox and ry < oy + oh + 1 and ry + rh + 1 > oy:
                overlap = True
                break
        if not overlap:
            rooms.append((rx, ry, rw, rh))
            for y in range(ry, ry + rh):
                for x in range(rx, rx + rw):
                    grid[y][x] = 0

    # Connect rooms with corridors
    for i in range(len(rooms) - 1):
        x1 = rooms[i][0] + rooms[i][2] // 2
        y1 = rooms[i][1] + rooms[i][3] // 2
        x2 = rooms[i+1][0] + rooms[i+1][2] // 2
        y2 = rooms[i+1][1] + rooms[i+1][3] // 2
        while x1 != x2:
            grid[y1][x1] = 0
            x1 += 1 if x2 > x1 else -1
        while y1 != y2:
            grid[y1][x1] = 0
            y1 += 1 if y2 > y1 else -1

    # Place stairs in last room
    if rooms:
        last = rooms[-1]
        sx = last[0] + last[2] // 2
        sy = last[1] + last[3] // 2
        grid[sy][sx] = 3

    return grid, rooms

# ============================================================
# Particle system
# ============================================================
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-3, -1)
        self.life = random.randint(20, 40)
        self.max_life = self.life
        self.size = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.life -= 1

    def draw(self, surface, cam_x, cam_y):
        alpha = int(255 * (self.life / self.max_life))
        r = max(0, min(255, self.color[0]))
        g = max(0, min(255, self.color[1]))
        b = max(0, min(255, self.color[2]))
        pygame.draw.circle(surface, (r, g, b),
                           (int(self.x - cam_x), int(self.y - cam_y)), self.size)

# ============================================================
# Player
# ============================================================
class Player:
    def __init__(self, x, y):
        self.x = x * TILE + TILE // 2
        self.y = y * TILE + TILE // 2
        self.size = 14
        self.speed = 3
        self.hp = 100
        self.max_hp = 100
        self.score = 0
        self.level = 1
        self.xp = 0
        self.xp_next = 50
        self.attack = 20
        self.defense = 5
        self.invincible = 0
        self.particles = []
        self.facing = "down"
        self.anim = 0

    def move(self, dx, dy, grid):
        if dx > 0: self.facing = "right"
        elif dx < 0: self.facing = "left"
        elif dy > 0: self.facing = "down"
        elif dy < 0: self.facing = "up"

        self.anim = (self.anim + 1) % 20

        new_x = self.x + dx * self.speed
        new_y = self.y + dy * self.speed

        tx = int(new_x // TILE)
        ty = int(new_y // TILE)
        tx2 = int((new_x + self.size - 1) // TILE)
        ty2 = int((new_y + self.size - 1) // TILE)
        txn = int((new_x - self.size + 1) // TILE)
        tyn = int((new_y - self.size + 1) // TILE)

        def walkable(gx, gy):
            if 0 <= gy < MAP_H and 0 <= gx < MAP_W:
                return grid[gy][gx] != 1
            return False

        if walkable(tx, tyn) and walkable(tx2, tyn) and walkable(tx, ty2) and walkable(tx2, ty2):
            self.x = new_x
            self.y = new_y

    def take_damage(self, amount):
        if self.invincible <= 0:
            dmg = max(1, amount - self.defense)
            self.hp -= dmg
            self.invincible = 45
            for _ in range(8):
                self.particles.append(Particle(self.x, self.y, RED))
            return dmg
        return 0

    def gain_xp(self, amount):
        self.xp += amount
        if self.xp >= self.xp_next:
            self.xp -= self.xp_next
            self.level += 1
            self.xp_next = int(self.xp_next * 1.5)
            self.attack += 5
            self.defense += 2
            self.max_hp += 20
            self.hp = min(self.hp + 20, self.max_hp)
            for _ in range(20):
                self.particles.append(Particle(self.x, self.y, YELLOW))
            return True
        return False

    def draw(self, surface, cam_x, cam_y):
        if self.invincible > 0:
            self.invincible -= 1
            if self.invincible % 6 < 3:
                return

        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        bob = math.sin(self.anim * 0.3) * 2

        # Shadow
        pygame.draw.ellipse(surface, (20, 20, 20),
                            (sx - 10, sy + self.size - 2, 20, 8))
        # Body
        pygame.draw.circle(surface, BLUE, (sx, int(sy + bob)), self.size)
        pygame.draw.circle(surface, CYAN, (sx, int(sy + bob)), self.size - 3)
        # Eyes
        if self.facing == "right":
            pygame.draw.circle(surface, WHITE, (sx + 6, int(sy - 3 + bob)), 4)
            pygame.draw.circle(surface, BLACK, (sx + 7, int(sy - 3 + bob)), 2)
        elif self.facing == "left":
            pygame.draw.circle(surface, WHITE, (sx - 6, int(sy - 3 + bob)), 4)
            pygame.draw.circle(surface, BLACK, (sx - 7, int(sy - 3 + bob)), 2)
        elif self.facing == "up":
            pygame.draw.circle(surface, WHITE, (sx - 4, int(sy - 7 + bob)), 3)
            pygame.draw.circle(surface, WHITE, (sx + 4, int(sy - 7 + bob)), 3)
        else:
            pygame.draw.circle(surface, WHITE, (sx - 4, int(sy + 2 + bob)), 4)
            pygame.draw.circle(surface, WHITE, (sx + 4, int(sy + 2 + bob)), 4)
            pygame.draw.circle(surface, BLACK, (sx - 4, int(sy + 3 + bob)), 2)
            pygame.draw.circle(surface, BLACK, (sx + 4, int(sy + 3 + bob)), 2)

        # Particles
        for p in self.particles[:]:
            p.update()
            p.draw(surface, cam_x, cam_y)
            if p.life <= 0:
                self.particles.remove(p)

# ============================================================
# Enemy
# ============================================================
class Enemy:
    TYPES = {
        "slime":  {"color": GREEN,  "hp": 30,  "atk": 8,  "spd": 1.2, "xp": 10, "size": 10},
        "skull":  {"color": WHITE,  "hp": 50,  "atk": 15, "spd": 1.5, "xp": 20, "size": 12},
        "demon":  {"color": RED,    "hp": 80,  "atk": 25, "spd": 1.8, "xp": 35, "size": 14},
        "shade":  {"color": PURPLE, "hp": 60,  "atk": 20, "spd": 2.2, "xp": 30, "size": 11},
    }

    def __init__(self, x, y, kind="slime"):
        stats = self.TYPES[kind]
        self.x = x * TILE + TILE // 2
        self.y = y * TILE + TILE // 2
        self.kind = kind
        self.color = stats["color"]
        self.hp = stats["hp"]
        self.max_hp = stats["hp"]
        self.atk = stats["atk"]
        self.speed = stats["spd"]
        self.xp = stats["xp"]
        self.size = stats["size"]
        self.attack_cooldown = 0
        self.anim = random.randint(0, 20)
        self.particles = []
        self.aggro_range = 200
        self.active = False

    def update(self, player, grid):
        self.anim = (self.anim + 1) % 20
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1

        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)

        if dist < self.aggro_range:
            self.active = True

        if self.active and dist > 0:
            # Move toward player
            nx = self.x + (dx / dist) * self.speed
            ny = self.y + (dy / dist) * self.speed
            tx = int(nx // TILE)
            ty = int(ny // TILE)
            if 0 <= ty < MAP_H and 0 <= tx < MAP_W and grid[ty][tx] != 1:
                self.x = nx
                self.y = ny

        # Attack player
        if dist < self.size + player.size + 2 and self.attack_cooldown <= 0:
            dmg = player.take_damage(self.atk)
            self.attack_cooldown = 60
            return dmg
        return 0

    def take_damage(self, amount):
        self.hp -= amount
        for _ in range(6):
            self.particles.append(Particle(self.x, self.y, self.color))

    def draw(self, surface, cam_x, cam_y):
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        bob = math.sin(self.anim * 0.25) * 3

        # Shadow
        pygame.draw.ellipse(surface, (20, 20, 20),
                            (sx - self.size, sy + self.size - 2, self.size * 2, 6))

        if self.kind == "slime":
            pygame.draw.ellipse(surface, self.color,
                                (sx - self.size, int(sy - self.size // 2 + bob),
                                 self.size * 2, int(self.size * 1.5)))
            pygame.draw.circle(surface, WHITE, (sx - 3, int(sy - 3 + bob)), 3)
            pygame.draw.circle(surface, WHITE, (sx + 3, int(sy - 3 + bob)), 3)
            pygame.draw.circle(surface, BLACK, (sx - 3, int(sy - 3 + bob)), 1)
            pygame.draw.circle(surface, BLACK, (sx + 3, int(sy - 3 + bob)), 1)
        elif self.kind == "skull":
            pygame.draw.circle(surface, self.color, (sx, int(sy + bob)), self.size)
            pygame.draw.circle(surface, BLACK, (sx - 4, int(sy - 2 + bob)), 3)
            pygame.draw.circle(surface, BLACK, (sx + 4, int(sy - 2 + bob)), 3)
            pygame.draw.rect(surface, BLACK,
                             (sx - 4, int(sy + 4 + bob), 3, 4))
            pygame.draw.rect(surface, BLACK,
                             (sx + 1, int(sy + 4 + bob), 3, 4))
        elif self.kind == "demon":
            pygame.draw.circle(surface, self.color, (sx, int(sy + bob)), self.size)
            pygame.draw.polygon(surface, DARK_RED, [
                (sx - self.size, int(sy - self.size + bob)),
                (sx - self.size + 4, int(sy - self.size - 8 + bob)),
                (sx - self.size + 8, int(sy - self.size + bob))
            ])
            pygame.draw.polygon(surface, DARK_RED, [
                (sx + self.size - 8, int(sy - self.size + bob)),
                (sx + self.size - 4, int(sy - self.size - 8 + bob)),
                (sx + self.size, int(sy - self.size + bob))
            ])
            pygame.draw.circle(surface, YELLOW, (sx - 4, int(sy - 2 + bob)), 3)
            pygame.draw.circle(surface, YELLOW, (sx + 4, int(sy - 2 + bob)), 3)
        elif self.kind == "shade":
            points = []
            for i in range(8):
                angle = i * math.pi / 4 + self.anim * 0.1
                r = self.size + math.sin(angle * 3) * 3
                points.append((sx + math.cos(angle) * r,
                                sy + math.sin(angle) * r + bob))
            if len(points) >= 3:
                pygame.draw.polygon(surface, self.color, points)
            pygame.draw.circle(surface, WHITE, (sx - 3, int(sy + bob)), 3)
            pygame.draw.circle(surface, WHITE, (sx + 3, int(sy + bob)), 3)

        # Health bar
        bar_w = self.size * 2
        hp_ratio = self.hp / self.max_hp
        pygame.draw.rect(surface, DARK_RED,
                         (sx - self.size, sy - self.size - 8, bar_w, 4))
        pygame.draw.rect(surface, GREEN,
                         (sx - self.size, sy - self.size - 8, int(bar_w * hp_ratio), 4))

        # Particles
        for p in self.particles[:]:
            p.update()
            p.draw(surface, cam_x, cam_y)
            if p.life <= 0:
                self.particles.remove(p)

# ============================================================
# Projectile
# ============================================================
class Projectile:
    def __init__(self, x, y, dx, dy):
        self.x = x
        self.y = y
        speed = 6
        dist = math.hypot(dx, dy)
        self.vx = (dx / dist) * speed if dist > 0 else 0
        self.vy = (dy / dist) * speed if dist > 0 else 0
        self.alive = True
        self.trail = []

    def update(self, grid):
        self.trail.append((self.x, self.y))
        if len(self.trail) > 6:
            self.trail.pop(0)
        self.x += self.vx
        self.y += self.vy
        tx = int(self.x // TILE)
        ty = int(self.y // TILE)
        if not (0 <= ty < MAP_H and 0 <= tx < MAP_W) or grid[ty][tx] == 1:
            self.alive = False

    def draw(self, surface, cam_x, cam_y):
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(255 * (i / len(self.trail))) if self.trail else 255
            r = min(255, 100 + alpha)
            pygame.draw.circle(surface, (r, 200, 50),
                               (int(tx - cam_x), int(ty - cam_y)), 2)
        pygame.draw.circle(surface, YELLOW,
                           (int(self.x - cam_x), int(self.y - cam_y)), 5)
        pygame.draw.circle(surface, WHITE,
                           (int(self.x - cam_x), int(self.y - cam_y)), 2)

# ============================================================
# Floating text
# ============================================================
class FloatText:
    def __init__(self, x, y, text, color):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = 50
        self.vy = -1.5

    def update(self):
        self.y += self.vy
        self.vy *= 0.95
        self.life -= 1

    def draw(self, surface, cam_x, cam_y):
        alpha = max(0, int(255 * (self.life / 50)))
        surf = font_small.render(self.text, True, self.color)
        surf.set_alpha(alpha)
        surface.blit(surf, (int(self.x - cam_x - surf.get_width() // 2),
                            int(self.y - cam_y)))

# ============================================================
# Draw dungeon
# ============================================================
def draw_map(surface, grid, cam_x, cam_y):
    start_x = max(0, int(cam_x // TILE))
    start_y = max(0, int(cam_y // TILE))
    end_x = min(MAP_W, start_x + SCREEN_W // TILE + 2)
    end_y = min(MAP_H, start_y + SCREEN_H // TILE + 2)

    for y in range(start_y, end_y):
        for x in range(start_x, end_x):
            rx = x * TILE - cam_x
            ry = y * TILE - cam_y
            tile = grid[y][x]

            if tile == 1:
                # Wall
                pygame.draw.rect(surface, DARK_GRAY, (rx, ry, TILE, TILE))
                pygame.draw.rect(surface, GRAY, (rx, ry, TILE, TILE), 1)
                # Brick detail
                if y % 2 == 0:
                    pygame.draw.line(surface, GRAY,
                                     (rx, ry + TILE // 2),
                                     (rx + TILE, ry + TILE // 2), 1)
                    pygame.draw.line(surface, GRAY,
                                     (rx + TILE // 2, ry),
                                     (rx + TILE // 2, ry + TILE // 2), 1)
                else:
                    pygame.draw.line(surface, GRAY,
                                     (rx, ry + TILE // 2),
                                     (rx + TILE, ry + TILE // 2), 1)
                    pygame.draw.line(surface, GRAY,
                                     (rx + TILE // 4, ry + TILE // 2),
                                     (rx + TILE // 4, ry + TILE), 1)
            elif tile == 0:
                # Floor
                pygame.draw.rect(surface, BROWN, (rx, ry, TILE, TILE))
                pygame.draw.rect(surface, DARK_BROWN, (rx, ry, TILE, TILE), 1)
            elif tile == 3:
                # Stairs
                pygame.draw.rect(surface, BROWN, (rx, ry, TILE, TILE))
                pygame.draw.rect(surface, YELLOW, (rx + 4, ry + 4, TILE - 8, TILE - 8))
                pygame.draw.rect(surface, ORANGE, (rx + 8, ry + 8, TILE - 16, TILE - 16))
                # Arrow down
                mx, my = rx + TILE // 2, ry + TILE // 2
                pygame.draw.polygon(surface, DARK_BROWN, [
                    (mx, my + 6), (mx - 5, my - 4), (mx + 5, my - 4)
                ])

# ============================================================
# HUD
# ============================================================
def draw_hud(surface, player, floor, message, msg_timer):
    # Background bar
    pygame.draw.rect(surface, (20, 20, 20), (0, 0, SCREEN_W, 50))
    pygame.draw.line(surface, GRAY, (0, 50), (SCREEN_W, 50), 1)

    # HP bar
    hp_w = 150
    hp_ratio = player.hp / player.max_hp
    pygame.draw.rect(surface, DARK_RED, (10, 10, hp_w, 16))
    pygame.draw.rect(surface, RED, (10, 10, int(hp_w * hp_ratio), 16))
    pygame.draw.rect(surface, WHITE, (10, 10, hp_w, 16), 1)
    hp_text = font_small.render(f"HP {player.hp}/{player.max_hp}", True, WHITE)
    surface.blit(hp_text, (15, 12))

    # XP bar
    xp_w = 150
    xp_ratio = player.xp / player.xp_next
    pygame.draw.rect(surface, (0, 50, 0), (170, 10, xp_w, 16))
    pygame.draw.rect(surface, GREEN, (170, 10, int(xp_w * xp_ratio), 16))
    pygame.draw.rect(surface, WHITE, (170, 10, xp_w, 16), 1)
    xp_text = font_small.render(f"XP {player.xp}/{player.xp_next}", True, WHITE)
    surface.blit(xp_text, (175, 12))

    # Stats
    stats = font_small.render(
        f"LVL {player.level}   SCORE {player.score}   FLOOR {floor}   ATK {player.attack}   DEF {player.defense}",
        True, YELLOW)
    surface.blit(stats, (330, 15))

    # Controls hint
    hint = font_small.render("WASD/Arrows: Move   SPACE/Click: Shoot   R: New floor", True, LIGHT_GRAY)
    surface.blit(hint, (10, SCREEN_H - 22))

    # Message
    if msg_timer > 0:
        msg_surf = font_medium.render(message, True, YELLOW)
        surface.blit(msg_surf, (SCREEN_W // 2 - msg_surf.get_width() // 2, 60))

# ============================================================
# Screens
# ============================================================
def draw_start_screen(surface):
    surface.fill(BLACK)
    # Title
    title = font_large.render("DUNGEON EXPLORER", True, YELLOW)
    surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 150))
    sub = font_medium.render("A Python & Pygame Adventure", True, ORANGE)
    surface.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 210))

    # Instructions
    lines = [
        "WASD or Arrow Keys — Move",
        "SPACE or Left Click — Shoot",
        "Reach the stairs (⬇) to go deeper",
        "Kill enemies to gain XP and level up",
        "",
        "Press ENTER to begin your descent...",
    ]
    for i, line in enumerate(lines):
        color = WHITE if i < len(lines) - 1 else CYAN
        surf = font_small.render(line, True, color)
        surface.blit(surf, (SCREEN_W // 2 - surf.get_width() // 2, 300 + i * 28))

def draw_game_over(surface, score, floor):
    surface.fill(BLACK)
    title = font_large.render("YOU DIED", True, DARK_RED)
    surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 180))
    s1 = font_medium.render(f"Score: {score}", True, YELLOW)
    s2 = font_medium.render(f"Reached Floor: {floor}", True, WHITE)
    surface.blit(s1, (SCREEN_W // 2 - s1.get_width() // 2, 280))
    surface.blit(s2, (SCREEN_W // 2 - s2.get_width() // 2, 320))
    restart = font_small.render("Press ENTER to play again or ESC to quit", True, LIGHT_GRAY)
    surface.blit(restart, (SCREEN_W // 2 - restart.get_width() // 2, 400))

def draw_level_up(surface):
    surf = font_medium.render("✨ LEVEL UP! ✨", True, YELLOW)
    surface.blit(surf, (SCREEN_W // 2 - surf.get_width() // 2, SCREEN_H // 2 - 20))

# ============================================================
# Spawn enemies
# ============================================================
def spawn_enemies(rooms, floor):
    enemies = []
    kinds = list(Enemy.TYPES.keys())
    count = min(floor + 2, len(kinds))
    available = kinds[:count]
    for i, (rx, ry, rw, rh) in enumerate(rooms[1:], 1):
        num = random.randint(1, min(3, floor))
        for _ in range(num):
            ex = random.randint(rx + 1, rx + rw - 2)
            ey = random.randint(ry + 1, ry + rh - 2)
            kind = random.choice(available)
            e = Enemy(ex, ey, kind)
            # Scale with floor
            e.hp = int(e.hp * (1 + floor * 0.2))
            e.max_hp = e.hp
            e.atk = int(e.atk * (1 + floor * 0.15))
            e.xp = int(e.xp * (1 + floor * 0.1))
            enemies.append(e)
    return enemies

# ============================================================
# Main game
# ============================================================
def new_floor(floor_num, player=None):
    grid, rooms = generate_dungeon()
    start = rooms[0] if rooms else (1, 1, 3, 3)
    px = start[0] + start[2] // 2
    py = start[1] + start[3] // 2
    if player is None:
        p = Player(px, py)
    else:
        p = player
        p.x = px * TILE + TILE // 2
        p.y = py * TILE + TILE // 2
        p.invincible = 60
    enemies = spawn_enemies(rooms, floor_num)
    return grid, p, enemies

def game_loop():
    floor = 1
    grid, player, enemies = new_floor(floor)
    projectiles = []
    float_texts = []
    shoot_cooldown = 0
    message = f"Floor {floor} — Good luck!"
    msg_timer = 180
    level_up_timer = 0

    running = True
    while running:
        dt = clock.tick(FPS)
        mx, my = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "quit"
                if event.key == pygame.K_r:
                    floor += 1
                    grid, player, enemies = new_floor(floor, player)
                    projectiles.clear()
                    float_texts.clear()
                    message = f"Floor {floor}!"
                    msg_timer = 120
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if shoot_cooldown <= 0:
                    cam_x = max(0, min(player.x - SCREEN_W // 2,
                                       MAP_W * TILE - SCREEN_W))
                    cam_y = max(0, min(player.y - SCREEN_H // 2,
                                       MAP_H * TILE - SCREEN_H))
                    wx = mx + cam_x
                    wy = my + cam_y
                    projectiles.append(Projectile(player.x, player.y,
                                                  wx - player.x, wy - player.y))
                    shoot_cooldown = 15

        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - \
             (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - \
             (keys[pygame.K_w] or keys[pygame.K_UP])
        if dx != 0 or dy != 0:
            player.move(dx, dy, grid)

        # Space to shoot toward last move direction
        if (keys[pygame.K_SPACE]) and shoot_cooldown <= 0:
            facing_vec = {"right": (1,0), "left": (-1,0),
                          "up": (0,-1), "down": (0,1)}
            fdx, fdy = facing_vec[player.facing]
            projectiles.append(Projectile(player.x, player.y, fdx, fdy))
            shoot_cooldown = 15

        if shoot_cooldown > 0:
            shoot_cooldown -= 1
        if msg_timer > 0:
            msg_timer -= 1
        if level_up_timer > 0:
            level_up_timer -= 1

        # Camera
        cam_x = max(0, min(player.x - SCREEN_W // 2, MAP_W * TILE - SCREEN_W))
        cam_y = max(0, min(player.y - SCREEN_H // 2, MAP_H * TILE - SCREEN_H))

        # Update projectiles
        for proj in projectiles[:]:
            proj.update(grid)
            if not proj.alive:
                projectiles.remove(proj)
                continue
            for enemy in enemies[:]:
                dist = math.hypot(proj.x - enemy.x, proj.y - enemy.y)
                if dist < enemy.size + 5:
                    enemy.take_damage(player.attack)
                    float_texts.append(FloatText(enemy.x, enemy.y - 20,
                                                  f"-{player.attack}", RED))
                    proj.alive = False
                    if enemy.hp <= 0:
                        leveled = player.gain_xp(enemy.xp)
                        player.score += enemy.xp * 10
                        float_texts.append(FloatText(enemy.x, enemy.y - 40,
                                                      f"+{enemy.xp}XP", GREEN))
                        enemies.remove(enemy)
                        if leveled:
                            level_up_timer = 120
                    break

        # Update enemies
        for enemy in enemies:
            dmg = enemy.update(player, grid)
            if dmg > 0:
                float_texts.append(FloatText(player.x, player.y - 30,
                                              f"-{dmg}", ORANGE))

        # Float texts
        for ft in float_texts[:]:
            ft.update()
            if ft.life <= 0:
                float_texts.remove(ft)

        # Check stairs
        tx = int(player.x // TILE)
        ty = int(player.y // TILE)
        if 0 <= ty < MAP_H and 0 <= tx < MAP_W and grid[ty][tx] == 3:
            floor += 1
            grid, player, enemies = new_floor(floor, player)
            projectiles.clear()
            float_texts.clear()
            message = f"Floor {floor} — Descending deeper..."
            msg_timer = 150

        # Check death
        if player.hp <= 0:
            return ("dead", player.score, floor)

        # Draw
        screen.fill(BLACK)
        draw_map(screen, grid, cam_x, cam_y)

        for enemy in enemies:
            enemy.draw(screen, cam_x, cam_y)
        for proj in projectiles:
            proj.draw(screen, cam_x, cam_y)
        player.draw(screen, cam_x, cam_y)
        for ft in float_texts:
            ft.draw(screen, cam_x, cam_y)

        if level_up_timer > 0:
            draw_level_up(screen)

        draw_hud(screen, player, floor, message, msg_timer)
        pygame.display.flip()

    return "quit"

# ============================================================
# Entry point
# ============================================================
def main():
    # Start screen
    while True:
        draw_start_screen(screen)
        pygame.display.flip()
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        waiting = False
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()

        result = game_loop()

        if result == "quit":
            break
        elif isinstance(result, tuple) and result[0] == "dead":
            _, score, floor = result
            while True:
                draw_game_over(screen, score, floor)
                pygame.display.flip()
                restart = False
                quit_game = False
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        quit_game = True
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_RETURN:
                            restart = True
                        if event.key == pygame.K_ESCAPE:
                            quit_game = True
                if restart:
                    break
                if quit_game:
                    pygame.quit()
                    sys.exit()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
