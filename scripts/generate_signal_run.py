#!/usr/bin/env python3
"""Generate Signal Run animated SVG profile cards from GitHub GraphQL data."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"

GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    name
    followers {
      totalCount
    }
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
            weekday
          }
        }
      }
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      orderBy: { field: PUSHED_AT, direction: DESC }
    ) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        forkCount
        pushedAt
        primaryLanguage {
          name
          color
        }
        languages(first: 8, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

CELL_COLORS = {
    0: "#0f172a",
    1: "#0e445c",
    2: "#087f8c",
    3: "#06b6d4",
    4: "#22d3ee",
}


def fetch_github_data(username: str, token: str) -> dict[str, Any]:
    """Fetch contribution calendar and repository metadata via GitHub GraphQL API."""
    now = dt.datetime.now(dt.timezone.utc)
    from_dt = now - dt.timedelta(days=364)
    payload = {
        "query": GRAPHQL_QUERY,
        "variables": {
            "login": username,
            "from": from_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "to": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    }
    req = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "signal-run-readme-generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API HTTP {exc.code}: {detail}") from exc

    if "errors" in body:
        raise RuntimeError(f"GitHub GraphQL error: {body['errors']}")

    user = body.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{username}' not found")
    return normalize_user_data(user)


def normalize_user_data(user: dict[str, Any]) -> dict[str, Any]:
    """Transform raw GraphQL user response into clean rendering metrics."""
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"]

    lang_totals: dict[str, dict[str, Any]] = {}
    repos = []
    total_stars = 0

    for node in user["repositories"]["nodes"]:
        stars = node.get("stargazerCount", 0)
        total_stars += stars
        repos.append(
            {
                "name": node["name"],
                "description": node.get("description") or "",
                "stars": stars,
                "forks": node.get("forkCount", 0),
                "language": (node.get("primaryLanguage") or {}).get("name") or "Code",
                "languageColor": (node.get("primaryLanguage") or {}).get("color") or "#38bdf8",
            }
        )
        for edge in node.get("languages", {}).get("edges", []):
            lang_name = edge["node"]["name"]
            lang_color = edge["node"].get("color") or "#38bdf8"
            entry = lang_totals.setdefault(lang_name, {"name": lang_name, "color": lang_color, "size": 0})
            entry["size"] += edge["size"]

    total_lang_bytes = sum(item["size"] for item in lang_totals.values()) or 1
    languages = sorted(lang_totals.values(), key=lambda x: x["size"], reverse=True)[:6]
    for lang in languages:
        lang["pct"] = round((lang["size"] / total_lang_bytes) * 100, 1)

    repos_sorted = sorted(repos, key=lambda r: (r["stars"], r["forks"]), reverse=True)[:3]

    return {
        "login": user["login"],
        "name": user.get("name") or user["login"],
        "followers": user["followers"]["totalCount"],
        "repoCount": user["repositories"]["totalCount"],
        "totalStars": total_stars,
        "totalContributions": calendar["totalContributions"],
        "weeks": weeks,
        "languages": languages,
        "topRepos": repos_sorted,
        "updatedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def build_demo_data(username: str) -> dict[str, Any]:
    """Build deterministic preview data when running locally without a GitHub token."""
    today = dt.date.today()
    start = today - dt.timedelta(days=52 * 7 + today.weekday() + 1)
    weeks = []
    total = 0

    for w in range(53):
        days = []
        for d in range(7):
            current = start + dt.timedelta(days=w * 7 + d)
            if current > today:
                continue
            # Deterministic wave pattern mimicking realistic weekday backend commit cadence.
            score = (w * 7 + d * 3 + (w % 5)) % 11
            if d in (5, 6) and score < 7:
                count = 0
            elif score >= 9:
                count = 9
            elif score >= 6:
                count = 5
            elif score >= 3:
                count = 2
            else:
                count = 0

            if count == 0:
                level = "NONE"
            elif count <= 2:
                level = "FIRST_QUARTILE"
            elif count <= 4:
                level = "SECOND_QUARTILE"
            elif count <= 6:
                level = "THIRD_QUARTILE"
            else:
                level = "FOURTH_QUARTILE"

            total += count
            days.append(
                {
                    "date": current.isoformat(),
                    "contributionCount": count,
                    "contributionLevel": level,
                    "weekday": d,
                }
            )
        if days:
            weeks.append({"contributionDays": days})

    return {
        "login": username,
        "name": "Swaraj Jalkote",
        "followers": 24,
        "repoCount": 18,
        "totalStars": 12,
        "totalContributions": total,
        "weeks": weeks,
        "languages": [
            {"name": "Python", "color": "#3572A5", "size": 580, "pct": 58.0},
            {"name": "Kotlin", "color": "#A97BFF", "size": 160, "pct": 16.0},
            {"name": "Rust", "color": "#dea584", "size": 100, "pct": 10.0},
            {"name": "TypeScript", "color": "#3178c6", "size": 80, "pct": 8.0},
            {"name": "Shell", "color": "#89e051", "size": 50, "pct": 5.0},
            {"name": "Dockerfile", "color": "#384d54", "size": 30, "pct": 3.0},
        ],
        "topRepos": [
            {
                "name": "PinDrop",
                "description": "Bookmark texts, WhatsApp messages, images, videos & links in one place.",
                "stars": 5,
                "forks": 1,
                "language": "Kotlin",
                "languageColor": "#A97BFF",
            },
            {
                "name": "SwarajJalkote",
                "description": "Self-updating Signal Run GitHub profile README.",
                "stars": 4,
                "forks": 0,
                "language": "Python",
                "languageColor": "#3572A5",
            },
            {
                "name": "microservice-toolkit",
                "description": "High-throughput Python & FastAPI service templates.",
                "stars": 3,
                "forks": 1,
                "language": "Python",
                "languageColor": "#3572A5",
            },
        ],
        "updatedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def compute_streaks(weeks: list[dict[str, Any]]) -> tuple[int, int, int]:
    """Return (current_streak, best_streak, active_days)."""
    flat_days = [
        day for week in weeks for day in week.get("contributionDays", [])
    ]
    active_days = sum(1 for d in flat_days if d["contributionCount"] > 0)

    best = 0
    running = 0
    for day in flat_days:
        if day["contributionCount"] > 0:
            running += 1
            best = max(best, running)
        else:
            running = 0

    current = 0
    # Allow today to have 0 commits so far without breaking an active streak ending yesterday.
    reversed_days = list(reversed(flat_days))
    if reversed_days and reversed_days[0]["contributionCount"] == 0:
        reversed_days = reversed_days[1:]
    for day in reversed_days:
        if day["contributionCount"] > 0:
            current += 1
        else:
            break

    return current, best, active_days


def compute_flight_path(
    weeks: list[dict[str, Any]], origin_x: float, origin_y: float, pitch: float, cell: float
) -> tuple[str, tuple[float, float, int], tuple[float, float]]:
    """Build a smooth Bezier path across the busiest node in each week."""
    waypoints: list[tuple[float, float]] = []
    peak = (origin_x + cell / 2, origin_y + cell / 2, 0)
    latest = (origin_x + cell / 2, origin_y + cell / 2)

    for w_idx, week in enumerate(weeks[-53:]):
        days = week.get("contributionDays", [])
        if not days:
            continue
        best_day = max(days, key=lambda d: (d["contributionCount"], -d["weekday"]))
        cx = origin_x + w_idx * pitch + cell / 2
        cy = origin_y + best_day["weekday"] * pitch + cell / 2
        waypoints.append((cx, cy))

        for day in days:
            dx = origin_x + w_idx * pitch + cell / 2
            dy = origin_y + day["weekday"] * pitch + cell / 2
            if day["contributionCount"] > peak[2]:
                peak = (dx, dy, day["contributionCount"])
            if day["contributionCount"] > 0:
                latest = (dx, dy)

    if not waypoints:
        return f"M {origin_x:.1f} {origin_y:.1f}", peak, latest

    if len(waypoints) == 1:
        x0, y0 = waypoints[0]
        return f"M {x0:.1f} {y0:.1f}", peak, latest

    parts = [f"M {waypoints[0][0]:.1f} {waypoints[0][1]:.1f}"]
    for i in range(1, len(waypoints)):
        x_prev, y_prev = waypoints[i - 1]
        x_curr, y_curr = waypoints[i]
        mid_x = (x_prev + x_curr) / 2
        parts.append(
            f"C {mid_x:.1f} {y_prev:.1f}, {mid_x:.1f} {y_curr:.1f}, {x_curr:.1f} {y_curr:.1f}"
        )

    return " ".join(parts), peak, latest


def render_signal_run_svg(data: dict[str, Any]) -> str:
    """Render the Signal Run animated starship & contribution grid SVG."""
    weeks = data["weeks"][-53:]
    current_streak, best_streak, active_days = compute_streaks(weeks)

    origin_x = 42.0
    origin_y = 76.0
    cell = 11.0
    gap = 4.0
    pitch = cell + gap

    flight_path, peak_node, latest_node = compute_flight_path(weeks, origin_x, origin_y, pitch, cell)

    cells_svg: list[str] = []
    for w_idx, week in enumerate(weeks):
        for day in week.get("contributionDays", []):
            level = LEVEL_MAP.get(day["contributionLevel"], 0)
            x = origin_x + w_idx * pitch
            y = origin_y + day["weekday"] * pitch
            fill = CELL_COLORS[level]
            stroke = "#1e293b" if level == 0 else fill
            stroke_opacity = "0.7" if level == 0 else "0.45"
            glow_attr = ' filter="url(#cellGlow)"' if level >= 3 else ""
            cells_svg.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.0f}" height="{cell:.0f}" rx="2.5" '
                f'fill="{fill}" stroke="{stroke}" stroke-opacity="{stroke_opacity}" stroke-width="0.8"{glow_attr}/>'
            )

    top_langs = data["languages"][:3]
    chosen_langs: list[str] = []
    for lang in top_langs:
        token = f"{lang['name']} {lang['pct']:.0f}%"
        candidate = " · ".join(chosen_langs + [token])
        if len(candidate) <= 28 or not chosen_langs:
            chosen_langs.append(token)
    lang_summary = html.escape(" · ".join(chosen_langs) or "Python")
    login_esc = html.escape(data["login"])
    updated_esc = html.escape(data["updatedAt"])

    # Subtle decorative stars in the background sky.
    star_coords = [
        (65, 62, 1.0), (140, 58, 0.8), (235, 64, 1.2), (355, 59, 0.9),
        (480, 63, 1.1), (610, 58, 0.8), (745, 64, 1.2), (835, 60, 0.9),
        (28, 130, 0.9), (854, 145, 1.0), (54, 192, 0.8), (822, 190, 1.1),
    ]
    stars_svg = "\n    ".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="#7dd3fc" opacity="0.45"/>'
        for sx, sy, sr in star_coords
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="304" viewBox="0 0 880 304" role="img" aria-label="Signal Run profile flight grid for {login_esc}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050811"/>
      <stop offset="55%" stop-color="#0b1220"/>
      <stop offset="100%" stop-color="#091526"/>
    </linearGradient>
    <linearGradient id="trailGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0ea5e9" stop-opacity="0.15"/>
      <stop offset="55%" stop-color="#22d3ee" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#a855f7" stop-opacity="0.9"/>
    </linearGradient>
    <linearGradient id="hullGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#f8fafc"/>
    </linearGradient>
    <filter id="cellGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="1.6" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="shipGlow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="2.8" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="scanGrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#1e293b" stroke-width="0.6" stroke-opacity="0.32"/>
    </pattern>
  </defs>

  <!-- Chassis -->
  <rect x="1" y="1" width="878" height="302" rx="14" fill="url(#bgGrad)" stroke="#1e293b" stroke-width="1.5"/>
  <rect x="2" y="2" width="876" height="300" rx="13" fill="url(#scanGrid)"/>

  <!-- Corner HUD brackets -->
  <path d="M 16 26 L 16 14 L 34 14" fill="none" stroke="#22d3ee" stroke-width="1.6" stroke-opacity="0.8"/>
  <path d="M 846 14 L 864 14 L 864 26" fill="none" stroke="#22d3ee" stroke-width="1.6" stroke-opacity="0.8"/>
  <path d="M 16 278 L 16 290 L 34 290" fill="none" stroke="#22d3ee" stroke-width="1.6" stroke-opacity="0.5"/>
  <path d="M 846 290 L 864 290 L 864 278" fill="none" stroke="#22d3ee" stroke-width="1.6" stroke-opacity="0.5"/>

  <!-- Starfield -->
  <g>
    {stars_svg}
  </g>

  <!-- Top HUD Header -->
  <circle cx="32" cy="34" r="4" fill="#22d3ee">
    <animate attributeName="opacity" values="1;0.3;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <text x="45" y="38" fill="#e2e8f0" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="13" font-weight="700" letter-spacing="1.2">SIGNAL RUN // TELEMETRY GRID</text>
  <text x="315" y="38" fill="#64748b" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="11.5">PILOT: @{login_esc}</text>

  <g font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="11">
    <rect x="602" y="22" width="114" height="23" rx="6" fill="#0f172a" stroke="#1e293b"/>
    <text x="659" y="37" text-anchor="middle" fill="#38bdf8" font-weight="600">{data["totalContributions"]} SIGNALS</text>

    <rect x="724" y="22" width="128" height="23" rx="6" fill="#0f172a" stroke="#1e293b"/>
    <text x="788" y="37" text-anchor="middle" fill="#a855f7" font-weight="600">{data["repoCount"]} REPOS · {data["totalStars"]}★</text>
  </g>

  <line x1="24" y1="53" x2="856" y2="53" stroke="#1e293b" stroke-width="1"/>

  <!-- 53-week Contribution Grid -->
  <g>
    {"".join(cells_svg)}
  </g>

  <!-- Flight Trajectory -->
  <path d="{flight_path}" fill="none" stroke="url(#trailGrad)" stroke-width="1.8" stroke-linecap="round" stroke-dasharray="5 5">
    <animate attributeName="stroke-dashoffset" values="0;-20" dur="1.6s" repeatCount="indefinite"/>
  </path>

  <!-- Peak Signal Beacon -->
  <g>
    <circle cx="{peak_node[0]:.1f}" cy="{peak_node[1]:.1f}" r="5" fill="none" stroke="#a855f7" stroke-width="1.4">
      <animate attributeName="r" values="4;12;4" dur="2.8s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.9;0;0.9" dur="2.8s" repeatCount="indefinite"/>
    </circle>
    <circle cx="{latest_node[0]:.1f}" cy="{latest_node[1]:.1f}" r="3.2" fill="#34d399">
      <animate attributeName="opacity" values="1;0.4;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
  </g>

  <!-- Animated Interceptor Ship -->
  <g filter="url(#shipGlow)">
    <!-- Thruster exhaust -->
    <polygon points="-14,0 -6,-2.6 -6,2.6" fill="#f43f5e">
      <animate attributeName="points" values="-15,0 -6,-2.6 -6,2.6;-19,0 -6,-3.2 -6,3.2;-15,0 -6,-2.6 -6,2.6" dur="0.28s" repeatCount="indefinite"/>
    </polygon>
    <!-- Wings + Hull -->
    <polygon points="-7,-6.5 2,-2 9,0 2,2 -7,6.5 -4,0" fill="url(#hullGrad)" stroke="#0ea5e9" stroke-width="0.7"/>
    <!-- Cockpit -->
    <ellipse cx="2.2" cy="0" rx="2.6" ry="1.3" fill="#0284c7"/>
    <animateMotion path="{flight_path}" dur="14s" repeatCount="indefinite" rotate="auto"/>
  </g>

  <!-- Grid Legend -->
  <g font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10" fill="#64748b">
    <text x="42" y="196">SECTOR: -52W</text>
    <text x="440" y="196" text-anchor="middle" fill="#475569">ACTIVE FLIGHT VECTOR ACROSS COMMIT MATRIX</text>
    <text x="720" y="196">LOW</text>
    <rect x="746" y="188" width="9" height="9" rx="2" fill="#0f172a" stroke="#1e293b"/>
    <rect x="758" y="188" width="9" height="9" rx="2" fill="#0e445c"/>
    <rect x="770" y="188" width="9" height="9" rx="2" fill="#087f8c"/>
    <rect x="782" y="188" width="9" height="9" rx="2" fill="#06b6d4"/>
    <rect x="794" y="188" width="9" height="9" rx="2" fill="#22d3ee"/>
    <text x="808" y="196">PEAK</text>
  </g>

  <!-- Bottom Telemetry Cards -->
  <g transform="translate(24, 212)">
    <rect x="0" y="0" width="194" height="68" rx="8" fill="#0b1324" stroke="#1e293b"/>
    <text x="14" y="20" fill="#64748b" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10" letter-spacing="0.8">ANNUAL OUTPUT</text>
    <text x="14" y="43" fill="#f8fafc" font-family="system-ui,-apple-system,sans-serif" font-size="20" font-weight="700">{data["totalContributions"]}</text>
    <text x="14" y="58" fill="#22d3ee" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10.5">{active_days} active flight days</text>

    <rect x="206" y="0" width="194" height="68" rx="8" fill="#0b1324" stroke="#1e293b"/>
    <text x="220" y="20" fill="#64748b" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10" letter-spacing="0.8">FLIGHT STREAK</text>
    <text x="220" y="43" fill="#f8fafc" font-family="system-ui,-apple-system,sans-serif" font-size="20" font-weight="700">{current_streak}d</text>
    <text x="220" y="58" fill="#a855f7" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10.5">Best streak: {best_streak} days</text>

    <rect x="412" y="0" width="234" height="68" rx="8" fill="#0b1324" stroke="#1e293b"/>
    <text x="426" y="20" fill="#64748b" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10" letter-spacing="0.8">PRIMARY THRUSTERS</text>
    <text x="426" y="42" fill="#e2e8f0" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="11.5" font-weight="600">{lang_summary}</text>
    <text x="426" y="58" fill="#34d399" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10.5">Backend · AWS · Microservices</text>

    <rect x="658" y="0" width="174" height="68" rx="8" fill="#0b1324" stroke="#1e293b"/>
    <text x="672" y="20" fill="#64748b" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="10" letter-spacing="0.8">TELEMETRY SYNC</text>
    <text x="672" y="42" fill="#34d399" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="12" font-weight="700">● ONLINE</text>
    <text x="672" y="58" fill="#64748b" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="9.5">{updated_esc}</text>
  </g>
</svg>
"""


