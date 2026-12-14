"""Procedural 16-bit PCM WAV sound effect generator for Scratch 3.0."""

import io
import math
import struct
import wave
from typing import List, Tuple

SAMPLE_RATE = 22050


def _synth_notes(notes: List[Tuple[float, float, float, str]]) -> Tuple[bytes, int]:
    """Synthesize a sequence of (freq_hz, duration_sec, volume, waveform) into WAV bytes.

    Returns (wav_bytes, total_sample_count).
    """
    samples: List[int] = []
    for freq, dur, vol, waveform in notes:
        n_samples = int(SAMPLE_RATE * dur)
        for i in range(n_samples):
            t = i / SAMPLE_RATE
            # Smooth attack/decay envelope to avoid clicks
            env = 1.0
            attack = min(0.015, dur * 0.2)
            release = min(0.06, dur * 0.4)
            if t < attack:
                env = t / attack
            elif t > dur - release:
                env = max(0.0, (dur - t) / release)

            phase = 2.0 * math.pi * freq * t
            if freq <= 0:
                val = 0.0
            elif waveform == "sine":
                val = math.sin(phase)
            elif waveform == "triangle":
                val = (2.0 / math.pi) * math.asin(math.sin(phase))
            elif waveform == "square":
                val = 0.65 if math.sin(phase) >= 0 else -0.65
            else:
                val = math.sin(phase) + 0.3 * math.sin(2.0 * phase)

            pcm = int(max(-32767, min(32767, val * env * vol * 32767)))
            samples.append(pcm)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(struct.pack("<" + "h" * len(samples), *samples))

    return buf.getvalue(), len(samples)


def generate_sounds() -> dict:
    """Return mapping sound_name -> (wav_bytes, sample_count, sample_rate)."""
    sound_specs = {
        "correct": [
            (523.25, 0.10, 0.45, "triangle"),  # C5
            (659.25, 0.10, 0.45, "triangle"),  # E5
            (783.99, 0.18, 0.50, "triangle"),  # G5
        ],
        "wrong": [
            (311.13, 0.16, 0.40, "square"),  # Eb4
            (233.08, 0.28, 0.40, "square"),  # Bb3
        ],
        "bump": [
            (180.0, 0.08, 0.45, "sine"),
            (120.0, 0.10, 0.40, "sine"),
        ],
        "level_up": [
            (523.25, 0.09, 0.45, "triangle"),  # C5
            (659.25, 0.09, 0.45, "triangle"),  # E5
            (783.99, 0.09, 0.45, "triangle"),  # G5
            (1046.50, 0.22, 0.50, "triangle"),  # C6
        ],
        "victory": [
            (523.25, 0.11, 0.45, "triangle"),  # C5
            (659.25, 0.11, 0.45, "triangle"),  # E5
            (783.99, 0.11, 0.45, "triangle"),  # G5
            (659.25, 0.08, 0.40, "triangle"),  # E5
            (783.99, 0.10, 0.45, "triangle"),  # G5
            (1046.50, 0.35, 0.55, "triangle"),  # C6
        ],
    }
    result = {}
    for name, spec in sound_specs.items():
        wav_bytes, count = _synth_notes(spec)
        result[name] = (wav_bytes, count, SAMPLE_RATE)
    return result
