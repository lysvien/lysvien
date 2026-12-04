#!/usr/bin/env python3
"""
Lysvien/Lysvien — Dual-Theme Feathered Drift Ocean Generator (Zero Dependencies)

Generates both:
- assets/ocean-light.svg (feathered seamlessly into #ffffff for GitHub Light Mode)
- assets/ocean-dark.svg  (feathered seamlessly into #0d1117 for GitHub Dark Mode)

Features:
- 6 natural time-of-day periods (Asia/Shanghai, UTC+8) + real astronomical lunar phase
- 5 natural local-evolution weather states (clear, mist, drizzle, overcast, storm)
- Distant painterly bottle peeking subtly above the waterline
- Strict pure-text sanitization for anonymous drift bottles
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import random
import re
from pathlib import Path
from urllib.parse import quote

REPO_OWNER = "Lysvien"
REPO_NAME = "Lysvien"
TZ_CN = dt.timezone(dt.timedelta(hours=8))

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "ocean.json"
SVG_DARK = ROOT / "assets" / "ocean-dark.svg"
SVG_LIGHT = ROOT / "assets" / "ocean-light.svg"
BOTTLE_MD = ROOT / "BOTTLE.md"

DARK_PERIODS = {
    "dawn": {
        "bg": "#0d1117", "sky0": "#0d1117", "sky1": "#2f2e4a", "sky2": "#7a535e", "sky3": "#c4947a",
        "horizonGlow": "#f2cba8", "orb": "#fff4d6", "orbGlow": "#ffc894",
        "orbX": 585, "orbY": 168, "orbR": 16, "isNight": False,
        "waterMid": "#28364d", "waterDeep": "#131c2b", "waterAbyss": "#0d1117",
        "bottleSil": "#152136", "bottleEdge": "#ebd0b7", "corkTint": "#5e4b45",
        "starsOp": 0.24, "hazeOp": 0.56,
    },
    "morning": {
        "bg": "#0d1117", "sky0": "#0d1117", "sky1": "#1c4373", "sky2": "#3b75a8", "sky3": "#7ab0d9",
        "horizonGlow": "#cfe8fa", "orb": "#fffbe6", "orbGlow": "#ffe9a8",
        "orbX": 595, "orbY": 96, "orbR": 15, "isNight": False,
        "waterMid": "#1b4369", "waterDeep": "#102136", "waterAbyss": "#0d1117",
        "bottleSil": "#13324d", "bottleEdge": "#d9f0ff", "corkTint": "#594c42",
        "starsOp": 0.0, "hazeOp": 0.45,
    },
    "afternoon": {
        "bg": "#0d1117", "sky0": "#0d1117", "sky1": "#234a73", "sky2": "#4f81ab", "sky3": "#92b8d1",
        "horizonGlow": "#ddebf5", "orb": "#fffdf2", "orbGlow": "#fff0c4",
        "orbX": 560, "orbY": 86, "orbR": 15, "isNight": False,
        "waterMid": "#224663", "waterDeep": "#122233", "waterAbyss": "#0d1117",
        "bottleSil": "#19364d", "bottleEdge": "#e6f2fa", "corkTint": "#615449",
        "starsOp": 0.0, "hazeOp": 0.42,
    },
    "dusk": {
        "bg": "#0d1117", "sky0": "#0d1117", "sky1": "#36203d", "sky2": "#823c4e", "sky3": "#d1805a",
        "horizonGlow": "#ffb98a", "orb": "#ffe7ad", "orbGlow": "#ff8a63",
        "orbX": 575, "orbY": 162, "orbR": 18, "isNight": False,
        "waterMid": "#261b36", "waterDeep": "#130f21", "waterAbyss": "#0d1117",
        "bottleSil": "#1e1429", "bottleEdge": "#f0baa0", "corkTint": "#593d3b",
        "starsOp": 0.35, "hazeOp": 0.54,
    },
    "blue_hour": {
        "bg": "#0d1117", "sky0": "#0d1117", "sky1": "#0f2042", "sky2": "#1c3866", "sky3": "#355180",
        "horizonGlow": "#8fb5e8", "orb": "#f4f1d6", "orbGlow": "#9bc2ff",
        "orbX": 585, "orbY": 116, "orbR": 16, "isNight": True,
        "waterMid": "#112442", "waterDeep": "#0c1526", "waterAbyss": "#0d1117",
        "bottleSil": "#0c1d36", "bottleEdge": "#a8ccf2", "corkTint": "#4e474a",
        "starsOp": 0.62, "hazeOp": 0.52,
    },
    "night": {
        "bg": "#0d1117", "sky0": "#0d1117", "sky1": "#0d1b33", "sky2": "#152d52", "sky3": "#20436e",
        "horizonGlow": "#7db4f0", "orb": "#f6f3dc", "orbGlow": "#8ab8ff",
        "orbX": 585, "orbY": 108, "orbR": 18, "isNight": True,
        "waterMid": "#0e2240", "waterDeep": "#0b182b", "waterAbyss": "#0d1117",
        "bottleSil": "#0f2540", "bottleEdge": "#9fc5ed", "corkTint": "#4f4645",
        "starsOp": 0.85, "hazeOp": 0.50,
    },
}

# Ethereal watercolor-light palettes that melt softly into #ffffff for GitHub Light Mode
LIGHT_PERIODS = {
    "dawn": {
        "bg": "#ffffff", "sky0": "#ffffff", "sky1": "#f7f1f5", "sky2": "#eedde3", "sky3": "#f5dcc8",
        "horizonGlow": "#ffffff", "orb": "#fffaf0", "orbGlow": "#ffd9b3",
        "orbX": 585, "orbY": 152, "orbR": 17, "isNight": False,
        "waterMid": "#d4c8d9", "waterDeep": "#ebe5ed", "waterAbyss": "#ffffff",
        "bottleSil": "#7c728a", "bottleEdge": "#ffffff", "corkTint": "#947c6d",
        "starsOp": 0.0, "hazeOp": 0.35,
    },
    "morning": {
        "bg": "#ffffff", "sky0": "#ffffff", "sky1": "#edf5fc", "sky2": "#d2e6f7", "sky3": "#b8d7f0",
        "horizonGlow": "#ffffff", "orb": "#fffdf5", "orbGlow": "#ffe7b8",
        "orbX": 585, "orbY": 112, "orbR": 18, "isNight": False,
        "waterMid": "#a8cde8", "waterDeep": "#d6e9f7", "waterAbyss": "#ffffff",
        "bottleSil": "#6d9cc2", "bottleEdge": "#ffffff", "corkTint": "#8f7868",
        "starsOp": 0.0, "hazeOp": 0.32,
    },
    "afternoon": {
        "bg": "#ffffff", "sky0": "#ffffff", "sky1": "#f0f7fc", "sky2": "#d8eaf7", "sky3": "#c4dff2",
        "horizonGlow": "#ffffff", "orb": "#ffffff", "orbGlow": "#fff0c4",
        "orbX": 555, "orbY": 96, "orbR": 16, "isNight": False,
        "waterMid": "#b0d1e8", "waterDeep": "#deedf7", "waterAbyss": "#ffffff",
        "bottleSil": "#6b94b5", "bottleEdge": "#ffffff", "corkTint": "#8f7a6c",
        "starsOp": 0.0, "hazeOp": 0.30,
    },
    "dusk": {
        "bg": "#ffffff", "sky0": "#ffffff", "sky1": "#f5eef2", "sky2": "#edd4d8", "sky3": "#f5c8ae",
        "horizonGlow": "#fff7f0", "orb": "#fff8e6", "orbGlow": "#ffba94",
        "orbX": 575, "orbY": 156, "orbR": 18, "isNight": False,
        "waterMid": "#d4b4bf", "waterDeep": "#efe1e6", "waterAbyss": "#ffffff",
        "bottleSil": "#856a78", "bottleEdge": "#fff5ed", "corkTint": "#8f6f62",
        "starsOp": 0.0, "hazeOp": 0.36,
    },
    "blue_hour": {
        "bg": "#ffffff", "sky0": "#ffffff", "sky1": "#e8eff8", "sky2": "#c6d8ee", "sky3": "#a6c1e3",
        "horizonGlow": "#f2f7fc", "orb": "#fffef2", "orbGlow": "#c4dbff",
        "orbX": 585, "orbY": 116, "orbR": 16, "isNight": True,
        "waterMid": "#9cb9db", "waterDeep": "#d4e3f2", "waterAbyss": "#ffffff",
        "bottleSil": "#5f81a8", "bottleEdge": "#ffffff", "corkTint": "#7d726e",
        "starsOp": 0.0, "hazeOp": 0.34,
    },
    "night": {
        "bg": "#ffffff", "sky0": "#ffffff", "sky1": "#e6edf7", "sky2": "#c2d4eb", "sky3": "#9db8db",
        "horizonGlow": "#eef4fc", "orb": "#fffef2", "orbGlow": "#bad4fa",
        "orbX": 585, "orbY": 108, "orbR": 17, "isNight": True,
        "waterMid": "#92b0d4", "waterDeep": "#d1e0f0", "waterAbyss": "#ffffff",
        "bottleSil": "#547499", "bottleEdge": "#ffffff", "corkTint": "#786d6a",
        "starsOp": 0.0, "hazeOp": 0.34,
    },
}

WEATHER_TRANSITIONS = {
    "clear":    [("clear", 0.52), ("mist", 0.22), ("overcast", 0.16), ("drizzle", 0.08), ("storm", 0.02)],
    "mist":     [("mist", 0.42), ("clear", 0.30), ("overcast", 0.18), ("drizzle", 0.08), ("storm", 0.02)],
    "overcast": [("overcast", 0.38), ("clear", 0.24), ("mist", 0.16), ("drizzle", 0.16), ("storm", 0.06)],
    "drizzle":  [("drizzle", 0.34), ("overcast", 0.28), ("mist", 0.20), ("clear", 0.12), ("storm", 0.06)],
    "storm":    [("drizzle", 0.42), ("overcast", 0.32), ("mist", 0.14), ("storm", 0.08), ("clear", 0.04)],
}


def get_period(now: dt.datetime) -> str:
    h = now.hour + now.minute / 60.0
    if 5.0 <= h < 7.0:
        return "dawn"
    if 7.0 <= h < 11.5:
        return "morning"
    if 11.5 <= h < 16.5:
        return "afternoon"
    if 16.5 <= h < 19.0:
        return "dusk"
    if 19.0 <= h < 21.0:
        return "blue_hour"
    return "night"


def get_lunar_phase(now: dt.datetime) -> float:
    known_new_moon = dt.datetime(2000, 1, 6, 18, 14, tzinfo=dt.timezone.utc)
    days = (now.astimezone(dt.timezone.utc) - known_new_moon).total_seconds() / 86400.0
    return (days % 29.53058867) / 29.53058867


def evolve_weather(current: str, last_updated_iso: str, now: dt.datetime) -> tuple[str, str]:
    try:
        last_dt = dt.datetime.fromisoformat(last_updated_iso)
    except Exception:
        last_dt = now - dt.timedelta(hours=12)
    if (now - last_dt).total_seconds() < 4 * 3600 and current in WEATHER_TRANSITIONS:
        return current, last_updated_iso
    choices = WEATHER_TRANSITIONS.get(current, WEATHER_TRANSITIONS["clear"])
    states, weights = zip(*choices)
    return random.choices(states, weights=weights, k=1)[0], now.isoformat(timespec="seconds")


def sanitize_message(raw: str, max_len: int = 120) -> str:
    if not raw:
        return ""
    text = raw.strip()
    text = re.sub(r"\[lock:\s*\d{1,2}d\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(?:https?|ftp)://\S+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bwww\.\S+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"@[A-Za-z0-9_-]+", "", text)
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[:max_len].rstrip() + "…"
    return text


def parse_lock_days(raw: str) -> int:
    m = re.search(r"\[lock:\s*(\d{1,2})d\]", raw or "", flags=re.IGNORECASE)
    return max(1, min(30, int(m.group(1)))) if m else 0


def render_orb(p: dict, phase: float, orb_op: float, prefix: str) -> str:
    cx, cy, r = p["orbX"], p["orbY"], p["orbR"]
    if not p["isNight"]:
        return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["orb"]}" opacity="{orb_op:.2f}" />'
    illum = 1.0 - abs(phase - 0.5) * 2.0
    if illum >= 0.92:
        return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["orb"]}" opacity="{orb_op:.2f}" />'
    if illum <= 0.08:
        return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["orb"]}" opacity="{(orb_op * 0.16):.2f}" />'
    direction = -1 if phase < 0.5 else 1
    offset = direction * (illum * 2.0 * r)
    return f'''
      <g opacity="{orb_op:.2f}">
        <mask id="{prefix}LunarMask">
          <rect x="{cx - r - 6}" y="{cy - r - 6}" width="{(r + 6) * 2}" height="{(r + 6) * 2}" fill="#ffffff" />
          <circle cx="{cx + offset:.1f}" cy="{cy}" r="{r * 1.02:.1f}" fill="#000000" />
        </mask>
        <circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["orb"]}" mask="url(#{prefix}LunarMask)" />
      </g>'''


def build_feathered_svg(period_key: str, weather: str, now: dt.datetime, dark_mode: bool) -> str:
    p = DARK_PERIODS[period_key] if dark_mode else LIGHT_PERIODS[period_key]
    prefix = "d" if dark_mode else "l"
    phase = get_lunar_phase(now)

    orb_op = 0.95
    glow_op = 1.0
    stars_op = p["starsOp"]
    mist_op = 0.16 if dark_mode else 0.62
    bottle_op = 0.82 if dark_mode else 0.72
    scale_lo, scale_hi, ripple_dur = 13, 21, 16
    sky_extra = ""
    water_extra = ""

    rain_stroke = "#9fc5ed" if dark_mode else "#6d9cc2"
    ripple_stroke = "#9fc5ed" if dark_mode else "#5c8ab0"

    if weather == "mist":
        orb_op, glow_op, stars_op, bottle_op = 0.58, 0.7, stars_op * 0.3, bottle_op * 0.65
        mist_op = 0.34 if dark_mode else 0.82
        scale_lo, scale_hi = 10, 16
    elif weather == "overcast":
        orb_op, glow_op, stars_op = 0.22, 0.45, 0.0
        sky_extra = f'<rect x="0" y="0" width="880" height="206" fill="{p["sky2"]}" opacity="0.28" />'
    elif weather == "drizzle":
        orb_op, glow_op, stars_op = 0.35, 0.52, 0.0
        scale_lo, scale_hi, ripple_dur = 16, 25, 12
        drops = []
        for idx, x in enumerate(range(70, 820, 46)):
            dur = 1.6 + (idx % 5) * 0.22
            begin = (idx * 0.37) % 1.8
            y0 = -30 - (idx % 4) * 18
            drops.append(
                f'<line x1="{x}" y1="{y0}" x2="{x - 10}" y2="{y0 + 26}" stroke="{rain_stroke}" stroke-width="0.65" opacity="0.24">'
                f'<animateTransform attributeName="transform" type="translate" dur="{dur:.2f}s" begin="{begin:.2f}s" values="0,0; -44,260" repeatCount="indefinite" />'
                f'</line>'
            )
        sky_extra = f'<g opacity="0.85">{"".join(drops)}</g>'
        rings = []
        for idx, (rx, ry) in enumerate([(200, 260), (410, 295), (535, 252), (675, 305)]):
            dur = 3.2 + (idx % 3) * 0.7
            rings.append(
                f'<ellipse cx="{rx}" cy="{ry}" rx="4" ry="1.1" fill="none" stroke="{ripple_stroke}" stroke-width="0.55">'
                f'<animate attributeName="rx" dur="{dur:.1f}s" begin="{idx * 0.9:.1f}s" values="2;18" repeatCount="indefinite" />'
                f'<animate attributeName="ry" dur="{dur:.1f}s" begin="{idx * 0.9:.1f}s" values="0.6;3.2" repeatCount="indefinite" />'
                f'<animate attributeName="opacity" dur="{dur:.1f}s" begin="{idx * 0.9:.1f}s" values="0.28;0" repeatCount="indefinite" />'
                f'</ellipse>'
            )
        water_extra = f'<g>{"".join(rings)}</g>'
    elif weather == "storm":
        orb_op, glow_op, stars_op = 0.14, 0.32, 0.0
        scale_lo, scale_hi, ripple_dur = 19, 30, 10
        sky_extra = f'''
      <rect x="0" y="0" width="880" height="206" fill="{p['sky1']}" opacity="0.34" />
      <ellipse cx="290" cy="82" rx="220" ry="70" fill="#dbeafe" opacity="0">
        <animate attributeName="opacity" dur="17s" values="0;0;0;0.24;0.04;0.16;0;0;0;0;0;0" keyTimes="0;0.58;0.60;0.61;0.62;0.635;0.65;0.75;0.85;0.92;0.96;1" repeatCount="indefinite" />
      </ellipse>'''

    orb_svg = render_orb(p, phase, orb_op, prefix)
    water_op0 = 0.12 if dark_mode else 0.28
    water_op1 = 0.62 if dark_mode else 0.58
    water_op2 = 0.94 if dark_mode else 0.88

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 420">
  <defs>
    <linearGradient id="{prefix}FadeX" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000" />
      <stop offset="10%" stop-color="#fff" />
      <stop offset="90%" stop-color="#fff" />
      <stop offset="100%" stop-color="#000" />
    </linearGradient>
    <linearGradient id="{prefix}FadeY" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#000" />
      <stop offset="14%" stop-color="#fff" />
      <stop offset="84%" stop-color="#fff" />
      <stop offset="100%" stop-color="#000" />
    </linearGradient>
    <mask id="{prefix}EdgeFeather">
      <rect width="880" height="420" fill="url(#{prefix}FadeX)" />
      <rect width="880" height="420" fill="url(#{prefix}FadeY)" style="mix-blend-mode: multiply;" />
    </mask>

    <linearGradient id="{prefix}Sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['sky0']}" />
      <stop offset="30%" stop-color="{p['sky1']}" />
      <stop offset="72%" stop-color="{p['sky2']}" />
      <stop offset="100%" stop-color="{p['sky3']}" />
    </linearGradient>
    <linearGradient id="{prefix}Water" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['waterMid']}" stop-opacity="{water_op0}" />
      <stop offset="40%" stop-color="{p['waterDeep']}" stop-opacity="{water_op1}" />
      <stop offset="82%" stop-color="{p['waterAbyss']}" stop-opacity="{water_op2}" />
      <stop offset="100%" stop-color="{p['waterAbyss']}" stop-opacity="1" />
    </linearGradient>
    <radialGradient id="{prefix}OrbGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{p['orbGlow']}" stop-opacity="{(0.75 * glow_op):.2f}" />
      <stop offset="48%" stop-color="{p['orbGlow']}" stop-opacity="{(0.22 * glow_op):.2f}" />
      <stop offset="100%" stop-color="{p['orbGlow']}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="{prefix}Horizon" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['horizonGlow']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{p['horizonGlow']}" stop-opacity="{mist_op:.2f}" />
      <stop offset="100%" stop-color="{p['horizonGlow']}" stop-opacity="0" />
    </linearGradient>

    <filter id="{prefix}Ripple" x="-12%" y="-10%" width="124%" height="120%">
      <feGaussianBlur in="SourceGraphic" stdDeviation="1.05 0.25" result="soft" />
      <feTurbulence type="fractalNoise" baseFrequency="0.011 0.21" numOctaves="3" seed="17" result="wave">
        <animate attributeName="baseFrequency" dur="{ripple_dur}s" values="0.009 0.18;0.014 0.25;0.009 0.18" repeatCount="indefinite" />
      </feTurbulence>
      <feDisplacementMap in="soft" in2="wave" scale="{scale_lo}" xChannelSelector="R" yChannelSelector="G">
        <animate attributeName="scale" dur="10s" values="{scale_lo};{scale_hi};{scale_lo}" repeatCount="indefinite" />
      </feDisplacementMap>
    </filter>
    <filter id="{prefix}Soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="0.52" /></filter>

    <clipPath id="{prefix}SkyClip"><rect x="0" y="0" width="880" height="206" /></clipPath>
    <clipPath id="{prefix}WaterClip"><rect x="0" y="206" width="880" height="214" /></clipPath>
    <clipPath id="{prefix}PeekAbove"><rect x="-24" y="-30" width="48" height="30" /></clipPath>

    <g id="{prefix}PaddedSky">
      <rect x="-24" y="-24" width="928" height="254" fill="url(#{prefix}Sky)" />
      <circle cx="{p['orbX']}" cy="{p['orbY']}" r="96" fill="url(#{prefix}OrbGlow)">
        <animate attributeName="r" dur="9s" values="86;106;86" repeatCount="indefinite" />
      </circle>
      {orb_svg}
      <g opacity="{stars_op:.2f}">
        <circle cx="155" cy="54" r="1.1" fill="#fff"><animate attributeName="opacity" dur="4.2s" values="0.25;0.95;0.25" repeatCount="indefinite" /></circle>
        <circle cx="315" cy="72" r="0.9" fill="#e0f2fe"><animate attributeName="opacity" dur="5.1s" values="0.2;0.85;0.2" repeatCount="indefinite" /></circle>
        <circle cx="715" cy="58" r="1.1" fill="#fef08a"><animate attributeName="opacity" dur="4.6s" values="0.25;0.9;0.25" repeatCount="indefinite" /></circle>
      </g>
    </g>
  </defs>

  <g mask="url(#{prefix}EdgeFeather)">
    <rect width="880" height="420" fill="{p['bg']}" />
    <g clip-path="url(#{prefix}SkyClip)">
      <use href="#{prefix}PaddedSky" />
      {sky_extra}
    </g>
    <g clip-path="url(#{prefix}WaterClip)">
      <g transform="translate(0, 412) scale(1, -1)" filter="url(#{prefix}Ripple)">
        <use href="#{prefix}PaddedSky" />
      </g>
      <rect x="0" y="206" width="880" height="214" fill="url(#{prefix}Water)" />
      {water_extra}
    </g>
    <rect x="0" y="188" width="880" height="36" fill="url(#{prefix}Horizon)">
      <animate attributeName="opacity" dur="9s" values="0.65;1;0.65" repeatCount="indefinite" />
    </rect>
    <g transform="translate(305, 270)">
      <ellipse cx="0" cy="0.5" rx="12" ry="2" fill="none" stroke="{ripple_stroke}" stroke-width="0.58">
        <animate attributeName="rx" dur="7.5s" values="8;22" repeatCount="indefinite" />
        <animate attributeName="ry" dur="7.5s" values="1.4;3.2" repeatCount="indefinite" />
        <animate attributeName="opacity" dur="7.5s" values="0.28;0" repeatCount="indefinite" />
      </ellipse>
      <g>
        <animateTransform attributeName="transform" type="translate" dur="8.2s" values="0,0.6; 0,-1.5; 0,0.6" repeatCount="indefinite" />
        <g clip-path="url(#{prefix}PeekAbove)" opacity="{bottle_op:.2f}" filter="url(#{prefix}Soft)">
          <g transform="rotate(24)">
            <rect x="-2" y="-17" width="4" height="4.8" rx="0.8" fill="{p['corkTint']}" />
            <path d="M-2.4,-13 L-2,-5.8 C-2,-2.6 -6,-0.8 -6.2,4 L6.2,4 C6,-0.8 2,-2.6 2,-5.8 L2.4,-13 Z" fill="{p['bottleSil']}" opacity="0.82" />
            <path d="M1.5,-12 L1.5,-5.5 C1.5,-2.4 4.8,-0.4 4.9,3.2" fill="none" stroke="{p['bottleEdge']}" stroke-width="0.9" opacity="0.72" />
          </g>
        </g>
      </g>
    </g>
  </g>
</svg>
'''


def render_bottle_md(data: dict, now: dt.datetime) -> str:
    unlocked = [b for b in data["bottles"] if dt.datetime.fromisoformat(b["unlock_at"]) <= now]
    current = next((b for b in unlocked if b["id"] == data.get("current_bottle_id")), None)
    if current is None and unlocked:
        current = unlocked[0]
        data["current_bottle_id"] = current["id"]

    if not current:
        lines_md = "> *海面此刻空无一物。*"
        meta = "—"
        cur_id = "000"
    else:
        cur_id = current["id"]
        days = max(0, (now - dt.datetime.fromisoformat(current["created_at"])).days)
        meta = f"#{cur_id} · {days}d"
        lines_md = "\n>\n".join(f"> {html.escape(line)}" for line in current["lines"])

    throw_url = (
        f"https://github.com/{REPO_OWNER}/{REPO_NAME}/issues/new"
        f"?title={quote('bottle:throw')}"
        f"&body={quote('在这里写下一句匿名的话（可选在末尾加 [lock:7d] 设为 7 天时间胶囊）')}"
    )
    relay_url = (
        f"https://github.com/{REPO_OWNER}/{REPO_NAME}/issues/new"
        f"?title={quote(f'bottle:relay:{cur_id}')}"
        f"&body={quote('接着上面写一句匿名续写，再把它推回海里')}"
    )

    return f"""<p align="center">
  <a href="https://github.com/{REPO_OWNER}">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/ocean-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="assets/ocean-light.svg" />
      <img src="assets/ocean-light.svg" width="100%" alt="" />
    </picture>
  </a>
