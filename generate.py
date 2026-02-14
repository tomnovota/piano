#!/usr/bin/env python3
"""
Piano Learning Materials Generator – Main Script
=================================================
Generates the complete library of scales, chords, visualizations,
documentation, MIDI files, and interactive HTML pages.

Usage:
    python generate.py [--output-dir OUTPUT] [--scales-only] [--chords-only] [--no-midi] [--no-html]
"""

from __future__ import annotations
import argparse
import json
import os
import sys
import time
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.theory import (
    ScaleData, ChordData,
    generate_scale, generate_chord,
    get_diatonic_chords,
    find_compatible_scales,
    SCALE_INTERVALS, CHORD_INTERVALS, CHORD_SYMBOL_MAP,
    ALL_ROOTS, COMMON_PROGRESSIONS, TheoryEncoder,
)
from src.visualize import (
    draw_scale_keyboard,
    draw_chord_keyboard,
    draw_all_chord_inversions,
    draw_staff_notation,
)
from src.docs import (
    generate_scale_info_md,
    generate_compatible_notes_md,
    generate_chord_progressions_md,
    generate_chord_voicings_md,
    generate_chord_scales_md,
    export_scale_json,
    export_chord_json,
    _safe_dir_name,
)
from src.midi_gen import create_scale_midi, create_chord_midi, create_progression_midi
from src.html_gen import generate_interactive_scale_html, generate_interactive_chord_html


# ---------------------------------------------------------------------------
# Scale type groupings for directory organization
# ---------------------------------------------------------------------------

SCALE_GROUPS = {
    "Major": ["major"],
    "Minor": ["natural_minor", "harmonic_minor", "melodic_minor"],
    "Pentatonic": ["major_pentatonic", "minor_pentatonic"],
    "Blues": ["blues"],
    "Modes": ["ionian", "dorian", "phrygian", "lydian", "mixolydian", "aeolian", "locrian"],
}

# Chord type groupings
CHORD_GROUPS = {
    "Major_Chords":      ["major", "maj7", "maj9", "maj11", "maj13"],
    "Minor_Chords":      ["minor", "min7", "min9", "min11", "min13"],
    "Dominant_Chords":   ["dom7", "dom9", "dom11", "dom13"],
    "Diminished_Chords": ["diminished", "dim7"],
    "Augmented_Chords":  ["augmented", "aug7"],
    "Suspended_Chords":  ["sus2", "sus4"],
    "Other_Chords":      ["min7b5", "minmaj7"],
}


def _group_for_scale(scale_type: str) -> str:
    for group, types in SCALE_GROUPS.items():
        if scale_type in types:
            return group
    return "Other"


def _group_for_chord(chord_type: str) -> str:
    for group, types in CHORD_GROUPS.items():
        if chord_type in types:
            return group
    return "Other_Chords"


# ---------------------------------------------------------------------------
# Progress tracking
# ---------------------------------------------------------------------------

class ProgressTracker:
    def __init__(self, total: int, label: str = ""):
        self.total = total
        self.current = 0
        self.label = label
        self.start_time = time.time()

    def advance(self, item: str = ""):
        self.current += 1
        pct = self.current / self.total * 100
        elapsed = time.time() - self.start_time
        rate = self.current / elapsed if elapsed > 0 else 0
        eta = (self.total - self.current) / rate if rate > 0 else 0
        bar_len = 30
        filled = int(bar_len * self.current / self.total)
        bar = "█" * filled + "░" * (bar_len - filled)
        print(f"\r  {self.label} |{bar}| {pct:5.1f}% ({self.current}/{self.total}) ETA:{eta:.0f}s  {item[:30]:30s}", end="", flush=True)
        if self.current == self.total:
            print()


# ---------------------------------------------------------------------------
# Generation functions
# ---------------------------------------------------------------------------

