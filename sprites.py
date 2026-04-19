# sprites.py
# All game sprites: Player, Platform variants, and Power-ups.
# Graphics are drawn with pygame.draw – no external assets required.

import pygame
import random
from settings import *


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _draw_rounded_rect(surface, color, rect, radius=6):
    """Draw a filled rounded rectangle."""
    pygame.draw.rect(surface, color, rect, border_radius=radius)


# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------

class Player(pygame.sprite.Sprite):
    """The controllable Doodle character.

    Physics:
      * Horizontal movement wraps around screen edges.
      * Gravity pulls the player down every frame.
      * Vertical collisions with platforms are checked only while falling
        (vy > 0).
      * Power-ups (spring / fan / jetpack) override the normal jump.
    """

    WIDTH  = 40
    HEIGHT = 50

    def __init__(self):
        super().__init__()
        self.image = self._build_image()
        self.rect  = self.image.get_rect()

        # Physics state
        self.vx: float = 0.0
        self.vy: float = 0.0

        # Power-up state
        self.powerup_active: str   = ""     # "fan" | "jetpack" | ""
        self.powerup_timer:  float = 0.0    # seconds remaining

        # Facing direction for sprite flip
        self._facing_right = True

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def _build_image(self) -> pygame.Surface:
        """Draw the player character programmatically."""
        surf = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)

        # Body (rounded rectangle)
        body_rect = pygame.Rect(2, 12, self.WIDTH - 4, self.HEIGHT - 14)
        _draw_rounded_rect(surf, PLAYER_BODY, body_rect, radius=10)

        # Head
        pygame.draw.ellipse(surf, PLAYER_BODY,
                            pygame.Rect(8, 0, self.WIDTH - 16, 22))

        # Eye (white + pupil)
        pygame.draw.ellipse(surf, WHITE, pygame.Rect(20, 5, 12, 10))
        pygame.draw.circle(surf, PLAYER_EYE, (28, 10), 4)
        pygame.draw.circle(surf, WHITE,      (29, 9),  1)  # highlight

        # Nose
        pygame.draw.ellipse(surf, (200, 140, 100), pygame.Rect(18, 13, 6, 4))

        # Legs
        pygame.draw.rect(surf, DARK_GREEN,
                         pygame.Rect(6, self.HEIGHT - 10, 10, 10), border_radius=4)
        pygame.draw.rect(surf, DARK_GREEN,
                         pygame.Rect(self.WIDTH - 16, self.HEIGHT - 10, 10, 10),
                         border_radius=4)
        return surf

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def jump(self, force: float = JUMP_FORCE):
        """Apply an upward velocity impulse."""
        self.vy = force

    def activate_powerup(self, kind: str):
        """Start a fan or jetpack power-up."""
        if kind == "fan":
            self.powerup_active = "fan"
            self.powerup_timer  = FAN_DURATION
        elif kind == "jetpack":
            self.powerup_active = "jetpack"
            self.powerup_timer  = JETPACK_DURATION

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float, keys):
        """Update physics and position.

        Args:
            dt:   Delta time in seconds.
            keys: pygame key state (from pygame.key.get_pressed()).
        """
        # --- Horizontal ---
        if keys[pygame.K_LEFT]:
            self.vx = -MOVE_SPEED
            self._facing_right = False
        elif keys[pygame.K_RIGHT]:
            self.vx = MOVE_SPEED
            self._facing_right = True
        else:
            self.vx = 0

        self.rect.x += int(self.vx)

        # Wrap horizontally
        if self.rect.right < 0:
            self.rect.left = SCREEN_WIDTH
        elif self.rect.left > SCREEN_WIDTH:
            self.rect.right = 0

        # --- Power-up logic ---
        if self.powerup_active:
            self.powerup_timer -= dt
            if self.powerup_timer <= 0:
                self.powerup_active = ""
            else:
                force = FAN_FORCE if self.powerup_active == "fan" else JETPACK_FORCE
                self.vy += force  # continuous upward thrust

        # --- Gravity ---
        self.vy += GRAVITY
        self.vy  = min(self.vy, 20)   # terminal velocity cap

        self.rect.y += int(self.vy)

        # --- Flip sprite to face movement direction ---
        if not self._facing_right:
            self.image = pygame.transform.flip(self._build_image(), True, False)
        else:
            self.image = self._build_image()

        # Draw jetpack/fan effect on top of base image
        if self.powerup_active:
            self._draw_powerup_effect()

    def _draw_powerup_effect(self):
        """Overlay a simple visual indicator for active power-up."""
        effect_surf = self.image.copy()
        color = JETPACK_COL if self.powerup_active == "jetpack" else FAN_COL
        # Flame / wind streaks beneath player
        for i in range(3):
            x = 8 + i * 12
            pygame.draw.line(effect_surf, color,
                             (x, self.HEIGHT - 5),
                             (x - 2 + random.randint(0, 4), self.HEIGHT + 8), 3)
        self.image = effect_surf


