"""
Piano Keyboard Visualization Module
====================================
Generates high-quality piano keyboard diagrams with highlighted notes,
and staff notation representations using matplotlib.
"""

from __future__ import annotations
import os
from typing import List, Dict, Optional, Tuple, Set

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
import numpy as np

from .theory import (
    ScaleData, ChordData, ChordVoicing,
    _note_index, _spell_note, use_sharps_for_key,
    SHARPS, FLATS,
    note_to_midi, midi_to_note,
)

# ---------------------------------------------------------------------------
# Constants for keyboard drawing
# ---------------------------------------------------------------------------

# White key dimensions
WHITE_KEY_W = 1.0
WHITE_KEY_H = 5.0

# Black key dimensions
BLACK_KEY_W = 0.65
BLACK_KEY_H = 3.2

# Colors
COLOR_BG = "#FAFAFA"
COLOR_WHITE_KEY = "#FFFFFF"
COLOR_WHITE_KEY_BORDER = "#AAAAAA"
COLOR_BLACK_KEY = "#222222"
COLOR_ROOT = "#E53935"         # Red for root
COLOR_CHORD_TONE = "#1E88E5"   # Blue for chord tones
COLOR_SCALE_TONE = "#43A047"   # Green for scale tones
COLOR_TENSION = "#FF9800"      # Orange for tension notes
COLOR_TEXT_DARK = "#222222"
COLOR_TEXT_LIGHT = "#FFFFFF"
COLOR_HIGHLIGHT_BORDER = "#000000"

# Which positions (0-6 within octave of white keys) have a black key to the right
# C=0, D=1, E=2, F=3, G=4, A=5, B=6
# Black keys: C#(between C,D), D#(between D,E), F#(between F,G), G#(between G,A), A#(between A,B)
BLACK_KEY_POSITIONS = {0, 1, 3, 4, 5}  # C, D, F, G, A have black key to right

# Mapping from chromatic note index to (is_white, white_key_offset_in_octave)
# White keys: C=0, D=1, E=2, F=3, G=4, A=5, B=6
# Black keys are between white keys
CHROMATIC_TO_WHITE = {
    0: 0,   # C
    2: 1,   # D
    4: 2,   # E
    5: 3,   # F
    7: 4,   # G
    9: 5,   # A
    11: 6,  # B
}

IS_BLACK = {1, 3, 6, 8, 10}  # C#, D#, F#, G#, A#

NOTE_NAMES_IN_OCTAVE = ["C", "C#/Db", "D", "D#/Eb", "E", "F",
                        "F#/Gb", "G", "G#/Ab", "A", "A#/Bb", "B"]


