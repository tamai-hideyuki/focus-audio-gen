"""Prototype focus audio generator.

Profile: ADHD/attention-difficulty (noise layer audible at -20 dB).
Duration: 25 minutes (one Pomodoro).

Design per docs/THEORY.md:
- Brown noise base for stochastic-resonance support (Söderlund moderate-arousal)
- Music pad with 14 to 16 Hz amplitude modulation (Woods 2024 Comm Bio)
- Synthesized rain (filtered + droplets) for soft fascination (Kaplan ART)
- 25 min session with gentle AM frequency drift to resist habituation
"""

from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100
DURATION_SEC = 25 * 60
N = SR * DURATION_SEC


def db_to_lin(db: float) -> float:
    return float(10 ** (db / 20))


def brown_noise_stereo(n: int, sr: int, gain_db: float = -20.0) -> np.ndarray:
    b_hp, a_hp = signal.butter(2, 20, btype="high", fs=sr)
    out = np.zeros((n, 2), dtype=np.float32)
    for ch in range(2):
        rng = np.random.default_rng(1 + ch)
        white = rng.standard_normal(n).astype(np.float32)
        brown = np.cumsum(white)
        brown = signal.lfilter(b_hp, a_hp, brown).astype(np.float32)
        brown /= max(float(np.max(np.abs(brown))), 1e-9)
        out[:, ch] = brown
    return out * np.float32(db_to_lin(gain_db))


def music_pad_with_am(
    n: int,
    sr: int,
    am_start: float = 14.0,
    am_end: float = 16.0,
    am_depth: float = 0.55,
    chord_seconds: float = 60.0,
    gain_db: float = -14.0,
) -> np.ndarray:
    """Slow chord pad with beta-range AM. Returns stereo (duplicated mono)."""
    chords_hz = [
        (130.81, 164.81, 196.00, 261.63),  # C major
        (110.00, 164.81, 220.00, 261.63),  # A minor
        (87.31, 130.81, 174.61, 220.00),   # F major
        (98.00, 146.83, 196.00, 246.94),   # G major
    ]
    chord_n = int(chord_seconds * sr)
    fade_n = int(0.8 * sr)

    pad = np.zeros(n, dtype=np.float32)
    t_chord = np.arange(chord_n, dtype=np.float32) / sr
    env = np.ones(chord_n, dtype=np.float32)
    env[:fade_n] = np.linspace(0, 1, fade_n)
    env[-fade_n:] = np.linspace(1, 0, fade_n)

    pos = 0
    idx = 0
    while pos < n:
        seg_n = min(chord_n, n - pos)
        seg = np.zeros(seg_n, dtype=np.float32)
        for f in chords_hz[idx % len(chords_hz)]:
            seg += np.sin(2 * np.pi * f * t_chord[:seg_n]).astype(np.float32)
        seg /= len(chords_hz[0])
        seg *= env[:seg_n]
        pad[pos : pos + seg_n] += seg
        pos += seg_n
        idx += 1

    t = np.arange(n, dtype=np.float32) / sr
    duration = float(t[-1])
    am_freq = am_start + (am_end - am_start) * (t / duration)
    am_phase = 2 * np.pi * np.cumsum(am_freq) / sr
    am_env = (1 - am_depth) + am_depth * (0.5 + 0.5 * np.sin(am_phase)).astype(np.float32)
    pad *= am_env
    pad *= np.float32(db_to_lin(gain_db))
    return np.stack([pad, pad], axis=1)


def rain_stereo(n: int, sr: int, gain_db: float = -18.0) -> np.ndarray:
    """Low brown hiss + sparse bandpassed droplets, decorrelated L/R."""
    out = np.zeros((n, 2), dtype=np.float32)
    b_lp, a_lp = signal.butter(2, 2500, btype="low", fs=sr)
    b_bp, a_bp = signal.butter(2, [600, 5000], btype="band", fs=sr)

    droplet_rate = 28
    kernel_len = 1500
    decay = np.exp(-np.linspace(0, 9, kernel_len)).astype(np.float32)

    for ch in range(2):
        rng = np.random.default_rng(10 + ch)

        white = rng.standard_normal(n).astype(np.float32)
        hiss = signal.lfilter(b_lp, a_lp, white).astype(np.float32)
        hiss /= max(float(np.max(np.abs(hiss))), 1e-9)

        impulses = np.zeros(n, dtype=np.float32)
        n_drops = int(n / sr * droplet_rate)
        positions = rng.integers(0, n, size=n_drops)
        amplitudes = rng.uniform(0.3, 1.0, size=n_drops).astype(np.float32)
        np.add.at(impulses, positions, amplitudes)
        kernel = rng.standard_normal(kernel_len).astype(np.float32) * decay
        droplets = signal.fftconvolve(impulses, kernel, mode="same").astype(np.float32)
        droplets = signal.lfilter(b_bp, a_bp, droplets).astype(np.float32)
        droplets /= max(float(np.max(np.abs(droplets))), 1e-9)

        out[:, ch] = 0.35 * hiss + 0.65 * droplets

    out /= max(float(np.max(np.abs(out))), 1e-9)
    return out * np.float32(db_to_lin(gain_db))


def session_fade(n: int, sr: int, fade_sec: float = 15.0) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    fn = int(fade_sec * sr)
    env[:fn] = np.linspace(0, 1, fn).astype(np.float32)
    env[-fn:] = np.linspace(1, 0, fn).astype(np.float32)
    return env


def main() -> None:
    print(f"Generating {DURATION_SEC}s @ {SR}Hz ({N:,} samples/ch)")

    print("[1/3] Brown noise base...")
    base = brown_noise_stereo(N, SR, gain_db=-20.0)

    print("[2/3] Music pad with 14->16 Hz AM...")
    pad = music_pad_with_am(
        N, SR, am_start=14.0, am_end=16.0, am_depth=0.55, gain_db=-14.0
    )

    print("[3/3] Rain layer...")
    rain = rain_stereo(N, SR, gain_db=-18.0)

    print("Mixing...")
    mix = base + pad + rain
    mix *= session_fade(N, SR, 15.0)[:, None]

    peak = float(np.max(np.abs(mix)))
    target = db_to_lin(-1.0)
    if peak > target:
        mix *= target / peak

    out_path = Path(__file__).parent / "output" / "focus_25min_v1.wav"
    out_path.parent.mkdir(exist_ok=True)
    print(f"Writing {out_path}...")
    sf.write(out_path, mix, SR, subtype="PCM_16")
    print(f"Done: {out_path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
