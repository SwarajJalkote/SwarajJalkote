#!/usr/bin/env python3
"""Generate three animated dark-mode SVG profile cards from GitHub GraphQL data."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import os
import textwrap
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
    bio
    company
    location
    avatarUrl(size: 160)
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
        stargazerCount
        languages(first: 6, orderBy: { field: SIZE, direction: DESC }) {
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
    0: "#111827",
    1: "#14532d",
    2: "#16a34a",
    3: "#22c55e",
    4: "#4ade80",
}

DEFAULT_BIO = (
    "Backend & Distributed Systems Engineer building scalable microservices, "
    "APIs, and Python libraries."
)


def fetch_avatar_data_uri(avatar_url: str | None) -> str | None:
    """Download the GitHub avatar and encode as a data URI for camo-safe SVG embedding."""
    if not avatar_url:
        return None
    req = urllib.request.Request(
        avatar_url,
        headers={"User-Agent": "github-profile-card-generator"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            content_type = resp.headers.get_content_type() or "image/jpeg"
            raw = resp.read()
        encoded = base64.b64encode(raw).decode("ascii")
        return f"data:{content_type};base64,{encoded}"
    except Exception:
        return None


def fetch_github_data(username: str, token: str) -> dict[str, Any]:
    """Fetch contribution calendar and profile metadata via GitHub GraphQL API."""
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
            "User-Agent": "github-profile-card-generator",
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
    """Transform raw GraphQL user response into rendering metrics."""
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"]

    lang_totals: dict[str, dict[str, Any]] = {}
    total_stars = 0

    for node in user["repositories"]["nodes"]:
        total_stars += node.get("stargazerCount", 0)
        for edge in node.get("languages", {}).get("edges", []):
            lang_name = edge["node"]["name"]
            lang_color = edge["node"].get("color") or "#22d3ee"
            entry = lang_totals.setdefault(lang_name, {"name": lang_name, "color": lang_color, "size": 0})
            entry["size"] += edge["size"]

    languages = sorted(lang_totals.values(), key=lambda x: x["size"], reverse=True)[:4]
    avatar_data_uri = fetch_avatar_data_uri(user.get("avatarUrl"))

    return {
        "login": user["login"],
        "name": user.get("name") or user["login"],
        "bio": (user.get("bio") or "").strip() or DEFAULT_BIO,
        "company": (user.get("company") or "").strip(),
        "location": (user.get("location") or "").strip(),
        "avatarDataUri": avatar_data_uri,
        "followers": user["followers"]["totalCount"],
        "repoCount": user["repositories"]["totalCount"],
        "totalStars": total_stars,
        "totalContributions": calendar["totalContributions"],
        "weeks": weeks,
        "languages": languages,
        "year": dt.datetime.now(dt.timezone.utc).year,
    }


def build_demo_data(username: str) -> dict[str, Any]:
    """Build deterministic local preview data when no GitHub token is present."""
    today = dt.date.today()
    start = today - dt.timedelta(days=51 * 7 + today.weekday())
    weeks = []
    total = 0

    for w in range(52):
        days = []
        for d in range(7):
            current = start + dt.timedelta(days=w * 7 + d)
            if current > today:
                continue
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
        "bio": DEFAULT_BIO,
        "company": "Backend & Cloud",
        "location": "India",
        "avatarDataUri": None,
        "followers": 24,
        "repoCount": 18,
        "totalStars": 12,
        "totalContributions": total,
        "weeks": weeks,
        "languages": [
            {"name": "Python", "color": "#3572A5", "size": 580},
            {"name": "Kotlin", "color": "#A97BFF", "size": 160},
            {"name": "Rust", "color": "#dea584", "size": 100},
            {"name": "TypeScript", "color": "#3178c6", "size": 80},
        ],
        "year": today.year,
    }


def compute_streaks(weeks: list[dict[str, Any]]) -> tuple[int, int]:
    """Return (current_streak, best_streak)."""
    flat_days = [day for week in weeks for day in week.get("contributionDays", [])]

    best = 0
    running = 0
    for day in flat_days:
        if day["contributionCount"] > 0:
            running += 1
            best = max(best, running)
        else:
            running = 0

    current = 0
    reversed_days = list(reversed(flat_days))
    if reversed_days and reversed_days[0]["contributionCount"] == 0:
        reversed_days = reversed_days[1:]
    for day in reversed_days:
        if day["contributionCount"] > 0:
            current += 1
        else:
            break

    return current, best


def format_compact(value: int) -> str:
    """Format large integer counters concisely (e.g. 64K, 1.2K)."""
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M".replace(".0M", "M")
    if value >= 1_000:
        return f"{value / 1_000:.1f}K".replace(".0K", "K")
    return f"{value:,}"


def avatar_markup(cx: int, cy: int, radius: int, clip_id: str, data_uri: str | None, initials: str) -> str:
    """Render circular avatar image if available, or clean monogram fallback."""
    if data_uri:
        size = radius * 2
        return (
            f'<clipPath id="{clip_id}"><circle cx="{cx}" cy="{cy}" r="{radius}"/></clipPath>'
            f'<image href="{data_uri}" x="{cx - radius}" y="{cy - radius}" '
            f'width="{size}" height="{size}" clip-path="url(#{clip_id})" preserveAspectRatio="xMidYMid slice"/>'
        )
    font_size = max(10, int(radius * 0.72))
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="#0f172a"/>'
        f'<text x="{cx}" y="{cy + font_size * 0.35:.1f}" text-anchor="middle" fill="#22d3ee" '
        f'font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',sans-serif" '
        f'font-size="{font_size}" font-weight="800">{html.escape(initials)}</text>'
    )


def render_flight_grid_svg(data: dict[str, Any]) -> str:
    """Render 880x420 animated pilot flight grid card."""
    weeks = data["weeks"][-52:]
    current_streak, _ = compute_streaks(weeks)

    origin_x = 32.0
    origin_y = 78.0
    cell = 14.6
    pitch = 16.2

    cells_svg: list[str] = []
    for w_idx, week in enumerate(weeks):
        delay = 0.74 + w_idx * 0.142
        for day in week.get("contributionDays", []):
            level = LEVEL_MAP.get(day["contributionLevel"], 0)
            x = origin_x + w_idx * pitch
            y = origin_y + day["weekday"] * pitch
            fill = CELL_COLORS[level]
            if level > 0:
                cells_svg.append(
                    f'<rect class="eat" style="animation-delay:{delay:.2f}s" '
                    f'x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3" fill="{fill}"/>'
                )
            else:
                cells_svg.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3" fill="{fill}"/>'
                )

    initials = "".join(part[0].upper() for part in data["name"].split()[:2]) or data["login"][:2].upper()
    ship_avatar = avatar_markup(0, 0, 13, "shipAvatarClip", data["avatarDataUri"], initials)

    streak_label = f"{current_streak} DAY" if current_streak == 1 else f"{current_streak} DAYS"
    cards = [
        ("LEVEL", str(data["year"])),
        ("STREAK", streak_label),
        ("STARS", format_compact(data["totalStars"])),
        ("FOLLOWERS", format_compact(data["followers"])),
    ]
    cards_svg: list[str] = []
    for idx, (label, val) in enumerate(cards):
        cx = 32 + idx * 206
        cards_svg.append(
            f'<rect x="{cx}" y="236" width="194" height="70" rx="12" fill="#0b1020" stroke="#1e293b"/>'
            f'<text x="{cx + 16}" y="264" fill="#64748b" font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" font-size="11" letter-spacing=".14em">{label}</text>'
            f'<text x="{cx + 16}" y="292" fill="#e2e8f0" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'Helvetica Neue\',sans-serif" font-size="24" font-weight="800">{html.escape(val)}</text>'
        )

    pills_svg: list[str] = []
    for idx, lang in enumerate(data["languages"][:4]):
        px = 120 + idx * 168
        color = html.escape(lang["color"])
        name = html.escape(lang["name"][:13] + ("…" if len(lang["name"]) > 13 else ""))
        delay = idx * 0.3
        pills_svg.append(
            f'<g class="pu" style="animation-delay:{delay:.1f}s">'
            f'<rect x="{px}" y="328" width="156" height="32" rx="16" fill="{color}" fill-opacity=".14" stroke="{color}" stroke-opacity=".85"/>'
            f'<circle cx="{px + 20}" cy="344" r="6" fill="{color}"/>'
            f'<text x="{px + 34}" y="348" fill="#e5e7eb" font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" font-size="12" font-weight="600">{name}</text>'
            f'</g>'
        )

    login_upper = html.escape(data["login"].upper())
    hi_score = f"{data['totalContributions']:,}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="420" viewBox="0 0 880 420" role="img" aria-label="Activity flight grid for {html.escape(data['login'])}">
  <defs>
    <style>
      @keyframes flyAcross {{
        0% {{ transform: translate(-45px, 134px); }}
        100% {{ transform: translate(925px, 134px); }}
      }}
      @keyframes eatCell {{
        0% {{ opacity: 1; }}
        2% {{ opacity: 1; filter: brightness(1.35); }}
        6% {{ opacity: 0.16; }}
        75% {{ opacity: 0.16; }}
        88% {{ opacity: 1; }}
        100% {{ opacity: 1; }}
      }}
      @keyframes pulsePill {{
        0%, 100% {{ opacity: 0.88; }}
        50% {{ opacity: 1; }}
      }}
      .ship {{
        animation: flyAcross 8.5s linear infinite;
      }}
      .eat {{
        animation: eatCell 8.5s linear infinite;
      }}
      .pu {{
        animation: pulsePill 2.8s ease-in-out infinite;
      }}
    </style>
    {ship_avatar.split('<image')[0] if '<clipPath' in ship_avatar else ''}
  </defs>

  <rect width="880" height="420" rx="18" fill="#05060f"/>

  <!-- Header -->
  <text x="32" y="44" fill="#22d3ee" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="13" font-weight="700" letter-spacing=".2em">FLIGHT DECK · @{login_upper}</text>
  <text x="848" y="44" text-anchor="end" fill="#facc15" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="13" font-weight="700" letter-spacing=".12em">HI-SCORE {hi_score}</text>

  <!-- 52x7 Contribution Grid -->
  <g>
    {"".join(cells_svg)}
  </g>

  <!-- Pilot Ship -->
  <g class="ship">
    <line x1="-56" y1="-5" x2="-24" y2="-5" stroke="#22d3ee" stroke-width="3" stroke-linecap="round" opacity=".7"/>
    <line x1="-62" y1="5" x2="-24" y2="5" stroke="#22d3ee" stroke-width="3" stroke-linecap="round" opacity=".7"/>
    <path d="M-26 0 L-8 -14 L18 0 L-8 14 Z" fill="#a855f7"/>
    <circle cx="0" cy="0" r="15" fill="#05060f" stroke="#22d3ee" stroke-width="2.5"/>
    {('<image' + ship_avatar.split('<image')[1]) if '<image' in ship_avatar else ship_avatar}
  </g>

  <!-- Metric Cards -->
  <g>
    {"".join(cards_svg)}
  </g>

  <!-- Power-Ups -->
  <text x="32" y="347" fill="#94a3b8" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="700" letter-spacing=".12em">POWER-UPS</text>
  <g>
    {"".join(pills_svg)}
  </g>

  <!-- Footer -->
  <text x="32" y="396" fill="#475569" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="11">the ship flies my real contribution grid and eats every busy day</text>
  <text x="848" y="396" text-anchor="end" fill="#ffffff" fill-opacity=".45" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',sans-serif" font-size="10" font-weight="600">@{html.escape(data['login'])}</text>
</svg>
"""