# ---------------------------------------------------------------------------
# Platforms
# ---------------------------------------------------------------------------

class Platform(pygame.sprite.Sprite):
    """A solid platform the player can land on."""

    def __init__(self, x: int, y: int, kind: str = "normal"):
        """
        Args:
            kind: "normal" (green, static) or "breakable" (brown, crumbles).
        """
        super().__init__()
        self.kind   = kind
        self.broken = False        # True after a breakable platform is hit
        self._break_anim = 0       # frames remaining in break animation

        self.image = self._build_image()
        self.rect  = self.image.get_rect(topleft=(x, y))

    # ------------------------------------------------------------------

    def _build_image(self) -> pygame.Surface:
        surf = pygame.Surface((PLATFORM_WIDTH, PLATFORM_HEIGHT), pygame.SRCALPHA)
        if self.kind == "normal":
            _draw_rounded_rect(surf, GREEN,
                               pygame.Rect(0, 0, PLATFORM_WIDTH, PLATFORM_HEIGHT),
                               radius=7)
            # Highlight stripe
            pygame.draw.rect(surf, DARK_GREEN,
                             pygame.Rect(4, PLATFORM_HEIGHT - 5,
                                         PLATFORM_WIDTH - 8, 4),
                             border_radius=4)
        else:
            # Breakable – brown with cracks
            _draw_rounded_rect(surf, BROWN,
                               pygame.Rect(0, 0, PLATFORM_WIDTH, PLATFORM_HEIGHT),
                               radius=7)
            pygame.draw.rect(surf, DARK_BROWN,
                             pygame.Rect(4, PLATFORM_HEIGHT - 5,
                                         PLATFORM_WIDTH - 8, 4),
                             border_radius=4)
            # Draw simple crack lines
            pygame.draw.line(surf, DARK_BROWN,
                             (PLATFORM_WIDTH // 3, 2),
                             (PLATFORM_WIDTH // 3 + 6, PLATFORM_HEIGHT - 2), 2)
            pygame.draw.line(surf, DARK_BROWN,
                             (PLATFORM_WIDTH * 2 // 3, 2),
                             (PLATFORM_WIDTH * 2 // 3 - 6, PLATFORM_HEIGHT - 2), 2)
        return surf

    # ------------------------------------------------------------------

    def trigger_break(self):
        """Mark this platform as broken; it will soon be removed."""
        if self.kind == "breakable" and not self.broken:
            self.broken      = True
            self._break_anim = 20   # frames

    def update(self, *_):
        if self.broken:
            self._break_anim -= 1
            # Fade out by modifying alpha
            alpha = int(255 * (self._break_anim / 20))
            self.image.set_alpha(alpha)
            if self._break_anim <= 0:
                self.kill()


# ---------------------------------------------------------------------------
# Power-ups
# ---------------------------------------------------------------------------

class PowerUp(pygame.sprite.Sprite):
    """Base class for collectible power-ups that sit on top of platforms."""

    KIND  = ""
    SIZE  = (20, 20)
    COLOR = WHITE

    def __init__(self, x: int, y: int):
        super().__init__()
        self.kind  = self.__class__.KIND
        self.image = self._build_image()
        self.rect  = self.image.get_rect(midbottom=(x, y))

    def _build_image(self) -> pygame.Surface:
        raise NotImplementedError

    def update(self, *_):
        pass   # power-ups are static; platforms move them via camera scroll


# ---- Spring ---------------------------------------------------------------

class Spring(PowerUp):
    """Yellow spring that gives a moderate jump boost."""
    KIND  = "spring"
    SIZE  = (16, 18)
    COLOR = SPRING_COL

    def _build_image(self) -> pygame.Surface:
        w, h = self.SIZE
        surf  = pygame.Surface((w, h), pygame.SRCALPHA)
        # Draw a simple coil spring shape
        coil_color = SPRING_COL
        dark_coil  = (200, 160, 20)
        # Base plate
        pygame.draw.rect(surf, dark_coil, pygame.Rect(0, h - 5, w, 5), border_radius=2)
        # Coils (alternating lines)
        for i in range(3):
            y = h - 8 - i * 4
            pygame.draw.line(surf, coil_color, (2, y), (w - 2, y - 2), 3)
        # Top cap
        pygame.draw.ellipse(surf, dark_coil, pygame.Rect(3, 0, w - 6, 5))
        return surf


# ---- Fan (Propeller) -------------------------------------------------------

class Fan(PowerUp):
    """Blue propeller hat that grants 2 s of continuous lift."""
    KIND  = "fan"
    SIZE  = (24, 20)
    COLOR = FAN_COL

    def _build_image(self) -> pygame.Surface:
        w, h = self.SIZE
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Hat body
        _draw_rounded_rect(surf, FAN_COL, pygame.Rect(4, h // 2, w - 8, h // 2), 4)
        # Hat brim
        pygame.draw.rect(surf, (50, 130, 210),
                         pygame.Rect(0, h // 2 + 2, w, 4), border_radius=2)
        # Propeller blades
        cx = w // 2
        cy = h // 2
        blade_col = (200, 240, 255)
        pygame.draw.ellipse(surf, blade_col, pygame.Rect(cx - 9, cy - 4, 8, 4))
        pygame.draw.ellipse(surf, blade_col, pygame.Rect(cx + 1, cy - 4, 8, 4))
        pygame.draw.ellipse(surf, blade_col, pygame.Rect(cx - 4, cy - 9, 4, 8))
        pygame.draw.ellipse(surf, blade_col, pygame.Rect(cx - 4, cy + 1, 4, 8))
        pygame.draw.circle(surf, (30, 80, 180), (cx, cy), 3)
        return surf


# ---- Jetpack ---------------------------------------------------------------

class Jetpack(PowerUp):
    """Orange jetpack that gives 4 s of fast upward thrust."""
    KIND  = "jetpack"
    SIZE  = (22, 28)
    COLOR = JETPACK_COL

    def _build_image(self) -> pygame.Surface:
        w, h = self.SIZE
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        # Main body
        _draw_rounded_rect(surf, JETPACK_COL, pygame.Rect(3, 0, w - 6, h - 6), 5)
        # Nozzle
        pygame.draw.rect(surf, (180, 70, 30),
                         pygame.Rect(6, h - 8, 5, 8), border_radius=2)
        pygame.draw.rect(surf, (180, 70, 30),
                         pygame.Rect(w - 11, h - 8, 5, 8), border_radius=2)
        # Flame
        flame_col = (255, 200, 50)
        pygame.draw.ellipse(surf, flame_col, pygame.Rect(5, h - 6, 7, 10))
        pygame.draw.ellipse(surf, flame_col, pygame.Rect(w - 12, h - 6, 7, 10))
        # Straps / panel
        pygame.draw.rect(surf, (220, 80, 30),
                         pygame.Rect(3, 6, w - 6, 4), border_radius=2)
        return surf
