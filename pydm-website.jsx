import { useState, useEffect, useRef } from "react";

const styles = `
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=DM+Sans:wght@300;400;500;600&display=swap');

  * { margin: 0; padding: 0; box-sizing: border-box; }

  :root {
    --bg: #0D0F12;
    --bg2: #161A20;
    --bg3: #1E2329;
    --bg4: #252B35;
    --accent: #00E5A0;
    --accent2: #7C6AF7;
    --red: #FF4F4F;
    --amber: #FFB347;
    --text: #E8EAF0;
    --text2: #8A909E;
    --muted: #4A5060;
    --border: #252B35;
    --mono: 'JetBrains Mono', monospace;
    --sans: 'DM Sans', sans-serif;
  }

  body { background: var(--bg); color: var(--text); font-family: var(--sans); overflow-x: hidden; }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: var(--bg); }
  ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }

  /* Navbar */
  .nav {
    position: fixed; top: 0; left: 0; right: 0; z-index: 100;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 32px; height: 52px;
    background: rgba(13,15,18,0.85);
    backdrop-filter: blur(16px);
    border-bottom: 1px solid transparent;
    transition: border-color 0.3s;
    font-family: var(--mono);
  }
  .nav.scrolled { border-bottom-color: var(--border); }
  .nav-logo { color: var(--accent); font-size: 15px; font-weight: 700; cursor: pointer; letter-spacing: -0.5px; }
  .nav-links { display: flex; gap: 4px; }
  .nav-link {
    padding: 6px 12px; font-size: 13px; color: var(--text2); cursor: pointer;
    border-radius: 6px; transition: color 0.2s, background 0.2s; font-family: var(--mono);
    position: relative;
  }
  .nav-link:hover { color: var(--text); background: var(--bg3); }
  .nav-link.active { color: var(--text); }
  .nav-link.active::after {
    content: ''; position: absolute; bottom: -1px; left: 12px; right: 12px;
    height: 2px; background: var(--accent); border-radius: 1px;
  }
  .nav-right { display: flex; align-items: center; gap: 8px; }
  .nav-icon-btn {
    width: 34px; height: 34px; border: 1px solid var(--border);
    border-radius: 8px; background: transparent; color: var(--text2);
    cursor: pointer; display: flex; align-items: center; justify-content: center;
    font-size: 15px; transition: color 0.2s, border-color 0.2s;
  }
  .nav-icon-btn:hover { color: var(--text); border-color: var(--text2); }
  .nav-dl-btn {
    padding: 7px 18px; background: var(--accent); color: #000;
    border: none; border-radius: 8px; font-family: var(--mono);
    font-size: 13px; font-weight: 600; cursor: pointer;
    transition: opacity 0.2s, transform 0.2s;
  }
  .nav-dl-btn:hover { opacity: 0.88; transform: translateY(-1px); }

  /* Page container */
  .page { min-height: 100vh; padding-top: 52px; }

  /* ── HERO PAGE ── */
  .hero {
    min-height: calc(100vh - 52px);
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    text-align: center; padding: 60px 24px 40px;
    position: relative; overflow: hidden;
  }
  .hero-grid {
    position: absolute; inset: 0; opacity: 0.04;
    background-image: linear-gradient(var(--accent) 1px, transparent 1px),
      linear-gradient(90deg, var(--accent) 1px, transparent 1px);
    background-size: 40px 40px;
    animation: gridDrift 20s linear infinite;
  }
  @keyframes gridDrift { from { background-position: 0 0; } to { background-position: 0 40px; } }

  .hero-scanline {
    position: absolute; inset: 0; opacity: 0.03;
    background: repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0,229,160,0.5) 2px, rgba(0,229,160,0.5) 3px);
    pointer-events: none;
  }

  .hero-title {
    font-family: var(--mono); font-size: clamp(28px, 5vw, 52px);
    font-weight: 700; color: var(--accent); letter-spacing: -1px;
    margin-bottom: 20px; position: relative; z-index: 1;
  }
  .cursor-blink { animation: blink 1s step-end infinite; }
  @keyframes blink { 0%,100% { opacity: 1; } 50% { opacity: 0; } }

  .hero-sub {
    font-size: 16px; color: var(--text2); max-width: 580px;
    line-height: 1.7; margin-bottom: 36px; position: relative; z-index: 1;
  }
  .hero-pills { display: flex; gap: 10px; margin-bottom: 36px; flex-wrap: wrap; justify-content: center; position: relative; z-index: 1; }
  .pill {
    padding: 5px 14px; border: 1px solid var(--border);
    border-radius: 20px; font-family: var(--mono); font-size: 12px;
    color: var(--accent); background: rgba(0,229,160,0.05);
  }
  .hero-btns { display: flex; gap: 12px; flex-wrap: wrap; justify-content: center; position: relative; z-index: 1; margin-bottom: 60px; }
  .btn-primary {
    display: flex; align-items: center; gap: 8px;
    padding: 11px 24px; background: transparent;
    border: 1.5px solid var(--accent); border-radius: 8px;
    font-family: var(--mono); font-size: 13px; color: var(--accent);
    cursor: pointer; transition: background 0.2s, transform 0.2s;
  }
  .btn-primary:hover { background: rgba(0,229,160,0.1); transform: translateY(-2px); }
  .btn-secondary {
    display: flex; align-items: center; gap: 8px;
    padding: 11px 24px; background: transparent;
    border: 1.5px solid var(--border); border-radius: 8px;
    font-family: var(--mono); font-size: 13px; color: var(--text2);
    cursor: pointer; transition: border-color 0.2s, color 0.2s, transform 0.2s;
  }
  .btn-secondary:hover { border-color: var(--text2); color: var(--text); transform: translateY(-2px); }

  /* Hero mockup */
  .hero-mockup {
    position: relative; z-index: 1;
    width: 100%; max-width: 900px;
    display: flex; gap: 16px;
  }
  .mockup-main {
    flex: 1; background: var(--bg2);
    border: 1px solid var(--border); border-radius: 12px;
    padding: 20px; min-width: 0;
  }
  .mockup-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 18px; }
  .mockup-title { font-family: var(--mono); font-size: 13px; color: var(--text); font-weight: 500; }
  .badge-realtime {
    padding: 3px 10px; background: rgba(0,229,160,0.1);
    border: 1px solid rgba(0,229,160,0.3); border-radius: 4px;
    font-family: var(--mono); font-size: 10px; color: var(--accent); letter-spacing: 0.5px;
  }
  .thread-row { margin-bottom: 14px; }
  .thread-meta { display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
  .thread-name { font-family: var(--mono); font-size: 12px; color: var(--text2); }
  .state-badge { font-family: var(--mono); font-size: 10px; font-weight: 600; letter-spacing: 0.5px; }
  .state-running { color: var(--accent); }
  .state-queued { color: var(--accent2); }
  .state-done { color: var(--text2); }
  .progress-track {
    height: 6px; background: var(--bg4); border-radius: 3px; overflow: hidden;
  }
  .progress-fill {
    height: 100%; border-radius: 3px;
    transition: width 0.8s cubic-bezier(0.16,1,0.3,1);
  }
  .fill-running { background: var(--accent); }
  .fill-queued { background: var(--accent2); }
  .fill-done { background: #3a4a3a; }

  .mockup-stats { display: flex; flex-direction: column; gap: 8px; width: 200px; }
  .stat-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 10px; padding: 16px 18px;
    transition: border-color 0.3s;
  }
  .stat-card:hover { border-color: var(--accent); }
  .stat-label { font-family: var(--mono); font-size: 10px; color: var(--muted); letter-spacing: 1px; text-transform: uppercase; margin-bottom: 4px; }
  .stat-number { font-family: var(--mono); font-size: 28px; font-weight: 700; color: var(--text); line-height: 1; margin-bottom: 4px; }
  .stat-desc { font-size: 12px; color: var(--text2); line-height: 1.4; }

  /* ── FEATURES PAGE ── */
  .section { padding: 80px 32px; max-width: 1100px; margin: 0 auto; }
  .section-label { font-family: var(--mono); font-size: 11px; color: var(--muted); letter-spacing: 2px; text-transform: uppercase; margin-bottom: 12px; }
  .section-title { font-family: var(--mono); font-size: clamp(24px, 4vw, 38px); font-weight: 700; color: var(--text); margin-bottom: 12px; }
  .section-sub { font-size: 15px; color: var(--text2); max-width: 560px; line-height: 1.7; margin-bottom: 48px; }

  .log-scroll {
    position: absolute; top: 0; left: 0; right: 0;
    font-family: var(--mono); font-size: 11px; color: rgba(0,229,160,0.12);
    line-height: 1.8; pointer-events: none; overflow: hidden;
    white-space: nowrap; animation: logScroll 12s linear infinite;
  }
  @keyframes logScroll { from { transform: translateY(0); } to { transform: translateY(-50%); } }

  .feature-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 16px;
  }
  .feature-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 12px; padding: 24px;
    border-left: 3px solid transparent;
    transition: transform 0.25s, border-color 0.25s, box-shadow 0.25s;
    position: relative; overflow: hidden;
    animation: fadeUp 0.5s ease both;
  }
  .feature-card:hover { transform: translateY(-4px); box-shadow: 0 12px 40px rgba(0,0,0,0.4); }
  .fc-sched { border-left-color: var(--accent); }
  .fc-sched:hover { border-left-color: var(--accent); border-color: rgba(0,229,160,0.4); }
  .fc-mem { border-left-color: var(--accent2); }
  .fc-mem:hover { border-color: rgba(124,106,247,0.4); }
  .fc-conc { border-left-color: var(--amber); }
  .fc-conc:hover { border-color: rgba(255,179,71,0.4); }
  .fc-disk { border-left-color: #FF6B6B; }
  .fc-disk:hover { border-color: rgba(255,107,107,0.4); }

  .fc-week {
    display: inline-flex; align-items: center;
    padding: 3px 10px; border: 1px solid var(--border);
    border-radius: 4px; font-family: var(--mono); font-size: 10px;
    color: var(--text2); margin-bottom: 16px; letter-spacing: 0.5px;
  }
  .fc-module {
    position: absolute; top: 20px; right: 20px;
    font-family: var(--mono); font-size: 10px; color: var(--muted);
  }
  .fc-title { font-family: var(--mono); font-size: 16px; font-weight: 600; color: var(--text); margin-bottom: 8px; }
  .fc-desc { font-size: 13px; color: var(--text2); line-height: 1.6; margin-bottom: 16px; }
  .fc-tag {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 10px; background: rgba(0,229,160,0.05);
    border: 1px solid rgba(0,229,160,0.15); border-radius: 4px;
    font-family: var(--mono); font-size: 10px; color: var(--accent);
  }
  .fc-icon { font-size: 22px; margin-top: 8px; opacity: 0.7; }

  /* Algorithm Picker */
  .algo-picker-section { margin-top: 60px; }
  .algo-picker-header {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 24px;
  }
  .algo-picker-title { font-family: var(--mono); font-size: 22px; font-weight: 700; }
  .system-stable { font-family: var(--mono); font-size: 11px; color: var(--accent); }
  .algo-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; }
  .algo-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 10px; padding: 20px 12px;
    display: flex; flex-direction: column; align-items: center; gap: 10px;
    cursor: pointer; transition: transform 0.2s, border-color 0.2s, background 0.2s;
    font-family: var(--mono);
  }
  .algo-card:hover { border-color: var(--accent); background: rgba(0,229,160,0.04); transform: translateY(-2px); }
  .algo-card.active { border-color: var(--accent); background: rgba(0,229,160,0.06); }
  .algo-icon { font-size: 20px; color: var(--accent); }
  .algo-name { font-size: 11px; font-weight: 600; color: var(--text2); letter-spacing: 0.5px; }

  /* ── HOW IT WORKS (HISTORY) PAGE ── */
  .how-hero { text-align: center; padding: 60px 24px 40px; }
  .how-hero-title { font-family: var(--mono); font-size: clamp(22px, 4vw, 36px); font-weight: 700; margin-bottom: 12px; }
  .how-hero-sub { font-size: 15px; color: var(--text2); }

  .how-section {
    max-width: 960px; margin: 0 auto; padding: 0 32px 80px;
  }
  .how-step {
    display: grid; grid-template-columns: 1fr 1fr; gap: 48px;
    align-items: center; padding: 60px 0;
    border-top: 1px solid var(--border);
  }
  .how-step.reverse { direction: rtl; }
  .how-step.reverse > * { direction: ltr; }
  .step-num { font-family: var(--mono); font-size: 13px; color: var(--accent); font-weight: 600; margin-bottom: 12px; }
  .step-title { font-family: var(--mono); font-size: 22px; font-weight: 700; margin-bottom: 12px; }
  .step-desc { font-size: 14px; color: var(--text2); line-height: 1.7; margin-bottom: 20px; }
  .code-block {
    background: var(--bg3); border: 1px solid var(--border);
    border-radius: 8px; padding: 16px;
    font-family: var(--mono); font-size: 12px; color: var(--text2);
    margin-bottom: 10px;
  }
  .code-label { font-size: 10px; color: var(--muted); letter-spacing: 1px; margin-bottom: 6px; text-transform: uppercase; }
  .code-value { color: var(--accent); }
  .step-visual {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 12px; padding: 24px; aspect-ratio: 4/3;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    position: relative; overflow: hidden;
  }

  /* Circular pulse visual */
  .circle-pulse {
    width: 120px; height: 120px; border-radius: 50%;
    border: 2px solid var(--accent);
    display: flex; align-items: center; justify-content: center;
    position: relative;
    animation: circlePulse 3s ease infinite;
  }
  .circle-pulse::before {
    content: ''; position: absolute; inset: -16px;
    border-radius: 50%; border: 1px solid rgba(0,229,160,0.2);
    animation: circlePulse 3s ease infinite 0.5s;
  }
  .circle-pulse::after {
    content: ''; position: absolute; inset: -32px;
    border-radius: 50%; border: 1px solid rgba(0,229,160,0.1);
    animation: circlePulse 3s ease infinite 1s;
  }
  @keyframes circlePulse {
    0%,100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.5; transform: scale(1.05); }
  }
  .circle-inner { font-family: var(--mono); font-size: 10px; color: var(--accent); text-align: center; }

  /* Dispatcher visual */
  .dispatcher-visual { width: 100%; }
  .dv-state {
    background: var(--bg3); border: 1px solid var(--border);
    border-radius: 6px; padding: 8px 14px;
    font-family: var(--mono); font-size: 11px; color: var(--text2);
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 10px;
  }
  .dv-arrow { text-align: center; color: var(--accent); margin-bottom: 10px; font-size: 18px; animation: bounce 2s ease infinite; }
  @keyframes bounce { 0%,100% { transform: translateY(0); } 50% { transform: translateY(4px); } }
  .dv-dispatcher {
    background: rgba(0,229,160,0.05); border: 1.5px solid var(--accent);
    border-radius: 8px; padding: 10px 14px;
    font-family: var(--mono); font-size: 12px; color: var(--accent);
    text-align: center; font-weight: 600; margin-bottom: 10px;
  }
  .dv-slots { display: flex; gap: 6px; margin-bottom: 8px; }
  .dv-slot {
    flex: 1; height: 28px; border-radius: 4px;
    border: 1px solid var(--border); background: var(--bg3);
    display: flex; align-items: center; justify-content: center;
    font-family: var(--mono); font-size: 10px; color: var(--muted);
    transition: all 0.3s;
  }
  .dv-slot.active { background: rgba(0,229,160,0.15); border-color: var(--accent); color: var(--accent); }
  .dv-limit { font-family: var(--mono); font-size: 10px; color: var(--muted); text-align: center; letter-spacing: 1px; }

  /* Execution visual */
  .ev-chunk-label { font-family: var(--mono); font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px; display: flex; justify-content: space-between; }
  .ev-chunks { display: flex; gap: 4px; margin-bottom: 12px; }
  .ev-chunk { height: 8px; flex: 1; border-radius: 2px; background: var(--bg4); overflow: hidden; }
  .ev-chunk-fill { height: 100%; background: var(--accent); border-radius: 2px; transition: width 1s ease; }
  .ev-btns { display: flex; gap: 8px; }
  .ev-btn {
    flex: 1; padding: 7px; border-radius: 6px;
    font-family: var(--mono); font-size: 11px; cursor: pointer; transition: all 0.2s;
  }
  .ev-btn-pause { background: transparent; border: 1px solid var(--border); color: var(--text2); }
  .ev-btn-pause:hover { border-color: var(--text); color: var(--text); }
  .ev-btn-resume { background: var(--accent); border: 1px solid var(--accent); color: #000; font-weight: 600; }
  .ev-badge {
    position: absolute; bottom: 16px; right: 16px;
    background: rgba(0,229,160,0.1); border: 1px solid rgba(0,229,160,0.3);
    border-radius: 4px; padding: 4px 10px;
    font-family: var(--mono); font-size: 10px; color: var(--accent);
  }

  /* Chrome bridge card */
  .chrome-bridge {
    margin: 60px 0 0;
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 16px; padding: 48px; text-align: center;
    animation: bridgePulse 4s ease infinite;
  }
  @keyframes bridgePulse {
    0%,100% { box-shadow: 0 0 0 0 rgba(0,229,160,0); }
    50% { box-shadow: 0 0 0 8px rgba(0,229,160,0.04); }
  }
  .chrome-title { font-family: var(--mono); font-size: 22px; font-weight: 700; margin-bottom: 10px; }
  .chrome-sub { font-size: 14px; color: var(--text2); margin-bottom: 28px; }
  .chrome-sub .port { color: var(--accent); font-family: var(--mono); }
  .chrome-btns { display: flex; gap: 12px; justify-content: center; }

  /* ── ABOUT PAGE ── */
  .about-section { max-width: 760px; margin: 0 auto; padding: 60px 32px 80px; }
  .about-label { font-family: var(--mono); font-size: 11px; color: var(--muted); letter-spacing: 2px; margin-bottom: 10px; }
  .about-title { font-family: var(--mono); font-size: clamp(22px, 4vw, 36px); font-weight: 700; margin-bottom: 20px; }
  .about-body { font-size: 15px; color: var(--text2); line-height: 1.8; margin-bottom: 32px; }
  .academic-card {
    background: var(--bg2); border-left: 3px solid var(--accent);
    border-top: 1px solid var(--border); border-right: 1px solid var(--border); border-bottom: 1px solid var(--border);
    border-radius: 0 12px 12px 0; padding: 24px 28px; margin-bottom: 40px;
  }
  .academic-course { font-family: var(--mono); font-size: 10px; color: var(--accent); letter-spacing: 1px; margin-bottom: 10px; display: flex; align-items: center; gap: 8px; }
  .academic-title { font-family: var(--mono); font-size: 18px; font-weight: 600; margin-bottom: 10px; }
  .academic-body { font-size: 13px; color: var(--text2); line-height: 1.7; }
  .academic-body strong { color: var(--text); }
  .stack-title { font-size: 18px; font-weight: 600; margin-bottom: 16px; }
  .stack-badges { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 40px; }
  .stack-badge {
    display: flex; align-items: center; gap: 8px;
    padding: 7px 14px; background: var(--bg2);
    border: 1px solid var(--border); border-radius: 8px;
    font-family: var(--mono); font-size: 12px; color: var(--text2);
    transition: border-color 0.2s, color 0.2s;
  }
  .stack-badge:hover { border-color: var(--accent); color: var(--text); }
  .mini-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 40px; }
  .mini-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 12px; padding: 20px;
    transition: border-color 0.2s;
  }
  .mini-card:hover { border-color: var(--accent); }
  .mini-icon { font-size: 20px; margin-bottom: 10px; color: var(--accent); }
  .mini-title { font-family: var(--mono); font-size: 14px; font-weight: 600; margin-bottom: 6px; }
  .mini-desc { font-size: 13px; color: var(--text2); line-height: 1.5; }

  /* Author card */
  .author-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 16px; padding: 32px; display: flex; gap: 28px; align-items: flex-start;
    transition: border-color 0.3s;
  }
  .author-card:hover { border-color: rgba(0,229,160,0.3); }
  .author-avatar {
    width: 80px; height: 80px; border-radius: 12px;
    background: var(--bg3); border: 1px solid var(--border);
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0; font-size: 28px; color: var(--accent);
    position: relative;
  }
  .author-avatar::before, .author-avatar::after {
    content: ''; position: absolute;
    width: 0; height: 0; border: 8px solid transparent;
  }
  .author-avatar::before { top: -1px; left: 50%; transform: translateX(-50%); border-bottom: 0; border-top-color: var(--accent); opacity: 0.4; }
  .author-avatar::after { bottom: -1px; left: 50%; transform: translateX(-50%); border-top: 0; border-bottom-color: var(--accent); opacity: 0.4; }
  .author-badge { font-family: var(--mono); font-size: 10px; color: var(--accent); letter-spacing: 1px; margin-bottom: 6px; }
  .author-name { font-family: var(--mono); font-size: 20px; font-weight: 700; margin-bottom: 8px; }
  .author-desc { font-size: 13px; color: var(--text2); line-height: 1.6; margin-bottom: 14px; }
  .author-links { display: flex; gap: 10px; }
  .author-link {
    width: 32px; height: 32px; border: 1px solid var(--border);
    border-radius: 6px; display: flex; align-items: center; justify-content: center;
    cursor: pointer; transition: border-color 0.2s; font-size: 14px;
    color: var(--text2);
  }
  .author-link:hover { border-color: var(--accent); color: var(--accent); }

  /* ── INSTALL / SETTINGS PAGE ── */
  .install-grid {
    max-width: 1000px; margin: 0 auto; padding: 40px 32px 80px;
    display: grid; grid-template-columns: 1fr 320px; gap: 32px;
  }
  .install-title { font-family: var(--mono); font-size: 26px; font-weight: 700; margin-bottom: 8px; }
  .install-sub { font-size: 14px; color: var(--text2); margin-bottom: 28px; line-height: 1.6; }
  .os-tabs { display: flex; background: var(--bg2); border-radius: 8px; border: 1px solid var(--border); padding: 4px; margin-bottom: 32px; width: fit-content; }
  .os-tab {
    padding: 7px 20px; border-radius: 6px;
    font-family: var(--mono); font-size: 12px; font-weight: 600;
    cursor: pointer; transition: all 0.2s; color: var(--text2); border: none; background: transparent;
    letter-spacing: 0.5px;
  }
  .os-tab.active { background: var(--bg4); color: var(--text); }

  .install-steps { display: flex; flex-direction: column; gap: 0; }
  .install-step { display: flex; gap: 20px; padding-bottom: 32px; position: relative; }
  .install-step:not(:last-child)::before {
    content: ''; position: absolute; left: 16px; top: 36px; bottom: 0; width: 2px;
    background: var(--border);
  }
  .step-circle {
    width: 34px; height: 34px; border-radius: 50%; flex-shrink: 0;
    background: var(--bg3); border: 2px solid var(--border);
    display: flex; align-items: center; justify-content: center;
    font-family: var(--mono); font-size: 13px; font-weight: 700; color: var(--text2);
    z-index: 1; transition: all 0.3s;
  }
  .install-step.done .step-circle { background: rgba(0,229,160,0.1); border-color: var(--accent); color: var(--accent); }
  .step-content { flex: 1; }
  .step-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .step-h { font-family: var(--mono); font-size: 15px; font-weight: 600; }
  .req-badge {
    padding: 3px 10px; background: rgba(0,229,160,0.05);
    border: 1px solid rgba(0,229,160,0.2); border-radius: 4px;
    font-family: var(--mono); font-size: 10px; color: var(--accent);
  }
  .step-p { font-size: 13px; color: var(--text2); margin-bottom: 12px; line-height: 1.6; }
  .code-snippet {
    background: var(--bg3); border: 1px solid var(--border);
    border-radius: 8px; padding: 14px 16px; position: relative;
  }
  .snippet-label { font-family: var(--mono); font-size: 9px; color: var(--muted); letter-spacing: 1px; text-transform: uppercase; margin-bottom: 6px; }
  .snippet-code { font-family: var(--mono); font-size: 12px; color: var(--accent); }
  .copy-btn {
    position: absolute; top: 12px; right: 12px;
    padding: 4px 10px; background: transparent;
    border: 1px solid var(--border); border-radius: 5px;
    font-family: var(--mono); font-size: 10px; color: var(--text2);
    cursor: pointer; transition: all 0.2s; display: flex; align-items: center; gap: 4px;
  }
  .copy-btn:hover { border-color: var(--accent); color: var(--accent); }
  .copy-btn.copied { border-color: var(--accent); color: var(--accent); }

  /* Sidebar cards */
  .sidebar-card {
    background: var(--bg2); border: 1px solid var(--border);
    border-radius: 12px; padding: 20px; margin-bottom: 16px;
  }
  .sc-header { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
  .sc-icon { font-size: 20px; color: var(--accent2); }
  .sc-title { font-family: var(--mono); font-size: 14px; font-weight: 600; }
  .sc-subtitle { font-family: var(--mono); font-size: 10px; color: var(--muted); letter-spacing: 1px; }
  .sc-body { font-size: 13px; color: var(--text2); line-height: 1.6; margin-bottom: 14px; }
  .sc-btn {
    width: 100%; padding: 9px; background: var(--accent2);
    border: none; border-radius: 8px; font-family: var(--mono);
    font-size: 12px; color: #fff; font-weight: 600; cursor: pointer;
    transition: opacity 0.2s; text-align: center;
  }
  .sc-btn:hover { opacity: 0.85; }
  .sc-list { list-style: none; display: flex; flex-direction: column; gap: 8px; }
  .sc-list li {
    display: flex; align-items: center; gap: 8px;
    font-size: 13px; color: var(--text2);
    font-family: var(--mono);
  }
  .sc-check { color: var(--accent); font-size: 14px; }
  .version-card { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; padding: 16px 20px; }
  .version-label { font-family: var(--mono); font-size: 10px; color: var(--muted); letter-spacing: 1px; margin-bottom: 8px; }
  .version-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .version-num { font-family: var(--mono); font-size: 15px; color: var(--accent); font-weight: 700; }
  .version-bar-track { height: 4px; background: var(--bg4); border-radius: 2px; margin-bottom: 6px; overflow: hidden; }
  .version-bar-fill { height: 100%; background: var(--accent); border-radius: 2px; width: 99%; }
  .version-uptime { display: flex; justify-content: space-between; font-family: var(--mono); font-size: 11px; color: var(--text2); }

  /* Troubleshoot accordion */
  .trouble-section { margin-top: 40px; }
  .trouble-title { font-family: var(--mono); font-size: 18px; font-weight: 600; border-left: 3px solid var(--accent); padding-left: 12px; margin-bottom: 16px; }
  .accordion-item { border: 1px solid var(--border); border-radius: 8px; margin-bottom: 8px; overflow: hidden; }
  .accordion-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 14px 18px; cursor: pointer;
    font-family: var(--mono); font-size: 13px; transition: background 0.2s;
  }
  .accordion-header:hover { background: var(--bg3); }
  .accordion-chevron { transition: transform 0.3s; font-size: 16px; color: var(--text2); }
  .accordion-chevron.open { transform: rotate(180deg); }
  .accordion-body { padding: 0 18px 14px; font-size: 13px; color: var(--text2); line-height: 1.6; }

  /* ── ALGORITHMS PAGE ── */
  .algo-page { display: flex; min-height: calc(100vh - 52px); }
  .algo-sidebar {
    width: 220px; flex-shrink: 0;
    border-right: 1px solid var(--border);
    padding: 32px 0; position: sticky;
    top: 52px; height: calc(100vh - 52px); overflow-y: auto;
  }
  .algo-sidebar-label { font-family: var(--mono); font-size: 10px; color: var(--muted); letter-spacing: 2px; padding: 0 20px 12px; }
  .algo-sidebar-item {
    display: flex; align-items: center; padding: 10px 20px;
    font-family: var(--mono); font-size: 13px; color: var(--text2);
    cursor: pointer; transition: all 0.2s; position: relative;
    border-left: 2px solid transparent;
  }
  .algo-sidebar-item:hover { color: var(--text); background: var(--bg2); }
  .algo-sidebar-item.active { color: var(--accent); border-left-color: var(--accent); background: rgba(0,229,160,0.04); }

  .algo-content { flex: 1; padding: 40px 48px; overflow-y: auto; }
  .algo-content-header { display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 16px; }
  .algo-content-title { font-family: var(--mono); font-size: clamp(20px, 3vw, 30px); font-weight: 700; color: var(--accent); }
  .algo-use-case-label { font-family: var(--mono); font-size: 10px; color: var(--muted); letter-spacing: 1px; margin-bottom: 6px; text-align: right; }
  .algo-use-badge {
    padding: 5px 14px; border: 1px solid var(--border);
    border-radius: 4px; font-family: var(--mono); font-size: 11px; color: var(--text2);
  }
  .algo-desc { font-size: 14px; color: var(--text2); line-height: 1.7; margin-bottom: 32px; max-width: 640px; }

  /* Gantt */
  .gantt-section { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; padding: 24px; margin-bottom: 32px; }
  .gantt-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }
  .gantt-title { font-family: var(--mono); font-size: 14px; font-weight: 600; display: flex; align-items: center; gap: 8px; }
  .gantt-legend { display: flex; gap: 12px; }
  .legend-item { display: flex; align-items: center; gap: 5px; font-family: var(--mono); font-size: 11px; color: var(--text2); }
  .legend-dot { width: 10px; height: 10px; border-radius: 2px; }
  .gantt-chart { position: relative; }
  .gantt-row { display: flex; height: 44px; margin-bottom: 2px; border-radius: 4px; overflow: hidden; }
  .gantt-block {
    display: flex; align-items: center; justify-content: center;
    font-family: var(--mono); font-size: 12px; font-weight: 600;
    transition: width 0.8s cubic-bezier(0.16,1,0.3,1);
    position: relative; overflow: hidden;
  }
  .gantt-block::after {
    content: ''; position: absolute; inset: 0;
    background: linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.05) 50%, transparent 100%);
    animation: shimmer 2s ease infinite;
  }
  @keyframes shimmer { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
  .gb1 { background: rgba(0,229,160,0.25); color: var(--accent); border: 1px solid rgba(0,229,160,0.3); }
  .gb2 { background: rgba(124,106,247,0.25); color: #a89ef7; border: 1px solid rgba(124,106,247,0.3); }
  .gb3 { background: rgba(255,179,71,0.25); color: var(--amber); border: 1px solid rgba(255,179,71,0.3); }
  .gantt-axis { display: flex; justify-content: space-between; margin-top: 8px; padding: 0 2px; }
  .gantt-tick { font-family: var(--mono); font-size: 10px; color: var(--muted); }

  /* Algorithm matrix */
  .matrix-section { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; padding: 24px; }
  .matrix-title { font-family: var(--mono); font-size: 16px; font-weight: 600; margin-bottom: 20px; }
  .matrix-table { width: 100%; border-collapse: collapse; }
  .matrix-table th {
    font-family: var(--mono); font-size: 10px; color: var(--muted);
    letter-spacing: 1px; text-align: left; padding: 8px 16px;
    border-bottom: 1px solid var(--border);
  }
  .matrix-table td { padding: 14px 16px; border-bottom: 1px solid var(--border); font-size: 13px; color: var(--text2); }
  .matrix-table tr:last-child td { border-bottom: none; }
  .matrix-table tr:hover td { background: var(--bg3); }
  .algo-name-cell { font-family: var(--mono); font-size: 13px; color: var(--accent); }
  .matrix-badge {
    display: inline-block; padding: 3px 10px;
    border: 1px solid var(--border); border-radius: 3px;
    font-family: var(--mono); font-size: 10px; color: var(--text2);
  }
  .matrix-badge.yes { border-color: rgba(0,229,160,0.4); color: var(--accent); }
  .matrix-badge.no { border-color: var(--border); }

  /* Footer */
  .footer {
    background: var(--bg); border-top: 1px solid var(--border);
    padding: 48px 32px 32px;
  }
  .footer-inner { max-width: 1100px; margin: 0 auto; }
  .footer-grid { display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 32px; margin-bottom: 40px; }
  .footer-logo { font-family: var(--mono); font-size: 18px; font-weight: 700; color: var(--accent); margin-bottom: 8px; }
  .footer-tagline { font-size: 13px; color: var(--text2); line-height: 1.5; }
  .footer-col-title { font-family: var(--mono); font-size: 11px; color: var(--text); letter-spacing: 1px; margin-bottom: 14px; text-transform: uppercase; }
  .footer-link { display: block; font-size: 13px; color: var(--text2); text-decoration: none; cursor: pointer; margin-bottom: 8px; transition: color 0.2s; }
  .footer-link:hover { color: var(--accent); }
  .footer-bottom { display: flex; align-items: center; justify-content: space-between; padding-top: 24px; border-top: 1px solid var(--border); }
  .footer-copy { font-size: 12px; color: var(--muted); }
  .footer-status { display: flex; align-items: center; gap: 6px; font-family: var(--mono); font-size: 11px; color: var(--accent); }
  .status-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); animation: statusPulse 2s ease infinite; }
  @keyframes statusPulse { 0%,100% { opacity: 1; } 50% { opacity: 0.4; } }

  /* Animations */
  @keyframes fadeUp {
    from { opacity: 0; transform: translateY(16px); }
    to { opacity: 1; transform: translateY(0); }
  }
  .fade-up { animation: fadeUp 0.5s ease both; }

  /* Scroll progress */
  .scroll-progress {
    position: fixed; top: 0; left: 0; height: 2px;
    background: var(--accent); z-index: 200;
    transition: width 0.1s linear;
  }
`;

