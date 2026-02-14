"""
Markdown Documentation Generator
=================================
Creates all .md files for scales and chords.
"""

from __future__ import annotations
import os
import json
from typing import List, Dict, Optional

from .theory import (
    ScaleData, ChordData, DiatonicChordInfo, ChordVoicing,
    generate_scale, generate_chord, generate_all_scales, generate_all_chords,
    get_diatonic_chords, find_compatible_scales, get_chord_tensions,
    get_chord_substitutions, analyze_compatible_notes,
    SCALE_INTERVALS, CHORD_INTERVALS, CHORD_SYMBOL_MAP,
    COMMON_PROGRESSIONS, DIATONIC_CHORDS, ALL_ROOTS,
    _note_index, _spell_note, use_sharps_for_key, TheoryEncoder,
)


def _safe_dir_name(name: str) -> str:
    """Make a filesystem-safe directory name."""
    return name.replace("#", "sharp").replace("/", "_").replace(" ", "_")


# ---------------------------------------------------------------------------
# Scale documentation
# ---------------------------------------------------------------------------

def generate_scale_info_md(scale: ScaleData) -> str:
    """Generate the scale_info.md content."""
    lines = [
        f"# {scale.root} {scale.scale_type.replace('_', ' ').title()} Scale",
        "",
        "## Notes",
        f"**{' - '.join(scale.notes)}**",
        "",
        "## Formula",
        f"`{scale.formula}`",
        "",
        "## Interval Pattern",
        f"`{scale.step_pattern}`",
        "",
        "## Scale Degrees",
        "| Degree | Note |",
        "|--------|------|",
    ]
    for i, (deg, note) in enumerate(zip(scale.degree_labels, scale.notes)):
        lines.append(f"| {deg} | {note} |")

    lines += [
        "",
        "## Characteristic Sound",
        scale.mood,
        "",
        "## Common Genres",
        scale.genres,
        "",
        "## Fingering (Right Hand)",
        scale.fingering_rh,
        "",
        "## Fingering (Left Hand)",
        scale.fingering_lh,
        "",
        "## Keyboard Diagram",
        f"![{scale.root} {scale.scale_type} keyboard](scale_keyboard.png)",
        "",
        "## Staff Notation",
        f"![{scale.root} {scale.scale_type} staff](scale_staff.png)",
        "",
    ]
    return "\n".join(lines)


def generate_compatible_notes_md(scale: ScaleData) -> str:
    """Generate compatible_notes.md."""
    analysis = analyze_compatible_notes(scale)

    lines = [
        f"# Compatible Notes – {scale.root} {scale.scale_type.replace('_', ' ').title()}",
        "",
        "## Consonant Notes (Scale Tones)",
        "These notes are part of the scale and always sound good:",
        "",
        f"**{', '.join(analysis['consonant'])}**",
        "",
        "## Tension Notes",
        "Notes outside the scale that can add color and interest when used carefully:",
        "",
    ]
    if analysis["tension"]:
        lines.append(f"**{', '.join(analysis['tension'])}**")
    else:
        lines.append("*No significant tension notes available.*")

    lines += [
        "",
        "## Avoid Notes",
        "These notes create strong dissonance with key scale tones – use with extreme caution:",
        "",
    ]
    if analysis["avoid"]:
        lines.append(f"**{', '.join(analysis['avoid'])}**")
    else:
        lines.append("*No strongly dissonant avoid notes.*")

    lines += [
        "",
        "## Note-by-Note Analysis",
        "",
        "| Note | Relationship | Usage Tip |",
        "|------|-------------|-----------|",
    ]
    for n in analysis["consonant"]:
        lines.append(f"| {n} | Scale tone | Freely use |")
    for n in analysis["tension"]:
        lines.append(f"| {n} | Tension | Use as passing tone or chromatic approach |")
    for n in analysis["avoid"]:
        lines.append(f"| {n} | Avoid | Creates dissonance with chord tones; use only for effect |")

    return "\n".join(lines)