def _get_white_key_x(midi_note: int) -> float:
    """Get x position for a white key given its MIDI number."""
    octave = (midi_note // 12) - 1
    pc = midi_note % 12
    white_offset = CHROMATIC_TO_WHITE.get(pc, -1)
    if white_offset == -1:
        return -1  # Not a white key
    return octave * 7 + white_offset


def _get_key_x_center(midi_note: int, start_white_x: float) -> Tuple[float, bool]:
    """Get x center position for any key (white or black), relative to keyboard start.
    Returns (x_center, is_black_key).
    """
    octave = (midi_note // 12) - 1
    pc = midi_note % 12
    is_black = pc in IS_BLACK

    if not is_black:
        white_idx = CHROMATIC_TO_WHITE[pc]
        abs_white = octave * 7 + white_idx
        x = (abs_white - start_white_x) * WHITE_KEY_W + WHITE_KEY_W / 2
        return x, False
    else:
        # Black key is between two white keys
        # Find the white key to the left
        left_white_pc = pc - 1
        left_white_idx = CHROMATIC_TO_WHITE[left_white_pc]
        abs_white = octave * 7 + left_white_idx
        x = (abs_white - start_white_x) * WHITE_KEY_W + WHITE_KEY_W
        return x, True


def draw_keyboard(
    highlighted_notes: List[int],          # MIDI note numbers to highlight
    root_notes: Optional[List[int]] = None,  # MIDI notes that are root
    chord_tones: Optional[List[int]] = None, # MIDI notes that are chord tones
    tension_notes: Optional[List[int]] = None,  # MIDI notes that are tensions
    note_labels: Optional[Dict[int, str]] = None,  # Custom labels per MIDI note
    title: str = "",
    start_octave: int = 3,
    num_octaves: int = 2,
    figsize: Optional[Tuple[float, float]] = None,
    dpi: int = 300,
    save_path: Optional[str] = None,
    show_all_note_names: bool = False,
) -> Optional[plt.Figure]:
    """
    Draw a piano keyboard diagram with highlighted notes.

    Parameters
    ----------
    highlighted_notes : list of MIDI numbers
        Notes to highlight (scale tones by default, green)
    root_notes : list of MIDI numbers, optional
        Root notes to highlight in red
    chord_tones : list of MIDI numbers, optional
        Chord tones to highlight in blue
    tension_notes : list of MIDI numbers, optional
        Tension notes to highlight in orange
    note_labels : dict mapping MIDI -> label string, optional
    title : str
    start_octave : int
    num_octaves : int
    figsize : tuple
    dpi : int
    save_path : str, optional
    show_all_note_names : bool

    Returns
    -------
    matplotlib Figure or None
    """
    if root_notes is None:
        root_notes = []
    if chord_tones is None:
        chord_tones = []
    if tension_notes is None:
        tension_notes = []
    if note_labels is None:
        note_labels = {}

    root_set = set(root_notes)
    chord_set = set(chord_tones)
    tension_set = set(tension_notes)
    highlight_set = set(highlighted_notes)

    # Calculate keyboard range
    start_midi = 12 * (start_octave + 1)  # C of start_octave
    end_midi = start_midi + num_octaves * 12

    # Count white keys
    white_keys = []
    black_keys = []
    for m in range(start_midi, end_midi + 1):  # +1 to include final C
        pc = m % 12
        if pc not in IS_BLACK:
            white_keys.append(m)
        else:
            black_keys.append(m)

    num_white = len(white_keys)
    start_white_x = _get_white_key_x(start_midi)

    if figsize is None:
        figsize = (max(num_white * 0.65, 8), 4.0)

    fig, ax = plt.subplots(1, 1, figsize=figsize, dpi=dpi)
    ax.set_xlim(-0.1, num_white * WHITE_KEY_W + 0.1)
    ax.set_ylim(-0.8, WHITE_KEY_H + 0.5)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor(COLOR_BG)

    # Draw white keys first
    for midi in white_keys:
        x_center, _ = _get_key_x_center(midi, start_white_x)
        x = x_center - WHITE_KEY_W / 2

        # Determine color
        if midi in root_set:
            facecolor = COLOR_ROOT
        elif midi in chord_set:
            facecolor = COLOR_CHORD_TONE
        elif midi in tension_set:
            facecolor = COLOR_TENSION
        elif midi in highlight_set:
            facecolor = COLOR_SCALE_TONE
        else:
            facecolor = COLOR_WHITE_KEY

        rect = FancyBboxPatch(
            (x, 0), WHITE_KEY_W * 0.95, WHITE_KEY_H,
            boxstyle="round,pad=0.03",
            facecolor=facecolor,
            edgecolor=COLOR_WHITE_KEY_BORDER,
            linewidth=1.0,
        )
        ax.add_patch(rect)

        # Note name label
        note_name, octave = midi_to_note(midi)
        label = note_labels.get(midi, note_name if (midi in highlight_set or midi in root_set or show_all_note_names) else "")
        if label:
            text_color = COLOR_TEXT_LIGHT if facecolor not in [COLOR_WHITE_KEY, COLOR_TENSION] else COLOR_TEXT_DARK
            if facecolor == COLOR_TENSION:
                text_color = COLOR_TEXT_DARK
            ax.text(x_center, 0.5, label, ha="center", va="center",
                    fontsize=7, fontweight="bold", color=text_color)

    # Draw black keys on top
    for midi in black_keys:
        x_center, _ = _get_key_x_center(midi, start_white_x)
        x = x_center - BLACK_KEY_W / 2

        if midi in root_set:
            facecolor = COLOR_ROOT
        elif midi in chord_set:
            facecolor = COLOR_CHORD_TONE
        elif midi in tension_set:
            facecolor = COLOR_TENSION
        elif midi in highlight_set:
            facecolor = "#444444"  # slightly lighter than normal black
        else:
            facecolor = COLOR_BLACK_KEY

        rect = FancyBboxPatch(
            (x, WHITE_KEY_H - BLACK_KEY_H), BLACK_KEY_W, BLACK_KEY_H,
            boxstyle="round,pad=0.03",
            facecolor=facecolor,
            edgecolor="#111111",
            linewidth=0.8,
        )
        ax.add_patch(rect)

        note_name, octave = midi_to_note(midi)
        sharps_name = note_name
        label = note_labels.get(midi, "")
        if not label and (midi in highlight_set or midi in root_set):
            label = sharps_name

        if label:
            text_color = COLOR_TEXT_LIGHT
            if facecolor == COLOR_TENSION:
                text_color = COLOR_TEXT_DARK
            ax.text(x_center, WHITE_KEY_H - BLACK_KEY_H + 0.4, label,
                    ha="center", va="center", fontsize=5.5,
                    fontweight="bold", color=text_color)

    # Title
    if title:
        ax.text(num_white * WHITE_KEY_W / 2, WHITE_KEY_H + 0.3, title,
                ha="center", va="bottom", fontsize=12, fontweight="bold",
                color=COLOR_TEXT_DARK)

    # Legend
    legend_items = []
    if root_notes:
        legend_items.append(("Root", COLOR_ROOT))
    if chord_tones:
        legend_items.append(("Chord Tone", COLOR_CHORD_TONE))
    if highlighted_notes:
        legend_items.append(("Scale Tone", COLOR_SCALE_TONE))
    if tension_notes:
        legend_items.append(("Tension", COLOR_TENSION))

    for i, (lbl, color) in enumerate(legend_items):
        lx = 0.3 + i * 2.5
        ax.add_patch(patches.Rectangle((lx, -0.6), 0.4, 0.3,
                                        facecolor=color, edgecolor="none"))
        ax.text(lx + 0.55, -0.45, lbl, fontsize=6, va="center", color=COLOR_TEXT_DARK)

    plt.tight_layout()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, dpi=dpi, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        plt.close(fig)
        return None

    return fig


# ---------------------------------------------------------------------------
# Convenience wrappers
# ---------------------------------------------------------------------------

def draw_scale_keyboard(
    scale: ScaleData,
    save_path: Optional[str] = None,
    start_octave: int = 3,
    num_octaves: int = 2,
) -> Optional[plt.Figure]:
    """Draw a keyboard diagram for a scale."""
    root_idx = _note_index(scale.root)
    root_midis = [note_to_midi(scale.root, start_octave + i) for i in range(num_octaves + 1)]

    highlight_midis = []
    for oct in range(start_octave, start_octave + num_octaves + 1):
        for iv in scale.intervals:
            m = 12 * (oct + 1) + root_idx + iv
            if 12 * (start_octave + 1) <= m <= 12 * (start_octave + num_octaves + 1):
                highlight_midis.append(m)

    # Labels: show note name + degree
    labels = {}
    for m in highlight_midis:
        pc = m % 12
        sharps = use_sharps_for_key(scale.root)
        note_name = _spell_note(pc, sharps)
        # Find degree
        rel = (pc - root_idx) % 12
        if rel in scale.intervals:
            deg_idx = scale.intervals.index(rel)
            if deg_idx < len(scale.degree_labels):
                labels[m] = f"{note_name}\n{scale.degree_labels[deg_idx]}"
            else:
                labels[m] = note_name
        else:
            labels[m] = note_name

    title = f"{scale.root} {scale.scale_type.replace('_', ' ').title()} Scale"

    return draw_keyboard(
        highlighted_notes=highlight_midis,
        root_notes=root_midis,
        note_labels=labels,
        title=title,
        start_octave=start_octave,
        num_octaves=num_octaves,
        save_path=save_path,
    )


def draw_chord_keyboard(
    chord: ChordData,
    voicing_index: int = 0,
    save_path: Optional[str] = None,
    start_octave: int = 3,
    num_octaves: int = 2,
    title_suffix: str = "",
) -> Optional[plt.Figure]:
    """Draw a keyboard diagram for a specific chord voicing."""
    if voicing_index >= len(chord.voicings):
        voicing_index = 0

    voicing = chord.voicings[voicing_index]
    midis = voicing.midi

    root_idx = _note_index(chord.root)
    root_midis = [m for m in midis if m % 12 == root_idx]

    chord_tone_midis = [m for m in midis if m % 12 != root_idx]

    labels = {}
    for m in midis:
        pc = m % 12
        sharps = use_sharps_for_key(chord.root)
        labels[m] = _spell_note(pc, sharps)

    title = f"{chord.symbol} - {voicing.name}"
    if title_suffix:
        title += f" {title_suffix}"

    return draw_keyboard(
        highlighted_notes=[],
        root_notes=root_midis,
        chord_tones=chord_tone_midis,
        note_labels=labels,
        title=title,
        start_octave=start_octave,
        num_octaves=num_octaves,
        save_path=save_path,
    )


def draw_all_chord_inversions(
    chord: ChordData,
    save_path: Optional[str] = None,
    start_octave: int = 3,
) -> Optional[plt.Figure]:
    """Draw all inversions of a chord in a single figure."""
    n_voicings = len(chord.voicings)
    extra = 0
    if chord.shell_voicing:
        extra += 1
    if chord.open_voicing:
        extra += 1
    total = n_voicings + extra

    fig, axes = plt.subplots(total, 1, figsize=(10, 2.5 * total), dpi=200)
    if total == 1:
        axes = [axes]

    all_voicings = list(chord.voicings)
    if chord.shell_voicing:
        all_voicings.append(chord.shell_voicing)
    if chord.open_voicing:
        all_voicings.append(chord.open_voicing)

    root_idx = _note_index(chord.root)
    sharps = use_sharps_for_key(chord.root)

    for idx, (ax, voicing) in enumerate(zip(axes, all_voicings)):
        # Determine range
        min_midi = min(voicing.midi) - 2
        max_midi = max(voicing.midi) + 2
        # Round to octave boundaries
        s_oct = (min_midi // 12) - 1
        e_oct = (max_midi // 12) - 1 + 1
        num_oct = max(e_oct - s_oct, 2)

        start_m = 12 * (s_oct + 1)
        end_m = 12 * (s_oct + num_oct + 1)

        # Count white keys in this range
        wk = [m for m in range(start_m, end_m + 1) if m % 12 not in IS_BLACK]
        bk = [m for m in range(start_m, end_m) if m % 12 in IS_BLACK]
        num_white = len(wk)
        start_white_x = _get_white_key_x(start_m)

        ax.set_xlim(-0.1, num_white * WHITE_KEY_W + 0.1)
        ax.set_ylim(-0.3, WHITE_KEY_H + 0.5)
        ax.set_aspect("equal")
        ax.axis("off")

        root_midis = [m for m in voicing.midi if m % 12 == root_idx]
        chord_midis = [m for m in voicing.midi if m % 12 != root_idx]
        all_midis = set(voicing.midi)

        # Draw white keys
        for midi in wk:
            x_center, _ = _get_key_x_center(midi, start_white_x)
            x = x_center - WHITE_KEY_W / 2
            if midi in root_midis:
                fc = COLOR_ROOT
            elif midi in chord_midis:
                fc = COLOR_CHORD_TONE
            else:
                fc = COLOR_WHITE_KEY

            rect = FancyBboxPatch((x, 0), WHITE_KEY_W * 0.95, WHITE_KEY_H,
                                  boxstyle="round,pad=0.03", facecolor=fc,
                                  edgecolor=COLOR_WHITE_KEY_BORDER, linewidth=0.8)
            ax.add_patch(rect)

            if midi in all_midis:
                note = _spell_note(midi % 12, sharps)
                tc = COLOR_TEXT_LIGHT if fc != COLOR_WHITE_KEY else COLOR_TEXT_DARK
                ax.text(x_center, 0.5, note, ha="center", va="center",
                        fontsize=7, fontweight="bold", color=tc)

        # Draw black keys
        for midi in bk:
            x_center, _ = _get_key_x_center(midi, start_white_x)
            x = x_center - BLACK_KEY_W / 2
            if midi in root_midis:
                fc = COLOR_ROOT
            elif midi in chord_midis:
                fc = COLOR_CHORD_TONE
            else:
                fc = COLOR_BLACK_KEY

            rect = FancyBboxPatch((x, WHITE_KEY_H - BLACK_KEY_H), BLACK_KEY_W, BLACK_KEY_H,
                                  boxstyle="round,pad=0.03", facecolor=fc,
                                  edgecolor="#111111", linewidth=0.6)
            ax.add_patch(rect)

            if midi in all_midis:
                note = _spell_note(midi % 12, sharps)
                ax.text(x_center, WHITE_KEY_H - BLACK_KEY_H + 0.4, note,
                        ha="center", va="center", fontsize=5.5,
                        fontweight="bold", color=COLOR_TEXT_LIGHT)

        ax.set_title(f"{chord.symbol} – {voicing.name}: {', '.join(voicing.notes)}",
                     fontsize=9, fontweight="bold", pad=5)

    fig.suptitle(f"{chord.symbol} – All Voicings", fontsize=14, fontweight="bold", y=1.01)
    plt.tight_layout()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, dpi=200, bbox_inches="tight", facecolor=COLOR_BG)
        plt.close(fig)
        return None

    return fig


# ---------------------------------------------------------------------------
# Staff Notation (simplified text-based for markdown + image)
# ---------------------------------------------------------------------------

def draw_staff_notation(
    notes: List[int],
    title: str = "",
    save_path: Optional[str] = None,
    clef: str = "treble",
    dpi: int = 300,
) -> Optional[plt.Figure]:
    """
    Draw a simplified staff notation showing notes on lines/spaces.
    Uses matplotlib to render 5-line staff with note heads.
    """
    fig, ax = plt.subplots(1, 1, figsize=(max(len(notes) * 0.8 + 2, 6), 3), dpi=dpi)
    ax.set_xlim(-0.5, max(len(notes) * 0.8 + 1, 5))
    ax.set_ylim(-4, 14)
    ax.axis("off")
    fig.patch.set_facecolor(COLOR_BG)

    # Staff lines (treble clef: E4=0, G4=1, B4=2, D5=3, F5=4 → y=0,2,4,6,8)
    # Using y positions: each staff line is 2 units apart
    staff_bottom = 0
    for i in range(5):
        y = staff_bottom + i * 2
        ax.plot([-0.3, len(notes) * 0.8 + 0.5], [y, y], color="#333333", linewidth=1.0)

    # Clef indicator
    ax.text(-0.2, 4, "𝄞" if clef == "treble" else "𝄢",
            fontsize=28, va="center", ha="center", color="#333333")

    # Note placement - treble clef: middle C (C4, MIDI 60) is at y=-2 (below staff)
    # Each semitone maps to staff position based on note name
    # Staff positions (y): C4=-2, D4=-1, E4=0, F4=1, G4=2, A4=3, B4=4, C5=5, D5=6, E5=7, F5=8
    STAFF_POS = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}  # white note pc->offset within octave

    def midi_to_staff_y(midi: int) -> Tuple[float, bool]:
        pc = midi % 12
        octave = (midi // 12) - 1
        # Map to staff position
        is_accidental = pc in IS_BLACK
        base_pc = pc - 1 if is_accidental else pc
        if base_pc not in STAFF_POS:
            base_pc = pc  # fallback
        if base_pc in STAFF_POS:
            offset = STAFF_POS[base_pc]
        else:
            offset = 0
        y = (octave - 4) * 7 + offset - 2  # C4 = -2
        return y, is_accidental

    sharps = True  # default
    for i, midi in enumerate(notes):
        x = i * 0.8 + 0.8
        y, is_acc = midi_to_staff_y(midi)

        # Ledger lines if needed
        if y < 0:
            for ly in range(int(y) if y % 2 == 0 else int(y) - 1, 0, 2):
                if ly % 2 == 0:
                    ax.plot([x - 0.25, x + 0.25], [ly, ly], color="#333333", linewidth=0.8)
        if y > 8:
            for ly in range(10, int(y) + 2, 2):
                if ly % 2 == 0:
                    ax.plot([x - 0.25, x + 0.25], [ly, ly], color="#333333", linewidth=0.8)

        # Note head
        note_head = plt.Circle((x, y), 0.35, facecolor="#222222", edgecolor="#222222")
        ax.add_patch(note_head)

        # Accidental
        if is_acc:
            ax.text(x - 0.45, y, "♯", fontsize=8, ha="center", va="center", color="#222222")

        # Note name below
        note_name, oct = midi_to_note(midi)
        ax.text(x, -3.5, f"{note_name}{oct}", fontsize=5, ha="center", va="center",
                color="#555555")

    if title:
        ax.text(len(notes) * 0.4 + 0.4, 10, title, fontsize=10, fontweight="bold",
                ha="center", va="bottom", color=COLOR_TEXT_DARK)

    plt.tight_layout()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        fig.savefig(save_path, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        return None

    return fig