// ── DATA ──────────────────────────────────────────────────────────
const NAV_LINKS = ["Dashboard", "Features", "Threads", "History", "Settings", "Logs"];
const PAGE_MAP = { Dashboard: "home", Features: "features", Threads: "algorithms", History: "how", Settings: "install", Logs: "about" };

const FEATURES = [
  { week: "WEEK 01", module: ".pydm_module", title: "Process Life Cycle", desc: "Advanced state management from NEW to TERMINATED. Visualize context switches and PCB management in real-time.", tag: "KERNEL_ACTIVE", cat: "fc-sched", icon: "⚙️" },
  { week: "WEEK 02", module: ".sched", title: "CPU Scheduling", desc: "Precision logic for prioritizing critical system tasks across FCFS, SJF, Priority, and SRTF modes.", tag: "DISPATCH_LOOP", cat: "fc-sched", icon: "📊" },
  { week: "WEEK 03", module: ".mem", title: "Memory Allocation", desc: "Virtual memory management and heap optimization strategies using Best/Worst/Next Fit.", tag: "ALLOCATOR", cat: "fc-mem", icon: "🧮" },
  { week: "WEEK 04", module: ".rr", title: "Round Robin", desc: "Time-quantum balancing for fair thread distribution. Adjustable quantum in real-time.", tag: "RR_QUANTUM", cat: "fc-sched", icon: "🔄" },
  { week: "WEEK 05", module: ".threads", title: "Multithreading", desc: "Parallel execution with zero-overhead worker pools. One thread per download with RW-lock.", tag: "THREAD_POOL", cat: "fc-sched", icon: "🔀" },
  { week: "WEEK 06", module: ".lock", title: "Deadlock Avoidance", desc: "Banker's Algorithm implementation for safe resource allocation and state monitoring.", tag: "BANKERS_SAFE", cat: "fc-conc", icon: "🔒" },
  { week: "WEEK 10", module: ".sync", title: "Producer-Consumer", desc: "Clipboard watcher feeds a bounded buffer, consumed by the download engine in real-time.", tag: "CLIP_BUFFER", cat: "fc-conc", icon: "📋" },
  { week: "WEEK 12", module: ".disk", title: "Disk Scheduling", desc: "Optimized I/O request handling using SCAN, C-SCAN, LOOK, and SSTF techniques for throughput.", tag: "DISK_SCHED", cat: "fc-disk", icon: "💿" },
];

