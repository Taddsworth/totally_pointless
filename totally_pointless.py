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
SCREEN_HEIGHT = 500  # Total window height
FLOOR_Y = 400        # Where the player walks and objects spawn
FPS = 60

# This ensures the config file is saved next to the EXE, not inside the temp folder
if hasattr(sys, '_MEIPASS'):
    # Running as EXE
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Running as .py
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(BASE_DIR, "settings.cfg")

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


def get_asset_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


def load_audio():
    global shoot_sfx, hurt_sfx, boss_hit_sfx, death_sfx, boss_shoot_sfx, click_sfx, pie_sfx, launcher_sfx, win_sfx
    s_vol = get_vol('sfx_volume')

    files = {
        "shoot": "rocket.wav", "hurt": "hurt.wav", "boss_hit": "impact.wav",
        "death": "death.wav", "boss_shoot": "boss_shoot.wav", "click": "click.wav",
        "pie": "pie.wav", "launcher": "launcher.wav", "win": "win.wav"
    }

    def try_load(key):
        if os.path.exists(get_asset_path("assets/sounds/" + files[key])):
            s = pygame.mixer.Sound(get_asset_path("assets/sounds/" + files[key]))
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


def play_music():
    if os.path.exists(get_asset_path("assets/sounds/" + "music.wav")):
        try:
            # Check if music is already playing to avoid redundant loads
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.load(get_asset_path("assets/sounds/" + "music.wav"))
                pygame.mixer.music.set_volume(get_vol('music_volume'))
                pygame.mixer.music.play(-1)
        except pygame.error:
            print("Music system busy, skipping for this frame.")

def stop_music():
    try:
        pygame.mixer.music.stop()
        pygame.mixer.music.unload() # Releases the file handle
    except:
        pass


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


def draw_ui_tray():
    # Tray background
    tray_rect = pygame.Rect(0, FLOOR_Y, SCREEN_WIDTH, 100)
    pygame.draw.rect(screen, GRAY, tray_rect)

    controls = [
        ("ARROWS", "Move/Jump"),
        ("DOWN", "Fire Rocket"),
        ("PIE", "+1 HP"),
        ("LAUNCHER", "Arm Rocket")
    ]

    for i, (key, action) in enumerate(controls):
        x_pos = 40 + (i * 190)
        k_txt = font_small.render(key, True, RED)
        a_txt = font_small.render(f": {action}", True, BLACK)
        screen.blit(k_txt, (x_pos, FLOOR_Y + 40))
        screen.blit(a_txt, (x_pos + k_txt.get_width(), FLOOR_Y + 40))


def draw_plague_doctor(x, y, is_jumping, moving, dead, frame, armed):
    speed = 0.15
    swing = math.sin(frame * speed) * 15 if moving and not dead else 0
    color = GREEN if armed else BLACK
    if dead: y += 40; swing = 0

    # Torso
    pygame.draw.line(screen, color, (x + 20, y + 10 if not dead else y + 20),
                     (x + 20 if not dead else x + 40, y + 30 if not dead else y + 20), 2)

    # Legs / Jump Animation
    torso_btm = (x + 20, y + 30)
    if not dead:
        if is_jumping:
            pygame.draw.line(screen, color, torso_btm, (x + 13, y + 50), 2)
            pygame.draw.line(screen, color, torso_btm, (x + 27, y + 50), 2)
        else:
            pygame.draw.line(screen, color, torso_btm, (x + 20 + swing, y + 50), 2)
            pygame.draw.line(screen, color, torso_btm, (x + 20 - swing, y + 50), 2)

    # Head
    head_x, head_y = (x + 20 if not dead else x - 10, y - 2 if not dead else y + 20)
    pygame.draw.circle(screen, DARK_GRAY, (head_x, head_y), 10)
    beak = [(head_x + 5, head_y + 4), (head_x + 5, head_y - 6), (head_x + 25, head_y + 7)]
    pygame.draw.polygon(screen, DARK_GRAY, beak)
    pygame.draw.polygon(screen, color, beak, 1)


def draw_helicopter(x, y, frame, flash, enrage):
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


# --- 5. GAME ENGINE ---

