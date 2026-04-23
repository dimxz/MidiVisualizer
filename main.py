#!/usr/bin/env python3
"""MIDI Analyzer CLI - analyze MIDI files for tracks, notes, instruments, and BPM."""

import argparse
import json
import os
import sys
from collections import Counter

import mido
from tabulate import tabulate

GM_INSTRUMENTS = [
    "Acoustic Grand Piano", "Bright Acoustic Piano", "Electric Grand Piano", "Honky-tonk Piano",
    "Electric Piano 1", "Electric Piano 2", "Harpsichord", "Clavinet",
    "Celesta", "Glockenspiel", "Music Box", "Vibraphone",
    "Marimba", "Xylophone", "Tubular Bells", "Dulcimer",
    "Drawbar Organ", "Percussive Organ", "Rock Organ", "Church Organ",
    "Reed Organ", "Accordion", "Harmonica", "Tango Accordion",
    "Acoustic Guitar (nylon)", "Acoustic Guitar (steel)", "Electric Guitar (jazz)",
    "Electric Guitar (clean)", "Electric Guitar (muted)", "Overdriven Guitar",
    "Distortion Guitar", "Guitar Harmonics",
    "Acoustic Bass", "Electric Bass (finger)", "Electric Bass (pick)", "Fretless Bass",
    "Slap Bass 1", "Slap Bass 2", "Synth Bass 1", "Synth Bass 2",
    "Violin", "Viola", "Cello", "Contrabass",
    "Tremolo Strings", "Pizzicato Strings", "Orchestral Harp", "Timpani",
    "String Ensemble 1", "String Ensemble 2", "Synth Strings 1", "Synth Strings 2",
    "Choir Aahs", "Voice Oohs", "Synth Voice", "Orchestra Hit",
    "Trumpet", "Trombone", "Tuba", "Muted Trumpet",
    "French Horn", "Brass Section", "Synth Brass 1", "Synth Brass 2",
    "Soprano Sax", "Alto Sax", "Tenor Sax", "Baritone Sax",
    "Oboe", "English Horn", "Bassoon", "Clarinet",
    "Piccolo", "Flute", "Recorder", "Pan Flute",
    "Blown Bottle", "Shakuhachi", "Whistle", "Ocarina",
    "Lead 1 (square)", "Lead 2 (sawtooth)", "Lead 3 (calliope)", "Lead 4 (chiff)",
    "Lead 5 (charang)", "Lead 6 (voice)", "Lead 7 (fifths)", "Lead 8 (bass + lead)",
    "Pad 1 (new age)", "Pad 2 (warm)", "Pad 3 (polysynth)", "Pad 4 (choir)",
    "Pad 5 (bowed)", "Pad 6 (metallic)", "Pad 7 (halo)", "Pad 8 (sweep)",
    "FX 1 (rain)", "FX 2 (soundtrack)", "FX 3 (crystal)", "FX 4 (atmosphere)",
    "FX 5 (brightness)", "FX 6 (goblins)", "FX 7 (echoes)", "FX 8 (sci-fi)",
    "Sitar", "Banjo", "Shamisen", "Koto",
    "Kalimba", "Bagpipe", "Fiddle", "Shanai",
    "Tinkle Bell", "Agogo", "Steel Drums", "Woodblock",
    "Taiko Drum", "Melodic Tom", "Synth Drum", "Reverse Cymbal",
    "Guitar Fret Noise", "Breath Noise", "Seashore", "Bird Tweet",
    "Telephone Ring", "Helicopter", "Applause", "Gunshot",
]


def instrument_name(program: int) -> str:
    if 0 <= program < len(GM_INSTRUMENTS):
        return GM_INSTRUMENTS[program]
    return f"Unknown ({program})"