def generate_chord_progressions_md(scale: ScaleData) -> str:
    """Generate chord_progressions.md."""
    lines = [
        f"# Chord Progressions – {scale.root} {scale.scale_type.replace('_', ' ').title()}",
        "",
    ]

    # Diatonic chords table
    dc = get_diatonic_chords(scale)
    if dc:
        lines += [
            "## Diatonic Chords",
            "",
            "| Degree | Numeral | Triad | 7th Chord | Function |",
            "|--------|---------|-------|-----------|----------|",
        ]
        for d in dc:
            lines.append(f"| {d.degree} | {d.numeral} | {d.triad.symbol} | {d.seventh.symbol} | {d.function} |")

        lines += [
            "",
            "## Functional Harmony",
            "",
            "**Tonic chords** (home/rest): " + ", ".join(
                f"{d.numeral} ({d.triad.symbol})" for d in dc if d.function == "tonic") or "—",
            "",
            "**Subdominant chords** (movement away): " + ", ".join(
                f"{d.numeral} ({d.triad.symbol})" for d in dc if d.function == "subdominant") or "—",
            "",
            "**Dominant chords** (tension/resolution): " + ", ".join(
                f"{d.numeral} ({d.triad.symbol})" for d in dc if d.function == "dominant") or "—",
            "",
        ]

    # Common progressions
    progs = COMMON_PROGRESSIONS.get(scale.scale_type, [])
    if progs:
        lines += [
            "## Common Progressions",
            "",
            "| Name | Numerals | Description |",
            "|------|----------|-------------|",
        ]
        for p in progs:
            lines.append(f"| {p['name']} | {p['numerals']} | {p['description']} |")

        lines += [""]

        # Show progressions with actual chord names
        if dc:
            lines += ["## Progressions in This Key", ""]
            chord_map = {d.numeral.replace("°", "").replace("+", "").lower(): d.triad.symbol for d in dc}
            # Also map uppercase
            for d in dc:
                chord_map[d.numeral.replace("°", "").replace("+", "")] = d.triad.symbol

            for p in progs[:5]:
                parts = p["numerals"].split(" - ")
                actual = []
                for part in parts:
                    clean = part.strip()
                    # Try to map
                    for d in dc:
                        if d.numeral.replace("°", "").replace("+", "") == clean:
                            actual.append(d.triad.symbol)
                            break
                    else:
                        actual.append(clean)
                lines.append(f"- **{p['name']}**: {' → '.join(actual)}")
            lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Chord documentation
# ---------------------------------------------------------------------------

def generate_chord_voicings_md(chord: ChordData) -> str:
    """Generate voicings.md for a chord."""
    lines = [
        f"# {chord.symbol} – Voicings & Inversions",
        "",
        f"**Root:** {chord.root}",
        f"**Type:** {chord.chord_type.replace('_', ' ').title()}",
        f"**Notes:** {', '.join(chord.notes)}",
        f"**Intervals (semitones):** {chord.intervals}",
        "",
        "## Inversions",
        "",
    ]

    for v in chord.voicings:
        lines += [
            f"### {v.name}",
            f"- **Notes:** {', '.join(v.notes)}",
            f"- **MIDI:** {v.midi}",
            "",
        ]

    if chord.shell_voicing:
        lines += [
            "## Shell Voicing (Jazz)",
            f"- **Notes:** {', '.join(chord.shell_voicing.notes)}",
            f"- **MIDI:** {chord.shell_voicing.midi}",
            "- *Shell voicings use only root, 3rd, and 7th – ideal for jazz comping*",
            "",
        ]

    if chord.open_voicing:
        lines += [
            "## Open Voicing",
            f"- **Notes:** {', '.join(chord.open_voicing.notes)}",
            f"- **MIDI:** {chord.open_voicing.midi}",
            "- *Spread voicing for richer, more orchestral sound*",
            "",
        ]

    lines += [
        "## Keyboard Diagrams",
        f"![All inversions](inversions_all.png)",
        "",
    ]

    return "\n".join(lines)


