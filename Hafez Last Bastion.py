
import pygame
import random
import math
import json
import os
import array
import arabic_reshaper
from bidi.algorithm import get_display

pygame.init()

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

WIDTH, HEIGHT = 1100, 720
FPS = 60
TITLE = "آخرین سنگر"

WORLD_WIDTH = 3600
WORLD_HEIGHT = 2600

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(TITLE)
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("tahoma", 23)
SMALL = pygame.font.SysFont("tahoma", 16)
BIG = pygame.font.SysFont("tahoma", 45)
HUGE = pygame.font.SysFont("tahoma", 70)

WHITE = (245, 245, 250)
BLACK = (12, 14, 20)
DARK = (20, 24, 31)
PANEL = (31, 39, 49)
BLUE = (55, 145, 245)
GOLD = (255, 195, 65)
RED = (235, 70, 75)
GREEN = (65, 220, 135)
PURPLE = (175, 100, 245)
STONE = (65, 68, 72)

SAVE_FILE = "last_bastion_save.json"

# --------------------------------------------------
# PERSIAN TEXT
# --------------------------------------------------

def persian(text):
    return get_display(arabic_reshaper.reshape(str(text)))


def draw_text(text, font, color, x, y, center=True):
    image = font.render(persian(text), True, color)
    rect = image.get_rect()

    if center:
        rect.center = (int(x), int(y))
    else:
        rect.topleft = (int(x), int(y))

    screen.blit(image, rect)
    return rect


def panel(rect, color=PANEL, border=BLUE, radius=14):
    pygame.draw.rect(screen, color, rect, border_radius=radius)
    pygame.draw.rect(screen, border, rect, 2, border_radius=radius)


def clamp(value, low, high):
    return max(low, min(high, value))


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def world_to_screen(x, y):
    return int(x - camera_x), int(y - camera_y)


# --------------------------------------------------
# SOUND SYSTEM
# --------------------------------------------------

sound_enabled = False
sounds = {}
ambient_sound = None


def make_tone(frequency, duration, volume=0.25, wave_type="sine"):
    sample_rate = 22050
    count = int(sample_rate * duration)
    samples = array.array("h")

    for i in range(count):
        t = i / sample_rate
        fade = min(1.0, i / 250, (count - i) / 500)
        fade = max(0, fade)

        if wave_type == "square":
            value = 1 if math.sin(math.tau * frequency * t) >= 0 else -1
        else:
            value = math.sin(math.tau * frequency * t)

        sample = int(32767 * volume * fade * value)
        samples.append(sample)

    return pygame.mixer.Sound(buffer=samples.tobytes())


def initialize_sounds():
    global sound_enabled, sounds, ambient_sound

    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=1)
        sound_enabled = True

        sounds["shoot"] = make_tone(620, 0.055, 0.13)
        sounds["hit"] = make_tone(180, 0.12, 0.2)
        sounds["pickup"] = make_tone(850, 0.18, 0.2)
        sounds["dash"] = make_tone(300, 0.16, 0.2)
        sounds["ability"] = make_tone(520, 0.3, 0.22)
        sounds["enemy_down"] = make_tone(130, 0.13, 0.16)
        sounds["level"] = make_tone(950, 0.4, 0.18)
        sounds["boss"] = make_tone(90, 0.7, 0.2)

        ambient_sound = make_tone(55, 2.0, 0.035)
        ambient_sound.set_volume(0.35)

    except Exception:
        sound_enabled = False


def play_sound(name):
    if sound_enabled and name in sounds:
        try:
            sounds[name].play()
        except pygame.error:
            pass


initialize_sounds()

# --------------------------------------------------
# SAVE SYSTEM
# --------------------------------------------------

def load_best():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as file:
            return int(json.load(file).get("best", 0))
    except Exception:
        return 0


def save_best(value):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as file:
            json.dump({"best": value}, file)
    except Exception:
        pass


best_score = load_best()

# --------------------------------------------------
# CAMERA
# --------------------------------------------------

camera_x = 0
camera_y = 0


def update_camera(player):
    global camera_x, camera_y

    target_x = player.x - WIDTH // 2
    target_y = player.y - HEIGHT // 2

    camera_x = clamp(target_x, 0, WORLD_WIDTH - WIDTH)
    camera_y = clamp(target_y, 0, WORLD_HEIGHT - HEIGHT)


# --------------------------------------------------
# ROCKY WORLD
# --------------------------------------------------

random.seed(72)

rock_details = []
cracks = []
pebbles = []

for _ in range(1700):
    x = random.randint(0, WORLD_WIDTH)
    y = random.randint(0, WORLD_HEIGHT)
    radius = random.randint(8, 34)
    shade = random.randint(34, 57)

    rock_details.append((x, y, radius, shade))

for _ in range(320):
    x = random.randint(0, WORLD_WIDTH)
    y = random.randint(0, WORLD_HEIGHT)
    length = random.randint(12, 45)
    angle = random.uniform(0, math.tau)

    cracks.append((
        x, y,
        x + math.cos(angle) * length,
        y + math.sin(angle) * length
    ))

for _ in range(2500):
    pebbles.append((
        random.randint(0, WORLD_WIDTH),
        random.randint(0, WORLD_HEIGHT),
        random.randint(1, 3),
        random.randint(55, 85)
    ))


