#!/usr/bin/env python3
"""
Generate the embedded JSON data blob for the Piano Learning App.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.theory import (
    generate_scale, generate_chord, get_diatonic_chords,
    analyze_compatible_notes,
    SCALE_INTERVALS, CHORD_INTERVALS, CHORD_SYMBOL_MAP,
    ALL_ROOTS, COMMON_PROGRESSIONS, DIATONIC_CHORDS,
    SCALE_STEP_PATTERNS, SCALE_FORMULAS, SCALE_MOOD, SCALE_GENRES,
    TheoryEncoder,
)
from dataclasses import asdict

def build_app_data():
    scales = []
    for stype in SCALE_INTERVALS:
        for root in ALL_ROOTS:
            s = generate_scale(root, stype)
            compat = analyze_compatible_notes(s)
            dc_raw = get_diatonic_chords(s)
            diatonic = []
            for d in dc_raw:
                diatonic.append({
                    "degree": d.degree,
                    "numeral": d.numeral,
                    "triad_symbol": d.triad.symbol,
                    "triad_notes": d.triad.notes,
                    "triad_midi": d.triad.voicings[0].midi,
                    "seventh_symbol": d.seventh.symbol,
                    "seventh_notes": d.seventh.notes,
                    "seventh_midi": d.seventh.voicings[0].midi,
                    "function": d.function,
                })
            scales.append({
                "root": s.root,
                "type": s.scale_type,
                "notes": s.notes,
                "midi": s.midi_notes,
                "intervals": s.intervals,
                "step_pattern": s.step_pattern,
                "formula": s.formula,
                "mood": s.mood,
                "genres": s.genres,
                "degrees": s.degree_labels,
                "fingering_rh": s.fingering_rh,
                "fingering_lh": s.fingering_lh,
                "compatible": compat,
                "diatonic": diatonic,
                "progressions": COMMON_PROGRESSIONS.get(s.scale_type, []),
            })

    chords = []
    for ctype in CHORD_INTERVALS:
        for root in ALL_ROOTS:
            c = generate_chord(root, ctype)
            voicings = []
            for v in c.voicings:
                voicings.append({"name": v.name, "notes": v.notes, "midi": v.midi})
            if c.shell_voicing:
                voicings.append({"name": c.shell_voicing.name, "notes": c.shell_voicing.notes, "midi": c.shell_voicing.midi})
            if c.open_voicing:
                voicings.append({"name": c.open_voicing.name, "notes": c.open_voicing.notes, "midi": c.open_voicing.midi})
            chords.append({
                "root": c.root,
                "type": c.chord_type,
                "symbol": c.symbol,
                "notes": c.notes,
                "intervals": c.intervals,
                "voicings": voicings,
            })

    return {"scales": scales, "chords": chords}

if __name__ == "__main__":
    data = build_app_data()
    print(json.dumps(data, cls=TheoryEncoder))
