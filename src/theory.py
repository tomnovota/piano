"""
Core Music Theory Engine
========================
Provides all scale, chord, and interval computation.
Uses music21 for accuracy, with pure-Python fallbacks for speed.
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Chromatic note names (sharps canonical; flats as aliases)
SHARPS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLATS  = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]

# Enharmonic mapping – always map to a preferred spelling
ENHARMONIC: Dict[str, str] = {
    "C#": "Db", "Db": "C#",
    "D#": "Eb", "Eb": "D#",
    "F#": "Gb", "Gb": "F#",
    "G#": "Ab", "Ab": "G#",
    "A#": "Bb", "Bb": "A#",
    "E#": "F",  "Fb": "E",
    "B#": "C",  "Cb": "B",
}

ALL_ROOTS = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]

# Which chromatic pitch classes are black keys on the piano
IS_BLACK = {1, 3, 6, 8, 10}  # C#, D#, F#, G#, A#

# Preferred spelling for each key (True = use sharps, False = use flats)
KEY_SPELLING: Dict[str, bool] = {
    "C": True, "G": True, "D": True, "A": True, "E": True, "B": True,
    "F#": True, "Gb": False,
    "F": False, "Bb": False, "Eb": False, "Ab": False, "Db": False,
}

# ---------------------------------------------------------------------------
# Interval patterns (in semitones from root)
# ---------------------------------------------------------------------------

SCALE_INTERVALS: Dict[str, List[int]] = {
    # Diatonic
    "major":            [0, 2, 4, 5, 7, 9, 11],
    "natural_minor":    [0, 2, 3, 5, 7, 8, 10],
    "harmonic_minor":   [0, 2, 3, 5, 7, 8, 11],
    "melodic_minor":    [0, 2, 3, 5, 7, 9, 11],

    # Pentatonic
    "major_pentatonic": [0, 2, 4, 7, 9],
    "minor_pentatonic": [0, 3, 5, 7, 10],

    # Blues
    "blues":            [0, 3, 5, 6, 7, 10],

    # Modes (all built from the major scale pattern shifted)
    "ionian":           [0, 2, 4, 5, 7, 9, 11],   # same as major
    "dorian":           [0, 2, 3, 5, 7, 9, 10],
    "phrygian":         [0, 1, 3, 5, 7, 8, 10],
    "lydian":           [0, 2, 4, 6, 7, 9, 11],
    "mixolydian":       [0, 2, 4, 5, 7, 9, 10],
    "aeolian":          [0, 2, 3, 5, 7, 8, 10],   # same as natural minor
    "locrian":          [0, 1, 3, 5, 6, 8, 10],
}

# Step patterns expressed as W/H strings
SCALE_STEP_PATTERNS: Dict[str, str] = {
    "major":            "W-W-H-W-W-W-H",
    "natural_minor":    "W-H-W-W-H-W-W",
    "harmonic_minor":   "W-H-W-W-H-WH-H",
    "melodic_minor":    "W-H-W-W-W-W-H",
    "major_pentatonic": "W-W-WH-W-WH",
    "minor_pentatonic": "WH-W-W-WH-W",
    "blues":            "WH-W-H-H-WH-W",
    "ionian":           "W-W-H-W-W-W-H",
    "dorian":           "W-H-W-W-W-H-W",
    "phrygian":         "H-W-W-W-H-W-W",
    "lydian":           "W-W-W-H-W-W-H",
    "mixolydian":       "W-W-H-W-W-H-W",
    "aeolian":          "W-H-W-W-H-W-W",
    "locrian":          "H-W-W-H-W-W-W",
}

# Scale degree formulas
SCALE_FORMULAS: Dict[str, str] = {
    "major":            "1 2 3 4 5 6 7",
    "natural_minor":    "1 2 b3 4 5 b6 b7",
    "harmonic_minor":   "1 2 b3 4 5 b6 7",
    "melodic_minor":    "1 2 b3 4 5 6 7",
    "major_pentatonic": "1 2 3 5 6",
    "minor_pentatonic": "1 b3 4 5 b7",
    "blues":            "1 b3 4 b5 5 b7",
    "ionian":           "1 2 3 4 5 6 7",
    "dorian":           "1 2 b3 4 5 6 b7",
    "phrygian":         "1 b2 b3 4 5 b6 b7",
    "lydian":           "1 2 3 #4 5 6 7",
    "mixolydian":       "1 2 3 4 5 6 b7",
    "aeolian":          "1 2 b3 4 5 b6 b7",
    "locrian":          "1 b2 b3 4 b5 b6 b7",
}

# Mood / character descriptions
SCALE_MOOD: Dict[str, str] = {
    "major":            "Bright, happy, triumphant. The most common scale in Western music.",
    "natural_minor":    "Sad, melancholic, dark. Foundation of minor-key music.",
    "harmonic_minor":   "Exotic, dramatic, Middle-Eastern flavour. The raised 7th creates a leading tone.",
    "melodic_minor":    "Smooth, jazzy, sophisticated. Used extensively in jazz improvisation.",
    "major_pentatonic": "Open, folk-like, universally pleasant. Common in pop, country, and rock.",
    "minor_pentatonic": "Bluesy, soulful, versatile. The go-to scale for rock and blues soloing.",
    "blues":            "Gritty, expressive, emotional. The minor pentatonic with an added 'blue note'.",
    "ionian":           "Bright, happy, triumphant (identical to major scale).",
    "dorian":           "Mellow, jazzy, soulful minor. Popular in jazz, funk, and blues.",
    "phrygian":         "Spanish, dark, exotic. Used in flamenco and metal music.",
    "lydian":           "Dreamy, ethereal, floating. Has an otherworldly quality from the #4.",
    "mixolydian":       "Bluesy major, relaxed, rock-oriented. Common in rock and folk.",
    "aeolian":          "Sad, melancholic (identical to natural minor).",
    "locrian":          "Unstable, tense, dissonant. Rarely used as a key center; common over half-diminished chords.",
}

# Genre associations
SCALE_GENRES: Dict[str, str] = {
    "major":            "Pop, Classical, Country, Musical Theatre, Hymns",
    "natural_minor":    "Classical, Rock, Pop ballads, Film scores",
    "harmonic_minor":   "Classical, Metal, Middle-Eastern, Flamenco, Film scores",
    "melodic_minor":    "Jazz, Fusion, Contemporary Classical",
    "major_pentatonic": "Pop, Country, Folk, Rock, World music",
    "minor_pentatonic": "Blues, Rock, Pop, R&B, Metal",
    "blues":            "Blues, Rock, Jazz, R&B, Funk",
    "ionian":           "Pop, Classical, Country",
    "dorian":           "Jazz, Funk, Blues, Soul, R&B",
    "phrygian":         "Flamenco, Metal, Middle-Eastern, Progressive Rock",
    "lydian":           "Film scores, Jazz, Progressive Rock, Dream Pop",
    "mixolydian":       "Rock, Blues, Folk, Country, Jam bands",
    "aeolian":          "Rock, Pop, Classical, Metal",
    "locrian":          "Jazz (over m7b5 chords), Progressive Metal, Experimental",
}

# Fingering patterns (RH = Right Hand, LH = Left Hand)
# Standard fingerings for common keys – we give C and note that others follow same groups
FINGERINGS: Dict[str, Dict[str, str]] = {
    "major": {
        "RH": "1-2-3-1-2-3-4-5 (C,G,D,A,E major) | 2-3-1-2-3-4-1-2 (Db) | varies by key",
        "LH": "5-4-3-2-1-3-2-1 (C,G,D,A,E major) | varies by key",
    },
    "natural_minor": {
        "RH": "1-2-3-1-2-3-4-5 (A,E,D minor) | varies by key",
        "LH": "5-4-3-2-1-3-2-1 (A,E,D minor) | varies by key",
    },
    "_default": {
        "RH": "Follow standard fingering charts for each key. Thumb passes under after finger 3 or 4.",
        "LH": "Mirror of right hand. Thumb passes under after finger 3 or 4.",
    },
}

# ---------------------------------------------------------------------------
# Chord interval templates (semitones from root)
# ---------------------------------------------------------------------------

CHORD_INTERVALS: Dict[str, List[int]] = {
    # Triads
    "major":        [0, 4, 7],
    "minor":        [0, 3, 7],
    "diminished":   [0, 3, 6],
    "augmented":    [0, 4, 8],
    "sus2":         [0, 2, 7],
    "sus4":         [0, 5, 7],

    # Seventh chords
    "maj7":         [0, 4, 7, 11],
    "min7":         [0, 3, 7, 10],
    "dom7":         [0, 4, 7, 10],
    "min7b5":       [0, 3, 6, 10],   # half-diminished
    "dim7":         [0, 3, 6, 9],
    "minmaj7":      [0, 3, 7, 11],
    "aug7":         [0, 4, 8, 10],

    # Extended
    "maj9":         [0, 4, 7, 11, 14],
    "min9":         [0, 3, 7, 10, 14],
    "dom9":         [0, 4, 7, 10, 14],
    "maj11":        [0, 4, 7, 11, 14, 17],
    "min11":        [0, 3, 7, 10, 14, 17],
    "dom11":        [0, 4, 7, 10, 14, 17],
    "maj13":        [0, 4, 7, 11, 14, 17, 21],
    "min13":        [0, 3, 7, 10, 14, 17, 21],
    "dom13":        [0, 4, 7, 10, 14, 17, 21],
}

CHORD_SYMBOL_MAP: Dict[str, str] = {
    "major": "", "minor": "m", "diminished": "dim", "augmented": "aug",
    "sus2": "sus2", "sus4": "sus4",
    "maj7": "maj7", "min7": "m7", "dom7": "7",
    "min7b5": "m7b5", "dim7": "dim7", "minmaj7": "m(maj7)", "aug7": "aug7",
    "maj9": "maj9", "min9": "m9", "dom9": "9",
    "maj11": "maj11", "min11": "m11", "dom11": "11",
    "maj13": "maj13", "min13": "m13", "dom13": "13",
}

# Diatonic chord qualities for each scale type (7-note scales)
DIATONIC_CHORDS: Dict[str, Dict[str, List[str]]] = {
    "major": {
        "triads":  ["major", "minor", "minor", "major", "major", "minor", "diminished"],
        "sevenths": ["maj7", "min7", "min7", "maj7", "dom7", "min7", "min7b5"],
        "numerals": ["I", "ii", "iii", "IV", "V", "vi", "vii°"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "tonic", "dominant"],
    },
    "natural_minor": {
        "triads":  ["minor", "diminished", "major", "minor", "minor", "major", "major"],
        "sevenths": ["min7", "min7b5", "maj7", "min7", "min7", "maj7", "dom7"],
        "numerals": ["i", "ii°", "III", "iv", "v", "VI", "VII"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "subdominant", "subtonic"],
    },
    "harmonic_minor": {
        "triads":  ["minor", "diminished", "augmented", "minor", "major", "major", "diminished"],
        "sevenths": ["minmaj7", "min7b5", "aug7", "min7", "dom7", "maj7", "dim7"],
        "numerals": ["i", "ii°", "III+", "iv", "V", "VI", "vii°"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "subdominant", "dominant"],
    },
    "melodic_minor": {
        "triads":  ["minor", "minor", "augmented", "major", "major", "diminished", "diminished"],
        "sevenths": ["minmaj7", "min7", "aug7", "dom7", "dom7", "min7b5", "min7b5"],
        "numerals": ["i", "ii", "III+", "IV", "V", "vi°", "vii°"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "subdominant", "dominant"],
    },
    "dorian": {
        "triads":  ["minor", "minor", "major", "major", "minor", "diminished", "major"],
        "sevenths": ["min7", "min7", "maj7", "dom7", "min7", "min7b5", "maj7"],
        "numerals": ["i", "ii", "III", "IV", "v", "vi°", "VII"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "subdominant", "subtonic"],
    },
    "phrygian": {
        "triads":  ["minor", "major", "major", "minor", "diminished", "major", "minor"],
        "sevenths": ["min7", "maj7", "dom7", "min7", "min7b5", "maj7", "min7"],
        "numerals": ["i", "II", "III", "iv", "v°", "VI", "vii"],
        "functions": ["tonic", "subtonic", "tonic", "subdominant", "dominant", "subdominant", "subtonic"],
    },
    "lydian": {
        "triads":  ["major", "major", "minor", "diminished", "major", "minor", "minor"],
        "sevenths": ["maj7", "dom7", "min7", "min7b5", "maj7", "min7", "min7"],
        "numerals": ["I", "II", "iii", "#iv°", "V", "vi", "vii"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "tonic", "dominant"],
    },
    "mixolydian": {
        "triads":  ["major", "minor", "diminished", "major", "minor", "minor", "major"],
        "sevenths": ["dom7", "min7", "min7b5", "maj7", "min7", "min7", "maj7"],
        "numerals": ["I", "ii", "iii°", "IV", "v", "vi", "VII"],
        "functions": ["tonic", "subdominant", "dominant", "subdominant", "tonic", "subdominant", "subtonic"],
    },
    "aeolian": {
        "triads":  ["minor", "diminished", "major", "minor", "minor", "major", "major"],
        "sevenths": ["min7", "min7b5", "maj7", "min7", "min7", "maj7", "dom7"],
        "numerals": ["i", "ii°", "III", "iv", "v", "VI", "VII"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "subdominant", "subtonic"],
    },
    "locrian": {
        "triads":  ["diminished", "major", "minor", "minor", "major", "major", "minor"],
        "sevenths": ["min7b5", "maj7", "min7", "min7", "maj7", "dom7", "min7"],
        "numerals": ["i°", "II", "iii", "iv", "V", "VI", "vii"],
        "functions": ["tonic", "subtonic", "tonic", "subdominant", "dominant", "subdominant", "subtonic"],
    },
    "ionian": {
        "triads":  ["major", "minor", "minor", "major", "major", "minor", "diminished"],
        "sevenths": ["maj7", "min7", "min7", "maj7", "dom7", "min7", "min7b5"],
        "numerals": ["I", "ii", "iii", "IV", "V", "vi", "vii°"],
        "functions": ["tonic", "subdominant", "tonic", "subdominant", "dominant", "tonic", "dominant"],
    },
}

# Common chord progressions
COMMON_PROGRESSIONS: Dict[str, List[Dict[str, str]]] = {
    "major": [
        {"name": "I-IV-V-I",        "numerals": "I - IV - V - I",        "description": "The most fundamental progression in Western music"},
        {"name": "I-V-vi-IV",       "numerals": "I - V - vi - IV",       "description": "The 'pop' progression (used in hundreds of hit songs)"},
        {"name": "I-vi-IV-V",       "numerals": "I - vi - IV - V",       "description": "'50s doo-wop progression"},
        {"name": "ii-V-I",          "numerals": "ii - V - I",            "description": "The most important jazz progression"},
        {"name": "I-IV-vi-V",       "numerals": "I - IV - vi - V",       "description": "Common pop/rock progression"},
        {"name": "I-ii-IV-V",       "numerals": "I - ii - IV - V",       "description": "Gospel/soul progression"},
        {"name": "vi-IV-I-V",       "numerals": "vi - IV - I - V",       "description": "Emotional pop progression"},
        {"name": "I-V-IV-V",        "numerals": "I - V - IV - V",        "description": "Rock 'n' roll turnaround"},
    ],
    "natural_minor": [
        {"name": "i-iv-v-i",        "numerals": "i - iv - v - i",        "description": "Basic minor progression"},
        {"name": "i-VI-III-VII",    "numerals": "i - VI - III - VII",    "description": "Andalusian-style minor progression"},
        {"name": "i-iv-VII-III",    "numerals": "i - iv - VII - III",    "description": "Common pop minor progression"},
        {"name": "i-VII-VI-V",      "numerals": "i - VII - VI - V",      "description": "Andalusian cadence"},
        {"name": "i-VI-iv-V",       "numerals": "i - VI - iv - V",       "description": "Dramatic minor progression"},
    ],
    "harmonic_minor": [
        {"name": "i-iv-V-i",        "numerals": "i - iv - V - i",        "description": "Classical minor cadence (V is major due to raised 7th)"},
        {"name": "i-iv-V7-i",       "numerals": "i - iv - V7 - i",       "description": "Strong classical resolution"},
        {"name": "i-VI-ii°-V",      "numerals": "i - VI - ii° - V",      "description": "Dramatic classical progression"},
    ],
    "melodic_minor": [
        {"name": "i-ii-V-i",        "numerals": "i - ii - V - i",        "description": "Jazz minor ii-V-i"},
        {"name": "i-IV-V-i",        "numerals": "i - IV - V - i",        "description": "Melodic minor cadence"},
    ],
    "dorian": [
        {"name": "i-IV-i",          "numerals": "i - IV - i",            "description": "Signature Dorian vamp (minor with major IV)"},
        {"name": "i-ii-III-IV",     "numerals": "i - ii - III - IV",     "description": "Dorian ascending progression"},
    ],
    "mixolydian": [
        {"name": "I-VII-IV-I",      "numerals": "I - VII - IV - I",      "description": "Mixolydian rock progression (flat VII)"},
        {"name": "I-VII-I",         "numerals": "I - VII - I",           "description": "Classic rock/blues turnaround"},
    ],
    "phrygian": [
        {"name": "i-II-i",          "numerals": "i - II - i",            "description": "Phrygian cadence (half-step movement)"},
        {"name": "i-II-III-II",     "numerals": "i - II - III - II",     "description": "Flamenco-style progression"},
    ],
    "lydian": [
        {"name": "I-II-I",          "numerals": "I - II - I",            "description": "Lydian floating progression"},
        {"name": "I-II-vii-I",      "numerals": "I - II - vii - I",      "description": "Lydian cadence"},
    ],
}

# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def note_to_midi(note: str, octave: int = 4) -> int:
    """Convert note name + octave to MIDI number."""
    idx = _note_index(note)
    return 12 * (octave + 1) + idx


def midi_to_note(midi: int) -> Tuple[str, int]:
    """Convert MIDI number to (note_name, octave)."""
    octave = (midi // 12) - 1
    idx = midi % 12
    return SHARPS[idx], octave


def _note_index(note: str) -> int:
    """Return 0-11 chromatic index for a note name."""
    note = note.strip()
    if note in SHARPS:
        return SHARPS.index(note)
    if note in FLATS:
        return FLATS.index(note)
    # Handle double sharps/flats and enharmonics
    if note in ENHARMONIC:
        equiv = ENHARMONIC[note]
        if equiv in SHARPS:
            return SHARPS.index(equiv)
        if equiv in FLATS:
            return FLATS.index(equiv)
    raise ValueError(f"Unknown note: {note}")


def _spell_note(index: int, use_sharps: bool = True) -> str:
    """Return note name for a chromatic index 0-11."""
    return SHARPS[index % 12] if use_sharps else FLATS[index % 12]


def use_sharps_for_key(root: str) -> bool:
    """Determine whether to use sharps or flats for this key."""
    return KEY_SPELLING.get(root, root in SHARPS and "#" in root or root in ["C", "G", "D", "A", "E", "B"])


# ---------------------------------------------------------------------------
# Scale Generation
# ---------------------------------------------------------------------------

@dataclass
class ScaleData:
    root: str
    scale_type: str
    notes: List[str]
    midi_notes: List[int]      # 2 octaves worth
    intervals: List[int]
    step_pattern: str
    formula: str
    mood: str
    genres: str
    fingering_rh: str
    fingering_lh: str
    degree_labels: List[str]   # ["1","2","3",...] or ["1","b3","4","5","b7"]

    def to_dict(self) -> dict:
        return asdict(self)


def generate_scale(root: str, scale_type: str) -> ScaleData:
    """Generate complete scale data for a given root and type."""
    intervals = SCALE_INTERVALS[scale_type]
    root_idx = _note_index(root)
    sharps = use_sharps_for_key(root)

    notes = [_spell_note((root_idx + iv) % 12, sharps) for iv in intervals]

    # Generate 2 octaves of MIDI notes starting from octave 4
    base_midi = note_to_midi(root, 4)
    midi_notes = []
    for octave_offset in range(2):
        for iv in intervals:
            midi_notes.append(base_midi + iv + 12 * octave_offset)
    # Add the final root to complete second octave
    midi_notes.append(base_midi + 24)

    step_pattern = SCALE_STEP_PATTERNS.get(scale_type, "")
    formula = SCALE_FORMULAS.get(scale_type, "")
    mood = SCALE_MOOD.get(scale_type, "")
    genres = SCALE_GENRES.get(scale_type, "")

    fing = FINGERINGS.get(scale_type, FINGERINGS["_default"])
    fingering_rh = fing.get("RH", FINGERINGS["_default"]["RH"])
    fingering_lh = fing.get("LH", FINGERINGS["_default"]["LH"])

    degree_labels = formula.split()

    return ScaleData(
        root=root, scale_type=scale_type,
        notes=notes, midi_notes=midi_notes,
        intervals=intervals, step_pattern=step_pattern,
        formula=formula, mood=mood, genres=genres,
        fingering_rh=fingering_rh, fingering_lh=fingering_lh,
        degree_labels=degree_labels,
    )


# ---------------------------------------------------------------------------
# Compatible Notes / Tension Analysis
# ---------------------------------------------------------------------------

def analyze_compatible_notes(scale: ScaleData) -> Dict[str, List[str]]:
    """Determine consonant, tension, and avoid notes for a scale."""
    root_idx = _note_index(scale.root)
    sharps = use_sharps_for_key(scale.root)
    scale_indices = set((_note_index(n)) % 12 for n in scale.notes)

    consonant = list(scale.notes)

    tension_notes = []
    avoid_notes = []

    for i in range(12):
        if i not in scale_indices:
            note = _spell_note(i, sharps)
            # Check if it's a half step above a chord tone (scale degrees 1,3,5)
            # These are generally "avoid" notes
            important_degrees = [0]  # root
            if len(scale.intervals) >= 3:
                important_degrees.append(scale.intervals[2])  # 3rd
            if len(scale.intervals) >= 5:
                important_degrees.append(scale.intervals[4])  # 5th

            is_avoid = False
            for deg in important_degrees:
                deg_abs = (root_idx + deg) % 12
                if i == (deg_abs + 1) % 12:  # half step above
                    is_avoid = True
                    break

            if is_avoid:
                avoid_notes.append(note)
            else:
                tension_notes.append(note)

    return {
        "consonant": consonant,
        "tension": tension_notes,
        "avoid": avoid_notes,
    }


# ---------------------------------------------------------------------------
# Chord Generation
# ---------------------------------------------------------------------------

@dataclass
class ChordVoicing:
    name: str           # e.g. "Root position", "1st inversion"
    notes: List[str]    # note names with octave: ["C4", "E4", "G4"]
    midi: List[int]

@dataclass
class ChordData:
    root: str
    chord_type: str
    symbol: str              # e.g. "Cmaj7"
    notes: List[str]         # note names without octave
    intervals: List[int]
    voicings: List[ChordVoicing]
    shell_voicing: Optional[ChordVoicing]
    open_voicing: Optional[ChordVoicing]

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def generate_chord(root: str, chord_type: str) -> ChordData:
    """Generate a chord with all inversions and voicings."""
    intervals = CHORD_INTERVALS[chord_type]
    root_idx = _note_index(root)
    sharps = use_sharps_for_key(root)

    notes = [_spell_note((root_idx + iv) % 12, sharps) for iv in intervals]
    symbol = root + CHORD_SYMBOL_MAP[chord_type]

    # Generate voicings (inversions)
    voicings = []
    base_midi = note_to_midi(root, 4)

    # Root position
    root_pos_midi = [base_midi + iv for iv in intervals]
    root_pos_notes = [f"{_spell_note(m % 12, sharps)}{(m // 12) - 1}" for m in root_pos_midi]
    voicings.append(ChordVoicing("Root position", root_pos_notes, root_pos_midi))

    # Inversions
    num_notes = len(intervals)
    for inv in range(1, num_notes):
        inv_midi = list(root_pos_midi)
        # Move the bottom 'inv' notes up an octave
        for i in range(inv):
            inv_midi[i] += 12
        inv_midi.sort()
        inv_notes = [f"{_spell_note(m % 12, sharps)}{(m // 12) - 1}" for m in inv_midi]
        inv_name = ["Root position", "1st inversion", "2nd inversion", "3rd inversion"][min(inv, 3)]
        voicings.append(ChordVoicing(inv_name, inv_notes, inv_midi))

    # Shell voicing (for 7th chords: root + 3rd + 7th)
    shell = None
    if len(intervals) >= 4:
        shell_intervals = [intervals[0], intervals[1], intervals[3]]
        shell_midi = [base_midi + iv for iv in shell_intervals]
        shell_notes = [f"{_spell_note(m % 12, sharps)}{(m // 12) - 1}" for m in shell_midi]
        shell = ChordVoicing("Shell voicing (R-3-7)", shell_notes, shell_midi)

    # Open voicing (spread across wider range)
    open_v = None
    if len(intervals) >= 3:
        open_midi = [base_midi + intervals[0],
                     base_midi + intervals[1] + 12,  # 3rd up an octave
                     base_midi + intervals[2]]
        if len(intervals) >= 4:
            open_midi.append(base_midi + intervals[3] + 12)
        open_midi.sort()
        open_notes = [f"{_spell_note(m % 12, sharps)}{(m // 12) - 1}" for m in open_midi]
        open_v = ChordVoicing("Open voicing", open_notes, open_midi)

    return ChordData(
        root=root, chord_type=chord_type, symbol=symbol,
        notes=notes, intervals=intervals,
        voicings=voicings, shell_voicing=shell, open_voicing=open_v,
    )


# ---------------------------------------------------------------------------
# Diatonic Chord Analysis
# ---------------------------------------------------------------------------

@dataclass
class DiatonicChordInfo:
    degree: int
    numeral: str
    triad: ChordData
    seventh: ChordData
    function: str


def get_diatonic_chords(scale: ScaleData) -> List[DiatonicChordInfo]:
    """Build diatonic triads and 7th chords from a scale."""
    dc = DIATONIC_CHORDS.get(scale.scale_type)
    if dc is None:
        return []

    result = []
    for i, note in enumerate(scale.notes):
        if i >= len(dc["triads"]):
            break
        triad = generate_chord(note, dc["triads"][i])
        seventh = generate_chord(note, dc["sevenths"][i])
        result.append(DiatonicChordInfo(
            degree=i + 1,
            numeral=dc["numerals"][i],
            triad=triad,
            seventh=seventh,
            function=dc["functions"][i],
        ))
    return result


# ---------------------------------------------------------------------------
# Chord-Scale Relationships
# ---------------------------------------------------------------------------

def find_compatible_scales(chord: ChordData) -> List[Dict[str, str]]:
    """Find scales that contain all chord tones."""
    chord_indices = set(_note_index(n) % 12 for n in chord.notes[:4])  # use up to 4 notes
    compatible = []

    for root in ALL_ROOTS:
        root_idx = _note_index(root)
        for stype, intervals in SCALE_INTERVALS.items():
            scale_indices = set((root_idx + iv) % 12 for iv in intervals)
            if chord_indices.issubset(scale_indices):
                compatible.append({
                    "root": root,
                    "scale_type": stype,
                    "name": f"{root} {stype.replace('_', ' ').title()}",
                })

    return compatible


def get_chord_tensions(chord: ChordData, scale_notes: List[str]) -> Dict[str, List[str]]:
    """Analyze available tensions for a chord within a scale context."""
    chord_indices = set(_note_index(n) % 12 for n in chord.notes)
    scale_indices = [_note_index(n) % 12 for n in scale_notes]
    root_idx = _note_index(chord.root)
    sharps = use_sharps_for_key(chord.root)

    chord_tones = list(chord.notes)
    available_tensions = []
    avoid_notes = []

    for si in scale_indices:
        if si not in chord_indices:
            note = _spell_note(si, sharps)
            # Interval from chord root
            interval = (si - root_idx) % 12
            # 9 = 2 semitones (or 14), 11 = 5 semitones (or 17), 13 = 9 semitones (or 21)
            # Check if half step above a chord tone
            is_avoid = any((si - ci) % 12 == 1 for ci in chord_indices if ci != si)
            if is_avoid:
                avoid_notes.append(note)
            else:
                available_tensions.append(note)

    return {
        "chord_tones": chord_tones,
        "available_tensions": available_tensions,
        "avoid_notes": avoid_notes,
    }


def get_chord_substitutions(chord: ChordData, scale: ScaleData) -> List[str]:
    """Suggest common chord substitutions."""
    subs = []
    ct = chord.chord_type
    root = chord.root
    sharps = use_sharps_for_key(root)
    root_idx = _note_index(root)

    # Tritone substitution for dominant chords
    if "dom" in ct or ct == "dom7":
        tritone_root = _spell_note((root_idx + 6) % 12, sharps)
        subs.append(f"{tritone_root}7 (tritone substitution)")

    # Relative major/minor substitution
    if "minor" in ct or ct in ["min7", "minor"]:
        rel_major = _spell_note((root_idx + 3) % 12, sharps)
        subs.append(f"{rel_major} (relative major)")
    elif ct in ["major", "maj7"]:
        rel_minor = _spell_note((root_idx + 9) % 12, sharps)
        subs.append(f"{rel_minor}m (relative minor)")

    # Diminished approach
    if ct in ["dom7"]:
        dim_root = _spell_note((root_idx + 1) % 12, sharps)
        subs.append(f"{dim_root}dim7 (diminished approach)")

    # Modal interchange
    if ct in ["major", "maj7"]:
        subs.append(f"{root}m (modal interchange from parallel minor)")

    return subs if subs else ["No common substitutions"]


# ---------------------------------------------------------------------------
# Master data generation
# ---------------------------------------------------------------------------

def generate_all_scales() -> List[ScaleData]:
    """Generate data for every scale in every key."""
    all_scales = []
    for scale_type in SCALE_INTERVALS:
        for root in ALL_ROOTS:
            all_scales.append(generate_scale(root, scale_type))
    return all_scales


def generate_all_chords() -> List[ChordData]:
    """Generate data for every chord type in every key."""
    all_chords = []
    for chord_type in CHORD_INTERVALS:
        for root in ALL_ROOTS:
            all_chords.append(generate_chord(root, chord_type))
    return all_chords


# ---------------------------------------------------------------------------
# JSON export helpers
# ---------------------------------------------------------------------------

class TheoryEncoder(json.JSONEncoder):
    def default(self, obj):
        if hasattr(obj, "to_dict"):
            return obj.to_dict()
        if hasattr(obj, "__dataclass_fields__"):
            return asdict(obj)
        return super().default(obj)


if __name__ == "__main__":
    # Quick self-test
    s = generate_scale("C", "major")
    print(f"C Major: {s.notes}")
    print(f"Intervals: {s.step_pattern}")

    c = generate_chord("C", "maj7")
    print(f"\nCmaj7 notes: {c.notes}")
    for v in c.voicings:
        print(f"  {v.name}: {v.notes}")

    dc = get_diatonic_chords(s)
    for d in dc:
        print(f"  Degree {d.degree} ({d.numeral}): {d.triad.symbol} / {d.seventh.symbol} - {d.function}")