const ALGOS = [
  { id: "FCFS", name: "First-Come, First-Served (FCFS)", useCase: "BATCH PROCESSING", desc: "The simplest CPU scheduling algorithm that manages processes by their arrival time. Once a process gets the CPU, it runs to completion (Non-preemptive).", gantt: [{ label: "P1 (0-8)", w: 40, cls: "gb1" }, { label: "P2 (8-14)", w: 30, cls: "gb2" }, { label: "P3 (14-20)", w: 30, cls: "gb3" }], preemptive: "NO", starvation: "NO", complexity: "O(n)", best: "General CPU scheduling" },
  { id: "SJF", name: "Shortest Job First (SJF)", useCase: "MINIMIZE WAIT TIME", desc: "Selects the process with the smallest execution time. Non-preemptive: once a process starts executing, it runs to completion before another can start.", gantt: [{ label: "P3 (0-4)", w: 20, cls: "gb3" }, { label: "P1 (4-10)", w: 30, cls: "gb1" }, { label: "P2 (10-20)", w: 50, cls: "gb2" }], preemptive: "OPTIONAL", starvation: "YES", complexity: "O(n log n)", best: "Minimizing average wait time" },
  { id: "SRTF", name: "Shortest Remaining Time First (SRTF)", useCase: "PREEMPTIVE SJF", desc: "Preemptive version of SJF. The process with the least remaining burst time is selected. New arrivals can preempt the currently running process.", gantt: [{ label: "P1", w: 15, cls: "gb1" }, { label: "P3", w: 20, cls: "gb3" }, { label: "P1", w: 15, cls: "gb1" }, { label: "P2", w: 50, cls: "gb2" }], preemptive: "YES", starvation: "YES", complexity: "O(n log n)", best: "Optimal average wait time" },
  { id: "LJF", name: "Longest Job First (LJF)", useCase: "BIG-FILE THROUGHPUT", desc: "Largest file size goes first. Maximizes throughput for large downloads while smaller tasks wait.", gantt: [{ label: "P2 (0-10)", w: 50, cls: "gb2" }, { label: "P1 (10-16)", w: 30, cls: "gb1" }, { label: "P3 (16-20)", w: 20, cls: "gb3" }], preemptive: "NO", starvation: "YES", complexity: "O(n log n)", best: "Large file prioritization" },
  { id: "LRTF", name: "Longest Remaining Time First (LRTF)", useCase: "DYNAMIC REORDERING", desc: "Task with most bytes remaining goes first. Re-orders queue dynamically as progress changes.", gantt: [{ label: "P2", w: 40, cls: "gb2" }, { label: "P1", w: 20, cls: "gb1" }, { label: "P2", w: 20, cls: "gb2" }, { label: "P1", w: 20, cls: "gb1" }], preemptive: "YES", starvation: "YES", complexity: "O(n)", best: "Dynamic large-file handling" },
  { id: "Priority", name: "Priority Scheduling", useCase: "SYSTEM TASK CONTROL", desc: "Assign 1 (High), 2 (Normal), or 3 (Low) at queue time. Lower number = higher priority. Models classic OS priority queues.", gantt: [{ label: "P1 HIGH (0-6)", w: 30, cls: "gb1" }, { label: "P3 MED (6-14)", w: 40, cls: "gb3" }, { label: "P2 LOW (14-20)", w: 30, cls: "gb2" }], preemptive: "OPTIONAL", starvation: "YES", complexity: "O(n log n)", best: "System task prioritization" },
  { id: "Round Robin", name: "Round Robin", useCase: "TIME-SHARING SYSTEMS", desc: "Each download gets a fixed time quantum, then yields. Fair time-sharing; quantum adjustable in-app.", gantt: [{ label: "P1 Q1", w: 25, cls: "gb1" }, { label: "P2 Q1", w: 25, cls: "gb2" }, { label: "P3 Q1", w: 25, cls: "gb3" }, { label: "P1 Q2", w: 25, cls: "gb1" }], preemptive: "YES", starvation: "NO", complexity: "O(1)", best: "Time-sharing systems" },
];

