"""
Interactive HTML Keyboard Generator
====================================
Creates self-contained HTML files with interactive piano keyboards
that highlight notes and can play sounds using the Web Audio API.
"""

from __future__ import annotations
import os
from typing import List, Dict, Optional

from .theory import (
    ScaleData, ChordData,
    _note_index, _spell_note, use_sharps_for_key,
    note_to_midi, SHARPS, IS_BLACK,
)

IS_BLACK_SET = {1, 3, 6, 8, 10}


def generate_interactive_scale_html(scale: ScaleData, save_path: str) -> None:
    """Generate an interactive HTML page for a scale."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    root_idx = _note_index(scale.root)
    sharps = use_sharps_for_key(scale.root)

    # Build note data for 2 octaves
    scale_pcs = set((_note_index(n)) % 12 for n in scale.notes)
    note_data = []
    for octave in range(3, 6):
        for pc in range(12):
            midi = 12 * (octave + 1) + pc
            is_black = pc in IS_BLACK_SET
            note_name = _spell_note(pc, sharps)
            in_scale = pc in scale_pcs
            is_root = pc == root_idx
            note_data.append({
                "midi": midi,
                "name": note_name,
                "octave": octave,
                "isBlack": is_black,
                "inScale": in_scale,
                "isRoot": is_root,
            })

    title = f"{scale.root} {scale.scale_type.replace('_', ' ').title()} Scale"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} – Interactive Piano</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
       background: #1a1a2e; color: #eee; text-align: center; padding: 20px; }}
h1 {{ margin-bottom: 5px; font-size: 1.5em; }}
.info {{ color: #aaa; margin-bottom: 15px; font-size: 0.9em; }}
.keyboard {{ display: inline-flex; position: relative; margin: 20px auto;
             height: 200px; user-select: none; }}
.white-key {{ width: 50px; height: 200px; background: #fff; border: 1px solid #bbb;
              border-radius: 0 0 6px 6px; position: relative; cursor: pointer;
              display: flex; flex-direction: column; justify-content: flex-end;
              align-items: center; padding-bottom: 8px; transition: background 0.1s; }}
.white-key:hover {{ background: #e8e8e8; }}
.white-key.active {{ background: #c8e6c9 !important; }}
.white-key.in-scale {{ background: #a5d6a7; border-color: #66bb6a; }}
.white-key.is-root {{ background: #ef5350; border-color: #c62828; }}
.white-key.is-root .note-label {{ color: #fff; }}
.black-key {{ width: 34px; height: 130px; background: #222; border: 1px solid #111;
              border-radius: 0 0 5px 5px; position: absolute; z-index: 2;
              cursor: pointer; display: flex; flex-direction: column;
              justify-content: flex-end; align-items: center; padding-bottom: 6px;
              transition: background 0.1s; }}
.black-key:hover {{ background: #444; }}
.black-key.active {{ background: #388e3c !important; }}
.black-key.in-scale {{ background: #388e3c; border-color: #2e7d32; }}
.black-key.is-root {{ background: #c62828; border-color: #b71c1c; }}
.note-label {{ font-size: 11px; font-weight: bold; pointer-events: none; }}
.white-key .note-label {{ color: #333; }}
.black-key .note-label {{ color: #eee; }}
.legend {{ margin-top: 20px; display: flex; justify-content: center; gap: 20px; font-size: 0.85em; }}
.legend-item {{ display: flex; align-items: center; gap: 6px; }}
.legend-dot {{ width: 16px; height: 16px; border-radius: 3px; }}
.scale-info {{ margin-top: 20px; background: #16213e; padding: 15px 25px;
               border-radius: 8px; display: inline-block; text-align: left; }}
.scale-info p {{ margin: 4px 0; }}
</style>
</head>
<body>
<h1>🎹 {title}</h1>
<p class="info">Click keys to hear notes • Notes: <strong>{' – '.join(scale.notes)}</strong> • Pattern: <code>{scale.step_pattern}</code></p>

<div class="keyboard" id="keyboard"></div>

<div class="legend">
  <div class="legend-item"><div class="legend-dot" style="background:#ef5350"></div> Root</div>
  <div class="legend-item"><div class="legend-dot" style="background:#a5d6a7"></div> Scale Tone</div>
  <div class="legend-item"><div class="legend-dot" style="background:#fff;border:1px solid #bbb"></div> Other</div>
</div>

<div class="scale-info">
  <p><strong>Formula:</strong> {scale.formula}</p>
  <p><strong>Mood:</strong> {scale.mood}</p>
  <p><strong>Genres:</strong> {scale.genres}</p>
</div>

<script>
const noteData = {_to_js_array(note_data)};

// Web Audio API
let audioCtx = null;
function initAudio() {{
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
}}

function playNote(midi) {{
  initAudio();
  const freq = 440 * Math.pow(2, (midi - 69) / 12);
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.type = 'sine';
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.3, audioCtx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 1.5);
  osc.connect(gain);
  gain.connect(audioCtx.destination);
  osc.start();
  osc.stop(audioCtx.currentTime + 1.5);
}}

// Build keyboard
const keyboard = document.getElementById('keyboard');
const whiteKeys = noteData.filter(n => !n.isBlack);
const blackKeys = noteData.filter(n => n.isBlack);

// Place white keys
whiteKeys.forEach((n, i) => {{
  const key = document.createElement('div');
  key.className = 'white-key' + (n.isRoot ? ' is-root' : n.inScale ? ' in-scale' : '');
  key.dataset.midi = n.midi;
  key.innerHTML = '<span class="note-label">' + (n.inScale || n.isRoot ? n.name : '') + '</span>';
  key.style.left = (i * 50) + 'px';
  key.addEventListener('mousedown', () => {{ playNote(n.midi); key.classList.add('active'); }});
  key.addEventListener('mouseup', () => key.classList.remove('active'));
  key.addEventListener('mouseleave', () => key.classList.remove('active'));
  keyboard.appendChild(key);
}});

// Set keyboard width
keyboard.style.width = (whiteKeys.length * 50) + 'px';

// Place black keys
const blackPositions = [1,3,0,6,8,10,0]; // skip positions
blackKeys.forEach(n => {{
  // Find position: locate the white key just below this black key
  const leftWhiteIdx = whiteKeys.findIndex(w => w.midi === n.midi - 1);
  if (leftWhiteIdx < 0) return;
  const key = document.createElement('div');
  key.className = 'black-key' + (n.isRoot ? ' is-root' : n.inScale ? ' in-scale' : '');
  key.dataset.midi = n.midi;
  key.innerHTML = '<span class="note-label">' + (n.inScale || n.isRoot ? n.name : '') + '</span>';
  key.style.left = ((leftWhiteIdx + 1) * 50 - 17) + 'px';
  key.addEventListener('mousedown', (e) => {{ e.stopPropagation(); playNote(n.midi); key.classList.add('active'); }});
  key.addEventListener('mouseup', () => key.classList.remove('active'));
  key.addEventListener('mouseleave', () => key.classList.remove('active'));
  keyboard.appendChild(key);
}});

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {{
  const keyMap = {{'a':0,'w':1,'s':2,'e':3,'d':4,'f':5,'t':6,'g':7,'y':8,'h':9,'u':10,'j':11,'k':12}};
  if (e.key in keyMap && whiteKeys.length > 0) {{
    const baseMidi = whiteKeys[0].midi;
    playNote(baseMidi + keyMap[e.key]);
  }}
}});
</script>
</body>
</html>"""

    with open(save_path, "w") as f:
        f.write(html)


