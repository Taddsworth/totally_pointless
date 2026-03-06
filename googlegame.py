import pygame
import random
import sys
import math
import configparser
import os

# --- 1. INITIALIZATION ---
pygame.init()
pygame.mixer.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 400
FPS = 60
CONFIG_FILE = "settings.cfg"

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 20, 60)
DARK_GRAY = (60, 60, 60)
GRAY = (200, 200, 200)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
PIE_CRUST = (210, 180, 140)
GREEN = (0, 200, 0)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Totally Pointless 3: The Spinoff")
clock = pygame.time.Clock()
font_large = pygame.font.SysFont("georgia", 50)
font_small = pygame.font.SysFont("arial", 20)

# --- 2. CONFIG & AUDIO ---
config = configparser.ConfigParser()
if not os.path.exists(CONFIG_FILE):
    config['Audio'] = {'music_volume': '75', 'sfx_volume': '50'}
    with open(CONFIG_FILE, 'w') as f:
        config.write(f)
else:
    config.read(CONFIG_FILE)


def get_vol(key):
    return int(config['Audio'][key]) / 100.0


shoot_sfx = hurt_sfx = boss_hit_sfx = death_sfx = boss_shoot_sfx = None
click_sfx = pie_sfx = launcher_sfx = win_sfx = None


def load_audio():
    global shoot_sfx, hurt_sfx, boss_hit_sfx, death_sfx, boss_shoot_sfx, click_sfx, pie_sfx, launcher_sfx, win_sfx
    m_vol = get_vol('music_volume')
    s_vol = get_vol('sfx_volume')

    # Updated to your new music file path
    if os.path.exists("music.wav"):
        pygame.mixer.music.load("music.wav")
        pygame.mixer.music.set_volume(m_vol)
        pygame.mixer.music.play(-1)

    files = {
        "shoot": "rocket.wav", "hurt": "hurt.wav", "boss_hit": "impact.wav",
        "death": "death.wav", "boss_shoot": "boss_shoot.wav", "click": "click.wav",
        "pie": "pie.wav", "launcher": "launcher.wav", "win": "win.wav"
    }

    def try_load(key):
        if os.path.exists(files[key]):
            s = pygame.mixer.Sound(files[key])
            s.set_volume(s_vol)
            return s
        return None

    shoot_sfx = try_load("shoot")
    hurt_sfx = try_load("hurt")
    boss_hit_sfx = try_load("boss_hit")
    death_sfx = try_load("death")
    boss_shoot_sfx = try_load("boss_shoot")
    click_sfx = try_load("click")
    pie_sfx = try_load("pie")
    launcher_sfx = try_load("launcher")
    win_sfx = try_load("win")


load_audio()


# --- 3. DRAWING HELPERS ---

def draw_button(text, x, y, w, h, inactive_color, active_color):
    mouse = pygame.mouse.get_pos()
    click = pygame.mouse.get_pressed()
    rect = pygame.Rect(x, y, w, h)
    hover = rect.collidepoint(mouse)
    pygame.draw.rect(screen, active_color if hover else inactive_color, rect)
    pygame.draw.rect(screen, BLACK, rect, 2)
    txt = font_small.render(text, True, BLACK)
    screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))
    if hover and click[0] == 1:
        if click_sfx: click_sfx.play()
        return True
    return False


def draw_plague_doctor(x, y, is_jumping, moving, dead, frame, armed):
    speed = 0.15
    # Calculate regular walking swing
    swing = math.sin(frame * speed) * 15 if moving and not dead else 0

    color = GREEN if armed else BLACK
    if dead: y += 40; swing = 0

    # 1. Torso/Cape
    start_p = (x + 20, y + 10 if not dead else y + 20)
    end_p = (x + 20 if not dead else x + 40, y + 30 if not dead else y + 20)
    pygame.draw.line(screen, color, start_p, end_p, 2)

    # 2. THE RESTORED LEGS/JUMP ANIMATION
    torso_btm = (x + 20, y + 30)
    if not dead:
        if is_jumping:
            # RESTORED: If jumping, legs are straight down/slightly pulled in
            # This 'hangs' the character. We remove horizontal offset (swing).
            pygame.draw.line(screen, color, torso_btm, (x + 13, y + 50), 2)  # Left leg
            pygame.draw.line(screen, color, torso_btm, (x + 27, y + 50), 2)  # Right leg
        else:
            # On the ground: normal swing or standing pose
            pygame.draw.line(screen, color, torso_btm, (x + 20 + swing, y + 50), 2)
            pygame.draw.line(screen, color, torso_btm, (x + 20 - swing, y + 50), 2)

    # 3. Head (remains unchanged)
    head_x, head_y = (x + 20 if not dead else x - 10, y - 2 if not dead else y + 20)
    pygame.draw.circle(screen, DARK_GRAY, (head_x, head_y), 10)
    beak = [(head_x + 5, head_y + 4), (head_x + 5, head_y - 6), (head_x + 25, head_y + 7)]
    pygame.draw.polygon(screen, DARK_GRAY, beak)
    pygame.draw.polygon(screen, color, beak, 1)


