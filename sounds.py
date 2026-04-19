# sounds.py
# ============================================================================
# Hybrid Audio Engine for Doodle Jump
# ============================================================================
#
# Priority order for every sound:
#   1. Load from  assets/<name>.wav / .ogg / .mp3  (your own files)
#   2. Fall back to procedurally synthesised sound  (numpy, no files needed)
#   3. If numpy is missing too → silent stub        (game never crashes)
#
# Drop your audio files into the  assets/  folder next to main.py:
#
#   assets/
#     jump.wav          – bounce off a normal platform
#     break.wav         – brown platform crumbles
#     spring.wav        – spring power-up boost
#     jetpack.wav       – jetpack engine loop   (should loop seamlessly)
#     fan.wav           – propeller / fan loop  (should loop seamlessly)
#     background.ogg    – background music      (loops via pygame.mixer.music)
#
# Free assets:  https://opengameart.org   |   https://freesound.org
# Rename your downloads to match the names above and the game picks them up
# automatically on next launch — no code changes needed.
#
# If any file is absent the game keeps running with a synthesised substitute.
# ============================================================================

from __future__ import annotations

import os
import math
import logging
from typing import Optional

import pygame

# numpy is optional – used only for procedural synthesis
try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:
    _HAS_NUMPY = False

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# File paths
# ---------------------------------------------------------------------------

_HERE      = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(_HERE, "assets")

# Logical name → candidate filenames tried in order
_SFX_FILES: dict[str, list[str]] = {
    "jump"   : ["jump.wav",    "jump.ogg"                  ],
    "break"  : ["break.wav",   "break.ogg", "crack.wav"    ],
    "spring" : ["spring.wav",  "spring.ogg"                ],
    "jetpack": ["jetpack.wav", "jetpack.ogg", "rocket.wav" ],
    "fan"    : ["fan.wav",     "fan.ogg",   "propeller.wav"],
}
_MUSIC_FILES: list[str] = [
    "background.ogg", "background.mp3", "music.ogg", "music.mp3",
]

# ---------------------------------------------------------------------------
# Mixer initialisation
# ---------------------------------------------------------------------------

SAMPLE_RATE = 44_100   # Hz
_BIT_DEPTH  = -16      # signed 16-bit PCM
_STEREO     = 2        # output channels (keeps pygame.mixer.music happy)


def _init_mixer() -> bool:
    """Initialise pygame.mixer once.  Returns True on success."""
    if pygame.mixer.get_init():
        return True
    try:
        pygame.mixer.pre_init(frequency=SAMPLE_RATE, size=_BIT_DEPTH,
                              channels=_STEREO, buffer=1024)
        pygame.mixer.init()
        pygame.mixer.set_num_channels(8)
        return True
    except pygame.error as exc:
        logger.warning("[SoundManager] mixer init failed: %s – running silent", exc)
        return False


# ---------------------------------------------------------------------------
# Asset loaders
# ---------------------------------------------------------------------------

def _load_sfx(candidates: list[str]) -> Optional[pygame.mixer.Sound]:
    """Try each filename in ASSETS_DIR; return Sound or None."""
    for name in candidates:
        path = os.path.join(ASSETS_DIR, name)
        if not os.path.isfile(path):
            continue
        try:
            snd = pygame.mixer.Sound(path)
            logger.info("[SoundManager] loaded sfx '%s'", path)
            return snd
        except pygame.error as exc:
            logger.warning("[SoundManager] could not load '%s': %s", path, exc)
    return None


def _load_music(candidates: list[str]) -> bool:
    """Try each music filename into pygame.mixer.music.  Returns True on success."""
    for name in candidates:
        path = os.path.join(ASSETS_DIR, name)
        if not os.path.isfile(path):
            continue
        try:
            pygame.mixer.music.load(path)
            logger.info("[SoundManager] loaded music '%s'", path)
            return True
        except pygame.error as exc:
            logger.warning("[SoundManager] could not load music '%s': %s", path, exc)
    return False


# ---------------------------------------------------------------------------
# Procedural synthesis helpers (numpy)
# ---------------------------------------------------------------------------