</p>

{lines_md}

<p align="right"><sub>{meta}</sub></p>

<p align="center">
  <a href="{throw_url}">投瓶 · 打捞</a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="{relay_url}">续写 · 放流</a>
</p>
"""


def handle_issue(data: dict, title: str, body: str, now: dt.datetime) -> None:
    clean_text = sanitize_message(body)
    if not clean_text:
        return
    if clean_text.startswith("在这里写下一句匿名的话") or clean_text.startswith("接着上面写一句匿名续写"):
        return

    t = (title or "").strip().lower()
    if t.startswith("bottle:relay:"):
        target_id = t.split(":")[-1].strip()
        target = next((b for b in data["bottles"] if b["id"] == target_id), None)
        if target and dt.datetime.fromisoformat(target["unlock_at"]) <= now:
            if len(target["lines"]) < 8:
                target["lines"].append(clean_text)
                target["relays"] = int(target.get("relays", 1)) + 1
            others = [
                b for b in data["bottles"]
                if b["id"] != target_id and dt.datetime.fromisoformat(b["unlock_at"]) <= now
            ]
            if others:
                data["current_bottle_id"] = random.choice(others)["id"]
            return

    lock_days = parse_lock_days(body)
    new_id = f"{int(data.get('next_id', len(data['bottles']) + 1)):03d}"
    data["next_id"] = int(new_id) + 1
    unlock_dt = now + dt.timedelta(days=lock_days)

    data["bottles"].append({
        "id": new_id,
        "created_at": now.isoformat(timespec="seconds"),
        "unlock_at": unlock_dt.isoformat(timespec="seconds"),
        "relays": 1,
        "lines": [clean_text],
    })
    if len(data["bottles"]) > 200:
        data["bottles"] = data["bottles"][-200:]

    candidates = [
        b for b in data["bottles"]
        if b["id"] != new_id and dt.datetime.fromisoformat(b["unlock_at"]) <= now
    ]
    if candidates:
        data["current_bottle_id"] = random.choice(candidates)["id"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["render", "issue"], default="render")
    parser.add_argument("--period", choices=list(DARK_PERIODS.keys()), default=None)
    parser.add_argument("--weather", choices=list(WEATHER_TRANSITIONS.keys()), default=None)
    args = parser.parse_args()

    now = dt.datetime.now(TZ_CN)
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))

    if args.mode == "issue":
        handle_issue(data, os.environ.get("ISSUE_TITLE", ""), os.environ.get("ISSUE_BODY", ""), now)

    period = args.period or get_period(now)
    if args.weather:
        weather = args.weather
        data["weather"] = weather
        data["weather_updated_at"] = now.isoformat(timespec="seconds")
    else:
        weather, updated_at = evolve_weather(data.get("weather", "clear"), data.get("weather_updated_at", ""), now)
        data["weather"] = weather
        data["weather_updated_at"] = updated_at

    SVG_DARK.parent.mkdir(parents=True, exist_ok=True)
    SVG_DARK.write_text(build_feathered_svg(period, weather, now, dark_mode=True), encoding="utf-8")
    SVG_LIGHT.write_text(build_feathered_svg(period, weather, now, dark_mode=False), encoding="utf-8")
    BOTTLE_MD.write_text(render_bottle_md(data, now), encoding="utf-8")
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered dual-theme ocean: period={period}, weather={weather}, bottle=#{data.get('current_bottle_id')}")


if __name__ == "__main__":
    main()