def validate_midi(file_path: str) -> mido.MidiFile:
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    if os.path.getsize(file_path) == 0:
        raise ValueError(f"File is empty: {file_path}")
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in (".mid", ".midi"):
        raise ValueError(f"Unsupported extension '{ext}'. Expected .mid or .midi")
    with open(file_path, "rb") as f:
        header = f.read(4)
    if header != b"MThd":
        raise ValueError("Invalid MIDI file: missing 'MThd' header")
    try:
        return mido.MidiFile(file_path)
    except (OSError, EOFError, ValueError, IOError) as e:
        raise ValueError(f"Failed to parse MIDI file: {e}") from e


def detect_bpm(mid: mido.MidiFile) -> dict:
    tempos = []
    for track in mid.tracks:
        abs_time = 0
        for msg in track:
            abs_time += msg.time
            if msg.type == "set_tempo":
                tempos.append((abs_time, msg.tempo))
    if not tempos:
        return {"detected": False, "bpm": 120.0, "note": "No tempo events found, default 120 BPM"}
    bpms = [round(mido.tempo2bpm(t), 2) for _, t in tempos]
    most_common_bpm, _ = Counter(bpms).most_common(1)[0]
    return {
        "detected": True,
        "bpm": most_common_bpm,
        "all_bpms": sorted(set(bpms)),
        "tempo_changes": len(tempos),
    }


def analyze_midi(mid: mido.MidiFile, file_path: str, with_bpm: bool) -> dict:
    tracks_data = []
    for i, track in enumerate(mid.tracks):
        note_count = 0
        instruments = set()
        for msg in track:
            if msg.type == "note_on" and msg.velocity > 0:
                note_count += 1
            if msg.type == "program_change":
                instruments.add(msg.program)
        tracks_data.append({
            "track_id": i,
            "track_name": track.name or "",
            "total_notes": note_count,
            "instruments": [
                {"program": p, "name": instrument_name(p)} for p in sorted(instruments)
            ],
        })

    result = {
        "file": file_path,
        "duration_seconds": round(mid.length, 2),
        "ticks_per_beat": mid.ticks_per_beat,
        "type": mid.type,
        "track_count": len(mid.tracks),
        "tracks": tracks_data,
    }
    if with_bpm:
        result["bpm"] = detect_bpm(mid)
    return result


def print_report(result: dict) -> None:
    print(f"File: {result['file']}")
    print(f"Duration: {result['duration_seconds']} seconds")
    print(f"MIDI Type: {result['type']} | Ticks/Beat: {result['ticks_per_beat']} | Tracks: {result['track_count']}")
    if "bpm" in result:
        bpm = result["bpm"]
        print(f"BPM: {bpm['bpm']}" + (f" (tempo changes: {bpm.get('tempo_changes', 0)})" if bpm.get("detected") else " (default)"))
    print()
    rows = []
    for t in result["tracks"]:
        instr = ", ".join(f"{i['program']}: {i['name']}" for i in t["instruments"]) or "-"
        rows.append([t["track_id"], t["track_name"], t["total_notes"], instr])
    print(tabulate(rows, headers=["Track ID", "Track Name", "Total Notes", "Instruments"], tablefmt="grid"))


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="midi-analyzer",
        description="Analyze MIDI files: tracks, notes, instruments, and BPM.",
    )
    parser.add_argument("input", help="Path to the MIDI file (.mid / .midi)")
    parser.add_argument(
        "--bpm",
        type=lambda v: str(v).lower() in ("true", "1", "yes", "y"),
        default=False,
        metavar="true|false",
        help="Enable BPM detection (default: false)",
    )
    parser.add_argument(
        "--export",
        metavar="FILENAME",
        default=None,
        help="Export analysis result to a JSON file",
    )
    args = parser.parse_args()

    try:
        mid = validate_midi(args.input)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    result = analyze_midi(mid, args.input, args.bpm)
    print_report(result)

    if args.export:
        try:
            with open(args.export, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"\nExported analysis to: {args.export}")
        except OSError as e:
            print(f"Error writing JSON: {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