def _adsr(arr: "np.ndarray", attack: float = 0.01, decay: float = 0.05,
          sustain: float = 0.70, release: float = 0.10) -> "np.ndarray":
    """Apply ADSR envelope (times in seconds) to a float32 numpy array."""
    n   = len(arr)
    env = np.ones(n, dtype=np.float32)
    a   = int(attack  * SAMPLE_RATE)
    d   = int(decay   * SAMPLE_RATE)
    r   = int(release * SAMPLE_RATE)
    s   = max(0, n - a - d - r)
    if a: env[:a]        = np.linspace(0, 1,       a, dtype=np.float32)
    if d: env[a:a+d]     = np.linspace(1, sustain, d, dtype=np.float32)
    if s: env[a+d:a+d+s] = sustain
    if r:
        i = a + d + s
        env[i:i+r]  = np.linspace(sustain, 0, r, dtype=np.float32)
        env[i+r:]   = 0.0
    return (arr * env).astype(np.float32)


def _glide(f0: float, f1: float, dur: float, amp: float = 0.55) -> "np.ndarray":
    """Sine wave with linearly sweeping frequency."""
    n    = int(SAMPLE_RATE * dur)
    freq = np.linspace(f0, f1, n, dtype=np.float32)
    phi  = np.cumsum(2 * np.pi * freq / SAMPLE_RATE, dtype=np.float32)
    return (amp * np.sin(phi)).astype(np.float32)


def _square(freq: float, dur: float, amp: float = 0.35) -> "np.ndarray":
    """Band-limited square wave via odd harmonics."""
    n   = int(SAMPLE_RATE * dur)
    t   = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    out = np.zeros(n, dtype=np.float32)
    for k in range(1, 14, 2):
        out += (1.0 / k) * np.sin(2 * np.pi * freq * k * t)
    out /= (np.max(np.abs(out)) + 1e-8)
    return (out * amp).astype(np.float32)


def _noise(dur: float, amp: float = 0.30) -> "np.ndarray":
    """White noise burst."""
    n = int(SAMPLE_RATE * dur)
    return (amp * (np.random.rand(n).astype(np.float32) * 2 - 1))


def _lowpass(arr: "np.ndarray", cutoff: float = 800.0) -> "np.ndarray":
    """Single-pole IIR low-pass filter."""
    a   = (1.0 / SAMPLE_RATE) / (1.0 / (2 * math.pi * cutoff) + 1.0 / SAMPLE_RATE)
    out = np.empty_like(arr)
    prev = 0.0
    for i, x in enumerate(arr):
        prev   = prev + a * (float(x) - prev)
        out[i] = prev
    return out


def _crossfade_loop(arr: "np.ndarray", fade_s: float = 0.02) -> "np.ndarray":
    """Crossfade the loop endpoints so the buffer tiles without a click."""
    fn = int(fade_s * SAMPLE_RATE)
    if fn * 2 >= len(arr):
        return arr
    fade = np.linspace(0, 1, fn, dtype=np.float32)
    arr[:fn]  *= fade
    arr[-fn:] *= fade[::-1]
    arr[-fn:] += arr[:fn] * fade[::-1]
    return arr


def _to_sound(arr: "np.ndarray") -> pygame.mixer.Sound:
    """Float32 PCM array (−1..1) → pygame.mixer.Sound (stereo 16-bit)."""
    arr = np.clip(arr, -1.0, 1.0)
    pcm = (arr * 32_767).astype(np.int16)
    if pcm.ndim == 1:
        pcm = np.column_stack([pcm, pcm])   # mono → stereo
    return pygame.sndarray.make_sound(pcm)


# ---- Individual sound synthesisers -----------------------------------------

def _synth_jump() -> pygame.mixer.Sound:
    """Springy upward chirp — 220 → 660 Hz glide, 120 ms."""
    arr = _glide(220, 660, 0.12, amp=0.60)
    return _to_sound(_adsr(arr, attack=0.005, decay=0.02,
                           sustain=0.80, release=0.07))