def draw_background():
    screen.fill((34, 36, 39))

    for x, y, radius, shade in rock_details:
        sx, sy = world_to_screen(x, y)

        if -50 < sx < WIDTH + 50 and -50 < sy < HEIGHT + 50:
            color = (shade, shade + 1, shade + 2)

            pygame.draw.circle(
                screen, color, (sx, sy), radius
            )

            pygame.draw.arc(
                screen,
                (shade + 13, shade + 13, shade + 14),
                (sx - radius, sy - radius, radius * 2, radius * 2),
                0.2, 2.2, 2
            )

    for x1, y1, x2, y2 in cracks:
        sx1, sy1 = world_to_screen(x1, y1)
        sx2, sy2 = world_to_screen(x2, y2)

        if (
            -60 < sx1 < WIDTH + 60
            and -60 < sy1 < HEIGHT + 60
        ):
            pygame.draw.line(
                screen, (23, 25, 27),
                (sx1, sy1), (sx2, sy2), 2
            )

    for x, y, radius, shade in pebbles:
        sx, sy = world_to_screen(x, y)

        if 0 <= sx < WIDTH and 0 <= sy < HEIGHT:
            pygame.draw.circle(
                screen, (shade, shade, shade + 2),
                (sx, sy), radius
            )

    # World boundaries
    top_left = world_to_screen(0, 0)
    pygame.draw.rect(
        screen, (105, 95, 78),
        (top_left[0], top_left[1], WORLD_WIDTH, WORLD_HEIGHT),
        5
    )


# --------------------------------------------------
# PARTICLES
# --------------------------------------------------

particles = []


def create_particles(x, y, color, amount=12):
    for _ in range(amount):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1, 5)

        particles.append({
            "x": x,
            "y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.randint(15, 35),
            "color": color,
            "size": random.randint(2, 5)
        })