def generate_chord_scales_md(chord: ChordData) -> str:
    """Generate compatible_scales.md for a chord."""
    compatible = find_compatible_scales(chord)

    lines = [
        f"# Compatible Scales – {chord.symbol}",
        "",
        "Scales that contain all chord tones and work for improvisation:",
        "",
        "| Scale | Root | Type |",
        "|-------|------|------|",
    ]

    # Limit to most relevant (same root first, then others)
    same_root = [c for c in compatible if c["root"] == chord.root]
    other = [c for c in compatible if c["root"] != chord.root]

    for c in same_root:
        lines.append(f"| **{c['name']}** | {c['root']} | {c['scale_type']} |")
    for c in other[:20]:  # limit
        lines.append(f"| {c['name']} | {c['root']} | {c['scale_type']} |")

    if len(other) > 20:
        lines.append(f"| *...and {len(other) - 20} more* | | |")

    # Chord tone / tension analysis for a few key scales
    lines += [
        "",
        "## Chord Tone Analysis",
        "",
        f"**Chord tones (strong notes):** {', '.join(chord.notes[:4])}",
        "",
    ]

    # Show analysis for the most common parent scale
    if same_root:
        for sc_info in same_root[:3]:
            sc = generate_scale(sc_info["root"], sc_info["scale_type"])
            tensions = get_chord_tensions(chord, sc.notes)
            lines += [
                f"### Over {sc_info['name']}",
                f"- **Available tensions:** {', '.join(tensions['available_tensions']) if tensions['available_tensions'] else 'None'}",
                f"- **Avoid notes:** {', '.join(tensions['avoid_notes']) if tensions['avoid_notes'] else 'None'}",
                "",
            ]

    # Substitutions
    # Use C major as default context
    dummy_scale = generate_scale(chord.root, "major")
    subs = get_chord_substitutions(chord, dummy_scale)
    lines += [
        "## Chord Substitutions",
        "",
    ]
    for s in subs:
        lines.append(f"- {s}")

    lines += [
        "",
        "## Harmonic Function",
        "",
        f"The {chord.symbol} chord commonly functions as:",
        "",
    ]

    ct = chord.chord_type
    if ct in ["major", "maj7", "maj9"]:
        lines.append("- **Tonic (I)** in the key of " + chord.root)
        sub_root = _spell_note((_note_index(chord.root) + 5) % 12, use_sharps_for_key(chord.root))
        lines.append(f"- **Subdominant (IV)** in the key of {sub_root}")
    elif ct in ["minor", "min7", "min9"]:
        lines.append("- **Tonic (i)** in the key of " + chord.root + " minor")
        rel = _spell_note((_note_index(chord.root) + 3) % 12, use_sharps_for_key(chord.root))
        lines.append(f"- **Supertonic (ii)** in the key of {rel}")
    elif ct in ["dom7", "dom9", "dom11", "dom13"]:
        res = _spell_note((_note_index(chord.root) + 5) % 12, use_sharps_for_key(chord.root))
        lines.append(f"- **Dominant (V7)** resolving to {res}")
    elif ct in ["min7b5"]:
        lines.append("- **Leading tone (viiø)** in minor keys")
    elif ct in ["dim7"]:
        lines.append("- **Diminished passing chord** or dominant substitute")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# JSON data export
# ---------------------------------------------------------------------------

def export_scale_json(scale: ScaleData, path: str):
    """Export scale data as JSON."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = scale.to_dict()
    data["compatible_notes"] = analyze_compatible_notes(scale)

    dc = get_diatonic_chords(scale)
    data["diatonic_chords"] = []
    for d in dc:
        data["diatonic_chords"].append({
            "degree": d.degree,
            "numeral": d.numeral,
            "triad": d.triad.symbol,
            "seventh": d.seventh.symbol,
            "function": d.function,
        })

    data["progressions"] = COMMON_PROGRESSIONS.get(scale.scale_type, [])

    with open(path, "w") as f:
        json.dump(data, f, indent=2, cls=TheoryEncoder)


def export_chord_json(chord: ChordData, path: str):
    """Export chord data as JSON."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = chord.to_dict()
    data["compatible_scales_count"] = len(find_compatible_scales(chord))
    # Include top compatible scales
    compat = find_compatible_scales(chord)
    same_root = [c for c in compat if c["root"] == chord.root]
    data["primary_compatible_scales"] = same_root[:10]

    with open(path, "w") as f:
        json.dump(data, f, indent=2, cls=TheoryEncoder)