def _synth_break() -> pygame.mixer.Sound:
    """Low thud + filtered noise — platform crumbling."""
    thud  = _adsr(_glide(180, 55, 0.20, amp=0.55),
                  attack=0.004, decay=0.04, sustain=0.50, release=0.13)
    crack = _adsr(_lowpass(_noise(0.20, amp=0.45), cutoff=1400),
                  attack=0.002, decay=0.02, sustain=0.30, release=0.15)
    return _to_sound(np.clip(thud + crack, -1.0, 1.0))


def _synth_spring() -> pygame.mixer.Sound:
    """Bouncier chirp — 300 → 950 Hz with harmonic shimmer."""
    arr     = _adsr(_glide(300, 950, 0.10, amp=0.55),
                    attack=0.004, decay=0.015, sustain=0.70, release=0.07)
    n_sh    = int(SAMPLE_RATE * 0.06)
    t_sh    = np.linspace(0, 0.06, n_sh, dtype=np.float32)
    shimmer = _adsr((0.15 * np.sin(2 * math.pi * 1800 * t_sh)).astype(np.float32),
                    attack=0.01, decay=0.01, sustain=0.50, release=0.03)
    arr[:n_sh] += shimmer
    return _to_sound(np.clip(arr, -1.0, 1.0))


def _synth_jetpack(dur: float = 1.5) -> pygame.mixer.Sound:
    """Engine roar — sawtooth + rumble noise + LFO wobble, seamless loop."""
    n   = int(SAMPLE_RATE * dur)
    t   = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    saw = np.zeros(n, dtype=np.float32)
    for k in range(1, 9):
        saw += (1.0 / k) * np.sin(2 * math.pi * 80 * k * t)
    saw    /= (np.max(np.abs(saw)) + 1e-8)
    rumble  = _lowpass(_noise(dur, amp=0.30), cutoff=600)
    lfo     = (1.0 + 0.08 * np.sin(2 * math.pi * 4 * t)).astype(np.float32)
    mix     = np.clip((saw * 0.55 + rumble) * lfo, -1.0, 1.0)
    return _to_sound(_crossfade_loop(mix))


def _synth_fan(dur: float = 1.5) -> pygame.mixer.Sound:
    """Propeller whirr — AM-modulated tone + air rush, seamless loop."""
    n    = int(SAMPLE_RATE * dur)
    t    = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    base = (0.35 * np.sin(2 * math.pi * 220 * t) +
            0.20 * np.sin(2 * math.pi * 660 * t)).astype(np.float32)
    chop = (0.5 + 0.5 * np.sin(2 * math.pi * 12 * t)).astype(np.float32)
    mix  = np.clip(base * chop + _noise(dur, amp=0.12), -1.0, 1.0)
    return _to_sound(_crossfade_loop(mix))


def _synth_background(dur: float = 4.0) -> pygame.mixer.Sound:
    """Chiptune ambient loop — C-major-7 arpeggio + bass + shimmer."""
    n     = int(SAMPLE_RATE * dur)
    t     = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
    mix   = np.zeros(n, dtype=np.float32)

    notes    = [261.63, 329.63, 392.00, 493.88, 392.00, 329.63]  # C4 E4 G4 B4 …
    note_dur = (60.0 / 120.0) / 2.0    # 8th notes at 120 BPM

    for i in range(int(dur / note_dur) + 1):
        onset = i * note_dur
        if onset >= dur:
            break
        seg_dur = min(note_dur * 0.85, dur - onset)
        seg     = _adsr(_square(notes[i % len(notes)], seg_dur, amp=0.22),
                        attack=0.01, decay=0.05, sustain=0.60, release=0.08)
        s = int(onset * SAMPLE_RATE)
        mix[s:s + len(seg)] += seg

    # Bass drone C2
    mix += (0.10 * np.sin(2 * math.pi * 65.41 * t)).astype(np.float32)
    # Shimmer (triangle harmonics at C5)
    for k in range(1, 6):
        mix += (0.08 * ((-1) ** (k + 1) / k ** 2) *
                np.sin(2 * math.pi * 523.25 * k * t)).astype(np.float32)

    return _to_sound(_crossfade_loop(np.clip(mix, -1.0, 1.0), fade_s=0.05))


# ---------------------------------------------------------------------------
# Silent stub
# ---------------------------------------------------------------------------