def update_particles():
    for p in particles[:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["life"] -= 1
        p["size"] *= 0.96

        if p["life"] <= 0:
            particles.remove(p)


def draw_particles():
    for p in particles:
        sx, sy = world_to_screen(p["x"], p["y"])

        if -20 < sx < WIDTH + 20 and -20 < sy < HEIGHT + 20:
            pygame.draw.circle(
                screen, p["color"],
                (sx, sy), max(1, int(p["size"]))
            )


# --------------------------------------------------
# PLAYER
# --------------------------------------------------

class Player:
    def __init__(self):
        self.x = WORLD_WIDTH // 2
        self.y = WORLD_HEIGHT // 2

        self.radius = 18
        self.speed = 4.2

        self.max_hp = 100
        self.hp = 100

        self.damage = 25
        self.fire_delay = 250
        self.last_shot = 0

        self.dash_speed = 15
        self.dash_frames = 0
        self.dash_cooldown = 0
        self.invincible = 0

        self.xp = 0
        self.level = 1

        self.rapid_timer = 0
        self.shield_timer = 0

        self.abilities = []
        self.selected_ability = 0

    def move(self, keys):
        dx = 0
        dy = 0

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1

        length = math.hypot(dx, dy)

        if length:
            dx /= length
            dy /= length

        speed = self.dash_speed if self.dash_frames > 0 else self.speed

        self.x += dx * speed
        self.y += dy * speed

        self.x = clamp(self.x, self.radius, WORLD_WIDTH - self.radius)
        self.y = clamp(self.y, self.radius, WORLD_HEIGHT - self.radius)

        if self.dash_frames > 0:
            self.dash_frames -= 1

        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1

        if self.invincible > 0:
            self.invincible -= 1

        if self.rapid_timer > 0:
            self.rapid_timer -= 1

        if self.shield_timer > 0:
            self.shield_timer -= 1

    def dash(self):
        if self.dash_cooldown <= 0:
            self.dash_frames = 10
            self.dash_cooldown = 100
            self.invincible = 15
            create_particles(self.x, self.y, BLUE, 20)
            play_sound("dash")

    def shoot(self, target):
        now = pygame.time.get_ticks()

        delay = self.fire_delay
        if self.rapid_timer > 0:
            delay = max(65, delay // 3)

        if now - self.last_shot < delay:
            return None

        self.last_shot = now

        dx = target[0] - self.x
        dy = target[1] - self.y
        length = math.hypot(dx, dy)

        if length == 0:
            return None

        play_sound("shoot")

        return Bullet(
            self.x, self.y,
            dx / length * 11,
            dy / length * 11,
            self.damage,
            False
        )

    def hit(self, damage):
        if self.invincible > 0 or self.shield_timer > 0:
            return

        self.hp -= damage
        self.invincible = 35

        create_particles(self.x, self.y, RED, 12)
        play_sound("hit")

    def collect_ability(self, ability):
        if len(self.abilities) >= 6:
            return False

        self.abilities.append(ability)

        if len(self.abilities) == 1:
            self.selected_ability = 0

        play_sound("pickup")
        return True


    def use_ability(self):
        global enemies, particles, ai_companion

        if not self.abilities:
            return

        ability = self.abilities.pop(self.selected_ability)
        self.selected_ability = 0

        play_sound("ability")

        if ability == "shockwave":
            create_particles(self.x, self.y, PURPLE, 70)

            for enemy in enemies[:]:
                if distance(
                    (self.x, self.y),
                    (enemy.x, enemy.y)
                ) < 280:
                    enemy.hp -= 110

        elif ability == "shield":
            self.shield_timer = 300
            self.invincible = 30
            create_particles(self.x, self.y, BLUE, 45)

        elif ability == "rapid":
            self.rapid_timer = 360
            create_particles(self.x, self.y, GOLD, 35)

        elif ability == "ai_companion":
            ai_companion = AICompanion(self.x, self.y)
            create_particles(self.x, self.y, (255, 80, 220), 55)


    def draw(self):
        sx, sy = world_to_screen(self.x, self.y)

        if self.invincible > 0 and self.invincible % 6 < 3:
            return

        if self.shield_timer > 0:
            pygame.draw.circle(
                screen, (70, 180, 255),
                (sx, sy), 34, 3
            )

        # Shadow
        pygame.draw.ellipse(
            screen, (12, 18, 30),
            (sx - 23, sy + 13, 46, 15)
        )

        # Armor legs
        pygame.draw.polygon(
            screen, (45, 55, 75),
            [(sx - 13, sy + 7), (sx - 8, sy + 23),
             (sx - 1, sy + 23), (sx + 1, sy + 7)]
        )
        pygame.draw.polygon(
            screen, (45, 55, 75),
            [(sx + 2, sy + 7), (sx + 7, sy + 23),
             (sx + 15, sy + 23), (sx + 12, sy + 6)]
        )

        # Main armor
        pygame.draw.polygon(
            screen, (25, 55, 100),
            [(sx - 17, sy - 12), (sx - 11, sy - 21),
             (sx + 11, sy - 21), (sx + 18, sy - 10),
             (sx + 13, sy + 12), (sx - 13, sy + 12)]
        )

        pygame.draw.polygon(
            screen, (65, 115, 180),
            [(sx - 11, sy - 17), (sx + 10, sy - 17),
             (sx + 13, sy + 7), (sx - 12, sy + 7)]
        )

        # Shoulder armor
        pygame.draw.circle(screen, (120, 145, 175), (sx - 17, sy - 9), 7)
        pygame.draw.circle(screen, (120, 145, 175), (sx + 17, sy - 9), 7)

        # Helmet
        pygame.draw.polygon(
            screen, (35, 45, 65),
            [(sx - 12, sy - 20), (sx - 9, sy - 31),
             (sx + 8, sy - 31), (sx + 13, sy - 19),
             (sx + 10, sy - 9), (sx - 10, sy - 9)]
        )

        # Glowing visor
        pygame.draw.line(
            screen, (50, 230, 255),
            (sx - 8, sy - 22), (sx + 8, sy - 22), 4
        )

        # Chest energy core
        pygame.draw.circle(screen, (30, 230, 255), (sx, sy - 3), 5)
        pygame.draw.circle(screen, WHITE, (sx, sy - 3), 2)

        # Weapon
        pygame.draw.line(
            screen, (190, 205, 225),
            (sx + 12, sy - 3), (sx + 27, sy - 13), 5
        )
        pygame.draw.line(
            screen, (50, 220, 255),
            (sx + 23, sy - 15), (sx + 30, sy - 19), 3
        )


# --------------------------------------------------
# BULLETS
# --------------------------------------------------

class Bullet:
    def __init__(self, x, y, vx, vy, damage, enemy=False):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.damage = damage
        self.enemy = enemy
        self.radius = 6 if not enemy else 7

    def update(self):
        self.x += self.vx
        self.y += self.vy

    def draw(self):
        sx, sy = world_to_screen(self.x, self.y)

        color = RED if self.enemy else GOLD

        pygame.draw.circle(
            screen, color, (sx, sy), self.radius
        )

        pygame.draw.circle(
            screen, WHITE, (sx, sy),
            max(2, self.radius // 2)
        )

    def outside(self):
        return (
            self.x < 0 or self.x > WORLD_WIDTH
            or self.y < 0 or self.y > WORLD_HEIGHT
        )


# --------------------------------------------------
# ENEMIES
# --------------------------------------------------

class Enemy:
    def __init__(self, wave, player):
        angle = random.uniform(0, math.tau)
        spawn_distance = random.randint(500, 700)

        self.x = clamp(
            player.x + math.cos(angle) * spawn_distance,
            35, WORLD_WIDTH - 35
        )
        self.y = clamp(
            player.y + math.sin(angle) * spawn_distance,
            35, WORLD_HEIGHT - 35
        )

        choice = random.choices(
            ["normal", "fast", "tank"],
            weights=[65, 25, 10],
            k=1
        )[0]

        self.kind = choice

        if choice == "normal":
            self.radius = 16
            self.speed = 1.5 + wave * 0.045
            self.hp = 55 + wave * 5
            self.damage = 10
            self.color = RED

        elif choice == "fast":
            self.radius = 12
            self.speed = 2.7 + wave * 0.05
            self.hp = 35 + wave * 3
            self.damage = 8
            self.color = GOLD

        else:
            self.radius = 25
            self.speed = 0.85 + wave * 0.025
            self.hp = 160 + wave * 12
            self.damage = 20
            self.color = PURPLE

        self.max_hp = self.hp

    def update(self, player):
        dx = player.x - self.x
        dy = player.y - self.y
        length = math.hypot(dx, dy)

        if length:
            self.x += dx / length * self.speed
            self.y += dy / length * self.speed


    def draw(self):
        sx, sy = world_to_screen(self.x, self.y)

        if not (-70 < sx < WIDTH + 70 and -70 < sy < HEIGHT + 70):
            return

        # Shadow
        pygame.draw.ellipse(
            screen, (15, 12, 20),
            (sx - self.radius, sy + self.radius - 3,
             self.radius * 2, 10)
        )

        if self.kind == "normal":
            # Mutant body
            pygame.draw.polygon(
                screen, (115, 35, 45),
                [(sx - 13, sy - 12), (sx - 7, sy - 22),
                 (sx + 9, sy - 19), (sx + 17, sy - 5),
                 (sx + 12, sy + 15), (sx - 10, sy + 17)]
            )

            # Claws
            for offset in [-1, 1]:
                pygame.draw.line(
                    screen, (220, 180, 160),
                    (sx + offset * 12, sy + 5),
                    (sx + offset * 22, sy + 17), 3
                )

            # Eyes
            pygame.draw.circle(screen, (255, 40, 35), (sx - 6, sy - 6), 3)
            pygame.draw.circle(screen, (255, 40, 35), (sx + 6, sy - 6), 3)

        elif self.kind == "fast":
            # Fast creature
            pygame.draw.polygon(
                screen, (220, 145, 25),
                [(sx, sy - 21), (sx + 14, sy - 2),
                 (sx + 8, sy + 17), (sx - 9, sy + 17),
                 (sx - 15, sy - 2)]
            )

            pygame.draw.polygon(
                screen, (255, 220, 90),
                [(sx, sy - 13), (sx + 7, sy),
                 (sx, sy + 9), (sx - 7, sy)]
            )

            pygame.draw.circle(screen, WHITE, (sx - 5, sy - 4), 2)
            pygame.draw.circle(screen, WHITE, (sx + 5, sy - 4), 2)

        else:
            # Heavy armored tank
            pygame.draw.rect(
                screen, (65, 45, 100),
                (sx - 23, sy - 21, 46, 42),
                border_radius=8
            )

            pygame.draw.rect(
                screen, (130, 105, 165),
                (sx - 17, sy - 15, 34, 30),
                border_radius=6
            )

            pygame.draw.polygon(
                screen, (185, 165, 210),
                [(sx - 13, sy - 20), (sx + 13, sy - 20),
                 (sx + 20, sy - 8), (sx - 20, sy - 8)]
            )

            pygame.draw.circle(screen, (255, 45, 55), (sx, sy), 6)

        # Health bar
        ratio = max(0, self.hp / self.max_hp)
        bar_width = self.radius * 2

        pygame.draw.rect(
            screen, RED,
            (sx - self.radius, sy - self.radius - 10,
             bar_width, 5)
        )

        pygame.draw.rect(
            screen, GREEN,
            (sx - self.radius, sy - self.radius - 10,
             bar_width * ratio, 5)
        )



class AICompanion:
    def __init__(self, x, y):
        self.x = x + 45
        self.y = y
        self.life = 900
        self.fire_delay = 350
        self.last_shot = 0
        self.bullets = []

    def update(self, player, enemies):
        dx = player.x - self.x
        dy = player.y - self.y
        length = math.hypot(dx, dy)

        if length > 65:
            self.x += dx / length * 3
            self.y += dy / length * 3

        self.life -= 1

        if not enemies:
            return

        target = min(
            enemies,
            key=lambda e: distance(
                (self.x, self.y), (e.x, e.y)
            )
        )

        now = pygame.time.get_ticks()

        if now - self.last_shot >= self.fire_delay:
            self.last_shot = now

            dx = target.x - self.x
            dy = target.y - self.y
            length = math.hypot(dx, dy)

            if length:
                self.bullets.append(
                    Bullet(
                        self.x, self.y,
                        dx / length * 12,
                        dy / length * 12,
                        20, False
                    )
                )

        for bullet in self.bullets[:]:
            bullet.update()

            if bullet.outside():
                self.bullets.remove(bullet)

    def draw(self):
        sx, sy = world_to_screen(self.x, self.y)

        colors = [
            (255, 50, 80),
            (255, 180, 40),
            (80, 255, 100),
            (50, 220, 255),
            (170, 80, 255)
        ]

        for i, color in enumerate(colors):
            pygame.draw.circle(
                screen, color,
                (sx, sy), 19 - i * 2, 2
            )

        pygame.draw.circle(
            screen, WHITE, (sx, sy), 7
        )

        for bullet in self.bullets:
            bullet.draw()


# --------------------------------------------------
# ABILITY DROPS
# --------------------------------------------------


ABILITY_DATA = {
    "shockwave": {
        "name": "موج انفجاری",
        "color": PURPLE
    },
    "shield": {
        "name": "سپر انرژی",
        "color": BLUE
    },
    "rapid": {
        "name": "رگبار سریع",
        "color": GOLD
    },
    "ai_companion": {
        "name": "همراه هوشمند",
        "color": (255, 80, 220)
    }
}


class AbilityDrop:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.ability = random.choice(list(ABILITY_DATA.keys()))
        self.color = ABILITY_DATA[self.ability]["color"]
        self.life = 900
        self.phase = random.random() * math.tau

    def update(self):
        self.life -= 1
        self.phase += 0.07


    def draw(self):
        sx, sy = world_to_screen(self.x, self.y)
        sy += int(math.sin(self.phase) * 5)

        if not (-30 < sx < WIDTH + 30 and -30 < sy < HEIGHT + 30):
            return

        points = []

        for i in range(10):
            angle = -math.pi / 2 + i * math.pi / 5
            radius = 19 if i % 2 == 0 else 9

            points.append((
                int(sx + math.cos(angle) * radius),
                int(sy + math.sin(angle) * radius)
            ))

        glow = tuple(min(255, c + 65) for c in self.color)

        pygame.draw.circle(screen, glow, (sx, sy), 25, 2)
        pygame.draw.polygon(screen, self.color, points)
        pygame.draw.polygon(screen, WHITE, points, 2)
        pygame.draw.circle(screen, WHITE, (sx, sy), 3)



# --------------------------------------------------
# BOSS
# --------------------------------------------------

class Boss:
    def __init__(self, wave, player):
        angle = random.uniform(0, math.tau)

        self.x = clamp(
            player.x + math.cos(angle) * 600,
            100, WORLD_WIDTH - 100
        )
        self.y = clamp(
            player.y + math.sin(angle) * 600,
            100, WORLD_HEIGHT - 100
        )

        self.radius = 55
        self.max_hp = 900 + wave * 120
        self.hp = self.max_hp

        self.speed = 1.5
        self.damage = 20
        self.attack_timer = 0

    def update(self, player, enemy_bullets):
        dx = player.x - self.x
        dy = player.y - self.y
        length = max(1, math.hypot(dx, dy))

        self.x += dx / length * self.speed
        self.y += dy / length * self.speed

        self.attack_timer += 1

        if self.attack_timer >= 75:
            self.attack_timer = 0

            angle = math.atan2(dy, dx)

            for spread in [-0.25, 0, 0.25]:
                shot_angle = angle + spread

                enemy_bullets.append(
                    Bullet(
                        self.x, self.y,
                        math.cos(shot_angle) * 5,
                        math.sin(shot_angle) * 5,
                        15, True
                    )
                )


    def draw(self):
        sx, sy = world_to_screen(self.x, self.y)

        if not (-150 < sx < WIDTH + 150 and -150 < sy < HEIGHT + 150):
            return

        # Ground shadow
        pygame.draw.ellipse(
            screen, (12, 8, 18),
            (sx - 65, sy + 48, 130, 25)
        )

        # Energy aura
        pygame.draw.circle(
            screen, (120, 20, 45),
            (sx, sy), 72, 4
        )

        # Back spikes
        pygame.draw.polygon(
            screen, (90, 20, 35),
            [(sx - 38, sy - 28), (sx - 70, sy - 65),
             (sx - 48, sy - 5)]
        )
        pygame.draw.polygon(
            screen, (90, 20, 35),
            [(sx + 38, sy - 28), (sx + 70, sy - 65),
             (sx + 48, sy - 5)]
        )

        # Legs
        pygame.draw.polygon(
            screen, (45, 40, 55),
            [(sx - 38, sy + 22), (sx - 48, sy + 55),
             (sx - 18, sy + 55), (sx - 10, sy + 25)]
        )
        pygame.draw.polygon(
            screen, (45, 40, 55),
            [(sx + 10, sy + 25), (sx + 18, sy + 55),
             (sx + 48, sy + 55), (sx + 38, sy + 22)]
        )

        # Main armor
        pygame.draw.polygon(
            screen, (65, 20, 40),
            [(sx - 38, sy - 35), (sx - 48, sy - 5),
             (sx - 32, sy + 35), (sx + 32, sy + 35),
             (sx + 48, sy - 5), (sx + 38, sy - 35)]
        )

        pygame.draw.polygon(
            screen, (135, 35, 55),
            [(sx - 28, sy - 29), (sx + 28, sy - 29),
             (sx + 34, sy + 15), (sx - 34, sy + 15)]
        )

        # Shoulder armor
        pygame.draw.circle(screen, (155, 110, 65), (sx - 45, sy - 15), 16)
        pygame.draw.circle(screen, (155, 110, 65), (sx + 45, sy - 15), 16)

        # Helmet
        pygame.draw.polygon(
            screen, (35, 30, 45),
            [(sx - 27, sy - 32), (sx - 20, sy - 58),
             (sx + 20, sy - 58), (sx + 27, sy - 32),
             (sx + 18, sy - 15), (sx - 18, sy - 15)]
        )

        # Horns
        pygame.draw.polygon(
            screen, (190, 160, 110),
            [(sx - 20, sy - 48), (sx - 42, sy - 75),
             (sx - 32, sy - 40)]
        )
        pygame.draw.polygon(
            screen, (190, 160, 110),
            [(sx + 20, sy - 48), (sx + 42, sy - 75),
             (sx + 32, sy - 40)]
        )

        # Eyes
        pygame.draw.line(
            screen, (255, 35, 35),
            (sx - 17, sy - 40), (sx - 3, sy - 40), 6
        )
        pygame.draw.line(
            screen, (255, 35, 35),
            (sx + 3, sy - 40), (sx + 17, sy - 40), 6
        )

        # Energy core
        pygame.draw.circle(screen, (255, 70, 20), (sx, sy + 3), 15)
        pygame.draw.circle(screen, GOLD, (sx, sy + 3), 9)
        pygame.draw.circle(screen, WHITE, (sx, sy + 3), 4)

        # Armor details
        pygame.draw.line(
            screen, GOLD,
            (sx - 22, sy + 20), (sx + 22, sy + 20), 3
        )

        # Boss health bar
        bar_width = 400
        ratio = max(0, self.hp / self.max_hp)

        pygame.draw.rect(
            screen, (70, 20, 25),
            (WIDTH // 2 - bar_width // 2, 25,
             bar_width, 18),
            border_radius=8
        )

        pygame.draw.rect(
            screen, RED,
            (WIDTH // 2 - bar_width // 2, 25,
             bar_width * ratio, 18),
            border_radius=8
        )

        pygame.draw.rect(
            screen, GOLD,
            (WIDTH // 2 - bar_width // 2, 25,
             bar_width, 18), 2,
            border_radius=8
        )

        draw_text(
            "فرمانده تاریکی", FONT, WHITE,
            WIDTH // 2, 65
        )


# --------------------------------------------------
# GAME DATA
# --------------------------------------------------

player = Player()

bullets = []
enemy_bullets = []
enemies = []
ability_drops = []
ai_companion = None

boss = None

score = 0
wave = 1
wave_spawned = 0
wave_total = 0
spawn_timer = 0

game_state = "menu"
upgrade_choices = []


UPGRADES = [
    {
        "name": "قدرت بیشتر",
        "description": "آسیب گلوله‌ها ۱۰ واحد افزایش می‌یابد.",
        "apply": lambda: setattr(
            player, "damage", player.damage + 10
        )
    },
    {
        "name": "سرعت شلیک",
        "description": "فاصله شلیک‌ها کمتر می‌شود.",
        "apply": lambda: setattr(
            player, "fire_delay",
            max(75, player.fire_delay - 35)
        )
    },
    {
        "name": "سلامتی بیشتر",
        "description": "ظرفیت سلامتی ۳۰ واحد افزایش می‌یابد.",
        "apply": lambda: (
            setattr(player, "max_hp", player.max_hp + 30),
            setattr(player, "hp", min(
                player.max_hp, player.hp + 30
            ))
        )
    },
    {
        "name": "سرعت حرکت",
        "description": "سرعت حرکت بازیکن بیشتر می‌شود.",
        "apply": lambda: setattr(
            player, "speed", player.speed + 0.5
        )
    },
    {
        "name": "ترمیم کامل",
        "description": "سلامتی بازیکن کاملاً بازیابی می‌شود.",
        "apply": lambda: setattr(
            player, "hp", player.max_hp
        )
    }
]


def start_wave():
    global wave_spawned, wave_total, boss

    wave_spawned = 0
    spawn_timer = 0

    if wave % 5 == 0:
        wave_total = 0
        boss = Boss(wave, player)
        play_sound("boss")
    else:
        boss = None
        wave_total = min(5 + wave * 2, 30)


def start_game():
    global player, bullets, enemy_bullets, enemies
    global ability_drops, boss, score, wave
    global game_state, particles, spawn_timer

    player = Player()

    bullets = []
    enemy_bullets = []
    enemies = []
    ability_drops = []
    particles = []

    boss = None
    score = 0
    wave = 1
    spawn_timer = 0

    start_wave()
    update_camera(player)

    game_state = "playing"


def check_level_up():
    global game_state, upgrade_choices

    needed = player.level * 100

    if player.xp >= needed:
        player.xp -= needed
        player.level += 1

        upgrade_choices = random.sample(UPGRADES, 3)
        game_state = "upgrade"

        play_sound("level")


def finish_game():
    global game_state, best_score

    game_state = "gameover"

    if score > best_score:
        best_score = score
        save_best(best_score)


# --------------------------------------------------
# HUD
# --------------------------------------------------

def draw_hud():
    panel((15, 15, 235, 112), DARK, (75, 85, 100))

    draw_text(
        f"امتیاز: {score}", SMALL, WHITE,
        30, 25, False
    )

    draw_text(
        f"مرحله: {wave}", SMALL, WHITE,
        30, 52, False
    )

    draw_text(
        f"سطح: {player.level}", SMALL, WHITE,
        30, 79, False
    )

    pygame.draw.rect(
        screen, (70, 25, 35),
        (WIDTH - 245, 25, 220, 20),
        border_radius=8
    )

    health_ratio = max(0, player.hp / player.max_hp)

    pygame.draw.rect(
        screen,
        GREEN if health_ratio > 0.3 else RED,
        (WIDTH - 245, 25, 220 * health_ratio, 20),
        border_radius=8
    )

    draw_text(
        f"سلامتی: {max(0, player.hp)}/{player.max_hp}",
        SMALL, WHITE, WIDTH - 135, 65
    )

    needed = player.level * 100
    ratio = clamp(player.xp / needed, 0, 1)

    pygame.draw.rect(
        screen, (45, 45, 65),
        (WIDTH // 2 - 150, HEIGHT - 25, 300, 12),
        border_radius=6
    )

    pygame.draw.rect(
        screen, PURPLE,
        (WIDTH // 2 - 150, HEIGHT - 25, 300 * ratio, 12),
        border_radius=6
    )

    dash_text = "آماده" if player.dash_cooldown <= 0 else "در حال شارژ"

    draw_text(
        f"جهش: {dash_text}", SMALL, BLUE,
        WIDTH - 110, 100
    )

    # Ability inventory
    panel((15, HEIGHT - 105, 320, 75), DARK, (85, 75, 115))

    draw_text(
        "توانایی‌ها (Tab انتخاب، Q استفاده)",
        SMALL, WHITE, 175, HEIGHT - 91
    )

    if not player.abilities:
        draw_text(
            "توانایی نداری", SMALL, (170, 170, 180),
            175, HEIGHT - 54
        )
    else:
        for i, ability in enumerate(player.abilities):
            x = 65 + i * 43
            color = ABILITY_DATA[ability]["color"]

            pygame.draw.circle(
                screen, color, (x, HEIGHT - 45), 14
            )

            if i == player.selected_ability:
                pygame.draw.circle(
                    screen, WHITE, (x, HEIGHT - 45), 19, 2
                )

            draw_text(
                str(i + 1), SMALL, WHITE,
                x, HEIGHT - 45
            )


# --------------------------------------------------
# GAME UPDATE
# --------------------------------------------------


def update_game():
    global score, wave, spawn_timer, wave_spawned
    global boss, game_state, ai_companion

    keys = pygame.key.get_pressed()
    player.move(keys)

    update_camera(player)

    mouse = pygame.mouse.get_pos()
    target = (
        mouse[0] + camera_x,
        mouse[1] + camera_y
    )

    if pygame.mouse.get_pressed()[0]:
        bullet = player.shoot(target)
        if bullet:
            bullets.append(bullet)

    # Spawn enemies
    if boss is None and wave_spawned < wave_total:
        spawn_timer += 1

        if spawn_timer >= max(18, 55 - wave):
            spawn_timer = 0
            enemies.append(Enemy(wave, player))
            wave_spawned += 1

    # Player bullets
    for bullet in bullets[:]:
        bullet.update()

        if bullet.outside():
            bullets.remove(bullet)

    # Enemies
    for enemy in enemies[:]:
        enemy.update(player)

        if distance(
            (enemy.x, enemy.y),
            (player.x, player.y)
        ) < enemy.radius + player.radius:
            player.hit(enemy.damage)

    # AI companion
    if ai_companion is not None:
        ai_companion.update(player, enemies)

        if ai_companion.life <= 0:
            ai_companion = None
        else:
            for bullet in ai_companion.bullets[:]:
                if bullet.outside():
                    ai_companion.bullets.remove(bullet)
                    continue

                for enemy in enemies[:]:
                    if distance(
                        (bullet.x, bullet.y),
                        (enemy.x, enemy.y)
                    ) < bullet.radius + enemy.radius:

                        enemy.hp -= bullet.damage
                        ai_companion.bullets.remove(bullet)

                        if enemy.hp <= 0:
                            score += 20
                            player.xp += 20

                            create_particles(
                                enemy.x, enemy.y,
                                enemy.color, 16
                            )

                            drop_chance = 0.50
                            if enemy.kind == "tank":
                                drop_chance = 0.50

                            if random.random() < drop_chance:
                                ability_drops.append(
                                    AbilityDrop(enemy.x, enemy.y)
                                )

                            enemies.remove(enemy)
                            play_sound("enemy_down")

                        break

    # Player bullet collisions
    for bullet in bullets[:]:
        if bullet not in bullets:
            continue

        for enemy in enemies[:]:
            if distance(
                (bullet.x, bullet.y),
                (enemy.x, enemy.y)
            ) < bullet.radius + enemy.radius:

                enemy.hp -= bullet.damage
                bullets.remove(bullet)

                if enemy.hp <= 0:
                    score += 20
                    player.xp += 20

                    create_particles(
                        enemy.x, enemy.y,
                        enemy.color, 16
                    )

                    drop_chance = 0.50
                    if enemy.kind == "tank":
                        drop_chance = 0.50

                    if random.random() < drop_chance:
                        ability_drops.append(
                            AbilityDrop(enemy.x, enemy.y)
                        )

                    enemies.remove(enemy)
                    play_sound("enemy_down")

                break

    # Boss
    if boss is not None:
        boss.update(player, enemy_bullets)

        for bullet in bullets[:]:
            if distance(
                (bullet.x, bullet.y),
                (boss.x, boss.y)
            ) < bullet.radius + boss.radius:

                boss.hp -= bullet.damage
                bullets.remove(bullet)

                if boss.hp <= 0:
                    score += 500
                    player.xp += 150

                    create_particles(
                        boss.x, boss.y, GOLD, 70
                    )

                    boss = None

                break

        if boss is not None:
            if distance(
                (boss.x, boss.y),
                (player.x, player.y)
            ) < boss.radius + player.radius:
                player.hit(boss.damage)

    # Enemy bullets
    for bullet in enemy_bullets[:]:
        bullet.update()

        if bullet.outside():
            enemy_bullets.remove(bullet)
            continue

        if distance(
            (bullet.x, bullet.y),
            (player.x, player.y)
        ) < bullet.radius + player.radius:

            player.hit(bullet.damage)
            enemy_bullets.remove(bullet)

    # Ability drops
    for drop in ability_drops[:]:
        drop.update()

        if drop.life <= 0:
            ability_drops.remove(drop)
            continue

        if distance(
            (drop.x, drop.y),
            (player.x, player.y)
        ) < 35:

            if player.collect_ability(drop.ability):
                ability_drops.remove(drop)

    # Level up
    check_level_up()

    if player.hp <= 0:
        finish_game()
        return

    # Wave completed
    if (
        game_state == "playing"
        and boss is None
        and not enemies
        and wave_spawned >= wave_total
    ):
        wave += 1
        start_wave()


# --------------------------------------------------
# DRAW GAME
# --------------------------------------------------

def draw_game():
    draw_background()

    for drop in ability_drops:
        drop.draw()

    for bullet in bullets:
        bullet.draw()

    for bullet in enemy_bullets:
        bullet.draw()

    for enemy in enemies:
        enemy.draw()

    if boss is not None:
        boss.draw()

    if ai_companion is not None:
        ai_companion.draw()
    player.draw()

    draw_particles()
    draw_hud()


# --------------------------------------------------
# MENUS
# --------------------------------------------------

def button(text, rect, mouse, color=BLUE):
    hovered = rect.collidepoint(mouse)

    current = tuple(
        min(255, int(c * (1.2 if hovered else 1)))
        for c in color
    )

    pygame.draw.rect(
        screen, current, rect, border_radius=12
    )

    pygame.draw.rect(
        screen, WHITE, rect, 2, border_radius=12
    )

    draw_text(
        text, FONT, WHITE,
        rect.centerx, rect.centery
    )

    return hovered


def draw_menu():
    screen.fill((34, 36, 39))

    for x, y, radius, shade in rock_details[:300]:
        pygame.draw.circle(
            screen,
            (shade, shade + 1, shade + 2),
            (x % WIDTH, y % HEIGHT),
            radius
        )

    draw_text(
        "آخرین سنگر", HUGE, GOLD,
        WIDTH // 2, 155
    )

    draw_text(
        "تنها امید بازماندگان، تو هستی",
        FONT, WHITE, WIDTH // 2, 225
    )

    mouse = pygame.mouse.get_pos()

    start_rect = pygame.Rect(
        WIDTH // 2 - 150, 320, 300, 65
    )

    quit_rect = pygame.Rect(
        WIDTH // 2 - 150, 410, 300, 65
    )

    button("شروع بازی", start_rect, mouse, BLUE)
    button("خروج", quit_rect, mouse, RED)

    draw_text(
        f"بهترین امتیاز: {best_score}",
        FONT, GOLD, WIDTH // 2, 530
    )

    draw_text(
        "حرکت: WASD | شلیک: موس | جهش: Space",
        SMALL, WHITE, WIDTH // 2, 610
    )

    draw_text(
        "انتخاب توانایی: Tab | استفاده: Q",
        SMALL, WHITE, WIDTH // 2, 645
    )

    return start_rect, quit_rect


def draw_pause():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    draw_text(
        "بازی متوقف شد", BIG, GOLD,
        WIDTH // 2, 250
    )

    draw_text(
        "برای ادامه، کلید Escape را بزن",
        FONT, WHITE, WIDTH // 2, 340
    )

    draw_text(
        "برای بازگشت به منو، کلید M را بزن",
        SMALL, WHITE, WIDTH // 2, 405
    )


def draw_upgrade():
    draw_background()

    draw_text(
        "ارتقای قهرمان", BIG, GOLD,
        WIDTH // 2, 110
    )

    draw_text(
        "یکی از قدرت‌های زیر را انتخاب کن",
        FONT, WHITE, WIDTH // 2, 180
    )

    mouse = pygame.mouse.get_pos()
    cards = []

    for i, upgrade in enumerate(upgrade_choices):
        rect = pygame.Rect(
            65 + i * 340, 270, 300, 230
        )

        cards.append(rect)

        hovered = rect.collidepoint(mouse)

        panel(
            rect,
            (38, 48, 72) if hovered else PANEL,
            GOLD if hovered else BLUE
        )

        draw_text(
            str(i + 1), BIG, GOLD,
            rect.centerx, rect.y + 45
        )

        draw_text(
            upgrade["name"], FONT, WHITE,
            rect.centerx, rect.y + 100
        )

        draw_text(
            upgrade["description"], SMALL, WHITE,
            rect.centerx, rect.y + 155
        )

    return cards


def draw_gameover():
    draw_background()

    draw_text(
        "پایان بازی", HUGE, RED,
        WIDTH // 2, 190
    )

    draw_text(
        f"امتیاز نهایی: {score}",
        BIG, GOLD, WIDTH // 2, 300
    )

    draw_text(
        f"بهترین امتیاز: {best_score}",
        FONT, WHITE, WIDTH // 2, 370
    )

    mouse = pygame.mouse.get_pos()

    restart_rect = pygame.Rect(
        WIDTH // 2 - 150, 450, 300, 65
    )

    button("شروع دوباره", restart_rect, mouse, BLUE)

    return restart_rect


# --------------------------------------------------
# MAIN LOOP
# --------------------------------------------------

running = True

while running:
    clock.tick(FPS)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:

                if game_state == "playing":
                    game_state = "paused"

                elif game_state == "paused":
                    game_state = "playing"

            if event.key == pygame.K_SPACE:
                if game_state == "playing":
                    player.dash()

            if event.key == pygame.K_q:
                if game_state == "playing":
                    player.use_ability()

            if event.key == pygame.K_TAB:
                if game_state == "playing" and player.abilities:
                    player.selected_ability = (
                        player.selected_ability + 1
                    ) % len(player.abilities)

            if event.key == pygame.K_m:
                if game_state == "paused":
                    game_state = "menu"

            if event.key == pygame.K_RETURN:

                if game_state == "menu":
                    start_game()

                elif game_state == "gameover":
                    start_game()

            if game_state == "upgrade":
                if event.key in (
                    pygame.K_1,
                    pygame.K_2,
                    pygame.K_3
                ):
                    index = event.key - pygame.K_1

                    if index < len(upgrade_choices):
                        upgrade_choices[index]["apply"]()
                        game_state = "playing"

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:

                mouse = event.pos

                if game_state == "menu":
                    start_rect = pygame.Rect(
                        WIDTH // 2 - 150, 320, 300, 65
                    )

                    quit_rect = pygame.Rect(
                        WIDTH // 2 - 150, 410, 300, 65
                    )

                    if start_rect.collidepoint(mouse):
                        start_game()

                    elif quit_rect.collidepoint(mouse):
                        running = False

                elif game_state == "upgrade":
                    cards = [
                        pygame.Rect(
                            65 + i * 340, 270, 300, 230
                        )
                        for i in range(3)
                    ]

                    for i, rect in enumerate(cards):
                        if rect.collidepoint(mouse):
                            upgrade_choices[i]["apply"]()
                            game_state = "playing"
                            break

                elif game_state == "gameover":
                    restart_rect = pygame.Rect(
                        WIDTH // 2 - 150,
                        450, 300, 65
                    )

                    if restart_rect.collidepoint(mouse):
                        start_game()

    # Update
    if game_state == "playing":
        update_game()

    if game_state in (
        "playing", "paused", "upgrade", "gameover"
    ):
        update_particles()

    # Render
    if game_state == "menu":
        start_rect, quit_rect = draw_menu()

    elif game_state == "playing":
        draw_game()

    elif game_state == "paused":
        draw_game()
        draw_pause()

    elif game_state == "upgrade":
        draw_upgrade()

    elif game_state == "gameover":
        draw_gameover()

    pygame.display.flip()

pygame.quit()
