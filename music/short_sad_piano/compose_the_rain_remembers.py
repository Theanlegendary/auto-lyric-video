"""Compose a short sad piano piece, "The Rain Remembers".

Everything is synthesized from scratch with numpy:
  - felt-piano style additive synthesis (inharmonic partials, soft attack)
  - sparse minor-key melody over broken left-hand chords
  - distant rain bed and one soft thunder swell
  - synthetic stereo hall impulse response for convolution reverb

Outputs 16-bit 44.1 kHz stereo WAV and a 320 kbps MP3.
Run: python compose_the_rain_remembers.py
"""

from __future__ import annotations

import os
import subprocess
import wave

import numpy as np

SR = 44_100
BPM = 64.0
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT
N_BARS = 10
TAIL = 4.5
DURATION = N_BARS * BAR + TAIL  # 42.0 s
N = int(round(DURATION * SR))

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WAV_PATH = os.path.join(OUT_DIR, "the_rain_remembers.wav")
MP3_PATH = os.path.join(OUT_DIR, "the_rain_remembers.mp3")
TITLE = "The Rain Remembers"
ARTIST = "Fade Replay"

rng = np.random.default_rng(20261211)


def midi_hz(m: float) -> float:
    return 440.0 * 2.0 ** ((m - 69.0) / 12.0)


# ---------------------------------------------------------------- score
# 10 bars in A minor: Am | Fmaj7 | C | G | Am | Em | Fmaj7 | C | G | Am
CHORDS = [
    ([45, 52, 57, 60, 64], "Am"),
    ([41, 48, 53, 57, 60, 64], "Fmaj7"),
    ([48, 55, 60, 64, 67], "C"),
    ([43, 50, 55, 59, 62], "G"),
    ([45, 52, 57, 60, 64], "Am"),
    ([40, 47, 52, 55, 59], "Em"),
    ([41, 48, 53, 57, 60, 64], "Fmaj7"),
    ([48, 55, 60, 64, 67], "C"),
    ([43, 50, 55, 59, 62], "G"),
    ([45, 52, 57, 60, 64], "Am"),
]

# (bar, beat-in-bar, duration in beats, midi, velocity)
MELODY = [
    (0, 0.00, 2.6, 76, 0.62),  # E5
    (0, 2.60, 1.2, 72, 0.48),  # C5
    (1, 0.00, 1.1, 69, 0.55),  # A4
    (1, 1.10, 0.9, 71, 0.52),  # B4
    (1, 2.00, 1.9, 72, 0.58),  # C5
    (2, 0.00, 1.5, 67, 0.50),  # G4
    (2, 1.50, 1.4, 64, 0.45),  # E4
    (2, 2.95, 0.9, 67, 0.48),  # G4
    (3, 0.00, 1.6, 74, 0.60),  # D5
    (3, 1.70, 2.0, 71, 0.52),  # B4
    (4, 0.00, 1.0, 72, 0.55),  # C5
    (4, 1.05, 2.5, 69, 0.58),  # A4
    (5, 0.00, 2.0, 67, 0.52),  # G4
    (5, 2.05, 1.5, 71, 0.55),  # B4
    (6, 0.00, 1.5, 69, 0.50),  # A4
    (6, 1.50, 1.4, 72, 0.55),  # C5
    (6, 2.95, 0.9, 76, 0.58),  # E5
    (7, 0.00, 1.0, 74, 0.54),  # D5
    (7, 1.00, 0.9, 71, 0.50),  # B4
    (7, 2.00, 0.9, 69, 0.46),  # A4
    (7, 3.00, 1.0, 67, 0.44),  # G4
    (8, 0.00, 3.0, 69, 0.56),  # A4 long
    (9, 0.00, 1.4, 64, 0.44),  # E4
    (9, 1.45, 2.4, 69, 0.50),  # A4
]

# left-hand broken-chord figure, one eighth note per step
ARP_PATTERN = [0, 2, 1, 3, 2, 4, 2, 3]
ARP_VELOCITY = [0.30, 0.22, 0.25, 0.23, 0.26, 0.22, 0.24, 0.21]
BAR_DYNAMICS = [0.86, 0.90, 0.94, 0.99, 0.95, 0.90, 0.94, 0.99, 0.94, 0.82]


def pan_for_midi(m: int) -> float:
    """Keep bass slightly left and melody slightly right, like a close mic."""
    return float(np.clip((m - 60) / 48.0 * 0.65, -0.42, 0.42))