def render_pilot_about_svg(data: dict[str, Any]) -> str:
    """Render 880x230 pilot profile bio card."""
    bio_lines = textwrap.wrap(data["bio"], width=58)[:2]
    bio_svg = []
    for idx, line in enumerate(bio_lines):
        by = 140 + idx * 24
        bio_svg.append(
            f'<text x="36" y="{by}" fill="#e2e8f0" fill-opacity=".86" '
            f'font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'Helvetica Neue\',sans-serif" '
            f'font-size="17">{html.escape(line)}</text>'
        )

    meta_parts = []
    if data["location"]:
        meta_parts.append(data["location"])
    if data["company"]:
        meta_parts.append(data["company"])
    meta_parts.append(f"{data['followers']:,} followers")
    meta_parts.append(f"{data['repoCount']} repositories")
    meta_text = "  ·  ".join(meta_parts)

    initials = "".join(part[0].upper() for part in data["name"].split()[:2]) or data["login"][:2].upper()
    avatar_el = avatar_markup(782, 123, 62, "aboutAvatarClip", data["avatarDataUri"], initials)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="230" viewBox="0 0 880 230" role="img" aria-label="Profile overview for {html.escape(data['name'])}">
  <defs>
    {avatar_el.split('<image')[0] if '<clipPath' in avatar_el else ''}
  </defs>

  <rect x="0.5" y="0.5" width="879" height="229" rx="18" fill="#05060f" stroke="#1e293b"/>

  <text x="36" y="52" fill="#22d3ee" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="700" letter-spacing=".2em">PILOT</text>
  <text x="36" y="104" fill="#e2e8f0" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',sans-serif" font-size="30" font-weight="800" letter-spacing="-.02em">{html.escape(data['name'])}</text>

  {"".join(bio_svg)}

  <text x="36" y="190" fill="#94a3b8" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="13">{html.escape(meta_text)}</text>

  <circle cx="782" cy="123" r="64" fill="none" stroke="#22d3ee" stroke-width="4"/>
  {('<image' + avatar_el.split('<image')[1]) if '<image' in avatar_el else avatar_el}