def generate_scales(output_dir: str, gen_midi: bool, gen_html: bool):
    """Generate all scale materials."""
    print("\n📚 Generating Scale Materials...")

    total_scales = sum(len(types) for types in SCALE_GROUPS.values()) * len(ALL_ROOTS)
    progress = ProgressTracker(total_scales, "Scales")

    all_scales_index = []

    for group_name, scale_types in SCALE_GROUPS.items():
        for scale_type in scale_types:
            for root in ALL_ROOTS:
                scale = generate_scale(root, scale_type)
                safe_root = _safe_dir_name(root)
                safe_type = _safe_dir_name(scale_type)
                type_label = scale_type.replace("_", " ").title()

                # Directory: Scales/Major/C_Major/
                scale_dir = os.path.join(output_dir, "Scales", group_name,
                                         f"{safe_root}_{safe_type}")
                os.makedirs(scale_dir, exist_ok=True)

                # 1. Scale info markdown
                md = generate_scale_info_md(scale)
                with open(os.path.join(scale_dir, "scale_info.md"), "w") as f:
                    f.write(md)

                # 2. Compatible notes
                md = generate_compatible_notes_md(scale)
                with open(os.path.join(scale_dir, "compatible_notes.md"), "w") as f:
                    f.write(md)

                # 3. Chord progressions
                md = generate_chord_progressions_md(scale)
                with open(os.path.join(scale_dir, "chord_progressions.md"), "w") as f:
                    f.write(md)

                # 4. Keyboard visualization
                draw_scale_keyboard(scale,
                    save_path=os.path.join(scale_dir, "scale_keyboard.png"))

                # 5. Staff notation
                draw_staff_notation(
                    scale.midi_notes[:len(scale.notes) + 1],
                    title=f"{root} {type_label}",
                    save_path=os.path.join(scale_dir, "scale_staff.png"),
                )

                # 6. JSON data
                export_scale_json(scale, os.path.join(scale_dir, "scale_data.json"))

                # 7. MIDI
                if gen_midi:
                    create_scale_midi(scale,
                        save_path=os.path.join(scale_dir, "scale_audio.mid"))

                # 8. Interactive HTML
                if gen_html:
                    generate_interactive_scale_html(scale,
                        save_path=os.path.join(scale_dir, "interactive.html"))

                all_scales_index.append({
                    "root": root, "type": scale_type, "group": group_name,
                    "notes": scale.notes, "path": scale_dir,
                    "formula": scale.formula,
                })

                progress.advance(f"{root} {type_label}")

    return all_scales_index


def generate_chords(output_dir: str, gen_midi: bool, gen_html: bool):
    """Generate all chord materials."""
    print("\n🎵 Generating Chord Materials...")

    total_chords = len(CHORD_INTERVALS) * len(ALL_ROOTS)
    progress = ProgressTracker(total_chords, "Chords")

    all_chords_index = []

    for chord_type in CHORD_INTERVALS:
        for root in ALL_ROOTS:
            chord = generate_chord(root, chord_type)
            safe_root = _safe_dir_name(root)
            safe_type = _safe_dir_name(chord_type)
            group = _group_for_chord(chord_type)

            # By_Root directory
            root_dir = os.path.join(output_dir, "Chords", "By_Root",
                                    f"{safe_root}_Chords",
                                    f"{safe_root}_{safe_type}")
            os.makedirs(root_dir, exist_ok=True)

            # By_Type directory (symlink-like: we write same content)
            type_dir = os.path.join(output_dir, "Chords", "By_Type",
                                    group,
                                    f"{safe_root}_{safe_type}")
            os.makedirs(type_dir, exist_ok=True)

            for d in [root_dir, type_dir]:
                # 1. Voicings markdown
                md = generate_chord_voicings_md(chord)
                with open(os.path.join(d, "voicings.md"), "w") as f:
                    f.write(md)

                # 2. Compatible scales
                md = generate_chord_scales_md(chord)
                with open(os.path.join(d, "compatible_scales.md"), "w") as f:
                    f.write(md)

                # 3. JSON
                export_chord_json(chord, os.path.join(d, "chord_data.json"))

            # Visualizations (only in By_Root to save space/time)
            draw_all_chord_inversions(chord,
                save_path=os.path.join(root_dir, "inversions_all.png"))

            for i, v in enumerate(chord.voicings):
                draw_chord_keyboard(chord, voicing_index=i,
                    save_path=os.path.join(root_dir, f"voicing_{i}.png"))

            # MIDI
            if gen_midi:
                create_chord_midi(chord,
                    save_path=os.path.join(root_dir, "chord_audio.mid"))

            # Interactive HTML
            if gen_html:
                generate_interactive_chord_html(chord,
                    save_path=os.path.join(root_dir, "interactive.html"))

            all_chords_index.append({
                "root": root, "type": chord_type, "symbol": chord.symbol,
                "group": group, "notes": chord.notes,
                "path_by_root": root_dir, "path_by_type": type_dir,
            })

            progress.advance(f"{chord.symbol}")

    return all_chords_index


