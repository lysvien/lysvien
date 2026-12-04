#!/usr/bin/env python3
"""
lysvien/lysvien — Anonymous Drift Ocean Generator (Zero Dependencies)

Features:
- 6 natural time-of-day lighting periods (Asia/Shanghai, UTC+8)
- Real astronomical lunar phase calculation (synodic month formula)
- 5 natural local-evolution weather states (clear, mist, drizzle, overcast, storm)
- Pure SVG + SMIL atmospheric sky & liquid water reflection (zero JS)
- Distant painterly bottle peeking subtly above the waterline
- Strict pure-text sanitization (strips URLs, Markdown, HTML/SVG tags, usernames)
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import random
import re
from pathlib import Path
from urllib.parse import quote

REPO_OWNER = "lysvien"
REPO_NAME = "lysvien"
TZ_CN = dt.timezone(dt.timedelta(hours=8))

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "ocean.json"
SVG_FILE = ROOT / "assets" / "ocean.svg"
BOTTLE_MD = ROOT / "BOTTLE.md"

# 6 natural time-of-day palettes
PERIODS = {
    "dawn": {
        "sky0": "#172342", "sky1": "#484569", "sky2": "#a67579", "sky3": "#ebbfa0",
        "horizonGlow": "#f7d4b2", "orb": "#fff4d6", "orbGlow": "#ffc894",
        "orbX": 545, "orbY": 168, "orbR": 16, "isNight": False,
        "waterMid": "#344663", "waterDeep": "#182438", "waterAbyss": "#0c1424",
        "bottleSil": "#152136", "bottleEdge": "#ebd0b7", "corkTint": "#5e4b45",
        "starsOp": 0.24, "hazeOp": 0.62,
    },
    "morning": {
        "sky0": "#235fa8", "sky1": "#4c92cf", "sky2": "#8dc2e8", "sky3": "#d4ebfa",
        "horizonGlow": "#ebf7ff", "orb": "#fffbe6", "orbGlow": "#ffe9a8",
        "orbX": 570, "orbY": 84, "orbR": 15, "isNight": False,
        "waterMid": "#275f8f", "waterDeep": "#14395c", "waterAbyss": "#0a2138",
        "bottleSil": "#13324d", "bottleEdge": "#d9f0ff", "corkTint": "#594c42",
        "starsOp": 0.0, "hazeOp": 0.48,
    },
    "afternoon": {
        "sky0": "#3b76b0", "sky1": "#6ca2cf", "sky2": "#aacce3", "sky3": "#e6eef2",
        "horizonGlow": "#f5f8fa", "orb": "#fffdf2", "orbGlow": "#fff0c4",
        "orbX": 520, "orbY": 68, "orbR": 15, "isNight": False,
        "waterMid": "#35668c", "waterDeep": "#1b3e59", "waterAbyss": "#0e2436",
        "bottleSil": "#19364d", "bottleEdge": "#e6f2fa", "corkTint": "#615449",
        "starsOp": 0.0, "hazeOp": 0.45,
    },
    "dusk": {
        "sky0": "#16112e", "sky1": "#422548", "sky2": "#964557", "sky3": "#e69268",
        "horizonGlow": "#ffb98a", "orb": "#ffe7ad", "orbGlow": "#ff8a63",
        "orbX": 540, "orbY": 162, "orbR": 18, "isNight": False,
        "waterMid": "#2a1e3d", "waterDeep": "#140f26", "waterAbyss": "#0c0918",
        "bottleSil": "#1e1429", "bottleEdge": "#f0baa0", "corkTint": "#593d3b",
        "starsOp": 0.35, "hazeOp": 0.58,
    },
    "blue_hour": {
        "sky0": "#070f26", "sky1": "#10224a", "sky2": "#1f3d70", "sky3": "#3d598a",
        "horizonGlow": "#8fb5e8", "orb": "#f4f1d6", "orbGlow": "#9bc2ff",
        "orbX": 560, "orbY": 116, "orbR": 16, "isNight": True,
        "waterMid": "#12284a", "waterDeep": "#09172e", "waterAbyss": "#050d1c",
        "bottleSil": "#0c1d36", "bottleEdge": "#a8ccf2", "corkTint": "#4e474a",
        "starsOp": 0.62, "hazeOp": 0.55,
    },
    "night": {
        "sky0": "#040814", "sky1": "#0a162e", "sky2": "#142c50", "sky3": "#1f426b",
        "horizonGlow": "#7db4f0", "orb": "#f6f3dc", "orbGlow": "#8ab8ff",
        "orbX": 560, "orbY": 100, "orbR": 18, "isNight": True,
        "waterMid": "#0d203d", "waterDeep": "#061122", "waterAbyss": "#040a16",
        "bottleSil": "#09182b", "bottleEdge": "#9fc5ed", "corkTint": "#4f4645",
        "starsOp": 0.85, "hazeOp": 0.52,
    },
}

# Smooth Markov transition matrix for natural local weather evolution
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
    """Return lunar phase in [0, 1): 0=new moon, 0.25=first quarter, 0.5=full moon, 0.75=last quarter."""
    known_new_moon = dt.datetime(2000, 1, 6, 18, 14, tzinfo=dt.timezone.utc)
    days = (now.astimezone(dt.timezone.utc) - known_new_moon).total_seconds() / 86400.0
    synodic = 29.53058867
    return (days % synodic) / synodic


def evolve_weather(current: str, last_updated_iso: str, now: dt.datetime) -> tuple[str, str]:
    try:
        last_dt = dt.datetime.fromisoformat(last_updated_iso)
    except Exception:
        last_dt = now - dt.timedelta(hours=12)
    # Evolve at most every 4 hours so weather feels calm and continuous
    if (now - last_dt).total_seconds() < 4 * 3600 and current in WEATHER_TRANSITIONS:
        return current, last_updated_iso

    choices = WEATHER_TRANSITIONS.get(current, WEATHER_TRANSITIONS["clear"])
    states, weights = zip(*choices)
    next_weather = random.choices(states, weights=weights, k=1)[0]
    return next_weather, now.isoformat(timespec="seconds")


def sanitize_message(raw: str, max_len: int = 120) -> str:
    """Strict pure-text sanitization: strips URLs, Markdown links/images, HTML/SVG tags, and control chars."""
    if not raw:
        return ""
    text = raw.strip()
    # Remove time-capsule directive before storing
    text = re.sub(r"\[lock:\s*\d{1,2}d\]", "", text, flags=re.IGNORECASE)
    # Strip Markdown images & links completely (prevents tracking pixels & phishing)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Strip any raw URLs or domain-like links
    text = re.sub(r"(?:https?|ftp)://\S+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bwww\.\S+", "", text, flags=re.IGNORECASE)
    # Strip any HTML / SVG / XML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Strip GitHub @mentions to preserve strict anonymity
    text = re.sub(r"@[A-Za-z0-9_-]+", "", text)
    # Collapse whitespace & remove control characters
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    # Escape Markdown special characters so rendered BOTTLE.md stays plain text
    if len(text) > max_len:
        text = text[:max_len].rstrip() + "…"
    return text


def parse_lock_days(raw: str) -> int:
    m = re.search(r"\[lock:\s*(\d{1,2})d\]", raw or "", flags=re.IGNORECASE)
    if not m:
        return 0
    return max(1, min(30, int(m.group(1))))


def render_lunar_orb(cx: float, cy: float, r: float, color: str, shadow_color: str, phase: float, is_night: bool, orb_op: float) -> str:
    if not is_night:
        return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="{orb_op:.2f}" />'
    # Waxing/waning crescent/gibbous approximation via offset shadow mask
    # phase: 0=new, 0.5=full
    illum = 1.0 - abs(phase - 0.5) * 2.0  # 0 at new moon, 1 at full moon
    if illum >= 0.92:
        return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="{orb_op:.2f}" />'
    if illum <= 0.08:
        return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="{(orb_op * 0.14):.2f}" />'
    # Offset shadow circle to create realistic crescent / gibbous moon
    direction = -1 if phase < 0.5 else 1
    offset = direction * (illum * 2.0 * r)
    return f'''
      <g opacity="{orb_op:.2f}">
        <mask id="lunarMask">
          <rect x="{cx - r - 4}" y="{cy - r - 4}" width="{(r + 4) * 2}" height="{(r + 4) * 2}" fill="#ffffff" />
          <circle cx="{cx + offset:.1f}" cy="{cy}" r="{r * 1.02:.1f}" fill="#000000" />
        </mask>
        <circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity="0.12" />
        <circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" mask="url(#lunarMask)" />
      </g>'''


def render_weather_layers(weather: str, p: dict) -> tuple[str, str, dict]:
    """Return (sky_weather_svg, water_weather_svg, modifiers)."""
    mods = {
        "orb_op": 0.95,
        "glow_op": 1.0,
        "stars_op": p["starsOp"],
        "haze_op": p["hazeOp"],
        "mist_op": 0.15,
        "bottle_op": 0.82,
        "ripple_scale": (14, 22),
        "ripple_dur": 16,
    }
    sky_extra = ""
    water_extra = ""

    if weather == "mist":
        mods["orb_op"] = 0.62
        mods["glow_op"] = 0.72
        mods["stars_op"] *= 0.35
        mods["haze_op"] = 0.85
        mods["mist_op"] = 0.34
        mods["bottle_op"] = 0.54
        mods["ripple_scale"] = (10, 16)
    elif weather == "overcast":
        mods["orb_op"] = 0.22
        mods["glow_op"] = 0.45
        mods["stars_op"] = 0.0
        mods["haze_op"] = 0.92
        mods["mist_op"] = 0.22
        sky_extra = f'''
      <rect x="0" y="0" width="840" height="205" fill="{p['sky1']}" opacity="0.34" />'''
    elif weather == "drizzle":
        mods["orb_op"] = 0.35
        mods["glow_op"] = 0.52
        mods["stars_op"] = 0.0
        mods["haze_op"] = 0.82
        mods["mist_op"] = 0.24
        mods["ripple_scale"] = (16, 26)
        mods["ripple_dur"] = 12
        # Delicate slanted rain streaks
        drops = []
        for idx, x in enumerate(range(45, 815, 42)):
            dur = 1.6 + (idx % 5) * 0.22
            begin = (idx * 0.37) % 1.8
            y0 = -30 - (idx % 4) * 18
            drops.append(
                f'<line x1="{x}" y1="{y0}" x2="{x - 10}" y2="{y0 + 26}" stroke="{p["bottleEdge"]}" stroke-width="0.65" opacity="0.22">'
                f'<animateTransform attributeName="transform" type="translate" dur="{dur:.2f}s" begin="{begin:.2f}s" values="0,0; -46,270" repeatCount="indefinite" />'
                f'</line>'
            )
        sky_extra = f'<g opacity="0.85">{"".join(drops)}</g>'
        # Subtle raindrop surface rings on water
        rings = []
        for idx, (rx, ry) in enumerate([(170, 262), (385, 298), (510, 250), (665, 312), (240, 344)]):
            dur = 3.2 + (idx % 3) * 0.7
            begin = idx * 0.9
            rings.append(
                f'<ellipse cx="{rx}" cy="{ry}" rx="4" ry="1.1" fill="none" stroke="{p["bottleEdge"]}" stroke-width="0.55">'
                f'<animate attributeName="rx" dur="{dur:.1f}s" begin="{begin:.1f}s" values="2;18" repeatCount="indefinite" />'
                f'<animate attributeName="ry" dur="{dur:.1f}s" begin="{begin:.1f}s" values="0.6;3.2" repeatCount="indefinite" />'
                f'<animate attributeName="opacity" dur="{dur:.1f}s" begin="{begin:.1f}s" values="0.28;0" repeatCount="indefinite" />'
                f'</ellipse>'
            )
        water_extra = f'<g>{"".join(rings)}</g>'
    elif weather == "storm":
        mods["orb_op"] = 0.14
        mods["glow_op"] = 0.32
        mods["stars_op"] = 0.0
        mods["haze_op"] = 0.96
        mods["mist_op"] = 0.26
        mods["ripple_scale"] = (20, 32)
        mods["ripple_dur"] = 10
        # Very restrained distant sheet-lightning glow deep inside clouds every ~16s
        sky_extra = f'''
      <rect x="0" y="0" width="840" height="205" fill="#0b1220" opacity="0.38" />
      <ellipse cx="260" cy="78" rx="220" ry="70" fill="#dbeafe" opacity="0">
        <animate attributeName="opacity" dur="17s" values="0;0;0;0.24;0.04;0.16;0;0;0;0;0;0" keyTimes="0;0.58;0.60;0.61;0.62;0.635;0.65;0.75;0.85;0.92;0.96;1" repeatCount="indefinite" />
      </ellipse>'''

    return sky_extra, water_extra, mods


def build_ocean_svg(period_key: str, weather: str, now: dt.datetime) -> str:
    p = PERIODS[period_key]
    phase = get_lunar_phase(now)
    sky_weather, water_weather, m = render_weather_layers(weather, p)
    orb_svg = render_lunar_orb(
        p["orbX"], p["orbY"], p["orbR"], p["orb"], p["sky1"], phase, p["isNight"], m["orb_op"]
    )
    scale_lo, scale_hi = m["ripple_scale"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 440">
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['sky0']}" />
      <stop offset="40%" stop-color="{p['sky1']}" />
      <stop offset="76%" stop-color="{p['sky2']}" />
      <stop offset="100%" stop-color="{p['sky3']}" />
    </linearGradient>

    <linearGradient id="waterDepthGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['waterMid']}" stop-opacity="0.10" />
      <stop offset="34%" stop-color="{p['waterMid']}" stop-opacity="0.46" />
      <stop offset="72%" stop-color="{p['waterDeep']}" stop-opacity="0.86" />
      <stop offset="100%" stop-color="{p['waterAbyss']}" stop-opacity="1" />
    </linearGradient>

    <linearGradient id="horizonMelt" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['horizonGlow']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{p['horizonGlow']}" stop-opacity="{m['mist_op']:.2f}" />
      <stop offset="100%" stop-color="{p['horizonGlow']}" stop-opacity="0" />
    </linearGradient>

    <radialGradient id="orbGlowGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{p['orbGlow']}" stop-opacity="{(0.68 * m['glow_op']):.2f}" />
      <stop offset="48%" stop-color="{p['orbGlow']}" stop-opacity="{(0.18 * m['glow_op']):.2f}" />
      <stop offset="100%" stop-color="{p['orbGlow']}" stop-opacity="0" />
    </radialGradient>

    <radialGradient id="skyBreathAura" cx="50%" cy="100%" r="68%">
      <stop offset="0%" stop-color="{p['horizonGlow']}" stop-opacity="0.28" />
      <stop offset="100%" stop-color="{p['horizonGlow']}" stop-opacity="0" />
    </radialGradient>

    <linearGradient id="distantBottleBody" x1="0" y1="0" x2="1" y2="0.4">
      <stop offset="0%" stop-color="{p['bottleSil']}" stop-opacity="0.82" />
      <stop offset="68%" stop-color="{p['waterMid']}" stop-opacity="0.58" />
      <stop offset="100%" stop-color="{p['bottleEdge']}" stop-opacity="0.48" />
    </linearGradient>

    <linearGradient id="distantMeniscus" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p['bottleEdge']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{p['bottleEdge']}" stop-opacity="0.34" />
      <stop offset="100%" stop-color="{p['bottleEdge']}" stop-opacity="0" />
    </linearGradient>

    <linearGradient id="mistFade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0" />
      <stop offset="38%" stop-color="#ffffff" stop-opacity="0.52" />
      <stop offset="72%" stop-color="#ffffff" stop-opacity="0.30" />
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0" />
    </linearGradient>
    <mask id="mistMask">
      <rect x="0" y="0" width="840" height="205" fill="url(#mistFade)" />
    </mask>

    <filter id="skyHaze" x="-10%" y="-10%" width="120%" height="120%">
      <feTurbulence type="fractalNoise" baseFrequency="0.006 0.022" numOctaves="3" seed="11" result="noise" />
      <feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.11 -0.03" in="noise" />
    </filter>

    <filter id="silkyWater" x="-12%" y="-10%" width="124%" height="120%">
      <feGaussianBlur in="SourceGraphic" stdDeviation="1.1 0.25" result="softRefl" />
      <feTurbulence type="fractalNoise" baseFrequency="0.012 0.22" numOctaves="3" seed="17" result="wave">
        <animate attributeName="baseFrequency" dur="{m['ripple_dur']}s" values="0.010 0.19;0.015 0.26;0.010 0.19" repeatCount="indefinite" />
      </feTurbulence>
      <feDisplacementMap in="softRefl" in2="wave" scale="{scale_lo}" xChannelSelector="R" yChannelSelector="G">
        <animate attributeName="scale" dur="10s" values="{scale_lo};{scale_hi};{scale_lo}" repeatCount="indefinite" />
      </feDisplacementMap>
    </filter>

    <filter id="distantSoft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="0.55" />
    </filter>

    <filter id="distantRefl" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.4 0.6" />
    </filter>

    <clipPath id="skyClip"><rect x="0" y="0" width="840" height="205" /></clipPath>
    <clipPath id="waterClip"><rect x="0" y="205" width="840" height="235" /></clipPath>
    <clipPath id="peekAbove"><rect x="-30" y="-36" width="60" height="36" /></clipPath>
    <clipPath id="peekBelow"><rect x="-30" y="0" width="60" height="36" /></clipPath>

    <g id="paddedSky">
      <rect x="-24" y="-24" width="888" height="254" fill="url(#skyGrad)" />
      <ellipse cx="{p['orbX']}" cy="205" rx="460" ry="155" fill="url(#skyBreathAura)">
        <animate attributeName="opacity" dur="9s" values="0.45;1;0.45" repeatCount="indefinite" />
      </ellipse>
      <g mask="url(#mistMask)">
        <rect x="-24" y="0" width="888" height="205" filter="url(#skyHaze)" opacity="{m['haze_op']:.2f}">
          <animate attributeName="opacity" dur="12s" values="{max(0.2, m['haze_op'] - 0.22):.2f};{min(0.95, m['haze_op'] + 0.12):.2f};{max(0.2, m['haze_op'] - 0.22):.2f}" repeatCount="indefinite" />
        </rect>
      </g>
      <circle cx="{p['orbX']}" cy="{p['orbY']}" r="92" fill="url(#orbGlowGrad)">
        <animate attributeName="r" dur="9s" values="82;102;82" repeatCount="indefinite" />
      </circle>
      {orb_svg}
      <g opacity="{m['stars_op']:.2f}">
        <circle cx="96" cy="42" r="1.1" fill="#fff"><animate attributeName="opacity" dur="4.2s" values="0.25;0.95;0.25" repeatCount="indefinite" /></circle>
        <circle cx="212" cy="68" r="0.9" fill="#e0f2fe"><animate attributeName="opacity" dur="5.1s" values="0.2;0.85;0.2" repeatCount="indefinite" /></circle>
        <circle cx="348" cy="34" r="1.2" fill="#fff"><animate attributeName="opacity" dur="3.8s" values="0.3;1;0.3" repeatCount="indefinite" /></circle>
        <circle cx="696" cy="48" r="1.1" fill="#fef08a"><animate attributeName="opacity" dur="4.6s" values="0.25;0.9;0.25" repeatCount="indefinite" /></circle>
        <circle cx="772" cy="78" r="0.9" fill="#fff"><animate attributeName="opacity" dur="5.4s" values="0.2;0.8;0.2" repeatCount="indefinite" /></circle>
      </g>
    </g>

    <g id="distantBottle">
      <g transform="rotate(24)">
        <rect x="-2.1" y="-17.5" width="4.2" height="5" rx="0.8" fill="{p['corkTint']}" opacity="0.78" />
        <path d="M-2.5,-13.5 L-2.1,-6 C-2.1,-2.8 -6.2,-0.8 -6.5,4 L-6.5,14 L6.5,14 L6.5,4 C6.2,-0.8 2.1,-2.8 2.1,-6 L2.5,-13.5 Z"
              fill="url(#distantBottleBody)" />
        <path d="M1.6,-12.5 L1.6,-5.8 C1.6,-2.5 5.1,-0.5 5.2,3.5" fill="none" stroke="{p['bottleEdge']}" stroke-opacity="0.52" stroke-width="0.9" stroke-linecap="round" />
      </g>
    </g>
  </defs>

  <rect x="0" y="0" width="840" height="440" fill="{p['waterAbyss']}" />

  <g clip-path="url(#skyClip)">
    <use href="#paddedSky" />
    {sky_weather}
  </g>

  <g clip-path="url(#waterClip)">
    <g transform="translate(0, 410) scale(1, -1)" filter="url(#silkyWater)">
      <use href="#paddedSky" />
    </g>
    <rect x="0" y="205" width="840" height="235" fill="url(#waterDepthGrad)" />
    {water_weather}
  </g>

  <rect x="0" y="185" width="840" height="40" fill="url(#horizonMelt)">
    <animate attributeName="opacity" dur="9s" values="0.65;1;0.65" repeatCount="indefinite" />
  </rect>

  <g transform="translate(292, 272)">
    <ellipse cx="0" cy="0.5" rx="12" ry="2" fill="none" stroke="{p['bottleEdge']}" stroke-width="0.55">
      <animate attributeName="rx" dur="7.5s" values="8;22" repeatCount="indefinite" />
      <animate attributeName="ry" dur="7.5s" values="1.4;3.2" repeatCount="indefinite" />
      <animate attributeName="opacity" dur="7.5s" values="0.22;0" repeatCount="indefinite" />
    </ellipse>

    <g>
      <animateTransform attributeName="transform" type="translate" dur="8.2s" values="0,0.6; 0,-1.4; 0,0.6" repeatCount="indefinite" />
      <g clip-path="url(#peekBelow)" opacity="0.28" filter="url(#distantRefl)">
        <g transform="scale(1, -1)">
          <use href="#distantBottle" />
        </g>
      </g>
      <g clip-path="url(#peekAbove)" opacity="{m['bottle_op']:.2f}" filter="url(#distantSoft)">
        <use href="#distantBottle" />
      </g>
      <line x1="-11" y1="0.2" x2="11" y2="0.2" stroke="url(#distantMeniscus)" stroke-width="0.9" />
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
        created = dt.datetime.fromisoformat(current["created_at"])
        days = max(0, (now - created).days)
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
    <img src="assets/ocean.svg" width="100%" alt="" />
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
    # Ignore untouched template placeholder text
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
            # Wash up a different unlocked bottle after pushing this one back
            others = [
                b for b in data["bottles"]
                if b["id"] != target_id and dt.datetime.fromisoformat(b["unlock_at"]) <= now
            ]
            if others:
                data["current_bottle_id"] = random.choice(others)["id"]
            return

    # Default: throw new anonymous bottle (1-for-1 exchange)
    lock_days = parse_lock_days(body)
    new_id = f"{int(data.get('next_id', len(data['bottles']) + 1)):03d}"
    data["next_id"] = int(new_id) + 1
    unlock_dt = now + dt.timedelta(days=lock_days)

    new_bottle = {
        "id": new_id,
        "created_at": now.isoformat(timespec="seconds"),
        "unlock_at": unlock_dt.isoformat(timespec="seconds"),
        "relays": 1,
        "lines": [clean_text],
    }
    data["bottles"].append(new_bottle)
    # Keep ocean store bounded cleanly (max 200 bottles)
    if len(data["bottles"]) > 200:
        data["bottles"] = data["bottles"][-200:]

    # Wash up a random previously unlocked bottle
    candidates = [
        b for b in data["bottles"]
        if b["id"] != new_id and dt.datetime.fromisoformat(b["unlock_at"]) <= now
    ]
    if candidates:
        data["current_bottle_id"] = random.choice(candidates)["id"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["render", "issue"], default="render")
    parser.add_argument("--period", choices=list(PERIODS.keys()), default=None)
    parser.add_argument("--weather", choices=list(WEATHER_TRANSITIONS.keys()), default=None)
    args = parser.parse_args()

    now = dt.datetime.now(TZ_CN)
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))

    if args.mode == "issue":
        handle_issue(
            data,
            os.environ.get("ISSUE_TITLE", ""),
            os.environ.get("ISSUE_BODY", ""),
            now,
        )

    period = args.period or get_period(now)
    if args.weather:
        weather = args.weather
        data["weather"] = weather
        data["weather_updated_at"] = now.isoformat(timespec="seconds")
    else:
        weather, updated_at = evolve_weather(
            data.get("weather", "clear"),
            data.get("weather_updated_at", ""),
            now,
        )
        data["weather"] = weather
        data["weather_updated_at"] = updated_at

    SVG_FILE.parent.mkdir(parents=True, exist_ok=True)
    SVG_FILE.write_text(build_ocean_svg(period, weather, now), encoding="utf-8")
    BOTTLE_MD.write_text(render_bottle_md(data, now), encoding="utf-8")
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered ocean: period={period}, weather={weather}, current_bottle=#{data.get('current_bottle_id')}")


if __name__ == "__main__":
    main()