def synthesize_piano(freq: float, dur: float, vel: float, high_note: bool) -> tuple[np.ndarray, np.ndarray]:
    """Felt-piano-ish additive tone. Returns mono (L, R) with equal-power pan."""
    base_ring = float(np.clip(3.1 * (220.0 / freq) ** 0.30, 1.5, 4.6))
    n = int(round((dur + base_ring + 0.4) * SR))
    t = np.arange(n, dtype=np.float64) / SR

    tone = np.zeros(n, dtype=np.float64)
    max_partial = 9 if high_note else 12
    for h in range(1, max_partial + 1):
        fh = freq * h * np.sqrt(1.0 + 0.00014 * h * h)
        if fh >= SR * 0.45:
            break
        amp = (1.0 / h**1.55) * np.exp(-0.055 * (h - 1))
        tau = base_ring / (1.0 + 0.48 * (h - 1))
        detune = 1.0 + rng.normal(0.0, 0.00035)
        phase = rng.uniform(0.0, 2.0 * np.pi)
        env = np.exp(-t / tau) * (1.0 - np.exp(-t / 0.0035))
        tone += amp * env * np.sin(2.0 * np.pi * fh * detune * t + phase)

    # soft hammer transient
    hn = int(0.028 * SR)
    hammer = rng.normal(0.0, 1.0, hn) * np.exp(-np.arange(hn) / (0.005 * SR))
    hammer = np.convolve(hammer, np.ones(7) / 7.0, mode="same")
    tone[:hn] += 0.045 * hammer

    # gentle high shelf roll-off for a felt / close-room character
    spectrum = np.fft.rfft(tone)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spectrum *= np.clip((6500.0 / np.maximum(freqs, 1.0)) ** 0.45, 0.0, 1.0)
    tone = np.fft.irfft(spectrum, n)

    tone *= vel * 0.20
    pan = pan_for_midi(int(round(69 + 12 * np.log2(freq / 440.0))))
    left = tone * np.sqrt((1.0 - pan) / 2.0)
    right = tone * np.sqrt((1.0 + pan) / 2.0)
    return left, right


def add(buf: np.ndarray, start_s: float, left: np.ndarray, right: np.ndarray) -> None:
    i = int(round(start_s * SR))
    if i >= buf.shape[1]:
        return
    if i < 0:
        left = left[-i:]
        right = right[-i:]
        i = 0
    j = min(buf.shape[1], i + len(left))
    buf[0, i:j] += left[: j - i]
    buf[1, i:j] += right[: j - i]


def build_piano() -> np.ndarray:
    buf = np.zeros((2, N), dtype=np.float64)

    # left hand: arpeggios + sustained chord root
    for bar, (notes, _name) in enumerate(CHORDS):
        bar_start = bar * BAR
        dyn = BAR_DYNAMICS[bar]
        for step, idx in enumerate(ARP_PATTERN):
            start = bar_start + step * BEAT / 2.0
            jitter = rng.normal(0.0, 0.010)
            midi = notes[idx]
            vel = float(np.clip(ARP_VELOCITY[step] * dyn + rng.normal(0.0, 0.012), 0.08, 0.45))
            dur = BEAT * (1.6 if step == 0 else 1.35)
            left, right = synthesize_piano(midi_hz(midi), dur, vel, high_note=False)
            add(buf, start + jitter, left, right)

        # low root, very soft, to anchor the harmony
        root_left, root_right = synthesize_piano(
            midi_hz(notes[0] - 12), BEAT * 3.6, 0.16 * dyn, high_note=False
        )
        add(buf, bar_start, root_left, root_right)

    # right hand melody
    for bar, beat, dur, midi, vel in MELODY:
        start = bar * BAR + beat * BEAT + rng.normal(0.0, 0.011)
        v = float(np.clip(vel * BAR_DYNAMICS[bar] * (1.0 + rng.normal(0.0, 0.02)), 0.15, 0.8))
        left, right = synthesize_piano(midi_hz(midi), dur * BEAT, v, high_note=True)
        add(buf, start, left, right)

    return buf