</svg>
"""


def render_flight_log_svg(data: dict[str, Any]) -> str:
    """Render 880x264 26-week flight log and streak card."""
    weeks_all = data["weeks"][-52:]
    weeks_26 = weeks_all[-26:]
    current_streak, best_streak = compute_streaks(weeks_all)

    origin_x = 36
    origin_y = 86
    cell = 13
    pitch = 16

    cells_svg: list[str] = []
    num_cols = max(1, len(weeks_26))
    for w_idx, week in enumerate(weeks_26):
        col_delay = 0.15 + (w_idx / max(1, num_cols - 1)) * 0.94
        for day in week.get("contributionDays", []):
            level = LEVEL_MAP.get(day["contributionLevel"], 0)
            x = origin_x + w_idx * pitch
            y = origin_y + day["weekday"] * pitch
            fill = CELL_COLORS[level]
            cells_svg.append(
                f'<rect class="hw" style="animation-delay:{col_delay:.2f}s" '
                f'x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{fill}"/>'
            )

    current_label = f"{current_streak} day" if current_streak == 1 else f"{current_streak} days"
    best_label = f"{best_streak} day" if best_streak == 1 else f"{best_streak} days"
    score_label = f"{data['totalContributions']:,}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="264" viewBox="0 0 880 264" role="img" aria-label="26-week flight log for {html.escape(data['login'])}">
  <defs>
    <style>
      @keyframes cellReveal {{
        0% {{ opacity: 0.12; }}
        100% {{ opacity: 1; }}
      }}
      .hw {{
        opacity: 0.12;
        animation: cellReveal 0.45s ease-out forwards;
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="263" rx="18" fill="#05060f" stroke="#1e293b"/>

  <text x="36" y="52" fill="#22d3ee" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="700" letter-spacing=".2em">FLIGHT LOG · 26 WEEKS</text>

  <!-- 26x7 Contribution Grid -->
  <g>
    {"".join(cells_svg)}
  </g>

  <!-- Telemetry Metrics -->
  <g transform="translate(520, 0)">
    <text x="0" y="92" fill="#94a3b8" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="11.5" letter-spacing=".1em">CURRENT RUN</text>
    <text x="0" y="118" fill="#e2e8f0" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',sans-serif" font-size="22" font-weight="800">{html.escape(current_label)}</text>

    <text x="0" y="148" fill="#94a3b8" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="11.5" letter-spacing=".1em">BEST RUN</text>
    <text x="0" y="174" fill="#e2e8f0" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',sans-serif" font-size="22" font-weight="800">{html.escape(best_label)}</text>

    <text x="0" y="204" fill="#94a3b8" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="11.5" letter-spacing=".1em">SCORE THIS YEAR</text>
    <text x="0" y="230" fill="#e2e8f0" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',sans-serif" font-size="22" font-weight="800">{html.escape(score_label)}</text>
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate profile SVG assets.")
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

    (out_dir / "flight-grid.svg").write_text(render_flight_grid_svg(data), encoding="utf-8")
    (out_dir / "pilot-about.svg").write_text(render_pilot_about_svg(data), encoding="utf-8")
    (out_dir / "flight-log.svg").write_text(render_flight_log_svg(data), encoding="utf-8")
    print(f"Generated profile SVGs ({mode} mode) in {out_dir}")


if __name__ == "__main__":
    main()
