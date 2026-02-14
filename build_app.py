#!/usr/bin/env python3
"""
Build the Piano Learning App as a self-contained HTML file.
Embeds all theory data directly into the HTML.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_app_data import build_app_data
from src.theory import TheoryEncoder

def build_html():
    print("Building theory data...")
    data = build_app_data()
    data_json = json.dumps(data, cls=TheoryEncoder, separators=(',', ':'))
    print(f"  Data size: {len(data_json)//1024} KB")
    print(f"  Scales: {len(data.get('scales',[]))}, Chords: {len(data.get('chords',[]))}")

    html = HTML_TEMPLATE.replace("__APP_DATA_PLACEHOLDER__", data_json)

    base_dir = os.path.dirname(os.path.abspath(__file__))

    out_path = os.path.join(base_dir, "output", "piano_app.html")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        f.write(html)
    print(f"  Written to: {out_path}")

    # Also write to docs/index.html for GitHub Pages
    docs_path = os.path.join(base_dir, "docs", "index.html")
    os.makedirs(os.path.dirname(docs_path), exist_ok=True)
    with open(docs_path, "w") as f:
        f.write(html)
    print(f"  Written to: {docs_path}")

    print(f"  HTML size: {len(html)//1024} KB")
    print("Done! Open piano_app.html in your browser or push to GitHub for Pages deployment.")

# ---------------------------------------------------------------------------
# The full HTML template
# ---------------------------------------------------------------------------

HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Piano Learning Studio</title>
<style>
/* ===== CSS Reset & Base ===== */
*{margin:0;padding:0;box-sizing:border-box}
:root{
  --bg:#0f0f1a;--bg2:#181830;--bg3:#222244;--bg4:#2a2a55;
  --text:#e8e8f0;--text2:#9999bb;--accent:#5c6bc0;--accent2:#7986cb;
  --root-color:#ef5350;--chord-color:#42a5f5;--scale-color:#66bb6a;
  --tension-color:#ffa726;--avoid-color:#ef5350;
  --white-key:#f5f5f5;--black-key:#1a1a1a;
  --radius:10px;--shadow:0 4px 24px rgba(0,0,0,0.4);
}
html{font-size:15px}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Inter',sans-serif;
  background:var(--bg);color:var(--text);min-height:100vh;overflow-x:hidden}
a{color:var(--accent2);text-decoration:none}
a:hover{text-decoration:underline}
button{font-family:inherit}

/* ===== Layout ===== */
.app{display:flex;min-height:100vh}
.sidebar{width:240px;background:var(--bg2);border-right:1px solid var(--bg3);
  position:fixed;top:0;left:0;bottom:0;overflow-y:auto;z-index:100;
  transition:transform .3s}
.sidebar.collapsed{transform:translateX(-240px)}
.main{margin-left:240px;flex:1;min-height:100vh;transition:margin .3s}
.main.expanded{margin-left:0}

/* Sidebar */
.sidebar-header{padding:20px;text-align:center;border-bottom:1px solid var(--bg3)}
.sidebar-header h1{font-size:1.2rem;margin-bottom:4px}
.sidebar-header .subtitle{font-size:.75rem;color:var(--text2)}
.nav-section{padding:12px 0}
.nav-section h3{padding:4px 20px;font-size:.7rem;text-transform:uppercase;
  letter-spacing:1.5px;color:var(--text2)}
.nav-btn{display:flex;align-items:center;gap:10px;width:100%;padding:10px 20px;
  background:none;border:none;color:var(--text);cursor:pointer;font-size:.9rem;
  transition:background .15s}
.nav-btn:hover{background:var(--bg3)}
.nav-btn.active{background:var(--accent);color:#fff;font-weight:600}
.nav-btn .icon{font-size:1.1rem;width:24px;text-align:center}

/* Toggle button */
.sidebar-toggle{position:fixed;top:12px;left:12px;z-index:200;background:var(--bg3);
  border:none;color:var(--text);width:36px;height:36px;border-radius:8px;
  cursor:pointer;font-size:1.2rem;display:none}
@media(max-width:900px){
  .sidebar-toggle{display:flex;align-items:center;justify-content:center}
  .sidebar{transform:translateX(-240px)}
  .sidebar.open{transform:translateX(0)}
  .main{margin-left:0}
}

/* ===== Page containers ===== */
.page{display:none;padding:30px;max-width:1200px;margin:0 auto}
.page.active{display:block}
.page-title{font-size:1.6rem;font-weight:700;margin-bottom:6px}
.page-subtitle{color:var(--text2);margin-bottom:24px;font-size:.9rem}

/* Cards */
.card{background:var(--bg2);border-radius:var(--radius);padding:20px;
  margin-bottom:16px;box-shadow:var(--shadow)}
.card h3{margin-bottom:10px;font-size:1rem}
.card-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}

/* ===== Selectors ===== */
.selector-row{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}
.sel-btn{padding:7px 16px;border-radius:20px;border:1.5px solid var(--bg4);
  background:transparent;color:var(--text);cursor:pointer;font-size:.82rem;
  transition:all .15s}
.sel-btn:hover{border-color:var(--accent);color:var(--accent2)}
.sel-btn.active{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
.sel-btn.root{min-width:44px;text-align:center}
select{padding:7px 12px;border-radius:8px;border:1.5px solid var(--bg4);
  background:var(--bg3);color:var(--text);font-size:.85rem;cursor:pointer}

/* ===== Piano Keyboard ===== */
.keyboard-container{position:relative;margin:16px auto;overflow-x:auto;
  padding-bottom:8px}
.keyboard{display:flex;position:relative;height:160px;user-select:none}
.keyboard.large{height:200px}
.key{position:relative;cursor:pointer;display:flex;flex-direction:column;
  justify-content:flex-end;align-items:center;padding-bottom:8px;
  transition:background .1s,transform .08s}
.key:active{transform:scaleY(.98)}
.white-key{width:48px;height:160px;background:var(--white-key);
  border:1px solid #bbb;border-radius:0 0 7px 7px;z-index:1}
.white-key.large{width:52px;height:200px}
.black-key{width:32px;height:105px;background:var(--black-key);
  border:1px solid #000;border-radius:0 0 5px 5px;position:absolute;z-index:2}
.black-key.large{width:36px;height:130px}
.key .lbl{font-size:10px;font-weight:700;pointer-events:none;line-height:1.2;text-align:center}
.white-key .lbl{color:#333}
.black-key .lbl{color:#ddd;margin-bottom:4px}

/* Highlight states */
.key.hl-root{background:var(--root-color) !important}
.key.hl-root .lbl{color:#fff !important}
.key.hl-chord{background:var(--chord-color) !important}
.key.hl-chord .lbl{color:#fff !important}
.key.hl-scale{background:var(--scale-color) !important}
.key.hl-scale .lbl{color:#fff !important}
.key.hl-tension{background:var(--tension-color) !important}
.key.hl-tension .lbl{color:#222 !important}
.black-key.hl-scale{background:#388e3c !important}
.black-key.hl-root{background:#c62828 !important}
.black-key.hl-chord{background:#1565c0 !important}
.key.pressed{filter:brightness(1.3);transform:scaleY(.97)}

/* Legend */
.legend{display:flex;gap:16px;flex-wrap:wrap;margin:8px 0 16px;font-size:.8rem}
.legend-item{display:flex;align-items:center;gap:5px}
.legend-dot{width:14px;height:14px;border-radius:3px}

/* ===== Info Panels ===== */
.info-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:700px){.info-grid{grid-template-columns:1fr}}
.info-row{display:flex;justify-content:space-between;padding:6px 0;
  border-bottom:1px solid var(--bg3);font-size:.88rem}
.info-row .label{color:var(--text2)}
.info-row .value{font-weight:600}
.note-list{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
.note-tag{padding:3px 10px;border-radius:12px;font-size:.8rem;font-weight:600}
.note-tag.consonant{background:rgba(102,187,106,.2);color:#66bb6a}
.note-tag.tension{background:rgba(255,167,38,.2);color:#ffa726}
.note-tag.avoid{background:rgba(239,83,80,.2);color:#ef5350}

/* ===== Chord table ===== */
table.chord-table{width:100%;border-collapse:collapse;font-size:.85rem}
.chord-table th,.chord-table td{padding:8px 10px;text-align:left;
  border-bottom:1px solid var(--bg3)}
.chord-table th{color:var(--text2);font-size:.75rem;text-transform:uppercase;
  letter-spacing:1px}
.chord-table tr{cursor:pointer;transition:background .1s}
.chord-table tr:hover{background:var(--bg3)}
.chord-table .fn-tonic{color:var(--scale-color)}
.chord-table .fn-subdominant{color:var(--chord-color)}
.chord-table .fn-dominant{color:var(--root-color)}

/* Chord progression pills */
.prog-list{display:flex;flex-direction:column;gap:10px}
.prog-item{background:var(--bg3);border-radius:8px;padding:12px 16px;cursor:pointer;
  transition:background .15s}
.prog-item:hover{background:var(--bg4)}
.prog-name{font-weight:700;margin-bottom:2px}
.prog-nums{color:var(--accent2);font-size:.9rem}
.prog-desc{color:var(--text2);font-size:.8rem;margin-top:2px}

/* ===== Voicings ===== */
.voicing-btns{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}
.voicing-btn{padding:6px 14px;border-radius:16px;border:1.5px solid var(--bg4);
  background:transparent;color:var(--text);cursor:pointer;font-size:.8rem;transition:all .15s}
.voicing-btn:hover{border-color:var(--accent)}
.voicing-btn.active{background:var(--accent);border-color:var(--accent);color:#fff}

/* Play button */
.play-btn{display:inline-flex;align-items:center;gap:8px;padding:10px 28px;
  border-radius:25px;border:none;background:var(--accent);color:#fff;
  font-size:.95rem;cursor:pointer;font-weight:600;transition:all .2s}
.play-btn:hover{background:var(--accent2);transform:translateY(-1px)}
.play-btn:active{transform:translateY(1px)}
.play-controls{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:12px 0}

/* ===== Dashboard ===== */
.dash-hero{background:linear-gradient(135deg,#1a237e,#283593,#3949ab);
  border-radius:var(--radius);padding:40px 30px;margin-bottom:24px;text-align:center}
.dash-hero h2{font-size:2rem;margin-bottom:8px}
.dash-hero p{color:rgba(255,255,255,.7);max-width:600px;margin:0 auto 20px}
.stat-row{display:flex;justify-content:center;gap:30px;flex-wrap:wrap}
.stat{text-align:center}
.stat .num{font-size:2rem;font-weight:800;color:#7986cb}
.stat .lbl{font-size:.75rem;color:rgba(255,255,255,.6);text-transform:uppercase;letter-spacing:1px}
.quick-start{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px}
.qs-card{background:var(--bg2);border-radius:var(--radius);padding:20px;
  cursor:pointer;transition:all .2s;border:1.5px solid transparent}
.qs-card:hover{border-color:var(--accent);transform:translateY(-2px);box-shadow:var(--shadow)}
.qs-card .qs-icon{font-size:2rem;margin-bottom:8px}
.qs-card h4{margin-bottom:4px}
.qs-card p{color:var(--text2);font-size:.8rem}

/* ===== Circle of Fifths ===== */
.cof-container{display:flex;justify-content:center;margin:20px 0}
.cof-svg{max-width:500px;width:100%}

/* ===== Tabs ===== */
.tabs{display:flex;gap:0;margin-bottom:16px;border-bottom:2px solid var(--bg3)}
.tab-btn{padding:10px 20px;border:none;background:none;color:var(--text2);
  cursor:pointer;font-size:.88rem;border-bottom:2px solid transparent;
  margin-bottom:-2px;transition:all .15s}
.tab-btn:hover{color:var(--text)}
.tab-btn.active{color:var(--accent2);border-bottom-color:var(--accent);font-weight:600}
.tab-content{display:none}
.tab-content.active{display:block}

/* Scrollbar */
::-webkit-scrollbar{width:8px;height:8px}
::-webkit-scrollbar-track{background:var(--bg)}
::-webkit-scrollbar-thumb{background:var(--bg4);border-radius:4px}

/* ===== Practice ===== */
.practice-level{margin-bottom:24px}
.practice-level h3{color:var(--accent2);margin-bottom:8px}
.practice-item{padding:8px 0;border-bottom:1px solid var(--bg3);font-size:.9rem}
.practice-item .time{color:var(--text2);font-size:.8rem}
</style>
</head>
<body>

<button class="sidebar-toggle" id="sidebarToggle" onclick="toggleSidebar()">☰</button>

<div class="app">
  <!-- Sidebar Navigation -->
  <nav class="sidebar" id="sidebar">
    <div class="sidebar-header">
      <h1>🎹 Piano Studio</h1>
      <div class="subtitle">Interactive Learning</div>
    </div>
    <div class="nav-section">
      <h3>Navigate</h3>
      <button class="nav-btn active" data-page="dashboard"><span class="icon">🏠</span>Dashboard</button>
      <button class="nav-btn" data-page="scales"><span class="icon">🎼</span>Scale Explorer</button>
      <button class="nav-btn" data-page="chords"><span class="icon">🎵</span>Chord Explorer</button>
      <button class="nav-btn" data-page="progressions"><span class="icon">🔄</span>Progressions</button>
      <button class="nav-btn" data-page="circle"><span class="icon">⭕</span>Circle of Fifths</button>
      <button class="nav-btn" data-page="practice"><span class="icon">📝</span>Practice Guide</button>
      <button class="nav-btn" data-page="reference"><span class="icon">📚</span>Reference</button>
    </div>
  </nav>

  <!-- Main Content -->
  <div class="main" id="mainContent">

    <!-- ==================== DASHBOARD ==================== -->
    <div class="page active" id="page-dashboard">
      <div class="dash-hero">
        <h2>🎹 Piano Learning Studio</h2>
        <p>Explore scales, chords, progressions and theory with interactive keyboard visualizations and audio playback.</p>
        <div class="stat-row">
          <div class="stat"><div class="num" id="statScales">0</div><div class="lbl">Scales</div></div>
          <div class="stat"><div class="num" id="statChords">0</div><div class="lbl">Chords</div></div>
          <div class="stat"><div class="num" id="statKeys">12</div><div class="lbl">Keys</div></div>
          <div class="stat"><div class="num" id="statVoicings">0</div><div class="lbl">Voicings</div></div>
        </div>
      </div>

      <h3 style="margin-bottom:14px">Quick Start</h3>
      <div class="quick-start">
        <div class="qs-card" onclick="goTo('scales')">
          <div class="qs-icon">🎼</div><h4>Learn a Scale</h4>
          <p>See any scale on the keyboard, hear it, and learn the theory behind it.</p>
        </div>
        <div class="qs-card" onclick="goTo('chords')">
          <div class="qs-icon">🎵</div><h4>Explore Chords</h4>
          <p>Browse all chord types, inversions, voicings with interactive playback.</p>
        </div>
        <div class="qs-card" onclick="goTo('progressions')">
          <div class="qs-icon">🔄</div><h4>Play Progressions</h4>
          <p>Hear common chord progressions in any key and learn how they work.</p>
        </div>
        <div class="qs-card" onclick="goTo('circle')">
          <div class="qs-icon">⭕</div><h4>Circle of Fifths</h4>
          <p>Interactive circle of fifths — click any key to explore its relationships.</p>
        </div>
        <div class="qs-card" onclick="goTo('practice')">
          <div class="qs-icon">📝</div><h4>Practice Routines</h4>
          <p>Structured practice plans for beginner, intermediate, and advanced players.</p>
        </div>
        <div class="qs-card" onclick="goTo('reference')">
          <div class="qs-icon">📚</div><h4>Quick Reference</h4>
          <p>Lookup tables for all scales and chords at a glance.</p>
        </div>
      </div>
    </div>

    <!-- ==================== SCALE EXPLORER ==================== -->
    <div class="page" id="page-scales">
      <div class="page-title">Scale Explorer</div>
      <div class="page-subtitle">Select a root note and scale type to visualize it on the keyboard</div>

      <div class="card">
        <h3>Root Note</h3>
        <div class="selector-row" id="scaleRootSel"></div>
        <h3 style="margin-top:12px">Scale Type</h3>
        <div class="selector-row" id="scaleTypeSel"></div>
      </div>

      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
          <h3 id="scaleTitle">C Major Scale</h3>
          <div class="play-controls">
            <button class="play-btn" onclick="playScale()">▶ Play Scale</button>
            <button class="play-btn" onclick="playScale(true)" style="background:var(--bg4)">▼ Descending</button>
          </div>
        </div>
        <div class="keyboard-container"><div class="keyboard large" id="scaleKeyboard"></div></div>
        <div class="legend">
          <div class="legend-item"><div class="legend-dot" style="background:var(--root-color)"></div>Root</div>
          <div class="legend-item"><div class="legend-dot" style="background:var(--scale-color)"></div>Scale tone</div>
        </div>
      </div>

      <div class="info-grid">
        <div class="card">
          <h3>Scale Theory</h3>
          <div id="scaleTheory"></div>
        </div>
        <div class="card">
          <h3>Compatible Notes</h3>
          <div id="scaleCompat"></div>
        </div>
      </div>

      <div class="card">
        <h3>Diatonic Chords</h3>
        <table class="chord-table" id="scaleDiatonicTable">
          <thead><tr><th>Degree</th><th>Numeral</th><th>Triad</th><th>7th</th><th>Function</th><th></th></tr></thead>
          <tbody></tbody>
        </table>
      </div>

      <div class="card" id="scaleProgressionsCard" style="display:none">
        <h3>Common Progressions</h3>
        <div class="prog-list" id="scaleProgressions"></div>
      </div>
    </div>

    <!-- ==================== CHORD EXPLORER ==================== -->
    <div class="page" id="page-chords">
      <div class="page-title">Chord Explorer</div>
      <div class="page-subtitle">Browse chords by root and type — see all inversions and voicings</div>

      <div class="card">
        <h3>Root Note</h3>
        <div class="selector-row" id="chordRootSel"></div>
        <h3 style="margin-top:12px">Chord Type</h3>
        <div class="selector-row" id="chordTypeSel"></div>
      </div>

      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
          <h3 id="chordTitle">C Major</h3>
          <button class="play-btn" onclick="playChordVoicing()">▶ Play Chord</button>
        </div>
        <div style="margin:8px 0">
          <strong>Notes:</strong> <span id="chordNotes"></span> &nbsp;|&nbsp;
          <strong>Intervals:</strong> <span id="chordIntervals"></span>
        </div>
        <h3 style="margin:12px 0 6px">Voicing</h3>
        <div class="voicing-btns" id="voicingBtns"></div>
        <div class="keyboard-container"><div class="keyboard large" id="chordKeyboard"></div></div>
        <div class="legend">
          <div class="legend-item"><div class="legend-dot" style="background:var(--root-color)"></div>Root</div>
          <div class="legend-item"><div class="legend-dot" style="background:var(--chord-color)"></div>Chord tone</div>
        </div>
        <div id="chordVoicingInfo" style="color:var(--text2);font-size:.85rem;margin-top:4px"></div>
      </div>

      <div class="card">
        <h3>All Voicings Quick View</h3>
        <div id="chordAllVoicings"></div>
      </div>
    </div>

    <!-- ==================== PROGRESSIONS ==================== -->
    <div class="page" id="page-progressions">
      <div class="page-title">Chord Progressions</div>
      <div class="page-subtitle">Hear and visualize common progressions in any key</div>

      <div class="card">
        <h3>Key</h3>
        <div class="selector-row" id="progRootSel"></div>
        <h3 style="margin-top:12px">Scale Type</h3>
        <div class="selector-row" id="progTypeSel"></div>
      </div>

      <div class="card" id="progListCard">
        <h3>Progressions</h3>
        <div class="prog-list" id="progList"></div>
      </div>

      <div class="card" id="progPlayerCard" style="display:none">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px">
          <h3 id="progPlayerTitle"></h3>
          <div class="play-controls">
            <button class="play-btn" onclick="playProgression()">▶ Play</button>
            <button class="play-btn" style="background:var(--bg4)" onclick="stopProgression()">⏹ Stop</button>
            <label style="font-size:.85rem;color:var(--text2)">BPM: <input type="range" id="progBPM" min="40" max="180" value="90" style="width:100px;vertical-align:middle"> <span id="progBPMVal">90</span></label>
          </div>
        </div>
        <div class="keyboard-container"><div class="keyboard large" id="progKeyboard"></div></div>
        <div class="legend">
          <div class="legend-item"><div class="legend-dot" style="background:var(--root-color)"></div>Root</div>
          <div class="legend-item"><div class="legend-dot" style="background:var(--chord-color)"></div>Chord tone</div>
        </div>
        <div id="progChordDisplay" style="display:flex;gap:10px;flex-wrap:wrap;margin:12px 0"></div>
      </div>
    </div>

    <!-- ==================== CIRCLE OF FIFTHS ==================== -->
    <div class="page" id="page-circle">
      <div class="page-title">Circle of Fifths</div>
      <div class="page-subtitle">Click any key to explore — inner ring shows relative minor</div>
      <div class="card">
        <div class="cof-container" id="cofContainer"></div>
        <div id="cofInfo" style="text-align:center;margin-top:12px"></div>
      </div>
    </div>

    <!-- ==================== PRACTICE ==================== -->
    <div class="page" id="page-practice">
      <div class="page-title">Practice Guide</div>
      <div class="page-subtitle">Structured routines for every level</div>

      <div class="tabs">
        <button class="tab-btn active" data-tab="beginner">Beginner</button>
        <button class="tab-btn" data-tab="intermediate">Intermediate</button>
        <button class="tab-btn" data-tab="advanced">Advanced</button>
      </div>

      <div class="tab-content active" id="tab-beginner">
        <div class="card">
          <h3>Daily Routine (30–45 min)</h3>
          <div class="practice-item"><strong>Warm-up</strong> <span class="time">5 min</span><br>Play C Major and A Natural Minor scales, hands separately, 2 octaves</div>
          <div class="practice-item"><strong>Scale Practice</strong> <span class="time">10 min</span><br>One new major scale per week. Ascending + descending, quarter notes at 60 BPM. Focus on even tone.</div>
          <div class="practice-item"><strong>Chord Practice</strong> <span class="time">10 min</span><br>Major triads in root position (C, F, G). Practice I–IV–V–I in C. Hold each chord 4 beats.</div>
          <div class="practice-item"><strong>Sight Reading</strong> <span class="time">10–15 min</span><br>Simple melodies using current scales. Focus on reading notes on the staff.</div>
        </div>
        <div class="card"><h3>Weekly Goals</h3>
          <ul style="padding-left:20px;font-size:.9rem;line-height:1.8">
            <li>Learn one new major scale</li><li>Memorize diatonic triads of one key</li><li>Play one simple piece hands together</li>
          </ul>
        </div>
      </div>

      <div class="tab-content" id="tab-intermediate">
        <div class="card">
          <h3>Daily Routine (45–60 min)</h3>
          <div class="practice-item"><strong>Warm-up</strong> <span class="time">5 min</span><br>Major and minor scales in contrary motion, chromatic scale 2 octaves</div>
          <div class="practice-item"><strong>Scale Practice</strong> <span class="time">15 min</span><br>All 12 major scales (review cycle), natural/harmonic/melodic minor, pentatonic. Tempo up to 100 BPM.</div>
          <div class="practice-item"><strong>Chord Practice</strong> <span class="time">15 min</span><br>7th chords all inversions, ii–V–I all keys, shell voicings (root + 3rd + 7th)</div>
          <div class="practice-item"><strong>Improvisation</strong> <span class="time">10 min</span><br>Improvise over ii–V–I, use scale tones and passing tones, focus on rhythm & phrasing</div>
          <div class="practice-item"><strong>Repertoire</strong> <span class="time">15–20 min</span><br>Intermediate pieces with dynamics and expression</div>
        </div>
      </div>

      <div class="tab-content" id="tab-advanced">
        <div class="card">
          <h3>Daily Routine (60–90 min)</h3>
          <div class="practice-item"><strong>Technical Warm-up</strong> <span class="time">10 min</span><br>All scales at ♩=120+, modes from each degree, arpeggios through cycle of fourths</div>
          <div class="practice-item"><strong>Advanced Scales</strong> <span class="time">15 min</span><br>Modes in all keys, blues with chromatic embellishments, melodic minor modes, diminished & whole-tone</div>
          <div class="practice-item"><strong>Advanced Harmony</strong> <span class="time">15 min</span><br>Extended chords (9th–13th), quartal voicings, tritone subs, modal interchange</div>
          <div class="practice-item"><strong>Improvisation</strong> <span class="time">20 min</span><br>Solo over jazz standards, guide tones, outside playing, transcription by ear</div>
          <div class="practice-item"><strong>Composition</strong> <span class="time">20–30 min</span><br>Original composition, arrangement, reharmonization</div>
        </div>
      </div>
    </div>

    <!-- ==================== REFERENCE ==================== -->
    <div class="page" id="page-reference">
      <div class="page-title">Quick Reference</div>
      <div class="page-subtitle">All scales and chords at a glance</div>

      <div class="tabs">
        <button class="tab-btn active" data-tab="refScales">All Scales</button>
        <button class="tab-btn" data-tab="refChords">All Chords</button>
        <button class="tab-btn" data-tab="refIntervals">Intervals</button>
      </div>

      <div class="tab-content active" id="tab-refScales">
        <div class="card" style="overflow-x:auto">
          <table class="chord-table" id="refScaleTable"><thead></thead><tbody></tbody></table>
        </div>
      </div>

      <div class="tab-content" id="tab-refChords">
        <div class="card" style="overflow-x:auto">
          <table class="chord-table" id="refChordTable"><thead></thead><tbody></tbody></table>
        </div>
      </div>

      <div class="tab-content" id="tab-refIntervals">
        <div class="card">
          <table class="chord-table">
            <thead><tr><th>Semitones</th><th>Name</th><th>Abbreviation</th><th>Example from C</th></tr></thead>
            <tbody>
              <tr><td>0</td><td>Unison / Perfect 1st</td><td>P1</td><td>C → C</td></tr>
              <tr><td>1</td><td>Minor 2nd</td><td>m2</td><td>C → Db</td></tr>
              <tr><td>2</td><td>Major 2nd</td><td>M2</td><td>C → D</td></tr>
              <tr><td>3</td><td>Minor 3rd</td><td>m3</td><td>C → Eb</td></tr>
              <tr><td>4</td><td>Major 3rd</td><td>M3</td><td>C → E</td></tr>
              <tr><td>5</td><td>Perfect 4th</td><td>P4</td><td>C → F</td></tr>
              <tr><td>6</td><td>Tritone / Aug 4th / Dim 5th</td><td>TT</td><td>C → F#/Gb</td></tr>
              <tr><td>7</td><td>Perfect 5th</td><td>P5</td><td>C → G</td></tr>
              <tr><td>8</td><td>Minor 6th</td><td>m6</td><td>C → Ab</td></tr>
              <tr><td>9</td><td>Major 6th</td><td>M6</td><td>C → A</td></tr>
              <tr><td>10</td><td>Minor 7th</td><td>m7</td><td>C → Bb</td></tr>
              <tr><td>11</td><td>Major 7th</td><td>M7</td><td>C → B</td></tr>
              <tr><td>12</td><td>Octave / Perfect 8th</td><td>P8</td><td>C → C</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

  </div><!-- main -->
</div><!-- app -->

<script>
// ===== DATA =====
const DATA = __APP_DATA_PLACEHOLDER__;

// ===== CONSTANTS =====
const ROOTS = ["C","Db","D","Eb","E","F","F#","G","Ab","A","Bb","B"];
const SHARPS = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"];
const FLATS = ["C","Db","D","Eb","E","F","Gb","G","Ab","A","Bb","B"];
const IS_BLACK = new Set([1,3,6,8,10]);
const WHITE_POS = {0:0,2:1,4:2,5:3,7:4,9:5,11:6}; // pc -> white key index in octave

const SCALE_GROUPS = {
  'Diatonic':['major','natural_minor','harmonic_minor','melodic_minor'],
  'Pentatonic':['major_pentatonic','minor_pentatonic'],
  'Blues':['blues'],
  'Modes':['ionian','dorian','phrygian','lydian','mixolydian','aeolian','locrian']
};
const CHORD_GROUPS = {
  'Triads':['major','minor','diminished','augmented','sus2','sus4'],
  '7th':['maj7','min7','dom7','min7b5','dim7','minmaj7','aug7'],
  'Extended':['maj9','min9','dom9','maj11','min11','dom11','maj13','min13','dom13']
};
const SCALE_TYPE_NAMES = {
  major:'Major',natural_minor:'Natural Minor',harmonic_minor:'Harmonic Minor',
  melodic_minor:'Melodic Minor',major_pentatonic:'Major Pentatonic',
  minor_pentatonic:'Minor Pentatonic',blues:'Blues',
  ionian:'Ionian',dorian:'Dorian',phrygian:'Phrygian',lydian:'Lydian',
  mixolydian:'Mixolydian',aeolian:'Aeolian',locrian:'Locrian'
};
const CHORD_TYPE_NAMES = {
  major:'Major',minor:'Minor',diminished:'Dim',augmented:'Aug',
  sus2:'sus2',sus4:'sus4',maj7:'Maj7',min7:'m7',dom7:'7',
  min7b5:'m7♭5',dim7:'dim7',minmaj7:'m(maj7)',aug7:'aug7',
  maj9:'Maj9',min9:'m9',dom9:'9',maj11:'Maj11',min11:'m11',dom11:'11',
  maj13:'Maj13',min13:'m13',dom13:'13'
};

// ===== AUDIO =====
let audioCtx = null;
let activeOscillators = [];
function initAudio(){if(!audioCtx) audioCtx = new (window.AudioContext||window.webkitAudioContext)()}
function midiToFreq(m){return 440*Math.pow(2,(m-69)/12)}
function playNote(midi, dur=1.2, vol=0.18){
  initAudio();
  const osc=audioCtx.createOscillator(), g=audioCtx.createGain();
  osc.type='triangle';osc.frequency.value=midiToFreq(midi);
  g.gain.setValueAtTime(vol,audioCtx.currentTime);
  g.gain.exponentialRampToValueAtTime(0.001,audioCtx.currentTime+dur);
  osc.connect(g);g.connect(audioCtx.destination);
  osc.start();osc.stop(audioCtx.currentTime+dur);
  activeOscillators.push(osc);
  osc.onended=()=>{const i=activeOscillators.indexOf(osc);if(i>-1)activeOscillators.splice(i,1)};
}
function playChord(midis, dur=2){midis.forEach(m=>playNote(m,dur,0.14))}
function stopAll(){activeOscillators.forEach(o=>{try{o.stop()}catch(e){}});activeOscillators=[]}

// ===== DATA LOOKUP =====
function findScale(root,type){return DATA.scales.find(s=>s.root===root&&s.type===type)}
function findChord(root,type){return DATA.chords.find(c=>c.root===root&&c.type===type)}
function noteIndex(n){
  let i=SHARPS.indexOf(n); if(i>=0) return i;
  i=FLATS.indexOf(n); return i>=0?i:-1;
}
function spellNote(pc,useSharps=true){return useSharps?SHARPS[pc%12]:FLATS[pc%12]}

// ===== KEYBOARD BUILDER =====
function buildKeyboard(container, midiLo, midiHi, large=false){
  container.innerHTML='';
  // Snap lo down & hi up to nearest white key so keyboard looks natural
  while(IS_BLACK.has(midiLo%12)) midiLo--;
  while(IS_BLACK.has(midiHi%12)) midiHi++;
  const keys=[];
  const whites=[], blacks=[];
  for(let m=midiLo;m<=midiHi;m++){
    const pc=m%12;
    if(!IS_BLACK.has(pc)) whites.push(m); else if(m<midiHi) blacks.push(m);
  }
  const cls=large?' large':'';
  const ww=large?52:48;
  // White keys
  whites.forEach((m,i)=>{
    const el=document.createElement('div');
    el.className='key white-key'+cls;
    el.dataset.midi=m;
    el.style.width=ww+'px';
    el.innerHTML='<span class="lbl"></span>';
    el.addEventListener('mousedown',()=>{playNote(m);el.classList.add('pressed')});
    el.addEventListener('mouseup',()=>el.classList.remove('pressed'));
    el.addEventListener('mouseleave',()=>el.classList.remove('pressed'));
    container.appendChild(el);
    keys.push({el,midi:m,black:false});
  });
  container.style.width=(whites.length*ww)+'px';
  // Black keys
  const bw=large?36:32;
  blacks.forEach(m=>{
    const leftWhite=whites.findIndex(w=>w===m-1);
    if(leftWhite<0) return;
    const el=document.createElement('div');
    el.className='key black-key'+cls;
    el.dataset.midi=m;
    el.style.left=((leftWhite+1)*ww-bw/2)+'px';
    el.innerHTML='<span class="lbl"></span>';
    el.addEventListener('mousedown',e=>{e.stopPropagation();playNote(m);el.classList.add('pressed')});
    el.addEventListener('mouseup',()=>el.classList.remove('pressed'));
    el.addEventListener('mouseleave',()=>el.classList.remove('pressed'));
    container.appendChild(el);
    keys.push({el,midi:m,black:true});
  });
  return keys;
}

function highlightKeys(keys, highlights, rootPc=-1){
  // highlights: Map<midi, 'root'|'chord'|'scale'|'tension'>
  keys.forEach(k=>{
    k.el.classList.remove('hl-root','hl-chord','hl-scale','hl-tension');
    const lbl=k.el.querySelector('.lbl');
    lbl.textContent='';
    const pc=k.midi%12;
    const h=highlights.get(k.midi);
    if(h){
      k.el.classList.add('hl-'+h);
      lbl.textContent=spellNote(pc, true);
    }
  });
}

function highlightScale(keys, scale){
  const rootPc=noteIndex(scale.root);
  const scalePcs=new Set(scale.notes.map(n=>noteIndex(n)));
  const hm=new Map();
  keys.forEach(k=>{
    const pc=k.midi%12;
    if(pc===rootPc && scalePcs.has(pc)) hm.set(k.midi,'root');
    else if(scalePcs.has(pc)) hm.set(k.midi,'scale');
  });
  highlightKeys(keys,hm,rootPc);
}

function highlightChordMidi(keys, midiArr, rootPc){
  const ms=new Set(midiArr);
  const hm=new Map();
  keys.forEach(k=>{
    if(ms.has(k.midi)){
      hm.set(k.midi, k.midi%12===rootPc?'root':'chord');
    }
  });
  highlightKeys(keys,hm,rootPc);
}

// ===== NAVIGATION =====
function goTo(page){
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  document.getElementById('page-'+page)?.classList.add('active');
  document.querySelectorAll('.nav-btn').forEach(b=>{
    b.classList.toggle('active',b.dataset.page===page);
  });
  // Close sidebar on mobile
  document.getElementById('sidebar').classList.remove('open');
}
document.querySelectorAll('.nav-btn').forEach(b=>{
  b.addEventListener('click',()=>goTo(b.dataset.page));
});
function toggleSidebar(){document.getElementById('sidebar').classList.toggle('open')}

// Tab switching
document.querySelectorAll('.tab-btn').forEach(b=>{
  b.addEventListener('click',()=>{
    const parent=b.closest('.page')||document;
    parent.querySelectorAll('.tab-btn').forEach(t=>t.classList.remove('active'));
    parent.querySelectorAll('.tab-content').forEach(t=>t.classList.remove('active'));
    b.classList.add('active');
    const tc=parent.querySelector('#tab-'+b.dataset.tab);
    if(tc) tc.classList.add('active');
  });
});

// ===== BUILDER: Selector buttons =====
function buildRootSelector(containerId, onSelect, initial='C'){
  const c=document.getElementById(containerId);
  ROOTS.forEach(r=>{
    const btn=document.createElement('button');
    btn.className='sel-btn root'+(r===initial?' active':'');
    btn.textContent=r;
    btn.addEventListener('click',()=>{
      c.querySelectorAll('.sel-btn').forEach(b=>b.classList.remove('active'));
      btn.classList.add('active');
      onSelect(r);
    });
    c.appendChild(btn);
  });
}
function buildTypeSelector(containerId, groups, onSelect, initial){
  const c=document.getElementById(containerId);
  let first=true;
  for(const[group,types] of Object.entries(groups)){
    const sep=document.createElement('span');
    sep.style.cssText='font-size:.7rem;color:var(--text2);margin:0 2px;align-self:center';
    sep.textContent=first?'':'|';
    if(!first) c.appendChild(sep);
    first=false;
    types.forEach(t=>{
      const btn=document.createElement('button');
      const isInit=initial?t===initial:false;
      btn.className='sel-btn'+(isInit?' active':'');
      btn.textContent=(SCALE_TYPE_NAMES[t]||CHORD_TYPE_NAMES[t]||t);
      btn.dataset.type=t;
      btn.addEventListener('click',()=>{
        c.querySelectorAll('.sel-btn').forEach(b=>b.classList.remove('active'));
        btn.classList.add('active');
        onSelect(t);
      });
      c.appendChild(btn);
    });
  }
}

// ===== SCALE EXPLORER =====
let curScaleRoot='C', curScaleType='major', scaleKeys=[];
function updateScale(){
  const s=findScale(curScaleRoot, curScaleType);
  if(!s) return;
  document.getElementById('scaleTitle').textContent=
    `${s.root} ${SCALE_TYPE_NAMES[s.type]||s.type} Scale`;

  // Keyboard — exactly the played range
  const kb=document.getElementById('scaleKeyboard');
  scaleKeys=buildKeyboard(kb, s.midi[0], s.midi[s.midi.length-1], true);
  highlightScale(scaleKeys,s);

  // Theory
  const th=document.getElementById('scaleTheory');
  th.innerHTML=`
    <div class="info-row"><span class="label">Notes</span><span class="value">${s.notes.join(' – ')}</span></div>
    <div class="info-row"><span class="label">Formula</span><span class="value">${s.formula}</span></div>
    <div class="info-row"><span class="label">Intervals</span><span class="value">${s.step_pattern}</span></div>
    <div class="info-row"><span class="label">Mood</span><span class="value">${s.mood}</span></div>
    <div class="info-row"><span class="label">Genres</span><span class="value">${s.genres}</span></div>
    <div class="info-row"><span class="label">RH Fingering</span><span class="value" style="font-size:.8rem">${s.fingering_rh}</span></div>
    <div class="info-row"><span class="label">LH Fingering</span><span class="value" style="font-size:.8rem">${s.fingering_lh}</span></div>
  `;

  // Compatible
  const cp=document.getElementById('scaleCompat');
  cp.innerHTML=`
    <h4 style="margin:6px 0 4px;font-size:.85rem">Consonant (scale tones)</h4>
    <div class="note-list">${s.compatible.consonant.map(n=>`<span class="note-tag consonant">${n}</span>`).join('')}</div>
    <h4 style="margin:10px 0 4px;font-size:.85rem">Tension (color notes)</h4>
    <div class="note-list">${s.compatible.tension.length?s.compatible.tension.map(n=>`<span class="note-tag tension">${n}</span>`).join(''):'<em>None</em>'}</div>
    <h4 style="margin:10px 0 4px;font-size:.85rem">Avoid (dissonant)</h4>
    <div class="note-list">${s.compatible.avoid.length?s.compatible.avoid.map(n=>`<span class="note-tag avoid">${n}</span>`).join(''):'<em>None</em>'}</div>
  `;

  // Diatonic chords
  const tbody=document.querySelector('#scaleDiatonicTable tbody');
  tbody.innerHTML='';
  (s.diatonic||[]).forEach(d=>{
    const fnClass=d.function==='tonic'?'fn-tonic':d.function==='dominant'?'fn-dominant':'fn-subdominant';
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${d.degree}</td><td><strong>${d.numeral}</strong></td>
      <td>${d.triad_symbol}</td><td>${d.seventh_symbol}</td>
      <td class="${fnClass}">${d.function}</td>
      <td><button class="play-btn" style="padding:4px 12px;font-size:.75rem" data-midi='${JSON.stringify(d.triad_midi)}'>▶</button>
          <button class="play-btn" style="padding:4px 12px;font-size:.75rem;background:var(--bg4)" data-midi='${JSON.stringify(d.seventh_midi)}'>7th</button></td>`;
    tr.querySelectorAll('button').forEach(btn=>{
      btn.addEventListener('click',e=>{
        e.stopPropagation();
        const midis=JSON.parse(btn.dataset.midi);
        playChord(midis);
        highlightChordMidi(scaleKeys,midis,noteIndex(s.diatonic[d.degree-1]?.triad_notes?.[0]||s.root));
        setTimeout(()=>highlightScale(scaleKeys,s),2500);
      });
    });
    tbody.appendChild(tr);
  });

  // Progressions
  const progCard=document.getElementById('scaleProgressionsCard');
  const progDiv=document.getElementById('scaleProgressions');
  if(s.progressions&&s.progressions.length){
    progCard.style.display='';
    progDiv.innerHTML='';
    s.progressions.forEach(p=>{
      const el=document.createElement('div');
      el.className='prog-item';
      el.innerHTML=`<div class="prog-name">${p.name}</div><div class="prog-nums">${p.numerals}</div><div class="prog-desc">${p.description}</div>`;
      el.addEventListener('click',()=>{
        // Play the progression using diatonic chords
        playProgressionFromScale(s,p);
      });
      progDiv.appendChild(el);
    });
  } else {
    progCard.style.display='none';
  }
}

function playScale(descending=false){
  const s=findScale(curScaleRoot,curScaleType);
  if(!s) return;
  stopAll();
  let notes=descending?[...s.midi].reverse():s.midi;
  notes.forEach((m,i)=>setTimeout(()=>{
    playNote(m,0.8);
    // Flash the matching key
    scaleKeys.forEach(k=>{
      k.el.classList.remove('pressed');
      if(k.midi===m) k.el.classList.add('pressed');
    });
    if(i>0){
      const prev=notes[i-1];
      setTimeout(()=>{
        scaleKeys.forEach(k=>{if(k.midi===prev)k.el.classList.remove('pressed')});
      },50);
    }
  },i*300));
  setTimeout(()=>scaleKeys.forEach(k=>k.el.classList.remove('pressed')),notes.length*300+500);
}

function playProgressionFromScale(scale, prog){
  if(!scale.diatonic||!scale.diatonic.length) return;
  stopAll();
  // Parse numerals
  const parts=prog.numerals.split(' - ').map(s=>s.trim());
  const chordMidis=[];
  parts.forEach(num=>{
    const clean=num.replace('°','').replace('+','').replace('7','');
    const d=scale.diatonic.find(dc=>{
      const dcClean=dc.numeral.replace('°','').replace('+','');
      return dcClean===clean||dcClean.toLowerCase()===clean.toLowerCase();
    });
    if(d) chordMidis.push(num.includes('7')?d.seventh_midi:d.triad_midi);
  });
  chordMidis.forEach((midis,i)=>setTimeout(()=>{
    playChord(midis,1.5);
    highlightChordMidi(scaleKeys,midis,noteIndex(scale.root));
  },i*1500));
  setTimeout(()=>highlightScale(scaleKeys,scale),chordMidis.length*1500+500);
}

// ===== CHORD EXPLORER =====
let curChordRoot='C', curChordType='major', curVoicing=0, chordKeys=[];
function updateChord(){
  const c=findChord(curChordRoot, curChordType);
  if(!c) return;
  curVoicing=0;
  document.getElementById('chordTitle').textContent=c.symbol;
  document.getElementById('chordNotes').textContent=c.notes.join(', ');
  document.getElementById('chordIntervals').textContent=c.intervals.join(', ');

  // Voicing buttons
  const vb=document.getElementById('voicingBtns');
  vb.innerHTML='';
  c.voicings.forEach((v,i)=>{
    const btn=document.createElement('button');
    btn.className='voicing-btn'+(i===0?' active':'');
    btn.textContent=v.name;
    btn.addEventListener('click',()=>{
      curVoicing=i;
      vb.querySelectorAll('.voicing-btn').forEach(b=>b.classList.remove('active'));
      btn.classList.add('active');
      showChordVoicing(c,i);
    });
    vb.appendChild(btn);
  });

  // Keyboard — exactly the played range across all voicings
  const kb=document.getElementById('chordKeyboard');
  const allMidi=c.voicings.flatMap(v=>v.midi);
  chordKeys=buildKeyboard(kb, Math.min(...allMidi), Math.max(...allMidi), true);
  showChordVoicing(c,0);

  // All voicings quick view
  const av=document.getElementById('chordAllVoicings');
  av.innerHTML='';
  c.voicings.forEach((v,i)=>{
    const row=document.createElement('div');
    row.style.cssText='display:flex;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid var(--bg3);cursor:pointer';
    row.innerHTML=`<strong style="min-width:150px">${v.name}</strong><span style="color:var(--text2)">${v.notes.join(', ')}</span>
      <button class="play-btn" style="padding:4px 12px;font-size:.75rem;margin-left:auto">▶</button>`;
    row.querySelector('button').addEventListener('click',e=>{
      e.stopPropagation();
      playChord(v.midi);
      curVoicing=i;
      showChordVoicing(c,i);
      vb.querySelectorAll('.voicing-btn').forEach((b,j)=>b.classList.toggle('active',j===i));
    });
    row.addEventListener('click',()=>{
      curVoicing=i;
      showChordVoicing(c,i);
      vb.querySelectorAll('.voicing-btn').forEach((b,j)=>b.classList.toggle('active',j===i));
    });
    av.appendChild(row);
  });
}

function showChordVoicing(c, idx){
  const v=c.voicings[idx];
  if(!v) return;
  const rootPc=noteIndex(c.root);
  highlightChordMidi(chordKeys, v.midi, rootPc);
  document.getElementById('chordVoicingInfo').textContent=`${v.name}: ${v.notes.join(', ')}`;
}

function playChordVoicing(){
  const c=findChord(curChordRoot,curChordType);
  if(!c||!c.voicings[curVoicing]) return;
  playChord(c.voicings[curVoicing].midi);
}

// ===== PROGRESSIONS PAGE =====
let curProgRoot='C', curProgType='major', progKeys=[], progTimer=null;
function updateProgressions(){
  const s=findScale(curProgRoot, curProgType);
  if(!s) return;
  const pl=document.getElementById('progList');
  pl.innerHTML='';
  document.getElementById('progPlayerCard').style.display='none';

  if(!s.progressions||!s.progressions.length){
    pl.innerHTML='<div style="color:var(--text2);padding:12px">No standard progressions for this scale type. Try Major, Minor, or a modal scale.</div>';
    return;
  }

  s.progressions.forEach(p=>{
    const el=document.createElement('div');
    el.className='prog-item';
    el.innerHTML=`<div class="prog-name">${p.name}</div><div class="prog-nums">${p.numerals}</div><div class="prog-desc">${p.description}</div>`;
    el.addEventListener('click',()=>selectProgression(s,p));
    pl.appendChild(el);
  });
}

let currentProgChords=[];
function selectProgression(scale, prog){
  document.getElementById('progPlayerCard').style.display='';
  document.getElementById('progPlayerTitle').textContent=`${scale.root} ${SCALE_TYPE_NAMES[scale.type]}: ${prog.name}`;

  // Keyboard — exactly the diatonic chord range
  const kb=document.getElementById('progKeyboard');
  const allDiatonicMidi=(scale.diatonic||[]).flatMap(d=>[...d.triad_midi,...d.seventh_midi]);
  if(allDiatonicMidi.length){
    progKeys=buildKeyboard(kb, Math.min(...allDiatonicMidi), Math.max(...allDiatonicMidi), true);
  } else {
    progKeys=buildKeyboard(kb, 48, 84, true);
  }

  // Resolve chords
  const parts=prog.numerals.split(' - ').map(s=>s.trim());
  currentProgChords=[];
  const display=document.getElementById('progChordDisplay');
  display.innerHTML='';

  parts.forEach((num,i)=>{
    const clean=num.replace('°','').replace('+','').replace('7','');
    const d=(scale.diatonic||[]).find(dc=>{
      const dcClean=dc.numeral.replace('°','').replace('+','');
      return dcClean===clean||dcClean.toLowerCase()===clean.toLowerCase();
    });
    const midis=d?(num.includes('7')?d.seventh_midi:d.triad_midi):[];
    const symbol=d?(num.includes('7')?d.seventh_symbol:d.triad_symbol):num;
    currentProgChords.push({midis,symbol,numeral:num});

    const pill=document.createElement('div');
    pill.id='prog-pill-'+i;
    pill.style.cssText='padding:10px 18px;border-radius:8px;background:var(--bg3);text-align:center;min-width:70px;transition:all .2s';
    pill.innerHTML=`<div style="font-weight:700;font-size:1.1rem">${symbol}</div><div style="color:var(--text2);font-size:.75rem">${num}</div>`;
    pill.addEventListener('click',()=>{if(midis.length) playChord(midis); highlightChordMidi(progKeys,midis,noteIndex(scale.root))});
    display.appendChild(pill);
  });
}

function playProgression(){
  if(!currentProgChords.length) return;
  stopProgression();
  const bpm=parseInt(document.getElementById('progBPM').value)||90;
  const interval=60000/bpm*2; // 2 beats per chord
  let i=0;
  function step(){
    if(i>=currentProgChords.length){i=0} // loop
    const ch=currentProgChords[i];
    // Highlight pill
    currentProgChords.forEach((_,j)=>{
      const pill=document.getElementById('prog-pill-'+j);
      if(pill) pill.style.background=j===i?'var(--accent)':'var(--bg3)';
    });
    if(ch.midis.length){
      playChord(ch.midis, interval/1000);
      const rootPc=noteIndex(ch.midis[0]!==undefined?spellNote(ch.midis[0]%12):'C');
      highlightChordMidi(progKeys,ch.midis,ch.midis[0]%12);
    }
    i++;
    progTimer=setTimeout(step,interval);
  }
  step();
}
function stopProgression(){
  if(progTimer){clearTimeout(progTimer);progTimer=null}
  stopAll();
  currentProgChords.forEach((_,j)=>{
    const pill=document.getElementById('prog-pill-'+j);
    if(pill) pill.style.background='var(--bg3)';
  });
  if(progKeys.length) highlightKeys(progKeys,new Map());
}

document.getElementById('progBPM').addEventListener('input',e=>{
  document.getElementById('progBPMVal').textContent=e.target.value;
});

// ===== CIRCLE OF FIFTHS =====
function buildCircleOfFifths(){
  const container=document.getElementById('cofContainer');
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','-260 -260 520 520');
  svg.classList.add('cof-svg');

  const majorKeys=['C','G','D','A','E','B','F#/Gb','Db','Ab','Eb','Bb','F'];
  const minorKeys=['Am','Em','Bm','F#m','C#m','G#m','Ebm','Bbm','Fm','Cm','Gm','Dm'];
  const majorRoots=['C','G','D','A','E','B','F#','Db','Ab','Eb','Bb','F'];

  // Draw outer ring (major keys)
  majorKeys.forEach((key,i)=>{
    const angle=(i*30-90)*Math.PI/180;
    const r=200;
    const x=Math.cos(angle)*r, y=Math.sin(angle)*r;

    const g=document.createElementNS('http://www.w3.org/2000/svg','g');
    g.style.cursor='pointer';

    const circle=document.createElementNS('http://www.w3.org/2000/svg','circle');
    circle.setAttribute('cx',x);circle.setAttribute('cy',y);
    circle.setAttribute('r',32);circle.setAttribute('fill','#283593');
    circle.setAttribute('stroke','#5c6bc0');circle.setAttribute('stroke-width','2');
    g.appendChild(circle);

    const text=document.createElementNS('http://www.w3.org/2000/svg','text');
    text.setAttribute('x',x);text.setAttribute('y',y+5);
    text.setAttribute('text-anchor','middle');
    text.setAttribute('fill','#e8e8f0');text.setAttribute('font-size','14');
    text.setAttribute('font-weight','bold');
    text.textContent=key;
    g.appendChild(text);

    g.addEventListener('click',()=>{
      const root=majorRoots[i];
      curScaleRoot=root; curScaleType='major';
      goTo('scales');
      // Update selector UI
      document.querySelectorAll('#scaleRootSel .sel-btn').forEach(b=>{
        b.classList.toggle('active',b.textContent===root);
      });
      updateScale();
    });
    g.addEventListener('mouseenter',()=>{
      circle.setAttribute('fill','#3949ab');
      const info=document.getElementById('cofInfo');
      const s=findScale(majorRoots[i],'major');
      info.innerHTML=s?`<strong>${key} Major:</strong> ${s.notes.join(' – ')} &nbsp; <em>Relative minor: ${minorKeys[i]}</em>`:'';
    });
    g.addEventListener('mouseleave',()=>{
      circle.setAttribute('fill','#283593');
    });
    svg.appendChild(g);
  });

  // Inner ring (minor keys)
  minorKeys.forEach((key,i)=>{
    const angle=(i*30-90)*Math.PI/180;
    const r=130;
    const x=Math.cos(angle)*r, y=Math.sin(angle)*r;

    const g=document.createElementNS('http://www.w3.org/2000/svg','g');
    g.style.cursor='pointer';

    const circle=document.createElementNS('http://www.w3.org/2000/svg','circle');
    circle.setAttribute('cx',x);circle.setAttribute('cy',y);
    circle.setAttribute('r',26);circle.setAttribute('fill','#1a237e');
    circle.setAttribute('stroke','#3949ab');circle.setAttribute('stroke-width','1.5');
    g.appendChild(circle);

    const text=document.createElementNS('http://www.w3.org/2000/svg','text');
    text.setAttribute('x',x);text.setAttribute('y',y+4);
    text.setAttribute('text-anchor','middle');
    text.setAttribute('fill','#9fa8da');text.setAttribute('font-size','11');
    text.setAttribute('font-weight','600');
    text.textContent=key;
    g.appendChild(text);

    const minorRoots=['A','E','B','F#','Db','Ab','Eb','Bb','F','C','G','D'];
    g.addEventListener('click',()=>{
      curScaleRoot=minorRoots[i]; curScaleType='natural_minor';
      goTo('scales');
      document.querySelectorAll('#scaleRootSel .sel-btn').forEach(b=>{
        b.classList.toggle('active',b.textContent===minorRoots[i]);
      });
      document.querySelectorAll('#scaleTypeSel .sel-btn').forEach(b=>{
        b.classList.toggle('active',b.dataset.type==='natural_minor');
      });
      updateScale();
    });
    svg.appendChild(g);
  });

  // Center label
  const ct=document.createElementNS('http://www.w3.org/2000/svg','text');
  ct.setAttribute('x',0);ct.setAttribute('y',5);ct.setAttribute('text-anchor','middle');
  ct.setAttribute('fill','#5c6bc0');ct.setAttribute('font-size','12');ct.setAttribute('font-weight','600');
  ct.textContent='Circle of 5ths';
  svg.appendChild(ct);

  container.appendChild(svg);
}

// ===== REFERENCE TABLES =====
function buildRefTables(){
  // Scales table
  const st=document.getElementById('refScaleTable');
  const scaleTypes=['major','natural_minor','harmonic_minor','melodic_minor',
    'major_pentatonic','minor_pentatonic','blues','dorian','phrygian','lydian','mixolydian'];
  let thead='<tr><th>Key</th>';
  scaleTypes.forEach(t=>thead+=`<th>${SCALE_TYPE_NAMES[t]||t}</th>`);
  thead+='</tr>';
  st.querySelector('thead').innerHTML=thead;

  let tbody='';
  ROOTS.forEach(root=>{
    tbody+=`<tr><td><strong>${root}</strong></td>`;
    scaleTypes.forEach(t=>{
      const s=findScale(root,t);
      tbody+=`<td style="font-size:.78rem;cursor:pointer" onclick="curScaleRoot='${root}';curScaleType='${t}';goTo('scales');
        document.querySelectorAll('#scaleRootSel .sel-btn').forEach(b=>b.classList.toggle('active',b.textContent==='${root}'));
        document.querySelectorAll('#scaleTypeSel .sel-btn').forEach(b=>b.classList.toggle('active',b.dataset&&b.dataset.type==='${t}'));
        updateScale();">${s?s.notes.join(' '):'—'}</td>`;
    });
    tbody+='</tr>';
  });
  st.querySelector('tbody').innerHTML=tbody;

  // Chords table
  const ct=document.getElementById('refChordTable');
  const chordTypes=['major','minor','dim','aug','maj7','min7','dom7','min7b5','dim7'];
  const chordTypeKeys=['major','minor','diminished','augmented','maj7','min7','dom7','min7b5','dim7'];
  let chead='<tr><th>Root</th>';
  chordTypes.forEach(t=>chead+=`<th>${t}</th>`);
  chead+='</tr>';
  ct.querySelector('thead').innerHTML=chead;

  let cbody='';
  ROOTS.forEach(root=>{
    cbody+=`<tr><td><strong>${root}</strong></td>`;
    chordTypeKeys.forEach(t=>{
      const c=findChord(root,t);
      cbody+=`<td style="font-size:.78rem;cursor:pointer" onclick="curChordRoot='${root}';curChordType='${t}';goTo('chords');
        document.querySelectorAll('#chordRootSel .sel-btn').forEach(b=>b.classList.toggle('active',b.textContent==='${root}'));
        document.querySelectorAll('#chordTypeSel .sel-btn').forEach(b=>b.classList.toggle('active',b.dataset&&b.dataset.type==='${t}'));
        updateChord();">${c?c.notes.join(' '):'—'}</td>`;
    });
    cbody+='</tr>';
  });
  ct.querySelector('tbody').innerHTML=cbody;
}

// ===== INIT =====
function init(){
  // Stats
  document.getElementById('statScales').textContent=DATA.scales.length;
  document.getElementById('statChords').textContent=DATA.chords.length;
  let totalVoicings=0;
  DATA.chords.forEach(c=>totalVoicings+=c.voicings.length);
  document.getElementById('statVoicings').textContent=totalVoicings;

  // Scale explorer
  buildRootSelector('scaleRootSel',r=>{curScaleRoot=r;updateScale()},'C');
  buildTypeSelector('scaleTypeSel',SCALE_GROUPS,t=>{curScaleType=t;updateScale()},'major');
  updateScale();

  // Chord explorer
  buildRootSelector('chordRootSel',r=>{curChordRoot=r;updateChord()},'C');
  buildTypeSelector('chordTypeSel',CHORD_GROUPS,t=>{curChordType=t;updateChord()},'major');
  updateChord();

  // Progressions
  buildRootSelector('progRootSel',r=>{curProgRoot=r;stopProgression();updateProgressions()},'C');
  buildTypeSelector('progTypeSel',
    {'Diatonic':['major','natural_minor','harmonic_minor','melodic_minor'],
     'Modes':['dorian','phrygian','lydian','mixolydian']},
    t=>{curProgType=t;stopProgression();updateProgressions()},'major');
  updateProgressions();

  // Circle of fifths
  buildCircleOfFifths();

  // Reference tables
  buildRefTables();
}

document.addEventListener('DOMContentLoaded',init);

// Keyboard shortcuts
document.addEventListener('keydown',e=>{
  if(e.key==='Escape') stopAll();
});
</script>
</body>
</html>'''

if __name__ == "__main__":
    build_html()
