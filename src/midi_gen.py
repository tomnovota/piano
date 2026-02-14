"""
MIDI Audio File Generator
=========================
Creates MIDI files for scales and chords using the mido library.
"""

from __future__ import annotations
import os
from typing import List, Optional

import mido
from mido import MidiFile, MidiTrack, Message, MetaMessage

from .theory import ScaleData, ChordData, ChordVoicing


def create_scale_midi(
    scale: ScaleData,
    save_path: str,
    tempo_bpm: int = 100,
    note_duration: float = 0.5,  # seconds per note
    velocity: int = 80,
) -> None:
    """Generate a MIDI file playing the scale ascending and descending."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    mid = MidiFile(type=0)
    track = MidiTrack()
    mid.tracks.append(track)

    # Set tempo
    tempo = mido.bpm2tempo(tempo_bpm)
    track.append(MetaMessage("set_tempo", tempo=tempo))

    # Track name
    name = f"{scale.root} {scale.scale_type.replace('_', ' ').title()} Scale"
    track.append(MetaMessage("track_name", name=name))

    ticks_per_note = int(mid.ticks_per_beat * (note_duration / (60 / tempo_bpm)))

    # Ascending
    for midi_note in scale.midi_notes:
        track.append(Message("note_on", note=midi_note, velocity=velocity, time=0))
        track.append(Message("note_off", note=midi_note, velocity=0, time=ticks_per_note))

    # Small gap
    track.append(Message("note_on", note=0, velocity=0, time=ticks_per_note))
    track.append(Message("note_off", note=0, velocity=0, time=0))

    # Descending
    for midi_note in reversed(scale.midi_notes):
        track.append(Message("note_on", note=midi_note, velocity=velocity, time=0))
        track.append(Message("note_off", note=midi_note, velocity=0, time=ticks_per_note))

    mid.save(save_path)


def create_chord_midi(
    chord: ChordData,
    save_path: str,
    tempo_bpm: int = 80,
    chord_duration: float = 2.0,  # seconds
    velocity: int = 75,
) -> None:
    """Generate a MIDI file playing all voicings of a chord."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    mid = MidiFile(type=0)
    track = MidiTrack()
    mid.tracks.append(track)

    tempo = mido.bpm2tempo(tempo_bpm)
    track.append(MetaMessage("set_tempo", tempo=tempo))
    track.append(MetaMessage("track_name", name=f"{chord.symbol} Chord"))

    ticks_duration = int(mid.ticks_per_beat * (chord_duration / (60 / tempo_bpm)))

    all_voicings: List[ChordVoicing] = list(chord.voicings)
    if chord.shell_voicing:
        all_voicings.append(chord.shell_voicing)
    if chord.open_voicing:
        all_voicings.append(chord.open_voicing)

    for voicing in all_voicings:
        # Play all notes simultaneously
        for i, midi_note in enumerate(voicing.midi):
            track.append(Message("note_on", note=midi_note, velocity=velocity,
                                 time=0))

        # Hold for duration then release
        track.append(Message("note_off", note=voicing.midi[0], velocity=0,
                             time=ticks_duration))
        for midi_note in voicing.midi[1:]:
            track.append(Message("note_off", note=midi_note, velocity=0, time=0))

        # Gap between voicings
        gap_ticks = int(mid.ticks_per_beat * 0.5)
        track.append(Message("note_on", note=0, velocity=0, time=gap_ticks))
        track.append(Message("note_off", note=0, velocity=0, time=0))

    mid.save(save_path)


def create_progression_midi(
    chords: List[ChordData],
    save_path: str,
    tempo_bpm: int = 100,
    beats_per_chord: int = 4,
    velocity: int = 80,
) -> None:
    """Generate a MIDI file playing a chord progression."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    mid = MidiFile(type=0)
    track = MidiTrack()
    mid.tracks.append(track)

    tempo = mido.bpm2tempo(tempo_bpm)
    track.append(MetaMessage("set_tempo", tempo=tempo))

    progression_name = " - ".join(c.symbol for c in chords)
    track.append(MetaMessage("track_name", name=progression_name))

    ticks_per_chord = mid.ticks_per_beat * beats_per_chord

    for chord in chords:
        voicing = chord.voicings[0]  # Root position

        for midi_note in voicing.midi:
            track.append(Message("note_on", note=midi_note, velocity=velocity, time=0))

        track.append(Message("note_off", note=voicing.midi[0], velocity=0,
                             time=ticks_per_chord))
        for midi_note in voicing.midi[1:]:
            track.append(Message("note_off", note=midi_note, velocity=0, time=0))

    mid.save(save_path)