def make_rain() -> np.ndarray:
    n = N
    noise = rng.normal(0.0, 1.0, n)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    band = np.clip(freqs / 260.0, 0.0, 1.0) * np.clip((7200.0 / np.maximum(freqs, 1.0)) ** 2.0, 0.0, 1.0)
    rain = np.fft.irfft(spec * band, n)

    tt = np.arange(n) / SR
    mod = 0.80 + 0.10 * np.sin(2 * np.pi * 0.071 * tt + 0.3) + 0.08 * np.sin(2 * np.pi * 0.017 * tt + 1.7)
    rain *= np.clip(mod, 0.55, 1.0)
    rain /= np.max(np.abs(rain)) + 1e-12

    # occasional close droplets
    drops = np.zeros(n)
    for _ in range(90):
        i = rng.integers(0, n)
        ln = int(rng.uniform(0.004, 0.014) * SR)
        if i + ln >= n:
            continue
        f = rng.uniform(1600, 4800)
        tl = np.arange(ln) / SR
        drops[i : i + ln] += (
            np.sin(2 * np.pi * f * tl) * np.exp(-tl / 0.0035) * rng.uniform(0.10, 0.35)
        )
    return rain * 0.9 + drops * 0.35


def make_thunder() -> np.ndarray:
    n = N
    noise = rng.normal(0.0, 1.0, n)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    band = np.clip((190.0 / np.maximum(freqs, 1.0)) ** 2.2, 0.0, 1.0)
    rumble = np.fft.irfft(spec * band, n)
    rumble /= np.max(np.abs(rumble)) + 1e-12
    tt = np.arange(n) / SR
    env = np.exp(-((tt - 16.2) ** 2) / (2 * 1.9**2))
    return rumble * env


def make_ir(channel: int) -> np.ndarray:
    seconds = 2.9
    n = int(seconds * SR)
    t = np.arange(n) / SR
    noise = rng.normal(0.0, 1.0, n)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec *= np.clip((5200.0 / np.maximum(freqs, 1.0)) ** 1.5, 0.0, 1.0)
    ir = np.fft.irfft(spec, n)
    ir *= np.exp(-t / 0.95)
    ir[: int(0.020 * SR)] = 0.0
    for delay_ms, gain in ((23, 0.55), (37, 0.40), (53, 0.30), (71, 0.22), (97, 0.15), (127, 0.10)):
        idx = int(delay_ms / 1000.0 * SR)
        if idx < n:
            ir[idx] += gain * (1.0 if channel == 0 else -1.0) * 0.5
    ir /= np.sqrt(np.sum(ir**2)) + 1e-12
    return ir


def fft_convolve(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)
    return y[: len(x)]


def stereo_convolve(x: np.ndarray, irs: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    return np.stack([fft_convolve(x[0], irs[0]), fft_convolve(x[1], irs[1])])


def main() -> None:
    print("Synthesizing piano...")
    piano = build_piano()

    print("Adding rain and thunder...")
    rain = make_rain()
    thunder = make_thunder()

    # place ambience gently behind the piano
    piano_rms = np.sqrt(np.mean(piano**2)) + 1e-12
    amb = np.stack([rain * 0.9 + thunder * 0.55, rain * 0.9 + thunder * 0.55])
    amb *= piano_rms * 0.045 / (np.sqrt(np.mean(amb**2)) + 1e-12)
    mix = piano + amb

    print("Convolving stereo hall reverb...")
    irs = (make_ir(0), make_ir(1))
    wet = stereo_convolve(mix, irs)
    wet *= 0.34
    mix = mix * 0.82 + wet

    # slow fade in / long fade out
    tt = np.arange(N) / SR
    fade_in = np.clip(tt / 0.9, 0.0, 1.0)
    fade_out = np.clip((DURATION - tt) / 3.8, 0.0, 1.0)
    mix *= (fade_in * fade_out)[None, :]

    # remove DC and normalize
    mix -= mix.mean(axis=1, keepdims=True)
    peak = np.max(np.abs(mix))
    mix *= 0.89 / peak
    print(f"Peak normalized: raw peak {peak:.3f}, RMS {np.sqrt(np.mean(mix**2)):.3f}")

    pcm = np.clip(mix.T, -1.0, 1.0)
    pcm = np.round(pcm * 32767.0).astype("<i2")
    with wave.open(WAV_PATH, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"Wrote {WAV_PATH} ({DURATION:.1f}s)")

    print("Encoding MP3...")
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", WAV_PATH,
            "-codec:a", "libmp3lame", "-b:a", "320k",
            "-metadata", f"title={TITLE}",
            "-metadata", f"artist={ARTIST}",
            "-metadata", "album=Short Sad Piano",
            "-metadata", "genre=Sad Piano",
            MP3_PATH,
        ],
        check=True,
    )
    print(f"Wrote {MP3_PATH}")


if __name__ == "__main__":
    main()
