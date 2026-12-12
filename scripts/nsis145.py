#!/usr/bin/env python3
"""Les filene i et NSIS 1.45-installasjonsprogram uten å kjøre det.

Brukes av scripts/prepare-boxedwine.py for Winamp 2.77 fra K-CD 16/2001. Ingen
veiviser kjøres, og ingenting skrives til disk her. Formatet (observert i filen):

    firstheader  int flags, int 0xDEADBEEF, "NullSoftInst", int header_length, int header_offset,
                 int all_following_data
    blokker      uint32 størrelse (høyeste bit = zlib), deretter data
    siste blokk  headeren: oppføringer på seks int32, så strengtabellen

Oppføring 3 er «sett utmappe», oppføring 5 er «pakk ut fil» (navn, dataoffset, FILETIME).
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass

SIGNATURE = struct.pack("<I", 0xDEADBEEF) + b"NullSoftInst"
SET_OUT_PATH, EXTRACT_FILE = 3, 5
MAX_BLOCK = 64 * 1024 * 1024


@dataclass(frozen=True)
class Member:
    path: str  # for eksempel $INSTDIR\\winamp.exe
    offset: int
    data: bytes


def _inflate(blob: bytes) -> bytes:
    stream = zlib.decompressobj()
    data = stream.decompress(blob, MAX_BLOCK)
    if stream.unconsumed_tail:
        raise ValueError("NSIS: for stor blokk")
    # NSIS 1.45 skriver strømmen uten sluttblokk og Adler-32, så zlib melder aldri «ferdig».
    # Innholdet kontrolleres derfor mot låste SHA-256-verdier av den som kaller.
    return data + stream.flush()


def _block(data: bytes, offset: int) -> bytes:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError("NSIS: blokk utenfor filen")
    size = struct.unpack_from("<I", data, offset)[0]
    packed, size = size >> 31, size & 0x7FFFFFFF
    blob = data[offset + 4:offset + 4 + size]
    if len(blob) != size:
        raise ValueError("NSIS: avkortet blokk")
    return _inflate(blob) if packed else blob


def read(data: bytes, strings_offset: int, entries_offset: int) -> tuple[bytes, list[Member]]:
    """Returner (header, filer). Offsetene er faste for det ene låste programmet."""
    found = data.find(SIGNATURE)
    if found < 4:
        raise ValueError("NSIS: fant ikke signaturen")
    header_length, header_offset = struct.unpack_from("<2I", data, found + 16)
    start = found + 28
    header = _block(data, start + header_offset)
    if len(header) != header_length:
        raise ValueError("NSIS: headeren har feil lengde")

    def text(offset: int) -> str:
        begin = strings_offset + offset
        if not strings_offset <= begin < len(header):
            raise ValueError("NSIS: streng utenfor tabellen")
        return header[begin:header.index(b"\0", begin)].decode("cp1252")

    members, folder, position = [], "$INSTDIR", entries_offset
    while position + 24 <= strings_offset:
        which, first, second, third, _, _ = struct.unpack_from("<6i", header, position)
        position += 24
        if which == SET_OUT_PATH:
            folder = text(first)
        elif which == EXTRACT_FILE:
            members.append(Member(f"{folder}\\{text(second)}", third, _block(data, start + third)))
    return header, members