def render_telemetry_svg(data: dict[str, Any]) -> str:
    """Render the language distribution and top repositories telemetry card."""
    languages = data["languages"]
    top_repos = data["topRepos"]

    bar_width = 376.0
    bar_x = 26.0
    bar_y = 54.0
    segments: list[str] = []
    cursor = bar_x
    for idx, lang in enumerate(languages):
        seg_w = (lang["pct"] / 100.0) * bar_width
        if idx == len(languages) - 1:
            seg_w = max(0.0, (bar_x + bar_width) - cursor)
        if seg_w <= 0:
            continue
        segments.append(
            f'<rect x="{cursor:.1f}" y="{bar_y:.1f}" width="{seg_w:.1f}" height="10" fill="{html.escape(lang["color"])}"/>'
        )
        cursor += seg_w

    legend_items: list[str] = []
    for idx, lang in enumerate(languages[:6]):
        col = idx % 2
        row = idx // 2
        lx = 26 + col * 195
        ly = 90 + row * 26
        lang_label = lang["name"][:12] + ("…" if len(lang["name"]) > 12 else "")
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{html.escape(lang["color"])}"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="#e2e8f0" font-family="\'SF Mono\',ui-monospace,monospace" font-size="11.5" font-weight="600">{html.escape(lang_label)}</text>'
            f'<text x="{lx + 165}" y="{ly}" text-anchor="end" fill="#94a3b8" font-family="\'SF Mono\',ui-monospace,monospace" font-size="11">{lang["pct"]:.1f}%</text>'
        )

    repo_cards: list[str] = []
    for idx, repo in enumerate(top_repos[:3]):
        ry = 48 + idx * 42
        repo_name = repo["name"][:28] + ("…" if len(repo["name"]) > 28 else "")
        desc = repo["description"][:44] + ("…" if len(repo["description"]) > 44 else "")
        repo_cards.append(
            f'<rect x="448" y="{ry}" width="406" height="35" rx="6" fill="#0b1324" stroke="#1e293b"/>'
            f'<circle cx="464" cy="{ry + 13}" r="4" fill="{html.escape(repo["languageColor"])}"/>'
            f'<text x="475" y="{ry + 17}" fill="#38bdf8" font-family="\'SF Mono\',ui-monospace,monospace" font-size="12" font-weight="700">{html.escape(repo_name)}</text>'
            f'<text x="840" y="{ry + 17}" text-anchor="end" fill="#94a3b8" font-family="\'SF Mono\',ui-monospace,monospace" font-size="10.5">★ {repo["stars"]}  ⑂ {repo["forks"]}</text>'
            f'<text x="460" y="{ry + 29}" fill="#64748b" font-family="system-ui,-apple-system,sans-serif" font-size="10">{html.escape(desc)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="186" viewBox="0 0 880 186" role="img" aria-label="Language and repository telemetry">
  <defs>
    <linearGradient id="cardBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050811"/>
      <stop offset="100%" stop-color="#0b1220"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="{bar_x:.0f}" y="{bar_y:.0f}" width="{bar_width:.0f}" height="10" rx="5"/>
    </clipPath>
  </defs>

  <rect x="1" y="1" width="878" height="184" rx="14" fill="url(#cardBg)" stroke="#1e293b" stroke-width="1.5"/>

  <!-- Left Panel: Languages -->
  <text x="26" y="32" fill="#e2e8f0" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="12" font-weight="700" letter-spacing="1">SYSTEMS // LANGUAGE TELEMETRY</text>
  <rect x="{bar_x:.0f}" y="{bar_y:.0f}" width="{bar_width:.0f}" height="10" rx="5" fill="#111a2e"/>
  <g clip-path="url(#barClip)">
    {"".join(segments)}
  </g>
  <g>
    {"".join(legend_items)}
  </g>

  <line x1="426" y1="22" x2="426" y2="164" stroke="#1e293b" stroke-width="1"/>

  <!-- Right Panel: Top Repos -->
  <text x="448" y="32" fill="#e2e8f0" font-family="'SF Mono','Fira Code',ui-monospace,monospace" font-size="12" font-weight="700" letter-spacing="1">ACTIVE PAYLOADS // TOP REPOS</text>
  <g>
    {"".join(repo_cards)}
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Signal Run SVG assets.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "SwarajJalkote"))
    parser.add_argument("--out-dir", default="assets")
    parser.add_argument("--demo", action="store_true", help="Force local demo data generation.")
    args = parser.parse_args()

    token = os.environ.get("METRICS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if args.demo or not token:
        data = build_demo_data(args.username)
        mode = "demo"
    else:
        data = fetch_github_data(args.username, token)
        mode = "live"

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "signal-run.svg").write_text(render_signal_run_svg(data), encoding="utf-8")
    (out_dir / "telemetry.svg").write_text(render_telemetry_svg(data), encoding="utf-8")
    print(f"Generated Signal Run SVGs ({mode} mode) in {out_dir}")


if __name__ == "__main__":
    main()