# ---------------------------------------------------------------------------
# Reference materials
# ---------------------------------------------------------------------------

def generate_reference_materials(output_dir: str, scale_index: list, chord_index: list):
    """Generate reference guides and master indexes."""
    print("\n📖 Generating Reference Materials...")

    ref_dir = os.path.join(output_dir, "Reference")
    os.makedirs(ref_dir, exist_ok=True)

    # ---- Master Scale Chart (markdown) ----
    lines = [
        "# Master Scale Reference Chart",
        "",
        "## All Scales by Key",
        "",
    ]
    for group_name, scale_types in SCALE_GROUPS.items():
        lines.append(f"### {group_name}")
        lines.append("")
        lines.append("| Key | " + " | ".join(st.replace("_", " ").title() for st in scale_types) + " |")
        lines.append("|-----|" + "|".join("---" for _ in scale_types) + "|")
        for root in ALL_ROOTS:
            row_parts = [root]
            for st in scale_types:
                s = generate_scale(root, st)
                row_parts.append(" ".join(s.notes))
            lines.append("| " + " | ".join(row_parts) + " |")
        lines.append("")

    with open(os.path.join(ref_dir, "master_scale_chart.md"), "w") as f:
        f.write("\n".join(lines))

    # ---- Chord Reference Guide ----
    lines = [
        "# Chord Reference Guide",
        "",
        "## All Chord Types by Root",
        "",
    ]
    for group_name, chord_types in CHORD_GROUPS.items():
        lines.append(f"### {group_name.replace('_', ' ')}")
        lines.append("")
        lines.append("| Root | " + " | ".join(ct for ct in chord_types) + " |")
        lines.append("|------|" + "|".join("---" for _ in chord_types) + "|")
        for root in ALL_ROOTS:
            row_parts = [root]
            for ct in chord_types:
                c = generate_chord(root, ct)
                row_parts.append(f"{c.symbol}: {', '.join(c.notes)}")
            lines.append("| " + " | ".join(row_parts) + " |")
        lines.append("")

    with open(os.path.join(ref_dir, "chord_reference_guide.md"), "w") as f:
        f.write("\n".join(lines))

    # ---- Practice Routine Suggestions ----
    practice_md = """# Piano Practice Routine Suggestions

## Beginner Level (Months 1-6)

### Daily Routine (30-45 minutes)

1. **Warm-up (5 min)**
   - Play C Major scale, hands separately, 2 octaves
   - Play A Natural Minor scale, hands separately

2. **Scale Practice (10 min)**
   - One new major scale per week
   - Play ascending and descending, quarter notes at 60 BPM
   - Focus on even tone and smooth thumb crossings

3. **Chord Practice (10 min)**
   - Major triads in root position (C, F, G)
   - Practice I-IV-V-I progression in C major
   - Hold each chord for 4 beats

4. **Sight Reading / Repertoire (10-15 min)**
   - Simple melodies using current scales
   - Focus on reading notes on the staff

### Weekly Goals
- [ ] Learn one new major scale
- [ ] Memorize the diatonic triads of one key
- [ ] Play one simple piece hands together

---

## Intermediate Level (Months 6-18)

### Daily Routine (45-60 minutes)

1. **Warm-up (5 min)**
   - Major and minor scales in contrary motion
   - Chromatic scale, 2 octaves

2. **Scale Practice (15 min)**
   - All 12 major scales (review cycle)
   - Natural, harmonic, and melodic minor scales
   - Pentatonic scales for improvisation
   - Increase tempo gradually (up to 100 BPM)

3. **Chord Practice (15 min)**
   - 7th chords in all inversions
   - ii-V-I progressions in all keys
   - Chord voicings: root position → 1st inv → 2nd inv
   - Shell voicings (root + 3rd + 7th)

4. **Improvisation (10 min)**
   - Improvise over a ii-V-I backing track
   - Use scale tones and passing tones
   - Focus on rhythm and phrasing

5. **Repertoire (15-20 min)**
   - Intermediate pieces
   - Focus on dynamics and expression

### Weekly Goals
- [ ] Play all 12 major scales from memory
- [ ] Learn 7th chord voicings in 3 new keys
- [ ] Improvise a 16-bar solo over changes
- [ ] Learn one new chord progression by ear

---

## Advanced Level (18+ months)

### Daily Routine (60-90 minutes)

1. **Technical Warm-up (10 min)**
   - All scale types at speed (♩=120+)
   - Modes starting from each scale degree
   - Arpeggios through the cycle of fourths

2. **Advanced Scales (15 min)**
   - Modal scales in all keys
   - Blues scales with chromatic embellishments
   - Melodic minor and its modes
   - Diminished and whole-tone scales

3. **Advanced Harmony (15 min)**
   - Extended chords (9th, 11th, 13th)
   - Quartal and upper-structure voicings
   - Tritone substitutions
   - Modal interchange chords

4. **Improvisation (20 min)**
   - Solo over jazz standards
   - Use guide tones and voice leading
   - Explore outside playing and chromaticism
   - Transcribe solos by ear

5. **Repertoire / Composition (20-30 min)**
   - Advanced pieces
   - Original composition using theory concepts
   - Arrangement and reharmonization

### Weekly Goals
- [ ] Master all modes in one new key
- [ ] Transcribe one solo section
- [ ] Compose an 8-bar progression using modal interchange
- [ ] Perform one piece from memory with dynamics

---

## Quick Reference: What to Practice When

| Concept | Start With | Progress To |
|---------|-----------|-------------|
| Scales | C Major → G, D, F | All 12 major → minor → modes |
| Chords | C, F, G triads | 7th chords → extensions → voicings |
| Progressions | I-IV-V-I in C | ii-V-I → all keys → substitutions |
| Improvisation | Pentatonic scales | Blues → modes → chromatic approach |
| Reading | Quarter notes, treble clef | Both clefs → sight reading |

## Tips for Effective Practice

1. **Always use a metronome** – Start slow, increase speed only when clean
2. **Practice hands separately first** – Then combine
3. **Listen to yourself** – Record and review
4. **Focus on problem spots** – Don't just play through; isolate difficulties
5. **Warm up and cool down** – Start easy, end easy
6. **Stay consistent** – 30 minutes daily beats 3 hours weekly
7. **Use the materials in this library** – Reference the keyboard diagrams when learning new scales
"""

    with open(os.path.join(ref_dir, "practice_routine_suggestions.md"), "w") as f:
        f.write(practice_md)

    # ---- Master JSON index ----
    master_data = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_scales": len(scale_index),
        "total_chords": len(chord_index),
        "scales": scale_index,
        "chords": chord_index,
    }
    with open(os.path.join(ref_dir, "master_index.json"), "w") as f:
        json.dump(master_data, f, indent=2, cls=TheoryEncoder)

    # ---- CSV ----
    import csv
    with open(os.path.join(ref_dir, "scales_data.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["root", "type", "group", "notes", "formula"])
        writer.writeheader()
        for s in scale_index:
            writer.writerow({
                "root": s["root"], "type": s["type"], "group": s["group"],
                "notes": " ".join(s["notes"]), "formula": s["formula"],
            })

    with open(os.path.join(ref_dir, "chords_data.csv"), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["root", "type", "symbol", "group", "notes"])
        writer.writeheader()
        for c in chord_index:
            writer.writerow({
                "root": c["root"], "type": c["type"], "symbol": c["symbol"],
                "group": c["group"], "notes": " ".join(c["notes"]),
            })


def generate_master_index(output_dir: str):
    """Generate a master README / table of contents."""
    print("\n📋 Generating Master Index...")

    lines = [
        "# 🎹 Piano Learning Materials Library",
        "",
        "A comprehensive collection of piano scales, chords, visualizations, and practice resources.",
        "",
        "## Directory Structure",
        "",
        "```",
        "├── Scales/           - All scale types with visualizations and theory",
        "│   ├── Major/        - Major scales (all 12 keys)",
        "│   ├── Minor/        - Natural, Harmonic, Melodic minor",
        "│   ├── Pentatonic/   - Major & Minor pentatonic",
        "│   ├── Blues/         - Blues scales",
        "│   └── Modes/        - All 7 modes (Dorian, Phrygian, etc.)",
        "├── Chords/           - All chord types with voicings",
        "│   ├── By_Root/      - Organized by root note (C, D, E...)",
        "│   └── By_Type/      - Organized by chord type (Major, Minor...)",
        "└── Reference/        - Quick reference guides and data files",
        "```",
        "",
        "## What's Inside Each Scale Folder",
        "",
        "| File | Description |",
        "|------|-------------|",
        "| `scale_info.md` | Theory, formula, fingerings, mood description |",
        "| `scale_keyboard.png` | Piano keyboard diagram with highlighted notes |",
        "| `scale_staff.png` | Staff notation diagram |",
        "| `compatible_notes.md` | Consonant, tension, and avoid notes |",
        "| `chord_progressions.md` | Diatonic chords and common progressions |",
        "| `scale_data.json` | Machine-readable scale data |",
        "| `scale_audio.mid` | MIDI file – play the scale |",
        "| `interactive.html` | Interactive keyboard – click to hear notes |",
        "",
        "## What's Inside Each Chord Folder",
        "",
        "| File | Description |",
        "|------|-------------|",
        "| `voicings.md` | All inversions, shell voicings, open voicings |",
        "| `inversions_all.png` | Visual diagram of all voicings |",
        "| `voicing_N.png` | Individual voicing diagrams |",
        "| `compatible_scales.md` | Scales for improvisation over this chord |",
        "| `chord_data.json` | Machine-readable chord data |",
        "| `chord_audio.mid` | MIDI file – hear all voicings |",
        "| `interactive.html` | Interactive keyboard with voicing selector |",
        "",
        "## Quick Start Guide",
        "",
        "### Learning a New Scale",
        "1. Open the scale's `scale_info.md` for theory and fingerings",
        "2. Study the `scale_keyboard.png` to see it on the piano",
        "3. Open `interactive.html` in a browser to hear each note",
        "4. Play the `scale_audio.mid` file to hear it at tempo",
        "5. Check `chord_progressions.md` for chords that go with the scale",
        "",
        "### Learning a New Chord",
        "1. Open `voicings.md` for all inversions and fingerings",
        "2. Study `inversions_all.png` to see each voicing on the keyboard",
        "3. Open `interactive.html` to hear different voicings",
        "4. Check `compatible_scales.md` for improvisation ideas",
        "",
        "## Scale Type Overview",
        "",
        "| Scale Type | # of Notes | Character |",
        "|-----------|-----------|-----------|",
        "| Major | 7 | Bright, happy |",
        "| Natural Minor | 7 | Sad, dark |",
        "| Harmonic Minor | 7 | Exotic, dramatic |",
        "| Melodic Minor | 7 | Jazzy, smooth |",
        "| Major Pentatonic | 5 | Open, folk-like |",
        "| Minor Pentatonic | 5 | Bluesy, soulful |",
        "| Blues | 6 | Gritty, expressive |",
        "| Dorian (mode) | 7 | Jazzy minor |",
        "| Phrygian (mode) | 7 | Spanish, dark |",
        "| Lydian (mode) | 7 | Dreamy, floating |",
        "| Mixolydian (mode) | 7 | Bluesy major |",
        "| Locrian (mode) | 7 | Unstable, tense |",
        "",
        "## Reference Files",
        "",
        "- [Master Scale Chart](Reference/master_scale_chart.md) – All scales in all keys",
        "- [Chord Reference Guide](Reference/chord_reference_guide.md) – All chords at a glance",
        "- [Practice Routines](Reference/practice_routine_suggestions.md) – Structured practice plans",
        "- [Scale Data (CSV)](Reference/scales_data.csv) – Importable scale database",
        "- [Chord Data (CSV)](Reference/chords_data.csv) – Importable chord database",
        "- [Master Index (JSON)](Reference/master_index.json) – Complete machine-readable index",
        "",
        "---",
        f"*Generated on {time.strftime('%B %d, %Y')} • All 12 keys • {len(SCALE_INTERVALS)} scale types • {len(CHORD_INTERVALS)} chord types*",
    ]

    with open(os.path.join(output_dir, "README.md"), "w") as f:
        f.write("\n".join(lines))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate Piano Learning Materials")
    parser.add_argument("--output-dir", "-o", default="output",
                        help="Output directory (default: output)")
    parser.add_argument("--scales-only", action="store_true",
                        help="Generate only scale materials")
    parser.add_argument("--chords-only", action="store_true",
                        help="Generate only chord materials")
    parser.add_argument("--no-midi", action="store_true",
                        help="Skip MIDI file generation")
    parser.add_argument("--no-html", action="store_true",
                        help="Skip interactive HTML generation")
    args = parser.parse_args()

    output_dir = os.path.abspath(args.output_dir)
    os.makedirs(output_dir, exist_ok=True)

    gen_midi = not args.no_midi
    gen_html = not args.no_html

    print("=" * 60)
    print("🎹 Piano Learning Materials Generator")
    print("=" * 60)
    print(f"Output directory: {output_dir}")
    print(f"MIDI generation: {'ON' if gen_midi else 'OFF'}")
    print(f"HTML generation: {'ON' if gen_html else 'OFF'}")

    start = time.time()

    scale_index = []
    chord_index = []

    if not args.chords_only:
        scale_index = generate_scales(output_dir, gen_midi, gen_html)

    if not args.scales_only:
        chord_index = generate_chords(output_dir, gen_midi, gen_html)

    generate_reference_materials(output_dir, scale_index, chord_index)
    generate_master_index(output_dir)

    elapsed = time.time() - start

    # Summary
    total_files = 0
    for root, dirs, files in os.walk(output_dir):
        total_files += len(files)

    total_dirs = 0
    for root, dirs, files in os.walk(output_dir):
        total_dirs += len(dirs)

    print("\n" + "=" * 60)
    print("✅ Generation Complete!")
    print("=" * 60)
    print(f"  Scales generated: {len(scale_index)}")
    print(f"  Chords generated: {len(chord_index)}")
    print(f"  Total files: {total_files}")
    print(f"  Total directories: {total_dirs}")
    print(f"  Time elapsed: {elapsed:.1f} seconds")
    print(f"\n  Output: {output_dir}/")
    print(f"  Start exploring: {output_dir}/README.md")


if __name__ == "__main__":
    main()
