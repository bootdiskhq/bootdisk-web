#!/usr/bin/env python3
"""Lag den syntetiske testlyden til Boxedwine-piloten.

Egenprodusert av Bootdisk-prosjektet og frigitt som CC0 1.0: fire enkle akkorder av
sinustoner. Ingen innspilling, ingen eksisterende melodi. Samme inndata gir byte for byte
samme fil (heltallsavrunding av en fast formel), slik at SHA-256 kan låses i profilen.

    python scripts/make-boxedwine-testlyd.py testlyd.wav
"""
from __future__ import annotations

import io
import math
import struct
import sys
import wave
from pathlib import Path

RATE = 22050
CHORD_SECONDS = 4
# Frekvenser i Hz, likesvevende stemming. C-dur, a-moll, F-dur, G-dur.
CHORDS = ((261.63, 329.63, 392.00), (220.00, 261.63, 329.63), (174.61, 220.00, 261.63), (196.00, 246.94, 293.66))


def samples() -> list[int]:
    result = []
    count = RATE * CHORD_SECONDS
    for chord in CHORDS:
        for n in range(count):
            t = n / RATE
            # 40 ms inn- og uttoning: ingen klikk mellom akkordene.
            envelope = min(1.0, t / 0.04, (CHORD_SECONDS - t) / 0.04)
            value = sum(math.sin(2 * math.pi * f * t) for f in chord) / len(chord)
            result.append(int(round(value * envelope * 11000)))
    return result


def wav_bytes() -> bytes:
    data = samples()
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(2)
        target.setframerate(RATE)
        target.writeframes(struct.pack(f"<{len(data)}h", *data))
    return buffer.getvalue()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    Path(sys.argv[1]).write_bytes(wav_bytes())