class _SilentSound:
    """Drop-in for pygame.mixer.Sound when audio is unavailable."""
    def play(self, *_, **__): pass
    def stop(self):           pass
    def set_volume(self, _):  pass
    def get_volume(self):     return 0.0


# ---------------------------------------------------------------------------
# SoundManager — public API
# ---------------------------------------------------------------------------

class SoundManager:
    """Central audio controller.

    Automatically uses real asset files when present, synthesises them
    otherwise, and degrades silently if neither is possible.

    Parameters
    ----------
    music_vol : float
        Initial background-music volume (0.0 – 1.0).
    sfx_vol : float
        Initial sound-effects volume (0.0 – 1.0).
    """

    # pygame.mixer channel indices
    _CH_BG      = 0   # synthesised background (not used when music file loaded)
    _CH_JETPACK = 1
    _CH_FAN     = 2
    _CH_SFX     = 3   # jump / break / spring one-shots

    def __init__(self, music_vol: float = 0.5, sfx_vol: float = 0.7):
        self._music_vol  = max(0.0, min(1.0, music_vol))
        self._sfx_vol    = max(0.0, min(1.0, sfx_vol))
        self._enabled    = True
        self._music_file = False   # True if a real music file was loaded

        self._mixer_ok = _init_mixer()

        if not self._mixer_ok:
            # No audio device at all — assign silent stubs everywhere
            stub = _SilentSound()
            (self._snd_jump, self._snd_break, self._snd_spring,
             self._snd_jetpack, self._snd_fan, self._snd_background) = [stub] * 6
            self._ch_bg = self._ch_jet = self._ch_fan = self._ch_sfx = None
            return

        print("[SoundManager] Loading audio …", end=" ", flush=True)

        # --- Sound effects ---
        self._snd_jump    = self._load_or_synth("jump",    _synth_jump)
        self._snd_break   = self._load_or_synth("break",   _synth_break)
        self._snd_spring  = self._load_or_synth("spring",  _synth_spring)
        self._snd_jetpack = self._load_or_synth("jetpack", _synth_jetpack)
        self._snd_fan     = self._load_or_synth("fan",     _synth_fan)

        # --- Background music ---
        # Prefer pygame.mixer.music (file) so we get true streaming without
        # holding the whole track in memory; synthesise as a looping Channel
        # otherwise.
        self._music_file = _load_music(_MUSIC_FILES)
        self._snd_background = (None if self._music_file
                                else self._synth_or_stub(_synth_background))

        print("done.")

        # Channel handles
        self._ch_bg  = pygame.mixer.Channel(self._CH_BG)
        self._ch_jet = pygame.mixer.Channel(self._CH_JETPACK)
        self._ch_fan = pygame.mixer.Channel(self._CH_FAN)
        self._ch_sfx = pygame.mixer.Channel(self._CH_SFX)

        self._apply_volumes()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_or_synth(self, name: str, synth_fn) -> pygame.mixer.Sound | _SilentSound:
        """Load from assets/ or fall back to synthesis or silence."""
        snd = _load_sfx(_SFX_FILES[name])
        return snd if snd is not None else self._synth_or_stub(synth_fn)

    @staticmethod
    def _synth_or_stub(synth_fn) -> pygame.mixer.Sound | _SilentSound:
        """Run the synthesis function; return a silent stub on any error."""
        if not _HAS_NUMPY:
            logger.info("[SoundManager] numpy absent – silent stub for %s",
                        synth_fn.__name__)
            return _SilentSound()
        try:
            return synth_fn()
        except Exception as exc:
            logger.warning("[SoundManager] synthesis error in %s: %s",
                           synth_fn.__name__, exc)
            return _SilentSound()

    # ------------------------------------------------------------------
    # Volume control  (called from the Settings menu)
    # ------------------------------------------------------------------

    def set_music_volume(self, vol: float) -> None:
        """Update background / loop volume.  Range: 0.0 – 1.0."""
        self._music_vol = max(0.0, min(1.0, vol))
        if not self._mixer_ok:
            return
        if self._music_file:
            pygame.mixer.music.set_volume(self._music_vol)
        elif self._snd_background:
            self._snd_background.set_volume(self._music_vol * 0.60)
        # Jetpack / fan are "ambient" so they share the music volume bucket
        self._snd_jetpack.set_volume(self._music_vol * 0.80)
        self._snd_fan.set_volume(    self._music_vol * 0.70)

    def set_sfx_volume(self, vol: float) -> None:
        """Update sound-effects volume.  Range: 0.0 – 1.0."""
        self._sfx_vol = max(0.0, min(1.0, vol))
        if not self._mixer_ok:
            return
        self._snd_jump.set_volume(  self._sfx_vol)
        self._snd_break.set_volume( self._sfx_vol)
        self._snd_spring.set_volume(self._sfx_vol)

    def _apply_volumes(self) -> None:
        """Re-apply stored volumes to all sounds (called after init / unmute)."""
        self.set_music_volume(self._music_vol)
        self.set_sfx_volume(  self._sfx_vol)

    # ------------------------------------------------------------------
    # Background music
    # ------------------------------------------------------------------

    def play_background(self) -> None:
        """Start (or resume) the background music loop."""
        if not self._enabled or not self._mixer_ok:
            return
        if self._music_file:
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)          # -1 → infinite loop
        elif self._snd_background and not self._ch_bg.get_busy():
            self._ch_bg.play(self._snd_background, loops=-1)

    def stop_background(self) -> None:
        """Stop background music immediately."""
        if not self._mixer_ok:
            return
        if self._music_file:
            pygame.mixer.music.stop()
        elif self._ch_bg:
            self._ch_bg.stop()

    def pause_background(self) -> None:
        """Pause background without losing track position."""
        if not self._mixer_ok:
            return
        if self._music_file:
            pygame.mixer.music.pause()
        elif self._ch_bg:
            self._ch_bg.pause()

    def unpause_background(self) -> None:
        """Resume a paused background track."""
        if not self._mixer_ok:
            return
        if self._music_file:
            pygame.mixer.music.unpause()
        elif self._ch_bg:
            self._ch_bg.unpause()

    # ------------------------------------------------------------------
    # One-shot sound effects
    # ------------------------------------------------------------------

    def play_jump(self) -> None:
        """Player bounces off a normal green platform."""
        if self._enabled and self._mixer_ok:
            self._ch_sfx.play(self._snd_jump)

    def play_break(self) -> None:
        """Brown (breakable) platform crumbles."""
        if self._enabled and self._mixer_ok:
            self._ch_sfx.play(self._snd_break)

    def play_spring(self) -> None:
        """Spring power-up launches player upward."""
        if self._enabled and self._mixer_ok:
            self._ch_sfx.play(self._snd_spring)

    # ------------------------------------------------------------------
    # Looping power-up sounds
    # ------------------------------------------------------------------

    def start_jetpack(self) -> None:
        """Begin looping the jetpack engine roar."""
        if not self._enabled or not self._mixer_ok:
            return
        if not self._ch_jet.get_busy():
            self._ch_jet.play(self._snd_jetpack, loops=-1)

    def stop_jetpack(self) -> None:
        """Fade the jetpack sound out over 200 ms."""
        if self._mixer_ok and self._ch_jet:
            self._ch_jet.fadeout(200)

    def start_fan(self) -> None:
        """Begin looping the propeller / fan whirr."""
        if not self._enabled or not self._mixer_ok:
            return
        if not self._ch_fan.get_busy():
            self._ch_fan.play(self._snd_fan, loops=-1)

    def stop_fan(self) -> None:
        """Fade the fan sound out over 200 ms."""
        if self._mixer_ok and self._ch_fan:
            self._ch_fan.fadeout(200)

    # ------------------------------------------------------------------
    # Global controls
    # ------------------------------------------------------------------

    def stop_all(self) -> None:
        """Immediately silence every channel and the music track."""
        if not self._mixer_ok:
            return
        pygame.mixer.stop()
        if self._music_file:
            pygame.mixer.music.stop()

    def toggle(self) -> None:
        """Toggle mute / unmute all audio."""
        self._enabled = not self._enabled
        if not self._enabled:
            self.stop_all()
        else:
            self._apply_volumes()
            self.play_background()

    @property
    def enabled(self) -> bool:
        """True when audio is not muted."""
        return self._enabled