const MATRIX_ROWS = ALGOS.map(a => ({ id: a.id, preemptive: a.preemptive, starvation: a.starvation, complexity: a.complexity, best: a.best }));

// ── COMPONENTS ───────────────────────────────────────────────────

function ScrollProgress() {
  const [pct, setPct] = useState(0);
  useEffect(() => {
    const fn = () => {
      const el = document.documentElement;
      setPct((el.scrollTop / (el.scrollHeight - el.clientHeight)) * 100);
    };
    window.addEventListener("scroll", fn);
    return () => window.removeEventListener("scroll", fn);
  }, []);
  return <div className="scroll-progress" style={{ width: pct + "%" }} />;
}

function Navbar({ page, setPage }) {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const fn = () => setScrolled(window.scrollY > 10);
    window.addEventListener("scroll", fn);
    return () => window.removeEventListener("scroll", fn);
  }, []);
  return (
    <nav className={`nav${scrolled ? " scrolled" : ""}`}>
      <div className="nav-logo" onClick={() => setPage("home")}>PyDM</div>
      <div className="nav-links">
        {NAV_LINKS.map(l => (
          <div key={l} className={`nav-link${PAGE_MAP[l] === page ? " active" : ""}`} onClick={() => setPage(PAGE_MAP[l])}>{l}</div>
        ))}
      </div>
      <div className="nav-right">
        <button className="nav-icon-btn" title="Notifications">✉</button>
        <button className="nav-icon-btn" title="Settings">⚙</button>
        <button className="nav-dl-btn">Download</button>
      </div>
    </nav>
  );
}