def draw_helicopter(x, y, frame, flash, enrage):
    # Boss flashes red/orange if enraged
    base_color = (255, 100, 0) if enrage and (frame % 20 < 10) else DARK_GRAY
    c = WHITE if flash > 0 else base_color
    pygame.draw.ellipse(screen, c, (x, y, 60, 30))
    pygame.draw.ellipse(screen, (100, 150, 255), (x + 35, y + 5, 20, 15))
    rotor_speed = 0.8 if enrage else 0.5
    rotor = math.sin(frame * rotor_speed) * 30
    pygame.draw.line(screen, BLACK, (x + 30 - rotor, y - 5), (x + 30 + rotor, y - 5), 2)


# --- 4. SCREENS ---

def splash_screen():
    for msg in ["Made with Google Gemini", "Red Garden Games Presents..."]:
        alpha, state, start_wait = 0, "in", 0
        while True:
            screen.fill(WHITE)
            txt = font_large.render(msg, True, BLACK)
            temp = txt.copy();
            temp.set_alpha(alpha)
            screen.blit(temp, (SCREEN_WIDTH // 2 - txt.get_width() // 2, SCREEN_HEIGHT // 2 - txt.get_height() // 2))
            if state == "in":
                alpha += 5
                if alpha >= 255: state, start_wait = "wait", pygame.time.get_ticks()
            elif state == "wait":
                if pygame.time.get_ticks() - start_wait > 1000: state = "out"
            elif state == "out":
                alpha -= 5
                if alpha <= 0: break
            for event in pygame.event.get():
                if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            pygame.display.flip();
            clock.tick(FPS)


def settings_menu():
    m_val, s_val = int(config['Audio']['music_volume']), int(config['Audio']['sfx_volume'])
    active_box, input_str = None, ""
    while True:
        screen.fill(WHITE)
        title = font_large.render("Settings", True, BLACK)
        screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 40))
        for i, (label, val) in enumerate([("Music", m_val), ("SFX", s_val)]):
            y = 150 + (i * 80)
            screen.blit(font_small.render(f"{label}:", True, BLACK), (120, y))
            pygame.draw.rect(screen, GRAY, (250, y + 10, 300, 10))
            pygame.draw.circle(screen, RED, (250 + (val * 3), y + 15), 10)
            box = pygame.Rect(580, y, 60, 30)
            pygame.draw.rect(screen, YELLOW if active_box == label else WHITE, box)
            pygame.draw.rect(screen, BLACK, box, 2)
            disp = input_str if active_box == label else str(val)
            screen.blit(font_small.render(disp, True, BLACK), (box.centerx - 10, box.centery - 5))
            if pygame.mouse.get_pressed()[0]:
                mouse = pygame.mouse.get_pos()
                if 250 <= mouse[0] <= 550 and y <= mouse[1] <= y + 30:
                    v = (mouse[0] - 250) // 3
                    if label == "Music":
                        m_val = v;
                        pygame.mixer.music.set_volume(m_val / 100.0)
                    else:
                        s_val = v
                        for sound in [shoot_sfx, hurt_sfx, boss_hit_sfx, death_sfx, boss_shoot_sfx, click_sfx, pie_sfx,
                                      launcher_sfx, win_sfx]:
                            if sound: sound.set_volume(s_val / 100.0)
        if draw_button("Main Menu", SCREEN_WIDTH // 2 - 60, 330, 120, 40, GRAY, DARK_GRAY):
            config['Audio'] = {'music_volume': str(m_val), 'sfx_volume': str(s_val)}
            with open(CONFIG_FILE, 'w') as f: config.write(f)
            pygame.time.delay(200)
            return
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and active_box:
                if event.key == pygame.K_RETURN:
                    try:
                        v = max(0, min(100, int(input_str)))
                        if active_box == "Music":
                            m_val = v; pygame.mixer.music.set_volume(v / 100.0)
                        else:
                            s_val = v
                            for sound in [shoot_sfx, hurt_sfx, boss_hit_sfx, death_sfx, boss_shoot_sfx, click_sfx,
                                          pie_sfx, launcher_sfx, win_sfx]:
                                if sound: sound.set_volume(s_val / 100.0)
                    except:
                        pass
                    active_box = None
                elif event.key == pygame.K_BACKSPACE:
                    input_str = input_str[:-1]
                elif event.unicode.isdigit():
                    input_str += event.unicode
        pygame.display.flip();
        clock.tick(FPS)


def main_menu():
    while True:
        screen.fill(WHITE)
        t = font_large.render("Totally Pointless 3, the spinoff", True, BLACK)
        screen.blit(t, (SCREEN_WIDTH // 2 - t.get_width() // 2, 80))
        if draw_button("PLAY", SCREEN_WIDTH // 2 - 60, 180, 120, 40, GRAY, GREEN): return "play"
        if draw_button("SETTINGS", SCREEN_WIDTH // 2 - 60, 240, 120, 40, GRAY, CYAN): settings_menu()
        if draw_button("EXIT", SCREEN_WIDTH // 2 - 60, 300, 120, 40, GRAY, RED): return "exit"
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
        pygame.display.flip();
        clock.tick(FPS)


# --- 5. GAME ENGINE ---

def game_loop():
    px, py, pvy, hp, inv, frame = 100, SCREEN_HEIGHT - 110, 0, 3, 0, 0
    jump, armed, h_hp, h_f, h_t = False, False, 5, 0, 0
    obs, bul, pies, lnc, rkt = [], [], [], [], []

    while True:
        screen.fill(WHITE)
        frame += 1
        if inv > 0: inv -= 1
        if h_f > 0: h_f -= 1

        # SPEED UP: Check if boss is enraged
        enraged = h_hp <= 2

        keys = pygame.key.get_pressed()
        moving = keys[pygame.K_LEFT] or keys[pygame.K_RIGHT]
        if keys[pygame.K_LEFT] and px > 0: px -= 5
        if keys[pygame.K_RIGHT] and px < SCREEN_WIDTH - 50: px += 5

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP and not jump: pvy = -15; jump = True
                if event.key == pygame.K_DOWN and armed:
                    rkt.append(pygame.Rect(px + 15, py, 10, 20));
                    armed = False
                    if shoot_sfx: shoot_sfx.play()

        pvy += 0.8;
        py += pvy
        if py + 60 >= SCREEN_HEIGHT - 50: py, jump = SCREEN_HEIGHT - 110, False
        prect = pygame.Rect(px, py, 40, 60)

        # BOSS MOVEMENT: Faster if enraged
        boss_speed = 0.04 if enraged else 0.02
        hx = (SCREEN_WIDTH // 2) + math.sin(frame * boss_speed) * 250
        hrect = pygame.Rect(hx - 20, 50, 80, 40);
        h_t += 1

        # BOSS SHOOTING: Faster cooldown if enraged
        shoot_threshold = 45 if enraged else 90
        if (shoot_threshold - 30) < h_t < shoot_threshold and frame % 4 != 0:
            pygame.draw.line(screen, RED, (hx + 30, 80), (px + 20, py + 25), 1)

        if h_t >= shoot_threshold:
            dx, dy = (px + 20) - (hx + 30), (py + 25) - 80;
            d = math.hypot(dx, dy)
            if d != 0:
                bul.append({'r': pygame.Rect(hx + 30, 80, 10, 10), 'vx': (dx / d) * 12, 'vy': (dy / d) * 12})
                if boss_shoot_sfx: boss_shoot_sfx.play()
            h_t = 0

        if frame % 80 == 0:
            obs.append(pygame.Rect(SCREEN_WIDTH, SCREEN_HEIGHT - 80, 30, 30))
            if random.random() < 0.2: pies.append(pygame.Rect(SCREEN_WIDTH + 60, SCREEN_HEIGHT - 75, 30, 20))
            if random.random() < 0.1: lnc.append(pygame.Rect(SCREEN_WIDTH + 120, SCREEN_HEIGHT - 70, 30, 15))

        for r in rkt[:]:
            r.y -= 10
            if r.colliderect(hrect):
                h_hp -= 1;
                h_f = 10;
                rkt.remove(r)
                if boss_hit_sfx: boss_hit_sfx.play()
                if h_hp <= 0: return px, py, True
            elif r.bottom < 0:
                rkt.remove(r)

        for l in lnc[:]:
            l.x -= 7
            if prect.colliderect(l):
                armed = True;
                lnc.remove(l)
                if launcher_sfx: launcher_sfx.play()

        for b in bul[:]:
            b['r'].x += b['vx'];
            b['r'].y += b['vy']
            if prect.colliderect(b['r']) and inv == 0:
                hp -= 1;
                inv = 50
                if hp <= 0:
                    (death_sfx.play() if death_sfx else None); return px, py, False
                elif hurt_sfx:
                    hurt_sfx.play()
            if b['r'].right < 0 or b['r'].top > SCREEN_HEIGHT: bul.remove(b)

        for o in obs[:]:
            o.x -= 7
            if prect.colliderect(o) and inv == 0:
                hp -= 1;
                inv = 50
                if hp <= 0:
                    (death_sfx.play() if death_sfx else None); return px, py, False
                elif hurt_sfx:
                    hurt_sfx.play()
            if o.right < 0: obs.remove(o)

        for p in pies[:]:
            p.x -= 7
            if prect.colliderect(p):
                hp = min(3, hp + 1);
                pies.remove(p)
                if pie_sfx: pie_sfx.play()

        # Render Game
        pygame.draw.line(screen, BLACK, (0, SCREEN_HEIGHT - 50), (SCREEN_WIDTH, SCREEN_HEIGHT - 50), 4)
        for i in range(hp):
            pygame.draw.circle(screen, RED, (25 + (i * 30), 30), 7)
            pygame.draw.polygon(screen, RED,
                                [(25 + (i * 30) - 7, 32), (25 + (i * 30) + 17, 32), (25 + (i * 30) + 5, 45)])

        pygame.draw.rect(screen, GRAY, (SCREEN_WIDTH // 2 - 100, 20, 200, 15))
        pygame.draw.rect(screen, RED, (SCREEN_WIDTH // 2 - 100, 20, h_hp * 40, 15))

        for o in obs: pygame.draw.rect(screen, RED, o)
        for b in bul: pygame.draw.circle(screen, YELLOW, b['r'].center, 5)
        for p in pies: pygame.draw.ellipse(screen, PIE_CRUST, p)
        for l in lnc: pygame.draw.rect(screen, DARK_GRAY, l)
        for r in rkt: pygame.draw.rect(screen, BLACK, r)

        draw_helicopter(hx, 50, frame, h_f, enraged)
        if inv == 0 or frame % 4 != 0: draw_plague_doctor(px, py, jump, moving, False, frame, armed)
        pygame.display.flip();
        clock.tick(FPS)


def end_screen(lx, ly, win):
    start = pygame.time.get_ticks()
    alpha, title, color = 0, ("YOU DEFEATED" if win else "YOU DIED"), (CYAN if win else RED)
    if win and win_sfx: win_sfx.play()

    while True:
        elapsed = pygame.time.get_ticks() - start
        screen.fill(WHITE)
        pygame.draw.line(screen, BLACK, (0, SCREEN_HEIGHT - 50), (SCREEN_WIDTH, SCREEN_HEIGHT - 50), 4)
        if not win: draw_plague_doctor(lx, ly, False, False, True, 0, False)
        if alpha < 255: alpha += 4
        bar = pygame.Surface((SCREEN_WIDTH, 120));
        bar.set_alpha(int(alpha * 0.6));
        bar.fill(BLACK)
        screen.blit(bar, (0, 100))
        t_surf = font_large.render(title, True, color);
        t_surf.set_alpha(alpha)
        screen.blit(t_surf, (SCREEN_WIDTH // 2 - t_surf.get_width() // 2, 115))

        if elapsed > 3000:
            screen.blit(font_small.render("Press UP ARROW to Retry", True, BLACK), (SCREEN_WIDTH // 2 - 100, 230))
            if draw_button("Main Menu", SCREEN_WIDTH // 2 - 60, 280, 120, 40, GRAY, DARK_GRAY):
                pygame.time.delay(200)
                return "menu"
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_UP: return "retry"

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
        pygame.display.flip();
        clock.tick(FPS)


# --- 6. FINAL MAIN RUNNER ---
splash_screen()
program_running = True
while program_running:
    choice = main_menu()
    if choice == "play":
        in_session = True
        while in_session:
            lx, ly, win = game_loop()
            result = end_screen(lx, ly, win)
            if result == "menu": in_session = False
    elif choice == "exit":
        program_running = False

pygame.quit();
sys.exit()