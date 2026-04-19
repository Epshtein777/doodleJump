# settings.py
# Global constants for the Doodle Jump clone.

# --- Screen ---
SCREEN_WIDTH = 480
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Doodle Jump"

# --- Colors (R, G, B) ---
WHITE        = (255, 255, 255)
BLACK        = (0,   0,   0)
SKY_TOP      = (200, 230, 255)   # light blue gradient top
SKY_BOT      = (240, 250, 255)   # near-white gradient bottom
GREEN        = (72,  199, 116)
DARK_GREEN   = (40,  140,  70)
BROWN        = (160, 100,  50)
DARK_BROWN   = (110,  65,  25)
SPRING_COL   = (255, 220,  50)   # yellow
FAN_COL      = (80,  180, 255)   # light blue
JETPACK_COL  = (255, 100,  50)   # orange-red
PLAYER_BODY  = (130, 200,  80)   # doodle-green body
PLAYER_EYE   = (30,  30,   30)
RED          = (220,  60,  60)
GRAY         = (180, 180, 180)
DARK_GRAY    = (100, 100, 100)
PANEL_BG     = (20,  20,   50, 200)  # semi-transparent dark navy
GOLD         = (255, 200,  30)
SILVER       = (192, 192, 192)
ACCENT       = (80,  180, 255)

# --- Physics ---
GRAVITY      = 0.45      # pixels per frame² downward
JUMP_FORCE   = -15.0     # initial vertical velocity on jump (negative = up)
MOVE_SPEED   = 5         # horizontal player speed

# --- Platform generation ---
PLATFORM_WIDTH       = 70
PLATFORM_HEIGHT      = 14
MIN_GAP              = 80    # minimum vertical gap between platforms
MAX_GAP              = 130   # maximum vertical gap (keeps game beatable)
PLATFORM_COUNT       = 10   # platforms kept on screen at once
BREAKABLE_CHANCE     = 0.20  # probability a platform is breakable (0-1)

# --- Power-up chances (out of 1.0) ---
SPRING_CHANCE  = 0.12
FAN_CHANCE     = 0.05
JETPACK_CHANCE = 0.03

# --- Power-up durations (seconds) ---
FAN_DURATION     = 2.0
JETPACK_DURATION = 4.0

# --- Power-up forces ---
SPRING_FORCE  = -22.0
FAN_FORCE     = -6.0    # applied per frame while active
JETPACK_FORCE = -10.0   # applied per frame while active

# --- Score ---
SCORE_SCALE = 10   # score = max_height / SCORE_SCALE (rounded)

# --- Leaderboard ---
LEADERBOARD_FILE = "leaderboard.json"
TOP_N            = 10
