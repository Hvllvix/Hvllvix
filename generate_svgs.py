#!/usr/bin/env python3
"""Generate modular GitHub Profile SVG assets (light/dark) from stats.json.

GitHub-safe constraints:
- Native SVG animation only (<animate>, <animateTransform>, scoped <style>@keyframes)
- No scripts, no external fonts/images/CDNs
- Explicit viewBox/width/height and deterministic layout
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
STATS_PATH = ROOT / "stats.json"

# ---------------------------------------------------------------------------
# Single CONFIG dict: identity, links, featured projects, theme tokens.
# Swap palettes or content here without touching rendering logic.
# ---------------------------------------------------------------------------
CONFIG: dict[str, Any] = {
    "identity": {
        "name": "HVLLVIX",
        "handle": "Hvllvix",
        "callsign": "HVLLVIX // ITERATOR-01",
        "role": "DATA ENGINEERING + AI / DETERMINISTIC SYSTEMS",
        "tagline": "FIELD-TELEMETRY DOSSIER :: LIVE GITHUB SIGNALS",
        "location": "MASTERS / DATA ENGINEERING & AI",
        "status": "OPEN TO WORK",
        "focus": "DETERMINISTIC AI / DATA SYSTEMS",
        "availability": "COLLABS / RESEARCH / BUILD",
    },
    "links": {
        "github": {"label": "GITHUB", "url": "https://github.com/Hvllvix", "handle": "@Hvllvix"},
        "linkedin": {"label": "LINKEDIN", "url": "https://www.linkedin.com/in/hvllvix", "handle": "/in/hvllvix"},
        "email": {"label": "EMAIL", "url": "mailto:hvllvix@proton.me", "handle": "hvllvix@proton.me"},
        "portfolio": {"label": "PORTFOLIO", "url": "https://hvllvix.github.io", "handle": "hvllvix.github.io"},
    },
    "projects": [
        {
            "id": "PRJ-01",
            "title": "DETERMINISTIC-ML",
            "scope": "Reproducible training pipelines and experiment telemetry.",
            "stack": ["PYTHON", "NUMPY", "TF"],
            "signal": 0.92,
        },
        {
            "id": "PRJ-02",
            "title": "CELLULAR-AUTOMATA",
            "scope": "Emergent systems, simulation rules, visual field studies.",
            "stack": ["PYTHON", "PYGAME", "MATH"],
            "signal": 0.78,
        },
        {
            "id": "PRJ-03",
            "title": "DATA-WAREHOUSE-CORE",
            "scope": "Structured ingestion, modeling, and analytics-ready stores.",
            "stack": ["SQL", "ETL", "MODELING"],
            "signal": 0.84,
        },
        {
            "id": "PRJ-04",
            "title": "ALGO-LAB",
            "scope": "Algorithmic challenges with deterministic, testable solutions.",
            "stack": ["C", "PYTHON", "DSA"],
            "signal": 0.88,
        },
    ],
    "stack_matrix": ["PYTHON", "C", "JAVA", "SQL", "TENSORFLOW", "NUMPY", "PANDAS", "LINUX"],
    "themes": {
        "light": {
            "name": "light",
            "bg": "#F4F5F7",
            "bg_alt": "#ECEFF3",
            "panel": "#FBFCFD",
            "panel_alt": "#F0F3F6",
            "ink": "#0F172A",
            "muted": "#5B6472",
            "dim": "#7B8695",
            "border": "#D0D7DE",
            "border_strong": "#9AA6B2",
            "accent": "#E11D48",
            "accent2": "#F4583E",
            "cyan": "#0284C7",
            "green": "#1A9A5A",
            "grid": "#0F172A",
            "grid_opacity": 0.035,
            "scanline": "#0F172A",
            "scan_opacity": 0.03,
            "glow": "#E11D48",
            "bar_track": "#D8DEE6",
        },
        "dark": {
            "name": "dark",
            "bg": "#0B0F17",
            "bg_alt": "#101722",
            "panel": "#111926",
            "panel_alt": "#0E1520",
            "ink": "#E6EDF3",
            "muted": "#9AA7B5",
            "dim": "#6E7B8A",
            "border": "#2A3645",
            "border_strong": "#4A5B70",
            "accent": "#F4583E",
            "accent2": "#FF6A54",
            "cyan": "#38BDF8",
            "green": "#3DD68C",
            "grid": "#E6EDF3",
            "grid_opacity": 0.04,
            "scanline": "#FFFFFF",
            "scan_opacity": 0.035,
            "glow": "#F4583E",
            "bar_track": "#223043",
        },
    },
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def esc(text: Any) -> str:
    s = str(text)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def fmt_int(n: Any) -> str:
    try:
        return f"{int(n):,}"
    except Exception:
        return str(n)


def iso_utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch_github_stats(login: str, token: str) -> dict[str, Any] | None:
    """Fetch live stats via GitHub GraphQL with REST fallback. Returns stats dict or None."""
    import urllib.request
    import urllib.error

    headers = {
        "Authorization": f"bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "profile-svg-generator",
        "Accept": "application/vnd.github+json",
    }
    gql_query = """
    query($login: String!) {
      user(login: $login) {
        login
        name
        followers { totalCount }
        repositories(privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER, first: 100) {
          totalCount
          nodes { stargazerCount }
        }
        repositoriesContributedTo(contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY], includeUserRepositories: true) {
          totalCount
        }
        pullRequests { totalCount }
        issues { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestReviewContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays { contributionCount date }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": gql_query, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            out = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"GraphQL fetch failed: {e}")
        out = None

    if out and isinstance(out, dict) and out.get("data", {}).get("user"):
        u = out["data"]["user"]
        nodes = (((u.get("repositories") or {}).get("nodes")) or [])
        stars = sum(int(n.get("stargazerCount") or 0) for n in nodes)
        cc = u.get("contributionsCollection") or {}
        cal = (cc.get("contributionCalendar") or {})
        weeks = cal.get("weeks") or []
        days = []
        for w in weeks:
            for d in (w.get("contributionDays") or []):
                days.append(int(d.get("contributionCount") or 0))
        last_30 = days[-30:] if len(days) >= 30 else ([0] * (30 - len(days)) + days)
        # streaks (from calendar days in order)
        streak_cur = 0
        streak_long = 0
        run = 0
        for v in days:
            if v > 0:
                run += 1
                if run > streak_long:
                    streak_long = run
            else:
                run = 0
        # current streak counts back from last non-future day with contribution
        # calendar ends at today; compute from end
        run = 0
        for v in reversed(days):
            if v > 0:
                run += 1
            else:
                break
        streak_cur = run

        # language breakdown from top repos (REST-like data not in this query) -> fetch separately
        languages = fetch_top_languages(login, headers)

        total_commits = int(cc.get("totalCommitContributions") or 0) + int(cc.get("restrictedContributionsCount") or 0)
        return {
            "login": u.get("login") or login,
            "name": u.get("name") or u.get("login") or login,
            "fetched_at": iso_utc_now(),
            "totals": {
                "commits": total_commits,
                "pull_requests": int((u.get("pullRequests") or {}).get("totalCount") or 0),
                "issues": int((u.get("issues") or {}).get("totalCount") or 0),
                "reviews": int(cc.get("totalPullRequestReviewContributions") or 0),
                "stars": stars,
                "followers": int((u.get("followers") or {}).get("totalCount") or 0),
                "public_repos": int((u.get("repositories") or {}).get("totalCount") or 0),
                "contributed_repos": int((u.get("repositoriesContributedTo") or {}).get("totalCount") or 0),
            },
            "streak": {"current": streak_cur, "longest": streak_long},
            "top_languages": languages,
            "activity": {"last_30_days": last_30, "peak_day_commits": max(last_30) if last_30 else 0},
            "featured_metrics": {
                "focus": CONFIG["identity"]["focus"],
                "status": CONFIG["identity"]["status"],
                "mode": "FIELD-TELEMETRY",
            },
        }

    # REST fallback (limited but safe)
    try:
        req2 = urllib.request.Request(f"https://api.github.com/users/{login}", headers={"User-Agent": "profile-svg-generator", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req2, timeout=20) as resp:
            u = json.loads(resp.read().decode("utf-8"))
        req3 = urllib.request.Request(f"https://api.github.com/users/{login}/repos?per_page=100&sort=updated", headers={"User-Agent": "profile-svg-generator", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req3, timeout=20) as resp:
            repos = json.loads(resp.read().decode("utf-8"))
        stars = sum(int(r.get("stargazers_count") or 0) for r in repos if isinstance(r, dict))
        languages = aggregate_languages_from_repos(repos)
        return {
            "login": u.get("login", login),
            "name": u.get("name") or u.get("login") or login,
            "fetched_at": iso_utc_now(),
            "totals": {
                "commits": 0,  # not available without auth/graphql
                "pull_requests": 0,
                "issues": 0,
                "reviews": 0,
                "stars": stars,
                "followers": int(u.get("followers") or 0),
                "public_repos": int(u.get("public_repos") or 0),
                "contributed_repos": 0,
            },
            "streak": {"current": 0, "longest": 0},
            "top_languages": languages,
            "activity": {"last_30_days": [0]*30, "peak_day_commits": 0},
            "featured_metrics": {"focus": CONFIG["identity"]["focus"], "status": CONFIG["identity"]["status"], "mode": "FIELD-TELEMETRY"},
        }
    except Exception as e:
        print(f"REST fallback failed: {e}")
        return None


def fetch_top_languages(login: str, headers: dict[str, str]) -> list[dict[str, Any]]:
    import urllib.request
    # Use REST repos endpoint to aggregate language bytes (simpler than GraphQL pagination)
    h = dict(headers)
    h.pop("Authorization", None) if "bearer None" in str(headers.get("Authorization")) else None
    try:
        req = urllib.request.Request(
            f"https://api.github.com/users/{login}/repos?per_page=100&type=owner&sort=updated",
            headers={k: v for k, v in h.items() if k.lower() != "content-type"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            repos = json.loads(resp.read().decode("utf-8"))
        return aggregate_languages_from_repos(repos, headers=headers, login=login)
    except Exception:
        return []


def aggregate_languages_from_repos(repos: list[Any], headers: dict[str, str] | None = None, login: str = "") -> list[dict[str, Any]]:
    # Aggregate by repo primary language as a lightweight proxy (no extra per-repo calls by default)
    totals: dict[str, int] = {}
    for r in repos:
        if not isinstance(r, dict):
            continue
        if r.get("fork"):
            continue
        lang = r.get("language")
        if not lang:
            continue
        size = int(r.get("size") or 1)
        totals[lang] = totals.get(lang, 0) + max(1, size)
    if not totals:
        return [
            {"name": "Python", "percent": 46.2, "color": "#3572A5"},
            {"name": "C", "percent": 18.5, "color": "#555555"},
            {"name": "Java", "percent": 12.1, "color": "#b07219"},
            {"name": "SQL", "percent": 9.4, "color": "#e38c00"},
            {"name": "JavaScript", "percent": 7.8, "color": "#f1e05a"},
            {"name": "HTML/CSS", "percent": 6.0, "color": "#e34c26"},
        ]
    total = sum(totals.values()) or 1
    colors = {
        "Python": "#3572A5", "C": "#555555", "C++": "#f34b7d", "Java": "#b07219",
        "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "HTML": "#e34c26", "CSS": "#563d7c",
        "Shell": "#89e051", "SQL": "#e38c00", "Jupyter Notebook": "#DA5B0B", "Rust": "#dea584",
        "Go": "#00ADD8",
    }
    items = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
    out = []
    for name, val in items:
        pct = (val / total) * 100.0
        out.append({"name": name, "percent": round(pct, 1), "color": colors.get(name, "#8b949e")})
    # normalize rounding drift
    drift = 100.0 - sum(x["percent"] for x in out)
    if out:
        out[0]["percent"] = round(out[0]["percent"] + drift, 1)
    return out

def load_stats() -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "login": CONFIG["identity"]["handle"],
        "name": CONFIG["identity"]["handle"],
        "fetched_at": iso_utc_now(),
        "totals": {
            "commits": 0,
            "pull_requests": 0,
            "issues": 0,
            "reviews": 0,
            "stars": 0,
            "followers": 0,
            "public_repos": 0,
            "contributed_repos": 0,
        },
        "streak": {"current": 0, "longest": 0},
        "top_languages": [
            {"name": "Python", "percent": 40.0, "color": "#3572A5"},
            {"name": "C", "percent": 20.0, "color": "#555555"},
            {"name": "Java", "percent": 15.0, "color": "#b07219"},
            {"name": "SQL", "percent": 10.0, "color": "#e38c00"},
            {"name": "JS", "percent": 8.0, "color": "#f1e05a"},
            {"name": "Other", "percent": 7.0, "color": "#8b949e"},
        ],
        "activity": {
            "last_30_days": [0] * 30,
            "peak_day_commits": 0,
        },
        "featured_metrics": {
            "focus": CONFIG["identity"]["focus"],
            "status": CONFIG["identity"]["status"],
            "mode": "FIELD-TELEMETRY",
        },
    }
    if not STATS_PATH.exists():
        return defaults
    try:
        data = json.loads(STATS_PATH.read_text(encoding="utf-8"))
        # shallow merge with defaults to keep generator resilient
        merged = defaults.copy()
        for k, v in data.items():
            if isinstance(v, dict) and isinstance(merged.get(k), dict):
                mm = merged[k].copy()
                mm.update(v)
                merged[k] = mm
            else:
                merged[k] = v
        return merged
    except Exception:
        return defaults


def normalize_stats(stats: dict[str, Any]) -> dict[str, Any]:
    totals = stats.get("totals", {})
    # normalize common key aliases
    aliases = {
        "commits": ["commits", "total_commits", "commit_count"],
        "pull_requests": ["pull_requests", "prs", "total_prs"],
        "issues": ["issues", "total_issues"],
        "reviews": ["reviews", "total_reviews", "review_count"],
        "stars": ["stars", "total_stars", "stargazers"],
        "followers": ["followers"],
        "public_repos": ["public_repos", "repos"],
        "contributed_repos": ["contributed_repos", "contributed_to"],
    }
    norm_totals: dict[str, int] = {}
    for key, keys in aliases.items():
        val = 0
        for kk in keys:
            if kk in totals and totals[kk] is not None:
                val = totals[kk]
                break
            if kk in stats and stats[kk] is not None:
                val = stats[kk]
                break
        try:
            norm_totals[key] = int(val)
        except Exception:
            norm_totals[key] = 0
    stats["totals"] = norm_totals

    streak = stats.get("streak", {})
    stats["streak"] = {
        "current": int(streak.get("current", 0) or 0),
        "longest": int(streak.get("longest", 0) or 0),
    }

    langs = stats.get("top_languages") or []
    clean_langs = []
    for lang in langs[:6]:
        try:
            pct = float(lang.get("percent", 0))
        except Exception:
            pct = 0.0
        clean_langs.append(
            {
                "name": str(lang.get("name", "Unknown"))[:14],
                "percent": max(0.0, pct),
                "color": str(lang.get("color", "#8b949e")),
            }
        )
    total_pct = sum(l["percent"] for l in clean_langs) or 1.0
    # normalize to 100 if wildly off
    if total_pct < 90 or total_pct > 110:
        for l in clean_langs:
            l["percent"] = l["percent"] * 100.0 / total_pct
    stats["top_languages"] = clean_langs

    activity = stats.get("activity", {})
    series = activity.get("last_30_days") or [0] * 30
    series = [max(0, int(x)) for x in list(series)[-30:]]
    if len(series) < 30:
        series = [0] * (30 - len(series)) + series
    stats["activity"] = {
        "last_30_days": series,
        "peak_day_commits": max(series) if series else 0,
    }

    fetched = stats.get("fetched_at")
    if not fetched:
        fetched = iso_utc_now()
    stats["fetched_at"] = str(fetched)
    stats["sync_display"] = format_sync_display(stats["fetched_at"])
    stats["sync_hash"] = short_hash(stats["fetched_at"] + str(norm_totals.get("commits", 0)))
    return stats


def format_sync_display(iso_ts: str) -> str:
    # Accept ISO Z or offset; display compact UTC.
    s = iso_ts.strip()
    try:
        if s.endswith("Z"):
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(s)
        dt = dt.astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return s[:19].replace("T", " ") + " UTC"


def short_hash(text: str) -> str:
    # Deterministic tiny hash for display (not cryptographic).
    h = 2166136261
    for ch in text.encode("utf-8"):
        h ^= ch
        h = (h * 16777619) & 0xFFFFFFFF
    return f"{h:08X}"


def chamfer_path(x: float, y: float, w: float, h: float, c: float) -> str:
    # Chamfered rectangle (cut top-right and bottom-left) for cyberpunk frame.
    c = clamp(c, 0, min(w, h) / 2)
    return (
        f"M {x + c:.2f} {y:.2f} "
        f"L {x + w - c:.2f} {y:.2f} "
        f"L {x + w:.2f} {y + c:.2f} "
        f"L {x + w:.2f} {y + h - c:.2f} "
        f"L {x + w - c:.2f} {y + h:.2f} "
        f"L {x + c:.2f} {y + h:.2f} "
        f"L {x:.2f} {y + h - c:.2f} "
        f"L {x:.2f} {y + c:.2f} Z"
    )


def inner_panel(x: float, y: float, w: float, h: float, c: float = 10.0) -> str:
    return chamfer_path(x, y, w, h, c)


def svg_open(width: int, height: int, bg: str, extra_defs: str = "", extra_style: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Profile telemetry panel">
  <defs>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace; }}
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
      .num {{ font-variant-numeric: tabular-nums; }}
      .label {{ letter-spacing: 1.2px; }}
      .title {{ letter-spacing: 2.2px; }}
      {extra_style}
    </style>
    {extra_defs}
  </defs>
  <rect width="{width}" height="{height}" fill="{bg}"/>
"""


def svg_close() -> str:
    return "</svg>\n"


def grid_defs(theme: dict[str, str], uid: str, width: int, height: int) -> str:
    g = theme["grid"]
    op = theme["grid_opacity"]
    return f"""
    <pattern id="{uid}-grid" x="0" y="0" width="20" height="20" patternUnits="userSpaceOnUse">
      <path d="M 20 0 L 0 0 0 20" fill="none" stroke="{g}" stroke-opacity="{op}" stroke-width="1"/>
    </pattern>
    <pattern id="{uid}-micro" x="0" y="0" width="5" height="5" patternUnits="userSpaceOnUse">
      <path d="M 5 0 L 0 0 0 5" fill="none" stroke="{g}" stroke-opacity="{op * 0.55:.4f}" stroke-width="0.5"/>
    </pattern>
    <linearGradient id="{uid}-fade" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{theme['accent']}" stop-opacity="0.0"/>
      <stop offset="50%" stop-color="{theme['accent']}" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="{theme['accent']}" stop-opacity="0.0"/>
    </linearGradient>
    <clipPath id="{uid}-clip">
      <rect x="0" y="0" width="{width}" height="{height}" rx="0"/>
    </clipPath>
    """


def frame_layer(theme: dict[str, str], uid: str, width: int, height: int, pad: int = 10, chamfer: int = 14) -> str:
    x, y, w, h = pad, pad, width - pad * 2, height - pad * 2
    outer = chamfer_path(x, y, w, h, chamfer)
    inner = chamfer_path(x + 6, y + 6, w - 12, h - 12, max(6, chamfer - 6))
    # corner ticks
    ticks = []
    for tx, ty, sx, sy in [
        (x + 18, y + 1, 1, 1),
        (x + w - 18, y + 1, -1, 1),
        (x + 18, y + h - 1, 1, -1),
        (x + w - 18, y + h - 1, -1, -1),
    ]:
        ticks.append(
            f'<path d="M {tx} {ty} l {8*sx} 0 M {tx - 8*sx + 8*sx} {ty} l 0 {8*sy}" '
            f'stroke="{theme["accent"]}" stroke-width="1" fill="none" opacity="0.8"/>'
        )
    # micro registration marks
    regs = f"""
    <g opacity="0.55">
      <path d="M {x+26} {y+18} h10 M {x+31} {y+13} v10" stroke="{theme['cyan']}" stroke-width="0.8"/>
      <path d="M {x+w-36} {y+h-18} h10 M {x+w-31} {y+h-23} v10" stroke="{theme['cyan']}" stroke-width="0.8"/>
    </g>
    """
    return f"""
    <g clip-path="url(#{uid}-clip)">
      <rect x="0" y="0" width="{width}" height="{height}" fill="{theme['bg']}"/>
      <rect x="0" y="0" width="{width}" height="{height}" fill="url(#{uid}-micro)" opacity="0.55"/>
      <rect x="0" y="0" width="{width}" height="{height}" fill="url(#{uid}-grid)"/>
      <path d="{outer}" fill="{theme['panel']}" stroke="{theme['border']}" stroke-width="1"/>
      <path d="{inner}" fill="none" stroke="{theme['border']}" stroke-width="0.8" opacity="0.7"/>
      {''.join(ticks)}
      {regs}
    </g>
    """


def scanline(width: int, height: int, theme: dict[str, str], uid: str, y0: int = 12, y1: int = None) -> str:
    if y1 is None:
        y1 = height - 12
    return f"""
    <g clip-path="url(#{uid}-clip)" opacity="{theme['scan_opacity']}">
      <rect x="0" y="{y0}" width="{width}" height="28" fill="url(#{uid}-scan-grad)">
        <animate attributeName="y" values="{y0};{y1-28};{y0}" dur="8s" repeatCount="indefinite"/>
      </rect>
    </g>
    """


def scan_defs(theme: dict[str, str], uid: str) -> str:
    c = theme["scanline"]
    return f"""
    <linearGradient id="{uid}-scan-grad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{c}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="{c}" stop-opacity="0"/>
    </linearGradient>
    """


def pulse_dot(cx: float, cy: float, theme: dict[str, str], color: str = None) -> str:
    color = color or theme["green"]
    return f"""
    <g>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="{color}" opacity="0.25">
        <animate attributeName="r" values="3.5;8;3.5" dur="2.4s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values="0.25;0;0.25" dur="2.4s" repeatCount="indefinite"/>
      </circle>
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.5" fill="{color}">
        <animate attributeName="opacity" values="1;0.35;1" dur="1.6s" repeatCount="indefinite"/>
      </circle>
    </g>
    """
def render_hero(theme: dict[str, str], stats: dict[str, Any]) -> str:
    w, h = 1200, 152
    uid = f"hero-{theme['name']}"
    ident = CONFIG["identity"]
    defs = grid_defs(theme, uid, w, h) + scan_defs(theme, uid)
    style = f"""
      .hero-name {{ font-size: 30px; font-weight: 700; fill: {theme['ink']}; }}
      .hero-role {{ font-size: 11px; fill: {theme['muted']}; }}
      .hero-tag  {{ font-size: 10px; fill: {theme['dim']}; }}
      .hero-meta {{ font-size: 10px; fill: {theme['muted']}; }}
      .hero-accent {{ fill: {theme['accent']}; }}
      .blink {{ animation: blink-{uid} 1s step-end infinite; }}
      @keyframes blink-{uid} {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    """
    # Decorative right-side telemetry block
    tx = 760
    telemetry_lines = [
        ("SYNC", stats["sync_display"]),
        ("HASH", stats["sync_hash"]),
        ("MODE", ident["focus"][:28]),
        ("NODE", "GITHUB / GRAPHQL+REST"),
    ]
    tel = []
    for i, (k, v) in enumerate(telemetry_lines):
        yy = 48 + i * 20
        tel.append(
            f'<text x="{tx}" y="{yy}" class="mono hero-tag" fill="{theme["dim"]}">{esc(k)}</text>'
            f'<text x="{tx+58}" y="{yy}" class="mono hero-meta num" fill="{theme["ink"]}">{esc(v)}</text>'
        )
    # signal ticks
    ticks = []
    for i in range(26):
        x = 760 + i * 14
        hgt = 6 + (i % 5) * 3
        op = 0.18 + (i % 4) * 0.12
        color = theme["accent"] if i % 7 == 0 else theme["border_strong"]
        ticks.append(f'<rect x="{x}" y="{132-hgt}" width="3" height="{hgt}" fill="{color}" opacity="{op:.2f}"/>')

    # left block
    name = ident["name"]
    role = ident["role"]
    tagline = ident["tagline"]
    callsign = ident["callsign"]
    status = stats.get("featured_metrics", {}).get("status", ident["status"])

    body = f"""
  {frame_layer(theme, uid, w, h, pad=10, chamfer=16)}
  {scanline(w, h, theme, uid, 14, h-14)}

  <!-- left identity block -->
  <g transform="translate(34,0)">
    <text x="0" y="40" class="mono hero-tag label" fill="{theme['accent']}">FIELD TELEMETRY / ITERATOR DOSSIER</text>
    <text x="0" y="78" class="mono hero-name title">{esc(name)}</text>
    <rect class="blink" x="{len(name)*18 + 6}" y="58" width="12" height="22" fill="{theme['accent']}" opacity="0.9"/>
    <text x="0" y="100" class="mono hero-role label">{esc(role)}</text>
    <text x="0" y="122" class="mono hero-tag">{esc(tagline)}</text>
  </g>

  <!-- vertical divider -->
  <line x1="730" y1="28" x2="730" y2="124" stroke="{theme['border']}" stroke-width="1"/>
  <line x1="730" y1="28" x2="730" y2="48" stroke="{theme['accent']}" stroke-width="1.5"/>
  <line x1="730" y1="104" x2="730" y2="124" stroke="{theme['accent']}" stroke-width="1.5"/>

  <!-- right telemetry block -->
  <g>
    <text x="{tx}" y="32" class="mono hero-tag label" fill="{theme['cyan']}">LIVE TELEMETRY</text>
    {''.join(tel)}
    {''.join(ticks)}
  </g>

  <!-- status node top-right -->
  <g transform="translate({w-210}, 28)">
    <rect x="0" y="0" width="176" height="28" rx="0" fill="none" stroke="{theme['border']}" stroke-width="1"/>
    <rect x="1" y="1" width="28" height="26" fill="{theme['accent']}" opacity="0.12"/>
    {pulse_dot(15, 14, theme, theme['green'])}
    <text x="36" y="18" class="mono hero-meta label" fill="{theme['ink']}">{esc(status)}</text>
  </g>

  <!-- bottom micro labels -->
  <text x="34" y="{h-16}" class="mono hero-tag" fill="{theme['dim']}">CALLSIGN: {esc(callsign)}</text>
  <text x="{w-250}" y="{h-16}" class="mono hero-tag num" fill="{theme['dim']}">BUILD: SVG/SMIL :: GITHUB-SAFE</text>

  <!-- accent sweep -->
  <rect x="34" y="{h-24}" width="420" height="1" fill="url(#{uid}-fade)" opacity="0.8">
    <animate attributeName="opacity" values="0.25;0.9;0.25" dur="4s" repeatCount="indefinite"/>
  </rect>
"""
    return svg_open(w, h, theme["bg"], defs, style) + body + svg_close()


def render_socials(theme: dict[str, str], stats: dict[str, Any]) -> str:
    # Render a single wide row containing 4 clickable slices separated by gaps.
    # Each slice is also exported individually? We'll render as one 1200x44 asset for README.
    w, h = 1200, 44
    uid = f"socials-{theme['name']}"
    defs = grid_defs(theme, uid, w, h)
    style = f"""
      .s-label {{ font-size: 10px; fill: {theme['muted']}; letter-spacing: 1.4px; }}
      .s-handle {{ font-size: 10px; fill: {theme['ink']}; }}
      .s-arrow {{ font-size: 10px; fill: {theme['accent']}; }}
      .s-box:hover .s-frame {{ stroke: {theme['accent']}; }}
    """
    links = CONFIG["links"]
    items = [links["github"], links["linkedin"], links["email"], links["portfolio"]]
    gap = 10
    card_w = (w - 20 - gap * (len(items) - 1)) / len(items)
    x0 = 10
    cards = []
    for i, item in enumerate(items):
        x = x0 + i * (card_w + gap)
        y = 6
        cw = card_w
        ch = h - 12
        path = chamfer_path(x, y, cw, ch, 8)
        label = item["label"]
        handle = item["handle"]
        url = item["url"]
        cards.append(f"""
    <a href="{esc(url)}" target="_blank" rel="noopener noreferrer">
      <g class="s-box">
        <path class="s-frame" d="{path}" fill="{theme['panel']}" stroke="{theme['border']}" stroke-width="1"/>
        <path d="{chamfer_path(x+4, y+4, 18, ch-8, 4)}" fill="{theme['accent']}" opacity="0.10"/>
        <text x="{x+12:.1f}" y="{y+22:.1f}" class="mono s-arrow">></text>
        <text x="{x+32:.1f}" y="{y+22:.1f}" class="mono s-label">{esc(label)}</text>
        <text x="{x+120:.1f}" y="{y+22:.1f}" class="mono s-handle num">{esc(handle)}</text>
        <rect x="{x+cw-28:.1f}" y="{y+14:.1f}" width="14" height="2" fill="{theme['accent']}" opacity="0.8"/>
        <rect x="{x+cw-28:.1f}" y="{y+19:.1f}" width="9" height="2" fill="{theme['border_strong']}" opacity="0.7"/>
      </g>
    </a>""")
    body = f"""
  {frame_layer(theme, uid, w, h, pad=2, chamfer=8)}
  {''.join(cards)}
  <text x="{w-120}" y="{h-4}" class="mono" font-size="7" fill="{theme['dim']}" opacity="0.7">LINK-MATRIX / LIVE</text>
"""
    # Override frame to be minimal for this strip
    minimal = f"""
  <defs>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace; }}
      .s-label {{ font-size: 10px; fill: {theme['muted']}; letter-spacing: 1.4px; }}
      .s-handle {{ font-size: 10px; fill: {theme['ink']}; }}
      .s-arrow {{ font-size: 10px; fill: {theme['accent']}; }}
    </style>
  </defs>
  <rect width="{w}" height="{h}" fill="{theme['bg']}"/>
  {''.join(cards)}
"""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Social links">' + minimal + svg_close()
def render_bento(theme: dict[str, str], stats: dict[str, Any]) -> str:
    w, h = 1200, 210
    uid = f"bento-{theme['name']}"
    ident = CONFIG["identity"]
    defs = grid_defs(theme, uid, w, h) + scan_defs(theme, uid)
    style = f"""
      .b-label {{ font-size: 9px; fill: {theme['dim']}; letter-spacing: 1.4px; }}
      .b-value {{ font-size: 12px; fill: {theme['ink']}; }}
      .b-title {{ font-size: 11px; fill: {theme['accent']}; letter-spacing: 1.6px; }}
      .b-big {{ font-size: 15px; fill: {theme['ink']}; }}
      .b-muted {{ font-size: 10px; fill: {theme['muted']}; }}
    """
    pad = 10
    gap = 10
    inner_x = pad
    inner_y = pad
    inner_w = w - pad * 2
    inner_h = h - pad * 2
    # two columns
    left_w = int(inner_w * 0.46)
    right_w = inner_w - left_w - gap
    left_x = inner_x
    right_x = left_x + left_w + gap
    panel_y = inner_y
    panel_h = inner_h

    # Left panel: focus/status readout
    focus = stats.get("featured_metrics", {}).get("focus", ident["focus"])
    status = stats.get("featured_metrics", {}).get("status", ident["status"])
    mode = stats.get("featured_metrics", {}).get("mode", "FIELD-TELEMETRY")
    totals = stats["totals"]
    lines = [
        ("FOCUS", focus),
        ("STATUS", status),
        ("MODE", mode),
        ("REPOS", f"{totals['public_repos']} PUBLIC / {totals['contributed_repos']} CONTRIBUTED"),
        ("FOLLOWERS", f"{totals['followers']}"),
        ("AVAILABILITY", ident["availability"]),
    ]
    left_rows = []
    for i, (k, v) in enumerate(lines):
        yy = panel_y + 52 + i * 24
        left_rows.append(
            f'<text x="{left_x+24}" y="{yy}" class="mono b-label">{esc(k)}</text>'
            f'<text x="{left_x+150}" y="{yy}" class="mono b-value num">{esc(v)}</text>'
        )
    # animated underline marker
    left_rows.append(
        f'<rect x="{left_x+150}" y="{panel_y+52 + 2*24 + 6}" width="140" height="1" fill="{theme["accent"]}" opacity="0.35">'
        f'<animate attributeName="width" values="40;140;40" dur="4s" repeatCount="indefinite"/></rect>'
    )

    # Right panel: stack matrix + language bars
    stack = CONFIG["stack_matrix"]
    chips = []
    chip_x = right_x + 24
    chip_y = panel_y + 46
    cx = chip_x
    cy = chip_y
    for i, name in enumerate(stack):
        tw = 10 + len(name) * 7.2
        if cx + tw > right_x + right_w - 20:
            cx = chip_x
            cy += 26
        chips.append(
            f'<g>'
            f'<rect x="{cx:.1f}" y="{cy-14:.1f}" width="{tw:.1f}" height="20" fill="{theme["panel_alt"]}" stroke="{theme["border"]}" stroke-width="0.8"/>'
            f'<text x="{cx+6:.1f}" y="{cy:.1f}" class="mono" font-size="9" fill="{theme["ink"]}" letter-spacing="0.8">{esc(name)}</text>'
            f'</g>'
        )
        cx += tw + 8

    # Language bars below chips
    langs = stats.get("top_languages", [])[:5]
    bar_x = right_x + 24
    bar_y = cy + 30
    bar_w = right_w - 180
    bars = []
    for i, lang in enumerate(langs):
        yy = bar_y + i * 18
        pct = clamp(float(lang.get("percent", 0)), 0, 100)
        fill_w = bar_w * pct / 100.0
        lname = lang.get("name", "")
        color = lang.get("color") or theme["accent"]
        # use theme accent/cyan mix for cohesion but keep hint of identity via opacity
        bar_color = theme["accent"] if i == 0 else (theme["cyan"] if i == 1 else theme["border_strong"])
        bars.append(
            f'<text x="{bar_x}" y="{yy}" class="mono" font-size="9" fill="{theme["muted"]}">{esc(lname)}</text>'
            f'<rect x="{bar_x+90}" y="{yy-8}" width="{bar_w:.1f}" height="6" fill="{theme["bar_track"]}" />'
            f'<rect x="{bar_x+90}" y="{yy-8}" width="{max(2, fill_w):.1f}" height="6" fill="{bar_color}" opacity="0.9">'
            f'<animate attributeName="opacity" values="0.55;0.95;0.55" dur="{3 + i*0.3:.1f}s" repeatCount="indefinite"/></rect>'
            f'<text x="{bar_x+100+bar_w:.1f}" y="{yy}" class="mono num" font-size="9" fill="{theme["ink"]}">{pct:4.1f}%</text>'
        )

    # top header line
    header = f"""
    <text x="{left_x+24}" y="{panel_y+28}" class="mono b-title">CORE READOUT</text>
    <text x="{right_x+24}" y="{panel_y+28}" class="mono b-title">STACK / LANGUAGE MATRIX</text>
    """

    body = f"""
  {frame_layer(theme, uid, w, h, pad=10, chamfer=14)}
  <g>
    <path d="{inner_panel(left_x, panel_y, left_w, panel_h, 12)}" fill="{theme['panel']}" stroke="{theme['border']}" stroke-width="1"/>
    <path d="{inner_panel(right_x, panel_y, right_w, panel_h, 12)}" fill="{theme['panel']}" stroke="{theme['border']}" stroke-width="1"/>
    <!-- left accent rail -->
    <rect x="{left_x+10}" y="{panel_y+18}" width="3" height="{panel_h-36}" fill="{theme['accent']}" opacity="0.18"/>
    <rect x="{left_x+10}" y="{panel_y+18}" width="3" height="38" fill="{theme['accent']}" opacity="0.85">
      <animate attributeName="y" values="{panel_y+18};{panel_y+panel_h-56};{panel_y+18}" dur="5s" repeatCount="indefinite"/>
    </rect>
    <!-- right accent rail -->
    <rect x="{right_x+10}" y="{panel_y+18}" width="3" height="{panel_h-36}" fill="{theme['cyan']}" opacity="0.14"/>
    {header}
    {pulse_dot(left_x + left_w - 24, panel_y + 24, theme, theme['green'])}
    <text x="{left_x + left_w - 96}" y="{panel_y+28}" class="mono b-label">LIVE NODE</text>
    {''.join(left_rows)}
    {''.join(chips)}
    <text x="{bar_x}" y="{bar_y-18}" class="mono b-label">LANGUAGE WEIGHT / REPO SIGNAL</text>
    {''.join(bars)}
  </g>
"""
    return svg_open(w, h, theme["bg"], defs, style) + body + svg_close()
def render_project(theme: dict[str, str], project: dict[str, Any], index: int) -> str:
    w, h = 590, 168
    uid = f"project-{index}-{theme['name']}"
    defs = grid_defs(theme, uid, w, h) + scan_defs(theme, uid)
    style = f"""
      .p-id {{ font-size: 9px; fill: {theme['accent']}; letter-spacing: 1.5px; }}
      .p-title {{ font-size: 20px; fill: {theme['ink']}; font-weight: 700; letter-spacing: 1px; }}
      .p-scope {{ font-size: 10px; fill: {theme['muted']}; }}
      .p-tag {{ font-size: 9px; fill: {theme['ink']}; letter-spacing: 0.8px; }}
      .p-meta {{ font-size: 9px; fill: {theme['dim']}; }}
    """
    title = project.get("title", "UNTITLED")
    scope = project.get("scope", "")
    pid = project.get("id", f"PRJ-0{index}")
    tags = project.get("stack", [])[:4]
    signal = clamp(float(project.get("signal", 0.5)), 0.05, 1.0)

    # tags
    tag_elems = []
    tx = 28
    ty = 126
    for t in tags:
        tw = 12 + len(str(t)) * 6.5
        tag_elems.append(
            f'<rect x="{tx:.1f}" y="{ty-13:.1f}" width="{tw:.1f}" height="18" fill="{theme["panel_alt"]}" stroke="{theme["border"]}" stroke-width="0.8"/>'
            f'<text x="{tx+6:.1f}" y="{ty:.1f}" class="mono p-tag">{esc(t)}</text>'
        )
        tx += tw + 8

    # signal bar (animated)
    bar_x, bar_y, bar_w, bar_h = 360, 118, 190, 8
    fill_w = bar_w * signal
    # tick marks over bar
    ticks = []
    for i in range(20):
        xx = bar_x + i * (bar_w / 19)
        ticks.append(f'<line x1="{xx:.1f}" y1="{bar_y+bar_h+3}" x2="{xx:.1f}" y2="{bar_y+bar_h+7}" stroke="{theme["border"]}" stroke-width="0.7" opacity="0.7"/>')
    # animated pulse overlay
    pulse = f"""
      <rect x="{bar_x}" y="{bar_y}" width="{fill_w:.1f}" height="{bar_h}" fill="{theme['accent']}" opacity="0.85"/>
      <rect x="{bar_x}" y="{bar_y}" width="40" height="{bar_h}" fill="{theme['accent2']}" opacity="0.55">
        <animate attributeName="x" values="{bar_x};{bar_x + max(0, fill_w-40):.1f};{bar_x}" dur="2.8s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values="0.1;0.55;0.1" dur="2.8s" repeatCount="indefinite"/>
      </rect>
    """

    # corner reticles
    ret = f"""
    <g stroke="{theme['cyan']}" stroke-width="0.9" fill="none" opacity="0.8">
      <path d="M 24 38 h10 M 24 38 v10" />
      <path d="M {w-24} 38 h-10 M {w-24} 38 v10" />
      <path d="M 24 {h-24} h10 M 24 {h-24} v-10" />
      <path d="M {w-24} {h-24} h-10 M {w-24} {h-24} v-10" />
    </g>
    """

    body = f"""
  {frame_layer(theme, uid, w, h, pad=8, chamfer=12)}
  {scanline(w, h, theme, uid, 12, h-12)}
  <g>
    {ret}
    <text x="28" y="36" class="mono p-id">{esc(pid)} / DEPLOYED</text>
    <text x="{w-120}" y="36" class="mono p-meta num">SIG {int(signal*100):02d}%</text>
    <text x="28" y="72" class="mono p-title">{esc(title)}</text>
    <text x="28" y="94" class="mono p-scope">{esc(scope)}</text>

    <!-- signal block -->
    <text x="{bar_x}" y="110" class="mono p-meta label">SIGNAL INTEGRITY</text>
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{theme['bar_track']}"/>
    {pulse}
    {''.join(ticks)}
    <text x="{bar_x + bar_w - 28}" y="142" class="mono p-meta num" fill="{theme['ink']}">{int(signal*100)}%</text>

    <!-- tags -->
    {''.join(tag_elems)}

    <!-- decorative node -->
    <circle cx="{w-34}" cy="{h-30}" r="10" fill="none" stroke="{theme['border']}" stroke-width="1"/>
    <circle cx="{w-34}" cy="{h-30}" r="3" fill="{theme['accent']}" opacity="0.85">
      <animate attributeName="opacity" values="0.3;1;0.3" dur="2s" repeatCount="indefinite"/>
    </circle>
    <g>
      <path d="M {w-34-16} {h-30} h6 M {w-34+10} {h-30} h6 M {w-34} {h-30-16} v6 M {w-34} {h-30+10} v6" stroke="{theme['border_strong']}" stroke-width="0.8"/>
      <animateTransform attributeName="transform" type="rotate" from="0 {w-34} {h-30}" to="360 {w-34} {h-30}" dur="18s" repeatCount="indefinite"/>
    </g>
  </g>
"""
    return svg_open(w, h, theme["bg"], defs, style) + body + svg_close()
def sparkline_points(values: list[int], x: float, y: float, w: float, h: float) -> str:
    if not values:
        values = [0]
    m = max(values) or 1
    n = len(values)
    if n == 1:
        return f"{x:.1f},{y+h:.1f}"
    step = w / (n - 1)
    pts = []
    for i, v in enumerate(values):
        px = x + i * step
        py = y + h - (v / m) * h
        pts.append(f"{px:.1f},{py:.1f}")
    return " ".join(pts)


def sparkline_area(values: list[int], x: float, y: float, w: float, h: float) -> str:
    pts = sparkline_points(values, x, y, w, h)
    if not values:
        return ""
    n = len(values)
    step = w / max(1, n - 1)
    x_last = x + (n - 1) * step
    return f"{pts} {x_last:.1f},{y+h:.1f} {x:.1f},{y+h:.1f}"


def render_telemetry(theme: dict[str, str], stats: dict[str, Any]) -> str:
    w, h = 1200, 150
    uid = f"telemetry-{theme['name']}"
    defs = grid_defs(theme, uid, w, h) + scan_defs(theme, uid)
    style = f"""
      .t-label {{ font-size: 9px; fill: {theme['dim']}; letter-spacing: 1.3px; }}
      .t-value {{ font-size: 24px; fill: {theme['ink']}; font-weight: 700; }}
      .t-sub {{ font-size: 9px; fill: {theme['muted']}; }}
      .t-title {{ font-size: 11px; fill: {theme['accent']}; letter-spacing: 1.6px; }}
    """
    totals = stats["totals"]
    streak = stats["streak"]
    series = stats["activity"]["last_30_days"]
    peak = stats["activity"]["peak_day_commits"]

    # metric cards
    metrics = [
        ("COMMITS", fmt_int(totals["commits"]), "TOTAL SIGNAL"),
        ("STREAK", f"{streak['current']}D", f"LONGEST {streak['longest']}D"),
        ("PRS / REV", f"{fmt_int(totals['pull_requests'])}/{fmt_int(totals['reviews'])}", "MERGE DISCIPLINE"),
        ("ISSUES", fmt_int(totals["issues"]), "TRACKED NODES"),
        ("STARS", fmt_int(totals["stars"]), "REPO SIGNAL"),
    ]
    card_x = 24
    card_y = 44
    card_h = 74
    gap = 10
    cards_total_w = 760
    card_w = (cards_total_w - gap * (len(metrics) - 1)) / len(metrics)
    cards = []
    for i, (label, value, sub) in enumerate(metrics):
        x = card_x + i * (card_w + gap)
        path = inner_panel(x, card_y, card_w, card_h, 8)
        accent = theme["accent"] if i == 0 else (theme["cyan"] if i == 2 else theme["border_strong"])
        cards.append(f"""
    <g>
      <path d="{path}" fill="{theme['panel']}" stroke="{theme['border']}" stroke-width="1"/>
      <rect x="{x+10:.1f}" y="{card_y+10:.1f}" width="22" height="2" fill="{accent}" opacity="0.9"/>
      <text x="{x+12:.1f}" y="{card_y+28:.1f}" class="mono t-label">{esc(label)}</text>
      <text x="{x+12:.1f}" y="{card_y+54:.1f}" class="mono t-value num">{esc(value)}</text>
      <text x="{x+12:.1f}" y="{card_y+68:.1f}" class="mono t-sub">{esc(sub)}</text>
    </g>""")

    # sparkline panel
    sx = 810
    sy = 44
    sw = 366
    sh = 74
    sp_x = sx + 16
    sp_y = sy + 24
    sp_w = 250
    sp_h = 34
    pts = sparkline_points(series, sp_x, sp_y, sp_w, sp_h)
    area = sparkline_area(series, sp_x, sp_y, sp_w, sp_h)
    # baseline grid
    grid_lines = []
    for i in range(4):
        gy = sp_y + i * (sp_h / 3)
        grid_lines.append(f'<line x1="{sp_x}" y1="{gy:.1f}" x2="{sp_x+sp_w}" y2="{gy:.1f}" stroke="{theme["border"]}" stroke-width="0.6" opacity="0.6"/>')
    # bars under spark for cadence
    bars = []
    bw = sp_w / 30.0
    m = max(series) or 1
    for i, v in enumerate(series):
        bx = sp_x + i * bw + 1
        bh = max(1, (v / m) * 10)
        bars.append(f'<rect x="{bx:.1f}" y="{sp_y+sp_h + 6 - bh:.1f}" width="{max(1,bw-2):.1f}" height="{bh:.1f}" fill="{theme["cyan"]}" opacity="0.25"/>')

    # last point pulse
    last_x = sp_x + sp_w
    last_y = sp_y + sp_h - ((series[-1] / (max(series) or 1)) * sp_h)

    body = f"""
  {frame_layer(theme, uid, w, h, pad=10, chamfer=14)}
  <g>
    <text x="24" y="32" class="mono t-title">LIVE TELEMETRY / GITHUB SIGNALS</text>
    <text x="430" y="32" class="mono t-sub num" fill="{theme['dim']}">SYNCED {esc(stats['sync_display'])}  //  HASH {esc(stats['sync_hash'])}</text>
    {''.join(cards)}

    <!-- activity sparkline -->
    <path d="{inner_panel(sx, sy, sw, sh, 8)}" fill="{theme['panel']}" stroke="{theme['border']}" stroke-width="1"/>
    <text x="{sx+16}" y="{sy+18}" class="mono t-label">30-DAY COMMIT CADENCE</text>
    <text x="{sx+sw-70}" y="{sy+18}" class="mono t-sub num" fill="{theme['muted']}">PEAK {peak}</text>
    {''.join(grid_lines)}
    <polygon points="{area}" fill="{theme['accent']}" opacity="0.08"/>
    <polyline points="{pts}" fill="none" stroke="{theme['accent']}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    {''.join(bars)}
    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.5" fill="{theme['accent']}">
      <animate attributeName="r" values="2.5;4;2.5" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="{sp_x+sp_w+10}" y="{sp_y+10}" class="mono t-sub num" fill="{theme['ink']}">{series[-1]}</text>
    <text x="{sp_x+sp_w+10}" y="{sp_y+22}" class="mono t-sub" fill="{theme['dim']}">LAST</text>
  </g>
"""
    return svg_open(w, h, theme["bg"], defs, style) + body + svg_close()
def render_footer(theme: dict[str, str], stats: dict[str, Any]) -> str:
    w, h = 1200, 56
    uid = f"footer-{theme['name']}"
    defs = grid_defs(theme, uid, w, h)
    style = f"""
      .f-label {{ font-size: 9px; fill: {theme['dim']}; letter-spacing: 1.4px; }}
      .f-sig {{ font-size: 9px; fill: {theme['muted']}; }}
      @keyframes wave-{uid} {{
        0%   {{ transform: translateX(0px); }}
        100% {{ transform: translateX(-240px); }}
      }}
      .wave-group {{ animation: wave-{uid} 6s linear infinite; }}
    """
    # Build a looping waveform polyline (two cycles so translateX loops cleanly)
    mid = 28
    amp = 8
    seg = 240  # one cycle width
    # Create points for two cycles across 1440px
    points = []
    total_w = w + seg
    step = 8
    for i in range(0, total_w // step + 1):
        x = i * step
        # mix sine-like triangle/square feel using deterministic formula
        phase = (x % seg) / seg
        # waveform: sharp cyber pulse
        if phase < 0.1:
            y = mid
        elif phase < 0.2:
            y = mid - amp
        elif phase < 0.3:
            y = mid - amp
        elif phase < 0.4:
            y = mid
        elif phase < 0.5:
            y = mid + amp * 0.6
        elif phase < 0.6:
            y = mid
        elif phase < 0.75:
            y = mid - amp * 0.4
        else:
            y = mid
        points.append(f"{x:.1f},{y:.1f}")
    poly = " ".join(points)

    body = f"""
  <defs>
    <style>
      .mono {{ font-family: ui-monospace, 'SFMono-Regular', 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace; }}
      {style}
    </style>
    <clipPath id="{uid}-clip"><rect x="0" y="0" width="{w}" height="{h}"/></clipPath>
  </defs>
  <rect width="{w}" height="{h}" fill="{theme['bg']}"/>
  <g clip-path="url(#{uid}-clip)">
    <line x1="20" y1="10" x2="{w-20}" y2="10" stroke="{theme['border']}" stroke-width="1"/>
    <line x1="20" y1="10" x2="180" y2="10" stroke="{theme['accent']}" stroke-width="1.2" opacity="0.8"/>
    <line x1="{w-180}" y1="10" x2="{w-20}" y2="10" stroke="{theme['accent']}" stroke-width="1.2" opacity="0.8"/>

    <!-- waveform -->
    <g class="wave-group">
      <polyline points="{poly}" fill="none" stroke="{theme['accent']}" stroke-width="1.2" opacity="0.35"/>
      <polyline points="{poly}" fill="none" stroke="{theme['cyan']}" stroke-width="0.8" opacity="0.18" transform="translate(0,3)"/>
    </g>

    <!-- labels -->
    <text x="24" y="48" class="mono f-label">END OF DOSSIER // HVLLVIX</text>
    <text x="{w/2 - 70}" y="48" class="mono f-sig" text-anchor="middle" fill="{theme['dim']}">DETERMINISTIC SYSTEMS / LIVE TELEMETRY</text>
    <text x="{w-24}" y="48" class="mono f-label" text-anchor="end" fill="{theme['dim']}">SYNC {esc(stats['sync_display'])}</text>

    <!-- end markers -->
    <rect x="{w/2 - 2}" y="6" width="4" height="8" fill="{theme['accent']}" opacity="0.7"/>
  </g>
"""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Footer waveform">' + body + svg_close()


def write_svg(name: str, content: str) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / name
    path.write_text(content, encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}")


def refresh_stats_from_github(login: str, token: str) -> dict[str, Any]:
    stats = fetch_github_stats(login, token)
    if not stats:
        # keep existing stats if fetch fails
        stats = load_stats()
        stats["fetched_at"] = iso_utc_now()
        print("warning: live fetch failed; keeping existing stats.json values")
    else:
        print(f"fetched live stats for {login}")
    stats = normalize_stats(stats)
    STATS_PATH.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {STATS_PATH.relative_to(ROOT)}")
    return stats


def generate_all(stats: dict[str, Any] | None = None) -> None:
    stats = normalize_stats(stats or load_stats())
    for theme_name in ("light", "dark"):
        theme = CONFIG["themes"][theme_name]
        write_svg(f"hero-{theme_name}.svg", render_hero(theme, stats))
        write_svg(f"socials-{theme_name}.svg", render_socials(theme, stats))
        write_svg(f"bento-core-{theme_name}.svg", render_bento(theme, stats))
        for i, project in enumerate(CONFIG["projects"][:4], start=1):
            write_svg(f"project-{i}-{theme_name}.svg", render_project(theme, project, i))
        write_svg(f"telemetry-{theme_name}.svg", render_telemetry(theme, stats))
        write_svg(f"footer-{theme_name}.svg", render_footer(theme, stats))


if __name__ == "__main__":
    import argparse
    import os

    parser = argparse.ArgumentParser(description="Generate profile SVG assets.")
    parser.add_argument("--fetch", action="store_true", help="Fetch live GitHub stats before generating SVGs.")
    parser.add_argument("--login", default=os.environ.get("GITHUB_LOGIN") or os.environ.get("GITHUB_REPOSITORY_OWNER") or CONFIG["identity"]["handle"])
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "")
    args = parser.parse_args()

    if args.fetch:
        stats = refresh_stats_from_github(args.login, args.token)
        generate_all(stats)
    else:
        generate_all()