def generate_interactive_chord_html(chord: ChordData, save_path: str) -> None:
    """Generate an interactive HTML page for a chord with all voicings."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    root_idx = _note_index(chord.root)
    sharps = use_sharps_for_key(chord.root)
    chord_pcs = set(_note_index(n) % 12 for n in chord.notes)

    note_data = []
    for octave in range(3, 6):
        for pc in range(12):
            midi = 12 * (octave + 1) + pc
            is_black = pc in IS_BLACK_SET
            note_name = _spell_note(pc, sharps)
            in_chord = pc in chord_pcs
            is_root = pc == root_idx
            note_data.append({
                "midi": midi,
                "name": note_name,
                "octave": octave,
                "isBlack": is_black,
                "inChord": in_chord,
                "isRoot": is_root,
            })

    voicings_js = []
    all_voicings = list(chord.voicings)
    if chord.shell_voicing:
        all_voicings.append(chord.shell_voicing)
    if chord.open_voicing:
        all_voicings.append(chord.open_voicing)

    for v in all_voicings:
        voicings_js.append({"name": v.name, "midi": v.midi, "notes": v.notes})

    title = f"{chord.symbol} Chord"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} – Interactive Piano</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
       background: #1a1a2e; color: #eee; text-align: center; padding: 20px; }}
h1 {{ margin-bottom: 5px; font-size: 1.5em; }}
.info {{ color: #aaa; margin-bottom: 10px; font-size: 0.9em; }}
.keyboard {{ display: inline-flex; position: relative; margin: 15px auto; height: 180px; user-select: none; }}
.white-key {{ width: 45px; height: 180px; background: #fff; border: 1px solid #bbb;
              border-radius: 0 0 6px 6px; position: relative; cursor: pointer;
              display: flex; flex-direction: column; justify-content: flex-end;
              align-items: center; padding-bottom: 8px; transition: background 0.15s; }}
.white-key:hover {{ background: #e8e8e8; }}
.white-key.active {{ background: #bbdefb !important; }}
.white-key.in-chord {{ background: #64b5f6; border-color: #1e88e5; }}
.white-key.is-root {{ background: #ef5350; border-color: #c62828; }}
.white-key.is-root .note-label {{ color: #fff; }}
.black-key {{ width: 30px; height: 115px; background: #222; border: 1px solid #111;
              border-radius: 0 0 5px 5px; position: absolute; z-index: 2;
              cursor: pointer; display: flex; flex-direction: column;
              justify-content: flex-end; align-items: center; padding-bottom: 6px;
              transition: background 0.15s; }}
.black-key:hover {{ background: #444; }}
.black-key.active {{ background: #1565c0 !important; }}
.black-key.in-chord {{ background: #1565c0; border-color: #0d47a1; }}
.black-key.is-root {{ background: #c62828; border-color: #b71c1c; }}
.note-label {{ font-size: 10px; font-weight: bold; pointer-events: none; }}
.white-key .note-label {{ color: #333; }}
.black-key .note-label {{ color: #eee; }}
.voicing-btns {{ margin: 15px auto; display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }}
.voicing-btn {{ padding: 8px 16px; border: 2px solid #1e88e5; background: transparent;
                color: #64b5f6; border-radius: 20px; cursor: pointer; font-size: 0.85em;
                transition: all 0.2s; }}
.voicing-btn:hover, .voicing-btn.active {{ background: #1e88e5; color: #fff; }}
.voicing-info {{ margin: 10px auto; color: #aaa; font-size: 0.9em; }}
</style>
</head>
<body>
<h1>🎹 {title}</h1>
<p class="info">Notes: <strong>{', '.join(chord.notes)}</strong></p>

<div class="keyboard" id="keyboard"></div>

<div class="voicing-btns" id="voicingBtns"></div>
<div class="voicing-info" id="voicingInfo"></div>

<button onclick="playCurrentVoicing()" style="margin:10px; padding:10px 30px; font-size:1em;
  background:#1e88e5; color:#fff; border:none; border-radius:25px; cursor:pointer;">
  ▶ Play Chord</button>

<script>
const noteData = {_to_js_array(note_data)};
const voicings = {_to_js_array(voicings_js)};
let currentVoicing = 0;
let audioCtx = null;

function initAudio() {{
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
}}

function playNote(midi, duration=1.5) {{
  initAudio();
  const freq = 440 * Math.pow(2, (midi - 69) / 12);
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.type = 'triangle';
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.25, audioCtx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + duration);
  osc.connect(gain);
  gain.connect(audioCtx.destination);
  osc.start();
  osc.stop(audioCtx.currentTime + duration);
}}

function playCurrentVoicing() {{
  const v = voicings[currentVoicing];
  v.midi.forEach(m => playNote(m, 2.0));
}}

function highlightVoicing(idx) {{
  currentVoicing = idx;
  const v = voicings[idx];
  const midiSet = new Set(v.midi);

  document.querySelectorAll('.white-key, .black-key').forEach(el => {{
    el.classList.remove('in-chord', 'is-root');
    const m = parseInt(el.dataset.midi);
    if (midiSet.has(m)) {{
      if (m % 12 === {root_idx}) el.classList.add('is-root');
      else el.classList.add('in-chord');
    }}
  }});

  document.querySelectorAll('.voicing-btn').forEach((btn, i) => {{
    btn.classList.toggle('active', i === idx);
  }});

  document.getElementById('voicingInfo').textContent = v.name + ': ' + v.notes.join(', ');
}}

// Build keyboard
const keyboard = document.getElementById('keyboard');
const whiteKeys = noteData.filter(n => !n.isBlack);
const blackKeys = noteData.filter(n => n.isBlack);

whiteKeys.forEach((n, i) => {{
  const key = document.createElement('div');
  key.className = 'white-key';
  key.dataset.midi = n.midi;
  key.innerHTML = '<span class="note-label">' + n.name + '</span>';
  key.style.left = (i * 45) + 'px';
  key.addEventListener('mousedown', () => {{ playNote(n.midi); key.classList.add('active'); }});
  key.addEventListener('mouseup', () => key.classList.remove('active'));
  key.addEventListener('mouseleave', () => key.classList.remove('active'));
  keyboard.appendChild(key);
}});
keyboard.style.width = (whiteKeys.length * 45) + 'px';

blackKeys.forEach(n => {{
  const leftIdx = whiteKeys.findIndex(w => w.midi === n.midi - 1);
  if (leftIdx < 0) return;
  const key = document.createElement('div');
  key.className = 'black-key';
  key.dataset.midi = n.midi;
  key.innerHTML = '<span class="note-label">' + n.name + '</span>';
  key.style.left = ((leftIdx + 1) * 45 - 15) + 'px';
  key.addEventListener('mousedown', (e) => {{ e.stopPropagation(); playNote(n.midi); key.classList.add('active'); }});
  key.addEventListener('mouseup', () => key.classList.remove('active'));
  key.addEventListener('mouseleave', () => key.classList.remove('active'));
  keyboard.appendChild(key);
}});

// Voicing buttons
const btnContainer = document.getElementById('voicingBtns');
voicings.forEach((v, i) => {{
  const btn = document.createElement('button');
  btn.className = 'voicing-btn' + (i === 0 ? ' active' : '');
  btn.textContent = v.name;
  btn.addEventListener('click', () => {{ highlightVoicing(i); playCurrentVoicing(); }});
  btnContainer.appendChild(btn);
}});

// Initial highlight
highlightVoicing(0);
</script>
</body>
</html>"""

    with open(save_path, "w") as f:
        f.write(html)


def _to_js_array(data) -> str:
    """Convert Python list/dict to JavaScript array/object literal."""
    import json
    return json.dumps(data)