def game_loop():
    play_music()

    # Core Player & Boss Variables
    px, py, pvy, hp, inv, frame = 100, SCREEN_HEIGHT - 110, 0, 3, 0, 0
    jump, armed, h_hp, h_f, h_t = False, False, 5, 0, 0
    h_angle = 0
    obs, bul, pies, lnc, rkt = [], [], [], [], []

    # Spawn Control Variables
    next_obs_tick = random.randint(40, 100)
    pie_pity = 0
    lnc_pity = 0
    pie_cooldown = 0
    lnc_cooldown = 0

    MAX_PITY = 8 * FPS  # 8 Seconds Max Wait
    MIN_SPAWN_GAP = 2 * FPS  # 2 Seconds Min Gap (Anti-Clutter)

    while True:
        screen.fill(WHITE)
        frame += 1
        pie_pity += 1
        lnc_pity += 1
        pie_cooldown += 1
        lnc_cooldown += 1

        if inv > 0: inv -= 1
        if h_f > 0: h_f -= 1

        enraged = h_hp <= 2
        keys = pygame.key.get_pressed()
        moving = keys[pygame.K_LEFT] or keys[pygame.K_RIGHT]

        # Player Movement
        if keys[pygame.K_LEFT] and px > 0: px -= 5
        if keys[pygame.K_RIGHT] and px < SCREEN_WIDTH - 50: px += 5

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP and not jump: pvy = -15; jump = True
                if event.key == pygame.K_DOWN and armed:
                    rkt.append(pygame.Rect(px + 15, py, 10, 20))
                    armed = False
                    if shoot_sfx: shoot_sfx.play()

        # Gravity and Ground Collision
        pvy += 0.8
        py += pvy
        if py + 60 >= FLOOR_Y:
            py, jump = FLOOR_Y - 60, False
        prect = pygame.Rect(px, py, 40, 60)

        # BOSS LOGIC: Continuous angle prevents teleporting
        boss_speed = 0.04 if enraged else 0.02
        h_angle += boss_speed
        hx = (SCREEN_WIDTH // 2) + math.sin(h_angle) * 250
        hrect = pygame.Rect(hx - 20, 50, 80, 40);
        h_t += 1

        # Boss Teasing/Shooting
        shoot_threshold = 45 if enraged else 90
        if (shoot_threshold - 30) < h_t < shoot_threshold and frame % 4 != 0:
            pygame.draw.line(screen, RED, (hx + 30, 80), (px + 20, py + 25), 1)

        if h_t >= shoot_threshold:
            dx, dy = (px + 20) - (hx + 30), (py + 25) - 80
            d = math.hypot(dx, dy)
            if d != 0:
                bul.append({'r': pygame.Rect(hx + 30, 80, 10, 10), 'vx': (dx / d) * 12, 'vy': (dy / d) * 12})
                if boss_shoot_sfx: boss_shoot_sfx.play()
            h_t = 0

        # --- RANDOMIZED SPAWNING LOGIC ---

        # 1. Random Obstacles
        # Obstacles (y = 400 - 30 = 370)
        if frame >= next_obs_tick:
            obs.append(pygame.Rect(SCREEN_WIDTH, FLOOR_Y - 30, 30, 30))
            next_obs_tick = frame + random.randint(40, 100)

        # Pies (y = 400 - 25 = 375)
        if (random.random() < 0.005 and pie_cooldown > MIN_SPAWN_GAP) or pie_pity >= MAX_PITY:
            spawn_x = SCREEN_WIDTH + random.randint(0, 150)
            pies.append(pygame.Rect(spawn_x, FLOOR_Y - 25, 30, 20))
            pie_pity = 0
            pie_cooldown = 0

        # Launchers (y = 400 - 20 = 380)
        if (random.random() < 0.003 and lnc_cooldown > MIN_SPAWN_GAP) or lnc_pity >= MAX_PITY:
            spawn_x = SCREEN_WIDTH + random.randint(0, 150)
            lnc.append(pygame.Rect(spawn_x, FLOOR_Y - 20, 30, 15))
            lnc_pity = 0
            lnc_cooldown = 0

        # --- COLLISION & OBJECT MOVEMENT ---

        for r in rkt[:]:
            r.y -= 10
            if r.colliderect(hrect):
                h_hp -= 1;
                h_f = 10;
                rkt.remove(r)
                if boss_hit_sfx: boss_hit_sfx.play()
                if h_hp <= 0: stop_music(); return px, py, True
            elif r.bottom < 0:
                rkt.remove(r)

        for l in lnc[:]:
            l.x -= 7
            if prect.colliderect(l):
                armed = True;
                lnc.remove(l)
                if launcher_sfx: launcher_sfx.play()
            elif l.right < 0:
                lnc.remove(l)

        for b in bul[:]:
            b['r'].x += b['vx'];
            b['r'].y += b['vy']
            if prect.colliderect(b['r']) and inv == 0:
                hp -= 1;
                inv = 50
                if hp <= 0:
                    stop_music(); (death_sfx.play() if death_sfx else None); return px, py, False
                elif hurt_sfx:
                    hurt_sfx.play()
            if b['r'].right < 0 or b['r'].top > SCREEN_HEIGHT: bul.remove(b)

        for o in obs[:]:
            o.x -= 7
            if prect.colliderect(o) and inv == 0:
                hp -= 1;
                inv = 50
                if hp <= 0:
                    stop_music(); (death_sfx.play() if death_sfx else None); return px, py, False
                elif hurt_sfx:
                    hurt_sfx.play()
            elif o.right < 0:
                obs.remove(o)

        for p in pies[:]:
            p.x -= 7
            if prect.colliderect(p):
                hp = min(3, hp + 1);
                pies.remove(p)
                if pie_sfx: pie_sfx.play()
            elif p.right < 0:
                pies.remove(p)

        # --- RENDERING ---

        # Draw Ground Line
        pygame.draw.line(screen, BLACK, (0, FLOOR_Y), (SCREEN_WIDTH, FLOOR_Y), 4)

        # Draw UI Tray (Starting at 400, extending 100px down)
        draw_ui_tray()

        # Proper Hearts (Health) - Using unique variable names to protect Helicopter
        for i in range(hp):
            life_x = 35 + (i * 35)
            life_y = 30
            pygame.draw.circle(screen, RED, (life_x - 4, life_y), 5)
            pygame.draw.circle(screen, RED, (life_x + 4, life_y), 5)
            pygame.draw.polygon(screen, RED,
                                [(life_x - 9, life_y + 1), (life_x + 9, life_y + 1), (life_x, life_y + 12)])

        # Boss HP Bar
        pygame.draw.rect(screen, GRAY, (SCREEN_WIDTH // 2 - 100, 20, 200, 15))
        pygame.draw.rect(screen, RED, (SCREEN_WIDTH // 2 - 100, 20, h_hp * 40, 15))

        # World Objects
        for o in obs: pygame.draw.rect(screen, RED, o)
        for b in bul: pygame.draw.circle(screen, YELLOW, b['r'].center, 5)
        for p in pies: pygame.draw.ellipse(screen, PIE_CRUST, p)
        for l in lnc: pygame.draw.rect(screen, DARK_GRAY, l)
        for r in rkt: pygame.draw.rect(screen, BLACK, r)

        # Boss & Player
        draw_helicopter(hx, 50, frame, h_f, enraged)
        if inv == 0 or frame % 4 != 0:
            draw_plague_doctor(px, py, jump, moving, False, frame, armed)

        pygame.display.flip()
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


def main_menu():
    # Only start music if it's not already playing
    if not pygame.mixer.music.get_busy():
        play_music()

    while True:
        screen.fill(WHITE)
        t = font_large.render("Totally Pointless 3, the spinoff", True, BLACK)
        screen.blit(t, (SCREEN_WIDTH // 2 - t.get_width() // 2, 80))

        if draw_button("PLAY", SCREEN_WIDTH // 2 - 60, 180, 120, 40, GRAY, GREEN):
            pygame.time.delay(150)  # Small delay to stabilize state transition
            return "play"
        if draw_button("SETTINGS", SCREEN_WIDTH // 2 - 60, 240, 120, 40, GRAY, CYAN):
            settings_menu()
        if draw_button("EXIT", SCREEN_WIDTH // 2 - 60, 300, 120, 40, GRAY, RED):
            return "exit"

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "exit"
        pygame.display.flip()
        clock.tick(FPS)


# --- 6. FINAL MAIN RUNNER ---
splash_screen()
program_running = True

while program_running:
    # Always clear events before entering a new menu state
    pygame.event.pump()

    choice = main_menu()

    if choice == "play":
        in_session = True
        while in_session:
            # game_loop handles its own play_music() call
            lx, ly, win = game_loop()

            # Show end screen
            result = end_screen(lx, ly, win)

            if result == "menu":
                stop_music()  # Ensure everything is quiet
                pygame.time.delay(100)  # Give the mixer a breath
                pygame.event.clear()  # Toss out any accidental double-clicks
                in_session = False
            elif result == "retry":
                stop_music()
                pygame.time.delay(100)
                pygame.event.clear()
                # Loop continues back to game_loop()

    elif choice == "exit":
        program_running = False

pygame.quit()
sys.exit()