// ── LIVE THREAD MOCKUP ───────────────────────────────────────────
function ThreadMockup() {
  const [threads, setThreads] = useState([
    { id: 1, label: "Worker Thread #001", state: "RUNNING", pct: 72 },
    { id: 2, label: "Worker Thread #002", state: "QUEUED", pct: 22 },
    { id: 3, label: "Worker Thread #003", state: "DONE", pct: 100 },
  ]);
  const stateClass = { RUNNING: "state-running fill-running", QUEUED: "state-queued fill-queued", DONE: "state-done fill-done" };
  useEffect(() => {
    const iv = setInterval(() => {
      setThreads(prev => prev.map(t => {
        if (t.state === "RUNNING") {
          const np = Math.min(t.pct + Math.random() * 4, 100);
          return { ...t, pct: np, state: np >= 100 ? "DONE" : "RUNNING" };
        }
        if (t.state === "QUEUED" && Math.random() > 0.7) return { ...t, state: "RUNNING" };
        if (t.state === "DONE" && Math.random() > 0.95) return { ...t, pct: 0, state: "QUEUED" };
        return t;
      }));
    }, 600);
    return () => clearInterval(iv);
  }, []);
  return (
    <div className="mockup-main">
      <div className="mockup-header">
        <span className="mockup-title">Active Threads Visualization</span>
        <span className="badge-realtime">REAL-TIME ENGINE</span>
      </div>
      {threads.map(t => {
        const parts = stateClass[t.state].split(" ");
        return (
          <div className="thread-row" key={t.id}>
            <div className="thread-meta">
              <span className="thread-name">{t.label}</span>
              <span className={`state-badge ${parts[0]}`}>{t.state}</span>
            </div>
            <div className="progress-track">
              <div className={`progress-fill ${parts[1]}`} style={{ width: t.pct + "%" }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ── HOME PAGE ─────────────────────────────────────────────────────
function HomePage({ setPage }) {
  const [typed, setTyped] = useState("");
  const full = "PyDM — OS Concepts, Downloaded.";
  useEffect(() => {
    let i = 0;
    const iv = setInterval(() => {
      setTyped(full.slice(0, i + 1));
      i++;
      if (i >= full.length) clearInterval(iv);
    }, 55);
    return () => clearInterval(iv);
  }, []);

  const [counter, setCounter] = useState({ algo: 0, concepts: 0, threads: 0 });
  useEffect(() => {
    const iv = setInterval(() => {
      setCounter(c => ({
        algo: Math.min(c.algo + 1, 7),
        concepts: Math.min(c.concepts + 1, 10),
        threads: Math.min(c.threads + 3, 32),
      }));
    }, 80);
    return () => clearInterval(iv);
  }, []);

  return (
    <div className="page">
      <div className="hero">
        <div className="hero-grid" />
        <div className="hero-scanline" />
        <h1 className="hero-title">{typed}<span className="cursor-blink">|</span></h1>
        <p className="hero-sub">A real multi-threaded download manager that visualizes CPU scheduling, memory allocation, deadlock avoidance, and more — live.</p>
        <div className="hero-pills">
          <span className="pill">Real Downloads</span>
          <span className="pill">7 Scheduling Modes</span>
          <span className="pill">YouTube Support</span>
          <span className="pill">Chrome Extension</span>
        </div>
        <div className="hero-btns">
          <button className="btn-primary">⬇ Download for Windows</button>
          <button className="btn-secondary">⬜ View on GitHub</button>
        </div>
        <div className="hero-mockup">
          <ThreadMockup />
          <div className="mockup-stats">
            <div className="stat-card fade-up" style={{ animationDelay: "0.1s" }}>
              <div className="stat-label">SYSTEMS</div>
              <div className="stat-number">{counter.algo}</div>
              <div className="stat-desc">Scheduling Algorithms implemented for precise resource control.</div>
            </div>
            <div className="stat-card fade-up" style={{ animationDelay: "0.2s" }}>
              <div className="stat-label">CONCEPTS</div>
              <div className="stat-number">{counter.concepts}</div>
              <div className="stat-desc">Interactive OS modules including Deadlock Avoidance.</div>
            </div>
          </div>
        </div>
        <div style={{ width: "100%", maxWidth: 900, display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 16, marginTop: 40 }}>
          {[
            { icon: "🧮", title: "Memory Allocation", desc: "Visualize dynamic partitioning and page replacement policies in real-time as your files download." },
            { icon: "🔒", title: "Deadlock Avoidance", desc: "Banker's Algorithm visualization ensures resource requests are granted only when system stability is guaranteed." },
            { icon: "⚡", title: "High Performance", desc: "Built on Python's multi-processing capabilities to bypass the GIL for true thread-level performance." },
          ].map((f, i) => (
            <div key={i} className="feature-card fade-up" style={{ animationDelay: `${0.3 + i * 0.1}s` }}>
              <div className="fc-icon">{f.icon}</div>
              <div className="fc-title" style={{ marginTop: 8 }}>{f.title}</div>
              <div className="fc-desc">{f.desc}</div>
            </div>
          ))}
        </div>
      </div>
      <Footer setPage={setPage} />
    </div>
  );
}

// ── LOG LINES BACKGROUND ─────────────────────────────────────────
const LOG_LINES = Array.from({ length: 30 }, (_, i) => {
  const events = ["QUEUED", "RUNNING", "DONE", "PAUSED", "CANCELLED", "PROBE", "RESTORE", "SCHED", "DISK", "RR-INIT"];
  const e = events[i % events.length];
  return `[09:12:${30 + i}] ${e.padEnd(10)} [${String(i + 1).padStart(3, "0")}] 'file_${i + 1}.iso' | PRIORITY.NORMAL`;
}).join("\n");

// ── FEATURES PAGE ────────────────────────────────────────────────
function FeaturesPage({ setPage }) {
  const ALGO_ICONS = [{ icon: "≡", name: "FCFS" }, { icon: "⏳", name: "SJF" }, { icon: "↻", name: "RR" }, { icon: "!", name: "PRIORITY" }, { icon: "▦", name: "MLQ" }, { icon: "🛡", name: "BANKER" }, { icon: "≡", name: "SCAN" }];
  return (
    <div className="page">
      <div style={{ position: "relative", overflow: "hidden" }}>
        <div className="log-scroll" style={{ zIndex: 0, position: "absolute", top: 0, left: 0, right: 0, height: "100%" }}>{(LOG_LINES + "\n" + LOG_LINES).split("\n").map((l, i) => <div key={i}>{l}</div>)}</div>
        <div className="section" style={{ position: "relative", zIndex: 1 }}>
          <div className="section-title">Engine Architecture</div>
          <div className="section-sub">Explore the low-level components of the PyDM multi-threaded environment. Every feature is precision-engineered for maximum concurrency and system transparency.</div>
          <div className="feature-grid">
            {FEATURES.map((f, i) => (
              <div key={i} className={`feature-card ${f.cat}`} style={{ animationDelay: `${i * 0.07}s` }}>
                <div className="fc-module">{f.module}</div>
                <div className="fc-week">{f.week}</div>
                <div className="fc-title">{f.title}</div>
                <div className="fc-desc">{f.desc}</div>
                <div className="fc-tag">⬡ {f.tag}</div>
              </div>
            ))}
          </div>

          <div className="algo-picker-section">
            <div className="algo-picker-header">
              <div className="algo-picker-title">Algorithm Picker</div>
              <div className="system-stable">SYSTEM_STABLE: 100%</div>
            </div>
            <div className="algo-grid">
              {ALGO_ICONS.map((a, i) => (
                <div key={i} className="algo-card">
                  <div className="algo-icon" style={{ fontSize: 24 }}>{a.icon}</div>
                  <div className="algo-name">{a.name}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
      <Footer setPage={setPage} />
    </div>
  );
}

// ── HOW IT WORKS PAGE ────────────────────────────────────────────
function HowPage({ setPage }) {
  const [chunkPcts, setChunkPcts] = useState([85, 60, 95, 40, 70]);
  useEffect(() => {
    const iv = setInterval(() => {
      setChunkPcts(p => p.map(v => Math.min(100, v + Math.random() * 5)));
    }, 700);
    return () => clearInterval(iv);
  }, []);
  const [activeSlot, setActiveSlot] = useState(2);
  useEffect(() => {
    const iv = setInterval(() => setActiveSlot(s => (s + 1) % 4), 1200);
    return () => clearInterval(iv);
  }, []);

  return (
    <div className="page">
      <div className="how-hero">
        <div className="section-label">HISTORY</div>
        <div className="how-hero-title">Architecture Explainer</div>
        <p className="how-hero-sub">Inside the high-performance multi-threaded engine. Every byte is optimized, every thread is synchronized.</p>
      </div>
      <div className="how-section">
        {/* Step 1 */}
        <div className="how-step">
          <div>
            <div className="step-num">01</div>
            <div className="step-title">Add a Download</div>
            <div className="step-desc">When a URL enters the system, PyDM immediately initiates a HEAD probe. This light request verifies server capabilities like Range Requests and ETag support, forming the blueprint for task creation.</div>
            <div className="code-block">
              <div className="code-label">INPUT PROBE</div>
              <div className="code-value">https://cdn.archive.org/data_package.iso</div>
            </div>
            <div className="code-block">
              <div className="code-label">SYSTEM_RESPONSE</div>
              <div className="code-value">200 OK | Accept-Ranges: bytes | Length: 4.2GB</div>
            </div>
          </div>
          <div className="step-visual">
            <div className="circle-pulse">
              <div className="circle-inner">HEAD<br />PROBE<br />OK</div>
            </div>
            <div style={{ position: "absolute", top: 12, right: 12, padding: "3px 8px", background: "rgba(0,0,0,0.4)", border: "1px solid var(--border)", borderRadius: 4, fontFamily: "var(--mono)", fontSize: 10, color: "var(--text2)" }}>JSON</div>
          </div>
        </div>

        {/* Step 2 */}
        <div className="how-step reverse">
          <div>
            <div className="step-num">02</div>
            <div className="step-title">Scheduler Dispatches</div>
            <div className="step-desc">Our multi-threaded logic dispatches tasks through a strict semaphore. A QUEUED status only transitions to RUNNING once a thread-slot becomes available, preventing CPU thrashing.</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 12 }}>
              {["Thread Pooling (Global limit: 64)", "Semaphore Gatekeeping", "Priority-based Re-ordering"].map((item, i) => (
                <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, color: "var(--text2)" }}>
                  <span style={{ color: "var(--accent)", fontSize: 14 }}>✓</span>{item}
                </div>
              ))}
            </div>
          </div>
          <div className="step-visual">
            <div className="dispatcher-visual">
              <div className="dv-state"><span>QUEUED</span><span style={{ color: "var(--accent2)", fontSize: 13 }}>⏳</span></div>
              <div className="dv-arrow">↓</div>
              <div className="dv-dispatcher">Dispatcher</div>
              <div className="dv-slots">
                {[0, 1, 2, 3].map(i => (
                  <div key={i} className={`dv-slot${i === activeSlot ? " active" : ""}`}>
                    {i === activeSlot ? "●" : "○"}
                  </div>
                ))}
              </div>
              <div className="dv-limit">SEMAPHORE LIMIT: 16 THREADS</div>
            </div>
          </div>
        </div>

        {/* Step 3 */}
        <div className="how-step">
          <div>
            <div className="step-num">03</div>
            <div className="step-title">Execution Engine</div>
            <div className="step-desc">Data flows in parallel chunks. Each segment is downloaded independently to maximize bandwidth. Disk scheduling ensures that segments are written efficiently to prevent IO bottlenecks.</div>
          </div>
          <div className="step-visual" style={{ position: "relative" }}>
            <div style={{ width: "100%" }}>
              <div className="ev-chunk-label"><span>CHUNK_STATUS</span><span>{Math.round(chunkPcts.reduce((a, b) => a + b, 0) / chunkPcts.length)}%</span></div>
              <div className="ev-chunks">
                {chunkPcts.map((p, i) => (
                  <div key={i} className="ev-chunk"><div className="ev-chunk-fill" style={{ width: p + "%" }} /></div>
                ))}
              </div>
              <div className="ev-btns">
                <button className="ev-btn ev-btn-pause">PAUSE</button>
                <button className="ev-btn ev-btn-resume">RESUME</button>
              </div>
            </div>
            <div className="ev-badge">DISK_SCHEDULER: OK</div>
          </div>
        </div>

        {/* Chrome Bridge */}
        <div className="chrome-bridge">
          <div className="chrome-title">Chrome Extension Bridge</div>
          <div className="chrome-sub">Automatically intercept browser downloads and route them to PyDM.<br />Connects via Flask API on <span className="port">port 8765</span>.</div>
          <div className="chrome-btns">
            <button className="btn-primary">Install Extension</button>
            <button className="btn-secondary">API Docs</button>
          </div>
        </div>
      </div>
      <Footer setPage={setPage} />
    </div>
  );
}

// ── ABOUT PAGE ───────────────────────────────────────────────────
function AboutPage({ setPage }) {
  const STACK = ["Python 3.11", "tkinter-core", "Flask REST", "yt-dlp engine", "Multi-threading"];
  const STACK_ICONS = { "Python 3.11": "🐍", "tkinter-core": "🖥", "Flask REST": "🌐", "yt-dlp engine": "⬇", "Multi-threading": "🔀" };
  return (
    <div className="page">
      <div className="about-section">
        <div className="about-label">SYSTEM OVERVIEW</div>
        <div className="about-title">The Multi-threaded Engine.</div>
        <div className="about-body">PyDM (Python Download Manager) is a high-concurrency architecture designed to maximize bandwidth utilization through intelligent thread pooling and segmented file acquisition. Built for the modern developer, it bridges the gap between raw command-line power and an intuitive system-monitoring interface.</div>
        <div className="academic-card">
          <div className="academic-course">
            <span>⬡</span> OS COURSE: SYST-302
          </div>
          <div className="academic-title">Academic Pedigree</div>
          <div className="academic-body">
            Originally conceived as a deep-dive into Operating Systems theory, this project explores the practical implementation of <strong>CPU Scheduling</strong>, <strong>Semaphore Logic</strong>, and <strong>I/O Bound Parallelism</strong>. By utilizing Python's threading primitives, PyDM simulates complex kernel-level thread management in a user-space environment.
          </div>
        </div>
        <div className="stack-title">Technology Stack</div>
        <div className="stack-badges">
          {STACK.map(s => (
            <div key={s} className="stack-badge">{STACK_ICONS[s]} {s}</div>
          ))}
        </div>
        <div className="mini-grid">
          <div className="mini-card">
            <div className="mini-icon">🔐</div>
            <div className="mini-title">Thread Safety</div>
            <div className="mini-desc">Implementing Mutex locks and Queues to ensure data integrity across 32+ concurrent download streams.</div>
          </div>
          <div className="mini-card">
            <div className="mini-icon">💾</div>
            <div className="mini-title">I/O Optimization</div>
            <div className="mini-desc">Asynchronous disk writing buffers to prevent UI lockup during high-speed network saturation.</div>
          </div>
        </div>
        <div className="author-card">
          <div className="author-avatar">👤</div>
          <div>
            <div className="author-badge">LEAD ARCHITECT</div>
            <div className="author-name">PyDM Project Team</div>
            <div className="author-desc">Specializing in distributed systems and systems-level Python development. Led the architectural design of the PyDM threading pool and core I/O scheduler.</div>
            <div className="author-links">
              <div className="author-link" title="GitHub">&lt;/&gt;</div>
              <div className="author-link" title="Website">🌐</div>
              <div className="author-link" title="Email">✉</div>
            </div>
          </div>
        </div>
      </div>
      <Footer setPage={setPage} />
    </div>
  );
}

// ── INSTALL PAGE ──────────────────────────────────────────────────
function InstallPage({ setPage }) {
  const [os, setOs] = useState("WINDOWS");
  const [copied, setCopied] = useState({});
  const [open, setOpen] = useState({});

  const STEPS = {
    WINDOWS: [
      { h: "Dependencies & Core Runtimes", badge: "REQUIRED", desc: "PyDM requires Python 3.10+ and pip. Install the core engine package:", label: "TERMINAL / POWERSHELL", code: "pip install pydm-engine-core" },
      { h: "Initialize Engine", desc: "Provision the local database and threading pool. This step optimizes resource allocation based on your CPU core count:", label: "INITIALIZATION COMMAND", code: "pydm init --threads auto" },
      { h: "Start Daemon", desc: "Launch the persistent background process. The UI will automatically detect the active engine once it's broadcast on port 8080.", label: "BACKGROUND SERVICE", code: "pydm serve --daemon" },
    ],
    MACOS: [
      { h: "Install via Homebrew", badge: "REQUIRED", desc: "Use Homebrew to install PyDM and all dependencies:", label: "TERMINAL", code: "brew install pydm && pip3 install pydm-engine-core" },
      { h: "Initialize Engine", desc: "Set up the thread pool and configure macOS-specific I/O handlers:", label: "INITIALIZATION", code: "pydm init --platform macos --threads auto" },
      { h: "Launch Service", desc: "Start PyDM as a launchd daemon for persistent background operation.", label: "LAUNCHD SERVICE", code: "pydm serve --daemon --launchd" },
    ],
    LINUX: [
      { h: "System Dependencies", badge: "REQUIRED", desc: "Install Python 3.10+ and the core package via pip:", label: "BASH", code: "sudo apt install python3.10 && pip install pydm-engine-core" },
      { h: "Initialize Engine", desc: "Configure the engine with Linux-specific disk scheduling backends:", label: "INIT COMMAND", code: "pydm init --threads auto --disk-mode scan" },
      { h: "Start as systemd Service", desc: "Run PyDM as a persistent background service using systemd.", label: "SYSTEMD", code: "systemctl --user enable pydm && systemctl --user start pydm" },
    ],
  };

  const TROUBLE = [
    "Permission denied on Unix socket",
    "SSL/TLS Handshake Timeout",
    "Incompatible CPU Architecture",
  ];

  const copy = (code, key) => {
    navigator.clipboard?.writeText(code).catch(() => { });
    setCopied(c => ({ ...c, [key]: true }));
    setTimeout(() => setCopied(c => ({ ...c, [key]: false })), 2000);
  };

  return (
    <div className="page">
      <div className="install-grid">
        <div>
          <div className="install-title">Environment Setup</div>
          <div className="install-sub">Deploy the high-performance multi-threaded engine across your infrastructure. Follow the precise steps below for your target architecture.</div>
          <div className="os-tabs">
            {["WINDOWS", "MACOS", "LINUX"].map(o => (
              <button key={o} className={`os-tab${os === o ? " active" : ""}`} onClick={() => setOs(o)}>{o}</button>
            ))}
          </div>
          <div className="install-steps">
            {STEPS[os].map((s, i) => (
              <div key={i} className="install-step">
                <div className="step-circle">{i + 1}</div>
                <div className="step-content">
                  <div className="step-head">
                    <div className="step-h">{s.h}</div>
                    {s.badge && <span className="req-badge">{s.badge}</span>}
                  </div>
                  <div className="step-p">{s.desc}</div>
                  <div className="code-snippet">
                    <div className="snippet-label">{s.label}</div>
                    <div className="snippet-code">{s.code}</div>
                    <button className={`copy-btn${copied[i] ? " copied" : ""}`} onClick={() => copy(s.code, i)}>
                      {copied[i] ? "✓ COPIED" : "⧉ COPY"}
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
          <div className="trouble-section">
            <div className="trouble-title">Troubleshooting</div>
            {TROUBLE.map((t, i) => (
              <div key={i} className="accordion-item">
                <div className="accordion-header" onClick={() => setOpen(o => ({ ...o, [i]: !o[i] }))}>
                  <span>{t}</span>
                  <span className={`accordion-chevron${open[i] ? " open" : ""}`}>⌄</span>
                </div>
                {open[i] && <div className="accordion-body">Check your system logs for detailed error messages. Ensure Python 3.10+ is installed and in your PATH. Run <code style={{ fontFamily: "var(--mono)", color: "var(--accent)" }}>pydm --version</code> to verify installation.</div>}
              </div>
            ))}
          </div>
        </div>
        <div>
          <div className="sidebar-card">
            <div className="sc-header">
              <span className="sc-icon">⭐</span>
              <div>
                <div className="sc-title">Browser Extension</div>
                <div className="sc-subtitle">CHROME / EDGE</div>
              </div>
            </div>
            <div className="sc-body">Capture download streams directly from your browser and route them through the multi-threaded engine.</div>
            <div className="sc-btn">Add to Chrome</div>
            <div style={{ height: 14 }} />
            <ul className="sc-list">
              <li><span className="sc-check">□</span> Install from Web Store</li>
              <li><span className="sc-check">□</span> Sync local engine port (8080)</li>
            </ul>
          </div>
          <div className="sidebar-card">
            <div className="sc-title" style={{ marginBottom: 8 }}>Automate Setup</div>
            <div className="sc-body">Integrate PyDM into your CI/CD pipelines using our Infrastructure as Code (IaC) modules.</div>
            <div style={{ fontFamily: "var(--mono)", fontSize: 12, color: "var(--accent)", cursor: "pointer" }}>VIEW DOCUMENTATION →</div>
          </div>
          <div className="version-card">
            <div className="version-label">CURRENT STABLE</div>
            <div className="version-row">
              <span style={{ fontSize: 13, color: "var(--text2)", fontFamily: "var(--mono)" }}>Release</span>
              <span className="version-num">v2.4.8</span>
            </div>
            <div className="version-bar-track"><div className="version-bar-fill" /></div>
            <div className="version-uptime"><span>Uptime SLA</span><span>99.98%</span></div>
          </div>
        </div>
      </div>
      <Footer setPage={setPage} />
    </div>
  );
}

// ── ALGORITHMS PAGE ───────────────────────────────────────────────
function AlgorithmsPage({ setPage }) {
  const [active, setActive] = useState(0);
  const algo = ALGOS[active];
  const [animate, setAnimate] = useState(true);
  useEffect(() => {
    setAnimate(false);
    const t = setTimeout(() => setAnimate(true), 50);
    return () => clearTimeout(t);
  }, [active]);

  return (
    <div className="page">
      <div className="algo-page">
        <div className="algo-sidebar">
          <div className="algo-sidebar-label">SCHEDULERS</div>
          {ALGOS.map((a, i) => (
            <div key={i} className={`algo-sidebar-item${active === i ? " active" : ""}`} onClick={() => setActive(i)}>{a.id}</div>
          ))}
        </div>
        <div className="algo-content">
          <div className="algo-content-header">
            <div className="algo-content-title" style={{ animation: animate ? "fadeUp 0.4s ease both" : "none" }}>{algo.name}</div>
            <div>
              <div className="algo-use-case-label">BEST USE CASE</div>
              <div className="algo-use-badge">{algo.useCase}</div>
            </div>
          </div>
          <div className="algo-desc" style={{ animation: animate ? "fadeUp 0.4s ease 0.1s both" : "none" }}>{algo.desc}</div>

          <div className="gantt-section" style={{ animation: animate ? "fadeUp 0.4s ease 0.15s both" : "none" }}>
            <div className="gantt-header">
              <div className="gantt-title">📊 Gantt-Chart Visualization</div>
              <div className="gantt-legend">
                <div className="legend-item"><div className="legend-dot" style={{ background: "var(--accent)" }} />P1</div>
                <div className="legend-item"><div className="legend-dot" style={{ background: "var(--accent2)" }} />P2</div>
                <div className="legend-item"><div className="legend-dot" style={{ background: "var(--amber)" }} />P3</div>
              </div>
            </div>
            <div className="gantt-row">
              {algo.gantt.map((b, i) => (
                <div key={i} className={`gantt-block ${b.cls}`} style={{ width: b.w + "%" }}>{b.label}</div>
              ))}
            </div>
            <div className="gantt-axis">
              {["0ms", "5ms", "10ms", "15ms", "20ms"].map(t => <span key={t} className="gantt-tick">{t}</span>)}
            </div>
          </div>

          <div className="matrix-section" style={{ animation: animate ? "fadeUp 0.4s ease 0.2s both" : "none" }}>
            <div className="matrix-title">Algorithm Matrix</div>
            <table className="matrix-table">
              <thead>
                <tr>
                  <th>ALGORITHM</th>
                  <th>PREEMPTIVE</th>
                  <th>STARVATION</th>
                  <th>COMPLEXITY</th>
                  <th>BEST FOR</th>
                </tr>
              </thead>
              <tbody>
                {MATRIX_ROWS.map((r, i) => (
                  <tr key={i}>
                    <td className="algo-name-cell">{r.id}</td>
                    <td><span className={`matrix-badge${r.preemptive === "YES" ? " yes" : ""}`}>{r.preemptive}</span></td>
                    <td><span className={`matrix-badge${r.starvation === "YES" ? " yes" : ""}`}>{r.starvation}</span></td>
                    <td style={{ fontFamily: "var(--mono)", fontSize: 12 }}>{r.complexity}</td>
                    <td>{r.best}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
      <Footer setPage={setPage} />
    </div>
  );
}

// ── FOOTER ────────────────────────────────────────────────────────
function Footer({ setPage }) {
  return (
    <footer className="footer">
      <div className="footer-inner">
        <div className="footer-grid">
          <div>
            <div className="footer-logo">PyDM</div>
            <div className="footer-tagline">Professional multi-threaded download management for high-performance computing environments.</div>
          </div>
          <div>
            <div className="footer-col-title">Resources</div>
            <a className="footer-link">Documentation</a>
            <a className="footer-link">GitHub</a>
            <a className="footer-link">API Reference</a>
          </div>
          <div>
            <div className="footer-col-title">Community</div>
            <a className="footer-link">GitHub</a>
            <a className="footer-link">Discussions</a>
            <a className="footer-link">Status</a>
          </div>
          <div>
            <div className="footer-col-title">Engine Status</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {[["NODE_01", "ONLINE"], ["DB_SYNC", "ACTIVE"]].map(([k, v]) => (
                <div key={k} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <div className="status-dot" />
                  <span style={{ fontFamily: "var(--mono)", fontSize: 12, color: "var(--text2)" }}>{k}: {v}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
        <div className="footer-bottom">
          <div className="footer-copy">© 2024 PyDM Multi-threaded Engine. All rights reserved.</div>
          <div className="footer-status"><div className="status-dot" />STABLE v2.4.1</div>
        </div>
      </div>
    </footer>
  );
}

// ── APP ───────────────────────────────────────────────────────────
export default function App() {
  const [page, setPage] = useState("home");
  useEffect(() => { window.scrollTo(0, 0); }, [page]);

  return (
    <>
      <style>{styles}</style>
      <ScrollProgress />
      <Navbar page={page} setPage={setPage} />
      {page === "home" && <HomePage setPage={setPage} />}
      {page === "features" && <FeaturesPage setPage={setPage} />}
      {page === "how" && <HowPage setPage={setPage} />}
      {page === "about" && <AboutPage setPage={setPage} />}
      {page === "install" && <InstallPage setPage={setPage} />}
      {page === "algorithms" && <AlgorithmsPage setPage={setPage} />}
    </>
  );
}
