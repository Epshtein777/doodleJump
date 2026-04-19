# main.py
# Core game engine: menu, input collection, gameplay loop, game-over screen.
# Run with:  python main.py

import sys
import math
import random

import pygame

from settings import *
from sprites  import Player, Platform, Spring, Fan, Jetpack
from leaderboard import load_scores, save_score, get_personal_best
from sounds import SoundManager


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def draw_text(surface, text, size, x, y, color=BLACK,
              align="center", font_name=None):
    font = pygame.font.SysFont(font_name or "segoeui", size, bold=False)
    surf = font.render(text, True, color)
    rect = surf.get_rect()
    if align == "center":
        rect.centerx = x
        rect.centery  = y
    elif align == "left":
        rect.left = x
        rect.centery = y
    else:
        rect.right = x
        rect.centery = y
    surface.blit(surf, rect)
    return rect


def draw_bold(surface, text, size, x, y, color=BLACK, align="center"):
    font = pygame.font.SysFont("segoeui", size, bold=True)
    surf = font.render(text, True, color)
    rect = surf.get_rect()
    if align == "center":
        rect.centerx = x
        rect.centery  = y
    elif align == "left":
        rect.left = x
        rect.centery = y
    else:
        rect.right = x
        rect.centery = y
    surface.blit(surf, rect)
    return rect


def draw_sky(surface):
    for y in range(SCREEN_HEIGHT):
        t = y / SCREEN_HEIGHT
        r = int(SKY_TOP[0] * (1 - t) + SKY_BOT[0] * t)
        g = int(SKY_TOP[1] * (1 - t) + SKY_BOT[1] * t)
        b = int(SKY_TOP[2] * (1 - t) + SKY_BOT[2] * t)
        pygame.draw.line(surface, (r, g, b), (0, y), (SCREEN_WIDTH, y))


def draw_panel(surface, rect, alpha=210):
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    panel.fill((20, 20, 50, alpha))
    pygame.draw.rect(panel, (80, 130, 255, 80),
                     panel.get_rect(), width=2, border_radius=14)
    surface.blit(panel, rect.topleft)


def make_button(surface, text, rect, hover=False):
    col  = (100, 180, 255) if hover else (60, 120, 200)
    bord = (180, 220, 255) if hover else (80, 140, 240)
    pygame.draw.rect(surface, col,  rect, border_radius=10)
    pygame.draw.rect(surface, bord, rect, width=2, border_radius=10)
    draw_bold(surface, text, 22, rect.centerx, rect.centery, WHITE)
    return hover


# ---------------------------------------------------------------------------
# Platform / power-up generation
# ---------------------------------------------------------------------------

def _spawn_powerup(plat: Platform) -> pygame.sprite.Sprite | None:
    r = random.random()
    cx = plat.rect.centerx
    y  = plat.rect.top
    if r < JETPACK_CHANCE:
        return Jetpack(cx, y)
    if r < JETPACK_CHANCE + FAN_CHANCE:
        return Fan(cx, y)
    if r < JETPACK_CHANCE + FAN_CHANCE + SPRING_CHANCE:
        return Spring(cx, y)
    return None


def generate_platforms(start_y: int, count: int,
                       all_plats: pygame.sprite.Group,
                       all_powerups: pygame.sprite.Group,
                       is_start: bool = False):
    y = start_y
    for _ in range(count):
        x    = random.randint(0, SCREEN_WIDTH - PLATFORM_WIDTH)
        gap  = random.randint(MIN_GAP, MAX_GAP)
        y   -= gap

        kind = "normal"
        if not is_start and random.random() < BREAKABLE_CHANCE:
            kind = "breakable"

        plat = Platform(x, y, kind)
        all_plats.add(plat)

        if kind == "normal":
            pu = _spawn_powerup(plat)
            if pu:
                all_powerups.add(pu)


# ---------------------------------------------------------------------------
# Game state
# ---------------------------------------------------------------------------

