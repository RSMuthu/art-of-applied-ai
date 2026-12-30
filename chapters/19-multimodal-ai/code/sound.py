"""A voice for our experiments, and the picture that a computer makes of a sound."""

import os
from functools import cache
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np

os.environ["ORT_DISABLE_TELEMETRY"] = "1"  # onnxruntime reports to Microsoft by default
MODELS = Path(__file__).resolve().parents[3] / "build" / "models"
FILES = ("https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
         "model-files-v1.0/")
RATE = 24_000  # numbers in a second


@cache
def kokoro():
    from kokoro_onnx import Kokoro  # only here, it takes a moment
    MODELS.mkdir(parents=True, exist_ok=True)
    paths = [MODELS / name for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin")]
    for path in paths:
        if not path.exists():  # about 350 MB, once. Half a file never gets this name
            Path(urlretrieve(FILES + path.name, f"{path}.part")[0]).rename(path)
    return Kokoro(*map(str, paths))


@cache
def speak(text, voice="af_heart", speed=1.0):
    return kokoro().create(text, voice=voice, speed=speed, lang="en-us")[0]


def mel(audio, bands=40, step=RATE // 100, window=RATE // 40):
    """One column for each 10 ms: how loud is each pitch? Low tones get finer bands."""
    frames = np.lib.stride_tricks.sliding_window_view(
        np.pad(audio, window // 2), window)[::step] * np.hanning(window)
    power = np.abs(np.fft.rfft(frames)) ** 2
    top = 2595 * np.log10(1 + 8000 / 700)
    edges = 700 * (10 ** (np.linspace(0, top, bands + 2) / 2595) - 1)
    pitch = np.fft.rfftfreq(window, 1 / RATE)
    low, middle, high = edges[:-2, None], edges[1:-1, None], edges[2:, None]
    triangles = np.clip(np.minimum((pitch - low) / (middle - low),
                                   (high - pitch) / (high - middle)), 0, None)
    return np.log10(power @ triangles.T + 1e-6)