class Game:
    """Encapsulates the entire game lifecycle."""

    def __init__(self):
        pygame.init()
        # НЕ вызываем pygame.mixer.init() здесь — SoundManager сам инициализирует микшер
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock  = pygame.time.Clock()

        # Sky gradient surface (pre-rendered once)
        self._sky = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        draw_sky(self._sky)

        # Volumes (used by slider UI and passed to SoundManager)
        self.music_vol = 0.5
        self.sfx_vol   = 0.7

        # *** ИСПРАВЛЕНИЕ: создаём SoundManager ***
        self.sounds = SoundManager(music_vol=self.music_vol, sfx_vol=self.sfx_vol)

        # Persistent state
        self.nickname = "Player"
        self.running  = True

    # ------------------------------------------------------------------
    # Main run loop
    # ------------------------------------------------------------------

    def run(self):
        while self.running:
            state = self._menu()
            if state == "quit":
                break
            if state == "start":
                result = self._nickname_screen()
                if result is not None:
                    self._gameplay()

    # ------------------------------------------------------------------
    # Menu
    # ------------------------------------------------------------------

    def _menu(self) -> str:
        btn_w, btn_h = 200, 48
        cx = SCREEN_WIDTH // 2

        btn_start    = pygame.Rect(cx - btn_w // 2, 300, btn_w, btn_h)
        btn_settings = pygame.Rect(cx - btn_w // 2, 370, btn_w, btn_h)
        btn_exit     = pygame.Rect(cx - btn_w // 2, 440, btn_w, btn_h)

        in_settings = False
        slider_rect = pygame.Rect(cx - 100, 340, 200, 10)
        slider_sfx  = pygame.Rect(cx - 100, 400, 200, 10)

        anim_t = 0.0

        # Запускаем фоновую музыку в меню
        self.sounds.play_background()

        while True:
            dt = self.clock.tick(FPS) / 1000.0
            anim_t += dt
            mx, my = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if in_settings:
                        in_settings = False
                    else:
                        return "quit"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if not in_settings:
                        if btn_start.collidepoint(mx, my):
                            return "start"
                        if btn_settings.collidepoint(mx, my):
                            in_settings = True
                        if btn_exit.collidepoint(mx, my):
                            return "quit"
                    else:
                        if my > 460:
                            in_settings = False
                if event.type == pygame.MOUSEMOTION and event.buttons[0]:
                    if in_settings:
                        if slider_rect.inflate(0, 20).collidepoint(mx, my):
                            rel = max(0, min(1, (mx - slider_rect.x) / slider_rect.w))
                            self.music_vol = rel
                            # *** ИСПРАВЛЕНИЕ: обновляем громкость в реальном времени ***
                            self.sounds.set_music_volume(self.music_vol)
                        if slider_sfx.inflate(0, 20).collidepoint(mx, my):
                            rel = max(0, min(1, (mx - slider_sfx.x) / slider_sfx.w))
                            self.sfx_vol = rel
                            # *** ИСПРАВЛЕНИЕ: обновляем громкость в реальном времени ***
                            self.sounds.set_sfx_volume(self.sfx_vol)

            # --- Draw ---
            self.screen.blit(self._sky, (0, 0))

            for i in range(6):
                phase = math.sin(anim_t * 0.8 + i * 1.1)
                bx = 30 + i * 75
                by = int(500 + phase * 12)
                col = GREEN if i % 2 == 0 else (100, 80, 50)
                pygame.draw.rect(self.screen, col,
                                 pygame.Rect(bx, by, 60, 12), border_radius=6)

            bob = int(math.sin(anim_t * 1.5) * 6)
            draw_bold(self.screen, "🐸 DOODLE JUMP", 46,
                      cx, 160 + bob, color=(40, 120, 60))
            draw_bold(self.screen, "DOODLE JUMP", 46,
                      cx + 1, 161 + bob, color=(30, 90, 50))
            draw_text(self.screen, "Hop to the top!", 20,
                      cx, 220, color=DARK_GRAY)

            if not in_settings:
                make_button(self.screen, "▶  Start",
                            btn_start,   btn_start.collidepoint(mx, my))
                make_button(self.screen, "⚙  Settings",
                            btn_settings, btn_settings.collidepoint(mx, my))
                make_button(self.screen, "✕  Exit",
                            btn_exit,    btn_exit.collidepoint(mx, my))
            else:
                draw_panel(self.screen, pygame.Rect(cx - 130, 270, 260, 220))
                draw_bold(self.screen, "Settings", 28, cx, 300, WHITE)

                draw_text(self.screen, "Music Volume", 18, cx, 330, GRAY)
                self._draw_slider(slider_rect, self.music_vol)

                draw_text(self.screen, "SFX Volume", 18, cx, 385, GRAY)
                self._draw_slider(slider_sfx, self.sfx_vol)

                draw_text(self.screen, "Press  ESC  to go back", 16,
                          cx, 465, GRAY)

            scores = load_scores()
            if scores:
                draw_text(self.screen, f"🏆  Best: {scores[0]['nickname']}  "
                          f"{scores[0]['score']} pts",
                          16, cx, SCREEN_HEIGHT - 24, DARK_GRAY)

            pygame.display.flip()

    def _draw_slider(self, rect: pygame.Rect, value: float):
        pygame.draw.rect(self.screen, DARK_GRAY, rect, border_radius=5)
        fill = rect.copy()
        fill.width = int(rect.width * value)
        pygame.draw.rect(self.screen, ACCENT, fill, border_radius=5)
        knob_x = rect.x + int(rect.width * value)
        pygame.draw.circle(self.screen, WHITE, (knob_x, rect.centery), 8)

    # ------------------------------------------------------------------
    # Nickname screen
    # ------------------------------------------------------------------

    def _nickname_screen(self) -> str | None:
        name    = ""
        cx      = SCREEN_WIDTH // 2
        box     = pygame.Rect(cx - 130, 310, 260, 48)
        btn_ok  = pygame.Rect(cx - 80, 390, 160, 44)
        cursor_vis = True
        cursor_t   = 0.0

        while True:
            dt = self.clock.tick(FPS) / 1000.0
            cursor_t += dt
            if cursor_t > 0.5:
                cursor_vis = not cursor_vis
                cursor_t   = 0.0
            mx, my = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return None
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return None
                    elif event.key == pygame.K_RETURN:
                        self.nickname = name.strip() or "Player"
                        return self.nickname
                    elif event.key == pygame.K_BACKSPACE:
                        name = name[:-1]
                    else:
                        if len(name) < 16 and event.unicode.isprintable():
                            name += event.unicode
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if btn_ok.collidepoint(mx, my):
                        self.nickname = name.strip() or "Player"
                        return self.nickname

            self.screen.blit(self._sky, (0, 0))
            draw_panel(self.screen, pygame.Rect(cx - 150, 230, 300, 240))
            draw_bold(self.screen, "Enter Nickname", 26, cx, 265, WHITE)
            draw_text(self.screen, "Your name will appear on the leaderboard.",
                      15, cx, 295, GRAY)

            pygame.draw.rect(self.screen, WHITE, box, border_radius=8)
            pygame.draw.rect(self.screen, ACCENT, box, width=2, border_radius=8)
            display = name + ("|" if cursor_vis else " ")
            draw_text(self.screen, display, 22, box.centerx,
                      box.centery, BLACK)

            make_button(self.screen, "Let's Jump! 🐸",
                        btn_ok, btn_ok.collidepoint(mx, my))
            pygame.display.flip()

    # ------------------------------------------------------------------
    # Gameplay
    # ------------------------------------------------------------------

    def _gameplay(self):
        """Main gameplay loop. Ends when the player falls off the bottom."""

        # --- Sprite groups ---
        all_sprites = pygame.sprite.Group()
        platforms   = pygame.sprite.Group()
        powerups    = pygame.sprite.Group()

        # --- Player setup ---
        player = Player()
        player.rect.centerx = SCREEN_WIDTH // 2
        all_sprites.add(player)

        # --- Generate starting platforms ---
        start_plat = Platform(SCREEN_WIDTH // 2 - PLATFORM_WIDTH // 2,
                              SCREEN_HEIGHT - 100, "normal")
        platforms.add(start_plat)
        all_sprites.add(start_plat)
        player.rect.bottom = start_plat.rect.top

        generate_platforms(SCREEN_HEIGHT - 100, PLATFORM_COUNT,
                           platforms, powerups, is_start=True)
        for pu in powerups:
            all_sprites.add(pu)

        # --- Camera & scoring ---
        camera_y      = 0
        max_height_px = 0
        personal_best = get_personal_best(self.nickname)

        # *** ИСПРАВЛЕНИЕ: запускаем музыку при старте геймплея ***
        self.sounds.play_background()

        # Отслеживаем предыдущее состояние powerup чтобы реагировать на изменения
        prev_powerup = ""

        while True:
            dt = self.clock.tick(FPS) / 1000.0

            # -- Events --
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.sounds.stop_all()
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.sounds.stop_all()
                    self.sounds.play_background()   # музыка снова в меню
                    return

            keys = pygame.key.get_pressed()

            # -- Update player --
            player.update(dt, keys)

            # -- Camera scroll --
            scroll = 0
            if player.rect.top < SCREEN_HEIGHT // 3:
                scroll           = SCREEN_HEIGHT // 3 - player.rect.top
                player.rect.top  = SCREEN_HEIGHT // 3
                camera_y        += scroll
                max_height_px    = max(max_height_px, camera_y)

                for spr in platforms:
                    spr.rect.y += scroll
                for spr in powerups:
                    spr.rect.y += scroll

            # -- Platform collisions (only while falling) --
            if player.vy > 0 and not player.powerup_active:
                for plat in pygame.sprite.spritecollide(player, platforms, False):
                    if player.rect.bottom <= plat.rect.top + 16:
                        if plat.kind == "breakable":
                            plat.trigger_break()
                            # *** ИСПРАВЛЕНИЕ: звук разрушения платформы ***
                            self.sounds.play_break()
                        else:
                            player.jump()
                            # *** ИСПРАВЛЕНИЕ: звук прыжка ***
                            self.sounds.play_jump()

            # -- Power-up collisions --
            for pu in pygame.sprite.spritecollide(player, powerups, True):
                if pu.kind == "spring":
                    player.jump(SPRING_FORCE)
                    # *** ИСПРАВЛЕНИЕ: звук пружины ***
                    self.sounds.play_spring()
                else:
                    player.activate_powerup(pu.kind)

            # *** ИСПРАВЛЕНИЕ: управление звуками jetpack/fan при их активации/деактивации ***
            current_powerup = player.powerup_active
            if current_powerup != prev_powerup:
                # Останавливаем предыдущие looping-звуки
                if prev_powerup == "jetpack":
                    self.sounds.stop_jetpack()
                elif prev_powerup == "fan":
                    self.sounds.stop_fan()

                # Запускаем новые
                if current_powerup == "jetpack":
                    self.sounds.start_jetpack()
                elif current_powerup == "fan":
                    self.sounds.start_fan()

                prev_powerup = current_powerup

            # -- Update platforms --
            platforms.update(dt)
            powerups.update(dt)

            # -- Cull off-screen platforms & spawn new ones --
            for plat in list(platforms):
                if plat.rect.top > SCREEN_HEIGHT + 50:
                    plat.kill()

            while len(platforms) < PLATFORM_COUNT + 2:
                top_y = min(p.rect.top for p in platforms) if platforms else 0
                generate_platforms(top_y, 3, platforms, powerups)
                for pu in powerups:
                    if pu not in all_sprites:
                        all_sprites.add(pu)
                for p in platforms:
                    if p not in all_sprites:
                        all_sprites.add(p)

            # -- Death check --
            if player.rect.top > SCREEN_HEIGHT + 20:
                # *** ИСПРАВЛЕНИЕ: останавливаем все звуки при смерти ***
                self.sounds.stop_all()
                score = int(max_height_px / SCORE_SCALE)
                updated = save_score(self.nickname, score)
                self._game_over(score, updated)
                return

            # -- Draw --
            self.screen.blit(self._sky, (0, 0))
            self._draw_clouds(camera_y)

            platforms.draw(self.screen)
            for pu in powerups:
                self.screen.blit(pu.image, pu.rect)
            self.screen.blit(player.image, player.rect)

            score = int(max_height_px / SCORE_SCALE)
            self._draw_hud(score, personal_best, player)

            pygame.display.flip()

    def _draw_clouds(self, camera_y: int):
        cloud_positions = [
            (80,  180, 50, 22),
            (280, 120, 60, 24),
            (160, 350, 45, 18),
            (360, 280, 55, 20),
            (40,  500, 70, 28),
        ]
        for (bx, by, w, h) in cloud_positions:
            scroll_y = (by - (camera_y * 0.3) % SCREEN_HEIGHT) % SCREEN_HEIGHT
            for cx_off, cy_off, r in [(0, 0, h // 2),
                                       (w // 4, -h // 4, h // 3),
                                       (w // 2, 0, h // 2),
                                       (3 * w // 4, -h // 4, h // 3)]:
                pygame.draw.circle(self.screen,
                                   (230, 240, 255),
                                   (bx + cx_off, int(scroll_y) + cy_off),
                                   r)

    def _draw_hud(self, score: int, personal_best: int, player: Player):
        cx = SCREEN_WIDTH // 2

        pill = pygame.Rect(cx - 70, 10, 140, 36)
        draw_panel(self.screen, pill, alpha=170)
        draw_bold(self.screen, f"⬆  {score}", 22, cx, 28, GOLD)

        pb_text = f"PB: {max(personal_best, score)}"
        draw_text(self.screen, pb_text, 15, 10, 20, DARK_GRAY, align="left")

        if player.powerup_active:
            duration = (FAN_DURATION if player.powerup_active == "fan"
                        else JETPACK_DURATION)
            ratio = player.powerup_timer / duration
            color = FAN_COL if player.powerup_active == "fan" else JETPACK_COL
            bar_w = 120
            bar_rect = pygame.Rect(SCREEN_WIDTH - bar_w - 10, 10, bar_w, 16)
            pygame.draw.rect(self.screen, DARK_GRAY, bar_rect, border_radius=8)
            fill = bar_rect.copy()
            fill.width = int(bar_rect.width * ratio)
            pygame.draw.rect(self.screen, color, fill, border_radius=8)
            label = "FAN" if player.powerup_active == "fan" else "JETPACK"
            draw_text(self.screen, label, 12,
                      bar_rect.centerx, bar_rect.centery, WHITE)

        draw_text(self.screen, "← → Move   ESC Menu",
                  13, 10, SCREEN_HEIGHT - 14, DARK_GRAY, align="left")

    # ------------------------------------------------------------------
    # Game-over / leaderboard
    # ------------------------------------------------------------------

    def _game_over(self, score: int, leaderboard: list[dict]):
        cx    = SCREEN_WIDTH // 2
        btn_r = pygame.Rect(cx - 100, SCREEN_HEIGHT - 80, 200, 44)

        rank = next(
            (i + 1 for i, e in enumerate(leaderboard)
             if e["nickname"] == self.nickname and e["score"] == score),
            None
        )

        # *** ИСПРАВЛЕНИЕ: запускаем музыку на экране конца игры ***
        self.sounds.play_background()

        while True:
            self.clock.tick(FPS)
            mx, my = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN and event.key in (
                        pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                    return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if btn_r.collidepoint(mx, my):
                        return

            self.screen.blit(self._sky, (0, 0))
            draw_panel(self.screen, pygame.Rect(30, 20, SCREEN_WIDTH - 60,
                                                SCREEN_HEIGHT - 110))

            draw_bold(self.screen, "GAME OVER", 40, cx, 55, RED)
            draw_text(self.screen, f"{self.nickname}  —  {score} pts",
                      22, cx, 95, WHITE)
            if rank:
                medal = "🥇" if rank == 1 else ("🥈" if rank == 2 else
                                                "🥉" if rank == 3 else f"#{rank}")
                draw_text(self.screen, f"Rank: {medal}", 20, cx, 120, GOLD)

            draw_bold(self.screen, "🏆  Top 10 Leaderboard", 22, cx, 155, GOLD)

            row_y = 182
            for i, entry in enumerate(leaderboard[:10]):
                row_col = GOLD if i == 0 else (SILVER if i == 1 else
                           (BROWN if i == 2 else GRAY))
                bg_col  = (255, 220, 50, 40) if entry["nickname"] == self.nickname \
                           and entry["score"] == score else (255, 255, 255, 15)

                row_rect = pygame.Rect(45, row_y - 10, SCREEN_WIDTH - 90, 22)
                hl = pygame.Surface((row_rect.w, row_rect.h), pygame.SRCALPHA)
                hl.fill(bg_col)
                self.screen.blit(hl, row_rect.topleft)

                draw_text(self.screen,
                          f"{i+1:>2}.  {entry['nickname']:<14}  {entry['score']:>5} pts",
                          17, cx, row_y, row_col)
                row_y += 26

            make_button(self.screen, "▶  Play Again",
                        btn_r, btn_r.collidepoint(mx, my))
            pygame.display.flip()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    game = Game()
    game.run()
    pygame.quit()
    sys.exit()
