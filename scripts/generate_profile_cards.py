#!/usr/bin/env python3
"""Generate three animated dark-mode SVG profile cards from GitHub GraphQL data."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import os
import re
import textwrap
import urllib.error
import urllib.parse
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
      restrictedContributionsCount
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
      orderBy: { field: PUSHED_AT, direction: DESC }
    ) {
      totalCount
      nodes {
        name
        description
        url
        isPrivate
        isArchived
        pushedAt
        stargazerCount
        repositoryTopics(first: 10) {
          nodes {
            topic {
              name
            }
          }
        }
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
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

BASE_BUILDING_PREFIX = "Scalable backend applications, high-performing microservices, and Python libraries"

IGNORED_LANGUAGES = {
    "batchfile",
    "cmake",
    "css",
    "html",
    "jupyter notebook",
    "makefile",
    "rich text format",
    "roff",
    "scss",
    "text",
}

CAT_LANG = "Languages & Backend Frameworks"
CAT_CLOUD = "Cloud, Data & Infrastructure"
CAT_TOOLS = "Tools"

AWS_LOGO_DATA_URI = (
    "data:image/svg%2Bxml;base64,"
    "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSI%2BPHBhdGggZD0iTTcgMTMuNWEzLjUgMy41IDAgMCAxIC40LTdBNC41IDQuNSAwIDAgMSAxNiA3LjVhMyAzIDAgMCAxIC41IDZIN3oiIGZpbGw9IiNGRjk5MDAiLz48cGF0aCBkPSJNNC41IDE2LjVjNC41IDMgMTAuNSAzIDE1IDAiIHN0cm9rZT0iI0ZGOTkwMCIgc3Ryb2tlLXdpZHRoPSIxLjkiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIvPjxwYXRoIGQ9Ik0xNy4yIDE1LjZsMi41LjgtLjkgMi40IiBzdHJva2U9IiNGRjk5MDAiIHN0cm9rZS13aWR0aD0iMS43IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiLz48L3N2Zz4%3D"
)

# Canonical skill badge catalog: key -> (category, label, badge_color, logo, logo_color)
# Uses dark cockpit #0b1020 pill backgrounds with vibrant brand-colored vector logos.
BADGE_CATALOG: dict[str, tuple[str, str, str, str, str]] = {
    # Languages & Backend Frameworks
    "python": (CAT_LANG, "Python", "0b1020", "python", "FFD43B"),
    "rust": (CAT_LANG, "Rust", "0b1020", "rust", "dea584"),
    "kotlin": (CAT_LANG, "Kotlin", "0b1020", "kotlin", "A97BFF"),
    "go": (CAT_LANG, "Go", "0b1020", "go", "00ADD8"),
    "typescript": (CAT_LANG, "TypeScript", "0b1020", "typescript", "3178C6"),
    "javascript": (CAT_LANG, "JavaScript", "0b1020", "javascript", "F7DF1E"),
    "java": (CAT_LANG, "Java", "0b1020", "openjdk", "F89820"),
    "dart": (CAT_LANG, "Dart", "0b1020", "dart", "0175C2"),
    "c++": (CAT_LANG, "C++", "0b1020", "cplusplus", "00599C"),
    "c": (CAT_LANG, "C", "0b1020", "c", "A8B9CC"),
    "shell": (CAT_LANG, "Shell", "0b1020", "gnu-bash", "4EAA25"),
    "fastapi": (CAT_LANG, "FastAPI", "0b1020", "fastapi", "009688"),
    "django": (CAT_LANG, "Django", "0b1020", "django", "44B78B"),
    "django rest": (CAT_LANG, "Django REST", "0b1020", "django", "FF4D4F"),
    "flask": (CAT_LANG, "Flask", "0b1020", "flask", "e2e8f0"),
    "graphql": (CAT_LANG, "GraphQL", "0b1020", "graphql", "E10098"),
    "flutter": (CAT_LANG, "Flutter", "0b1020", "flutter", "54C5F8"),
    "android": (CAT_LANG, "Android", "0b1020", "android", "3DDC84"),
    "jetpack compose": (CAT_LANG, "Jetpack Compose", "0b1020", "jetpackcompose", "4285F4"),
    "react": (CAT_LANG, "React", "0b1020", "react", "61DAFB"),
    "next.js": (CAT_LANG, "Next.js", "0b1020", "nextdotjs", "e2e8f0"),
    "node.js": (CAT_LANG, "Node.js", "0b1020", "nodedotjs", "5FA04E"),
    "tokio": (CAT_LANG, "Tokio", "0b1020", "rust", "e2e8f0"),
    "axum": (CAT_LANG, "Axum", "0b1020", "rust", "22d3ee"),
    "spring boot": (CAT_LANG, "Spring Boot", "0b1020", "springboot", "6DB33F"),
    # Cloud, Data & Infrastructure
    "aws": (CAT_CLOUD, "AWS", "0b1020", AWS_LOGO_DATA_URI, "FF9900"),
    "docker": (CAT_CLOUD, "Docker", "0b1020", "docker", "2496ED"),
    "kubernetes": (CAT_CLOUD, "Kubernetes", "0b1020", "kubernetes", "326CE5"),
    "terraform": (CAT_CLOUD, "Terraform", "0b1020", "terraform", "844FBA"),
    "postgresql": (CAT_CLOUD, "PostgreSQL", "0b1020", "postgresql", "4169E1"),
    "redis": (CAT_CLOUD, "Redis", "0b1020", "redis", "FF4438"),
    "mongodb": (CAT_CLOUD, "MongoDB", "0b1020", "mongodb", "47A248"),
    "mysql": (CAT_CLOUD, "MySQL", "0b1020", "mysql", "4479A1"),
    "sqlite": (CAT_CLOUD, "SQLite", "0b1020", "sqlite", "38BDF8"),
    "kafka": (CAT_CLOUD, "Apache Kafka", "0b1020", "apachekafka", "e2e8f0"),
    "nginx": (CAT_CLOUD, "Nginx", "0b1020", "nginx", "009639"),
    "linux": (CAT_CLOUD, "Linux", "0b1020", "linux", "FCC624"),
    "firebase": (CAT_CLOUD, "Firebase", "0b1020", "firebase", "FFCA28"),
    "supabase": (CAT_CLOUD, "Supabase", "0b1020", "supabase", "3ECF8E"),
    # Tools
    "github actions": (CAT_TOOLS, "GitHub Actions", "0b1020", "githubactions", "2088FF"),
    "postman": (CAT_TOOLS, "Postman", "0b1020", "postman", "FF6C37"),
    "swagger": (CAT_TOOLS, "Swagger", "0b1020", "swagger", "85EA2D"),
    "figma": (CAT_TOOLS, "Figma", "0b1020", "figma", "F24E1E"),
    "notion": (CAT_TOOLS, "Notion", "0b1020", "notion", "e2e8f0"),
    "gradle": (CAT_TOOLS, "Gradle", "0b1020", "gradle", "4ADE80"),
    "cargo": (CAT_TOOLS, "Cargo", "0b1020", "rust", "dea584"),
    "poetry": (CAT_TOOLS, "Poetry", "0b1020", "poetry", "60A5FA"),
    "uv": (CAT_TOOLS, "uv", "0b1020", "uv", "DE5FE9"),
}

# Topic aliases -> canonical BADGE_CATALOG keys
SKILL_ALIASES: dict[str, str] = {
    "py": "python",
    "rs": "rust",
    "kt": "kotlin",
    "golang": "go",
    "ts": "typescript",
    "js": "javascript",
    "dockerfile": "docker",
    "docker-compose": "docker",
    "k8s": "kubernetes",
    "hcl": "terraform",
    "postgres": "postgresql",
    "mongo": "mongodb",
    "drf": "django rest",
    "djangorest": "django rest",
    "djangorestframework": "django rest",
    "django-rest-framework": "django rest",
    "apache-kafka": "kafka",
    "nextjs": "next.js",
    "nodejs": "node.js",
    "jetpack-compose": "jetpack compose",
    "compose": "jetpack compose",
    "springboot": "spring boot",
    "spring-boot": "spring boot",
    "github-actions": "github actions",
    "amazon-web-services": "aws",
    "openapi": "swagger",
}

# Dependency patterns matched inside manifest files -> canonical BADGE_CATALOG keys
MANIFEST_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("fastapi", re.compile(r"\bfastapi\b", re.I)),
    ("django rest", re.compile(r"\b(djangorestframework|rest_framework)\b", re.I)),
    ("django", re.compile(r"\bdjango\b", re.I)),
    ("flask", re.compile(r"\bflask\b", re.I)),
    ("graphql", re.compile(r"\b(graphql|graphene|strawberry-graphql|ariadne|apollo)\b", re.I)),
    ("postgresql", re.compile(r"\b(psycopg|psycopg2|asyncpg|pg|postgres)\b", re.I)),
    ("redis", re.compile(r"\b(redis|aioredis|ioredis)\b", re.I)),
    ("mongodb", re.compile(r"\b(pymongo|motor|mongoose|mongodb)\b", re.I)),
    ("mysql", re.compile(r"\b(pymysql|mysqlclient|mysql2)\b", re.I)),
    ("sqlite", re.compile(r"\b(sqlite3|aiosqlite|rusqlite)\b", re.I)),
    ("kafka", re.compile(r"\b(kafka-python|confluent-kafka|aiokafka|kafkajs|rdkafka)\b", re.I)),
    ("aws", re.compile(r"\b(boto3|botocore|aws-sdk|@aws-sdk|rusoto|aws-config)\b", re.I)),
    ("tokio", re.compile(r"\btokio\b", re.I)),
    ("axum", re.compile(r"\baxum\b", re.I)),
    ("flutter", re.compile(r"\bflutter\b", re.I)),
    ("jetpack compose", re.compile(r"\b(androidx\.compose|compose-bom)\b", re.I)),
    ("android", re.compile(r"\b(com\.android\.application|com\.android\.library)\b", re.I)),
    ("next.js", re.compile(r'"next"\s*:', re.I)),
    ("react", re.compile(r'"react"\s*:', re.I)),
    ("poetry", re.compile(r"\[tool\.poetry\]", re.I)),
    ("uv", re.compile(r"\[tool\.uv\]", re.I)),
    ("swagger", re.compile(r"\b(swagger|openapi|drf-spectacular|drf-yasg)\b", re.I)),
]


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


def parse_bool_env(value: str | None, default: bool = False) -> bool:
    """Parse common boolean environment variable strings."""
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def parse_allowlist(value: str | None) -> set[str]:
    """Parse comma-separated repository allowlist."""
    if not value:
        return set()
    return {item.strip().lower() for item in value.split(",") if item.strip()}


def _graphql_post(token: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
    """Execute a GitHub GraphQL POST request and return parsed JSON."""
    payload = {"query": query, "variables": variables}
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
    return body


def fetch_repo_manifests(username: str, token: str, repo_names: list[str]) -> dict[str, dict[str, Any]]:
    """Fetch root entries and dependency manifests for recently active repos."""
    names = repo_names[:15]
    if not names:
        return {}

    var_defs = ["$owner: String!"]
    variables: dict[str, Any] = {"owner": username}
    fields: list[str] = []

    for idx, repo_name in enumerate(names):
        var_name = f"r{idx}"
        var_defs.append(f"${var_name}: String!")
        variables[var_name] = repo_name
        fields.append(
            f"""
            {var_name}: repository(owner: $owner, name: ${var_name}) {{
              tree: object(expression: "HEAD:") {{ ... on Tree {{ entries {{ name }} }} }}
              workflows: object(expression: "HEAD:.github/workflows") {{ ... on Tree {{ entries {{ name }} }} }}
              cargo: object(expression: "HEAD:Cargo.toml") {{ ... on Blob {{ text }} }}
              pyproject: object(expression: "HEAD:pyproject.toml") {{ ... on Blob {{ text }} }}
              reqs: object(expression: "HEAD:requirements.txt") {{ ... on Blob {{ text }} }}
              pkg: object(expression: "HEAD:package.json") {{ ... on Blob {{ text }} }}
              gradleKts: object(expression: "HEAD:build.gradle.kts") {{ ... on Blob {{ text }} }}
              gradle: object(expression: "HEAD:build.gradle") {{ ... on Blob {{ text }} }}
              appGradleKts: object(expression: "HEAD:app/build.gradle.kts") {{ ... on Blob {{ text }} }}
              androidGradleKts: object(expression: "HEAD:android/app/build.gradle.kts") {{ ... on Blob {{ text }} }}
              backendPyproject: object(expression: "HEAD:backend/pyproject.toml") {{ ... on Blob {{ text }} }}
              backendReqs: object(expression: "HEAD:backend/requirements.txt") {{ ... on Blob {{ text }} }}
              webPkg: object(expression: "HEAD:web/package.json") {{ ... on Blob {{ text }} }}
              frontendPkg: object(expression: "HEAD:frontend/package.json") {{ ... on Blob {{ text }} }}
              tauriCargo: object(expression: "HEAD:src-tauri/Cargo.toml") {{ ... on Blob {{ text }} }}
              pubspec: object(expression: "HEAD:pubspec.yaml") {{ ... on Blob {{ text }} }}
              gomod: object(expression: "HEAD:go.mod") {{ ... on Blob {{ text }} }}
            }}
            """
        )

    query = f"query({', '.join(var_defs)}) {{ {' '.join(fields)} }}"
    try:
        body = _graphql_post(token, query, variables)
    except Exception:
        return {}

    data = body.get("data", {})
    manifests: dict[str, dict[str, Any]] = {}
    for idx, repo_name in enumerate(names):
        entry = data.get(f"r{idx}")
        if entry:
            manifests[repo_name] = entry
    return manifests


_SHORT_LANG_CODES: dict[str, str] = {
    "python": "py",
    "kotlin": "kt",
    "rust": "rs",
    "typescript": "ts",
    "javascript": "js",
    "markdown": "md",
    "shell": "sh",
    "c++": "cpp",
    "c#": "cs",
    "objective-c": "objc",
}

_PRIVATE_COMMIT_LABELS: dict[str, str] = {
    "feat": "Shipped new feature",
    "fix": "Resolved bug fix",
    "refactor": "Refactored module internals",
    "perf": "Performance optimization",
    "docs": "Updated documentation",
    "test": "Added / updated tests",
    "style": "UI / style polish",
    "chore": "Maintenance & tooling update",
    "ci": "CI pipeline update",
    "build": "Build configuration update",
    "revert": "Reverted prior change",
    "merge": "Merged branch update",
}

_CONVENTIONAL_PREFIX_RE = re.compile(
    r"^(feat|fix|refactor|perf|docs|test|style|chore|ci|build|revert)(?:\([^)]*\))?!?:\s*",
    re.I,
)
_MERGE_PREFIX_RE = re.compile(r"^merge\b", re.I)


def mask_commit_message(headline: str) -> str:
    """Return a non-sensitive summary derived strictly from commit prefix."""
    cleaned = headline.strip()
    match = _CONVENTIONAL_PREFIX_RE.match(cleaned)
    if match:
        return _PRIVATE_COMMIT_LABELS[match.group(1).lower()]
    if _MERGE_PREFIX_RE.match(cleaned):
        return _PRIVATE_COMMIT_LABELS["merge"]
    return "Encrypted update"


def mask_repo_label(repo_node: dict[str, Any]) -> str:
    """Build an anonymous private repo pill using only its primary language."""
    edges = (repo_node.get("languages") or {}).get("edges") or []
    if edges:
        lang_name = (edges[0].get("node") or {}).get("name") or ""
        if lang_name:
            lower = lang_name.lower()
            short = _SHORT_LANG_CODES.get(lower, re.sub(r"[^a-z0-9+]", "", lower)[:6])
            if short:
                return f"private · {short}"
    return "private"


def _format_short_date(iso_ts: str, current_year: int | None = None) -> str:
    """Format an ISO timestamp as 'Mon DD', or \"Mon 'YY\" for earlier years."""
    if not iso_ts:
        return ""
    try:
        parsed = dt.datetime.fromisoformat(iso_ts.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        if current_year is not None and parsed.year != current_year:
            return parsed.strftime("%b '%y")
        return parsed.strftime("%b %d").replace(" 0", " ")
    except ValueError:
        return iso_ts[:10]


def fetch_recent_commits(
    username: str,
    token: str,
    repo_nodes: list[dict[str, Any]],
    *,
    include_private_repos: bool = False,
    private_allowlist: set[str] | None = None,
    private_commit_mode: str = "masked",
    current_year: int | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Fetch the latest non-bot commits, masking unallowlisted private repos by default."""
    allowlist = private_allowlist or set()
    allow_all_private = "*" in allowlist
    mode = (private_commit_mode or "masked").strip().lower()
    if mode not in {"masked", "off"}:
        mode = "masked"

    candidates = []
    for node in repo_nodes:
        if node.get("isArchived"):
            continue
        is_private = bool(node.get("isPrivate"))
        if is_private:
            is_allowlisted = allow_all_private or node["name"].lower() in allowlist
            if not is_allowlisted and (not include_private_repos or mode == "off"):
                continue
        candidates.append(node)
    candidates = candidates[:10]
    if not candidates:
        return []

    var_defs = ["$owner: String!"]
    variables: dict[str, Any] = {"owner": username}
    fields: list[str] = []
    repo_meta: dict[str, tuple[bool, bool, str]] = {}

    for idx, node in enumerate(candidates):
        var_name = f"c{idx}"
        var_defs.append(f"${var_name}: String!")
        variables[var_name] = node["name"]
        is_private = bool(node.get("isPrivate"))
        is_allowlisted = allow_all_private or node["name"].lower() in allowlist
        should_mask = is_private and not is_allowlisted
        repo_meta[var_name] = (is_private, should_mask, mask_repo_label(node))
        fields.append(
            f"""
            {var_name}: repository(owner: $owner, name: ${var_name}) {{
              name
              defaultBranchRef {{
                target {{
                  ... on Commit {{
                    history(first: 10) {{
                      nodes {{
                        messageHeadline
                        committedDate
                        additions
                        deletions
                        url
                        author {{
                          name
                          user {{ login }}
                        }}
                      }}
                    }}
                  }}
                }}
              }}
            }}
            """
        )

    query = f"query({', '.join(var_defs)}) {{ {' '.join(fields)} }}"
    try:
        body = _graphql_post(token, query, variables)
    except Exception:
        return []

    commits: list[dict[str, Any]] = []
    data = body.get("data", {})
    username_lower = username.lower()
    for var_name, (is_private, should_mask, masked_label) in repo_meta.items():
        repo = data.get(var_name)
        if not repo:
            continue
        history = (((repo.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}).get("nodes") or []
        for item in history:
            headline = (item.get("messageHeadline") or "").strip()
            author = item.get("author") or {}
            author_name = (author.get("name") or "").lower()
            author_login = ((author.get("user") or {}).get("login") or "").lower()
            # Skip automated profile-refresh commits so the log highlights real work.
            if "github-actions" in author_name or "github-actions" in author_login:
                continue
            if headline.lower().startswith("chore: refresh profile telemetry"):
                continue
            if author_login and author_login != username_lower:
                continue
            committed_date = item.get("committedDate") or ""
            additions = int(item.get("additions") or 0)
            deletions = int(item.get("deletions") or 0)
            commits.append(
                {
                    "repo": masked_label if should_mask else repo["name"],
                    "message": mask_commit_message(headline) if should_mask else (headline or "commit"),
                    "committedDate": committed_date,
                    "date": _format_short_date(committed_date, current_year=current_year),
                    "url": "" if should_mask else (item.get("url") or ""),
                    "isPrivate": is_private,
                    "masked": should_mask,
                    "additions": additions,
                    "deletions": deletions,
                }
            )

    commits.sort(key=lambda c: c.get("committedDate", ""), reverse=True)
    return commits[:limit]


def fetch_github_data(
    username: str,
    token: str,
    *,
    include_private_repos: bool = False,
    private_allowlist: set[str] | None = None,
    private_commit_mode: str = "masked",
) -> dict[str, Any]:
    """Fetch contribution calendar and profile metadata via GitHub GraphQL API."""
    today_utc = dt.datetime.now(dt.timezone.utc).date()
    from_date = today_utc - dt.timedelta(days=364)
    from_dt = dt.datetime.combine(from_date, dt.time.min, tzinfo=dt.timezone.utc)
    to_dt = dt.datetime.combine(today_utc, dt.time(23, 59, 59), tzinfo=dt.timezone.utc)
    body = _graphql_post(
        token,
        GRAPHQL_QUERY,
        {
            "login": username,
            "from": from_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "to": to_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )

    user = body.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{username}' not found")

    repo_nodes = user["repositories"]["nodes"]
    inspect_names = [
        node["name"]
        for node in repo_nodes
        if not node.get("isArchived")
        and node["name"].lower() != username.lower()
        and (include_private_repos or not node.get("isPrivate"))
    ]
    manifests = fetch_repo_manifests(username, token, inspect_names)
    recent_commits = fetch_recent_commits(
        username,
        token,
        repo_nodes,
        include_private_repos=include_private_repos,
        private_allowlist=private_allowlist,
        private_commit_mode=private_commit_mode,
        current_year=today_utc.year,
    )
    return normalize_user_data(
        user,
        today=today_utc,
        include_private_repos=include_private_repos,
        manifests=manifests,
        recent_commits=recent_commits,
    )


def merge_calendar_private_activity(
    commits: list[dict[str, Any]],
    weeks: list[dict[str, Any]],
    *,
    restricted_contributions: int,
    as_of: dt.date,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Fill recent Flight Log rows from anonymous private calendar activity when private repos aren't read."""
    if restricted_contributions <= 0:
        return commits[:limit]

    public_dates = {
        parsed
        for c in commits
        if not c.get("isPrivate") and (parsed := parse_pushed_date(c.get("committedDate", ""))) is not None
    }
    by_date: dict[dt.date, int] = {}
    for week in weeks:
        for day in week.get("contributionDays", []):
            raw_date = day.get("date")
            if not raw_date:
                continue
            parsed = dt.date.fromisoformat(raw_date)
            if parsed <= as_of:
                by_date[parsed] = max(by_date.get(parsed, 0), int(day.get("contributionCount") or 0))

    synthetic: list[dict[str, Any]] = []
    for day, count in sorted(by_date.items(), reverse=True):
        if count <= 0 or day in public_dates:
            continue
        iso = f"{day.isoformat()}T00:00:00Z"
        noun = "contribution" if count == 1 else "contributions"
        synthetic.append(
            {
                "repo": "private",
                "message": f"{count} private {noun}",
                "committedDate": iso,
                "date": _format_short_date(iso, current_year=as_of.year),
                "url": "",
                "isPrivate": True,
                "masked": True,
                "additions": 0,
                "deletions": 0,
            }
        )
        if len(synthetic) >= limit:
            break

    merged = list(commits) + synthetic
    merged.sort(key=lambda c: c.get("committedDate", ""), reverse=True)
    return merged[:limit]


def apply_power_ups_override(raw_override: str | None) -> list[dict[str, Any]]:
    """Parse optional comma-separated POWER_UPS override (e.g. 'Rust,Python,Kotlin,TypeScript')."""
    if not raw_override:
        return []
    lang_colors = {
        "python": ("Python", "#3572A5"),
        "rust": ("Rust", "#dea584"),
        "kotlin": ("Kotlin", "#A97BFF"),
        "typescript": ("TypeScript", "#3178C6"),
        "javascript": ("JavaScript", "#F7DF1E"),
        "go": ("Go", "#00ADD8"),
        "java": ("Java", "#ED8B00"),
        "dart": ("Dart", "#00B4AB"),
        "c++": ("C++", "#00599C"),
        "c": ("C", "#A8B9CC"),
        "shell": ("Shell", "#4EAA25"),
        "fastapi": ("FastAPI", "#009688"),
        "django": ("Django", "#44B78B"),
        "flask": ("Flask", "#e2e8f0"),
        "graphql": ("GraphQL", "#E10098"),
        "flutter": ("Flutter", "#54C5F8"),
        "docker": ("Docker", "#2496ED"),
        "aws": ("AWS", "#FF9900"),
        "postgresql": ("PostgreSQL", "#4169E1"),
        "redis": ("Redis", "#FF4438"),
        "mongodb": ("MongoDB", "#47A248"),
    }
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for part in raw_override.split(","):
        cleaned = part.strip()
        if not cleaned:
            continue
        key = canonicalize_skill(cleaned)
        if key in seen:
            continue
        seen.add(key)
        if key in lang_colors:
            name, color = lang_colors[key]
        elif key in BADGE_CATALOG:
            _, name, _, _, logo_color = BADGE_CATALOG[key]
            color = f"#{logo_color.lstrip('#')}"
        else:
            name, color = cleaned, "#22d3ee"
        items.append({"name": name, "color": color, "size": 1})
        if len(items) == 4:
            break
    return items


def normalize_user_data(
    user: dict[str, Any],
    today: dt.date | None = None,
    *,
    include_private_repos: bool = False,
    manifests: dict[str, dict[str, Any]] | None = None,
    recent_commits: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Transform raw GraphQL user response into rendering metrics."""
    as_of = today or dt.datetime.now(dt.timezone.utc).date()
    collection = user["contributionsCollection"]
    restricted_contributions = int(collection.get("restrictedContributionsCount") or 0)
    calendar = collection["contributionCalendar"]
    weeks = calendar["weeks"]

    lang_totals: dict[str, dict[str, Any]] = {}
    total_stars = 0
    public_repo_count = 0
    private_repo_count = 0
    repos: list[dict[str, Any]] = []

    for node in user["repositories"]["nodes"]:
        is_private = bool(node.get("isPrivate", False))
        if is_private:
            private_repo_count += 1
        else:
            public_repo_count += 1
            total_stars += node.get("stargazerCount", 0)

        topics = [
            t["topic"]["name"]
            for t in node.get("repositoryTopics", {}).get("nodes", [])
            if t.get("topic", {}).get("name")
        ]
        lang_edges = node.get("languages", {}).get("edges", [])
        repos.append(
            {
                "name": node["name"],
                "description": (node.get("description") or "").strip(),
                "url": node.get("url") or f"https://github.com/{user['login']}/{node['name']}",
                "isPrivate": is_private,
                "isArchived": bool(node.get("isArchived", False)),
                "pushedAt": node.get("pushedAt") or "",
                "topics": topics,
                "languages": [
                    {
                        "name": edge["node"]["name"],
                        "color": edge["node"].get("color") or "#22d3ee",
                        "size": edge["size"],
                    }
                    for edge in lang_edges
                ],
            }
        )

        if (include_private_repos or not is_private) and not node.get("isArchived"):
            pushed_date = parse_pushed_date(node.get("pushedAt") or "")
            if pushed_date is not None:
                age_days = max(0, (as_of - pushed_date).days)
                if age_days <= 30:
                    recency_weight = 3.0
                elif age_days <= 90:
                    recency_weight = 1.75
                elif age_days <= 180:
                    recency_weight = 1.0
                else:
                    recency_weight = 0.35
            else:
                recency_weight = 0.5

            seen_repo_langs: set[str] = set()
            for edge in lang_edges:
                lang_name = edge["node"]["name"]
                lang_lower = lang_name.lower()
                if lang_lower in IGNORED_LANGUAGES:
                    continue
                size = max(0, int(edge["size"] or 0))
                if size <= 0:
                    continue
                seen_repo_langs.add(lang_lower)
                lang_color = edge["node"].get("color") or "#22d3ee"
                entry = lang_totals.setdefault(lang_name, {"name": lang_name, "color": lang_color, "size": 0.0})
                # Sub-linear byte weight * recency multiplier keeps newly active apps visible.
                entry["size"] += (size ** 0.5) * recency_weight

            # Manifest fallback when GitHub hasn't indexed language bytes on a new repo yet.
            repo_manifest = (manifests or {}).get(node["name"], {})
            tree_entries = {
                e["name"].lower()
                for e in (repo_manifest.get("tree") or {}).get("entries", [])
                if e.get("name")
            }
            manifest_seeds = [
                ("Rust", "#dea584", "cargo.toml" in tree_entries or bool((repo_manifest.get("tauriCargo") or {}).get("text"))),
                ("Go", "#00ADD8", "go.mod" in tree_entries),
                ("Dart", "#00B4AB", "pubspec.yaml" in tree_entries),
                ("Kotlin", "#A97BFF", bool((repo_manifest.get("androidGradleKts") or {}).get("text")) or bool((repo_manifest.get("appGradleKts") or {}).get("text"))),
            ]
            for seed_name, seed_color, present in manifest_seeds:
                if present and seed_name.lower() not in seen_repo_langs:
                    entry = lang_totals.setdefault(seed_name, {"name": seed_name, "color": seed_color, "size": 0.0})
                    entry["size"] += 45.0 * recency_weight

    languages = sorted(lang_totals.values(), key=lambda x: x["size"], reverse=True)[:4]
    avatar_data_uri = fetch_avatar_data_uri(user.get("avatarUrl"))

    final_commits = recent_commits or []
    if (not include_private_repos or private_repo_count == 0) and restricted_contributions > 0:
        final_commits = merge_calendar_private_activity(
            final_commits,
            weeks,
            restricted_contributions=restricted_contributions,
            as_of=as_of,
        )

    return {
        "login": user["login"],
        "name": user.get("name") or user["login"],
        "bio": (user.get("bio") or "").strip() or DEFAULT_BIO,
        "company": (user.get("company") or "").strip(),
        "location": (user.get("location") or "").strip(),
        "avatarDataUri": avatar_data_uri,
        "followers": user["followers"]["totalCount"],
        "repoCount": public_repo_count,
        "privateRepoCount": private_repo_count,
        "restrictedContributions": restricted_contributions,
        "totalStars": total_stars,
        "totalContributions": calendar["totalContributions"],
        "weeks": weeks,
        "languages": languages,
        "repos": repos,
        "manifests": manifests or {},
        "recentCommits": final_commits,
        "today": as_of.isoformat(),
        "year": as_of.year,
    }


def build_demo_data(username: str) -> dict[str, Any]:
    """Build deterministic local preview data when no GitHub token is present."""
    today = dt.date.today()
    # Align to Sunday=0..Saturday=6 to match GitHub GraphQL contributionDays.weekday.
    sun_weekday = (today.weekday() + 1) % 7
    start = today - dt.timedelta(days=51 * 7 + sun_weekday)
    weeks = []
    total = 0

    for w in range(52):
        days = []
        for d in range(7):
            current = start + dt.timedelta(days=w * 7 + d)
            if current > today:
                continue
            score = (w * 7 + d * 3 + (w % 5)) % 11
            if d in (0, 6) and score < 7:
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
                    "weekday": (current.weekday() + 1) % 7,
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
        "repoCount": 6,
        "privateRepoCount": 0,
        "restrictedContributions": 237,
        "totalStars": 12,
        "totalContributions": total,
        "weeks": weeks,
        "languages": [
            {"name": "Python", "color": "#3572A5", "size": 580},
            {"name": "Kotlin", "color": "#A97BFF", "size": 160},
            {"name": "Rust", "color": "#dea584", "size": 100},
            {"name": "TypeScript", "color": "#3178c6", "size": 80},
        ],
        "repos": [
            {
                "name": "Wordsmith",
                "description": "Local-first writing tool.",
                "url": f"https://github.com/{username}/Wordsmith",
                "isPrivate": False,
                "isArchived": False,
                "pushedAt": f"{today.isoformat()}T10:00:00Z",
                "topics": ["rust", "cli"],
                "languages": [{"name": "Rust", "color": "#dea584", "size": 100}],
            },
        ],
        "manifests": {},
        "recentCommits": [
            {"repo": "private · kt", "message": "Shipped new feature", "committedDate": f"{today.isoformat()}T09:12:00Z", "date": today.strftime("%b %d").replace(" 0", " "), "url": "", "isPrivate": True, "masked": True, "additions": 184, "deletions": 42},
            {"repo": "private · py", "message": "Resolved bug fix", "committedDate": f"{(today - dt.timedelta(days=1)).isoformat()}T18:40:00Z", "date": (today - dt.timedelta(days=1)).strftime("%b %d").replace(" 0", " "), "url": "", "isPrivate": True, "masked": True, "additions": 19, "deletions": 6},
            {"repo": "SwarajJalkote", "message": "feat: auto-update Flight Loadout from repos", "committedDate": f"{(today - dt.timedelta(days=2)).isoformat()}T14:22:00Z", "date": (today - dt.timedelta(days=2)).strftime("%b %d").replace(" 0", " "), "url": "", "isPrivate": False, "masked": False, "additions": 0, "deletions": 0},
            {"repo": "private · rs", "message": "Refactored module internals", "committedDate": f"{(today - dt.timedelta(days=4)).isoformat()}T11:05:00Z", "date": (today - dt.timedelta(days=4)).strftime("%b %d").replace(" 0", " "), "url": "", "isPrivate": True, "masked": True, "additions": 63, "deletions": 31},
            {"repo": "private · md", "message": "Updated documentation", "committedDate": f"{(today - dt.timedelta(days=6)).isoformat()}T16:18:00Z", "date": (today - dt.timedelta(days=6)).strftime("%b %d").replace(" 0", " "), "url": "", "isPrivate": True, "masked": True, "additions": 28, "deletions": 4},
        ],
        "today": today.isoformat(),
        "year": today.year,
    }


def compute_streaks(
    weeks: list[dict[str, Any]],
    today: dt.date | None = None,
) -> tuple[int, int]:
    """Return (current_streak, best_streak) using contiguous calendar dates."""
    by_date: dict[dt.date, int] = {}
    for week in weeks:
        for day in week.get("contributionDays", []):
            raw_date = day.get("date")
            if not raw_date:
                continue
            parsed = dt.date.fromisoformat(raw_date)
            count = int(day.get("contributionCount", 0))
            by_date[parsed] = max(by_date.get(parsed, 0), count)

    if not by_date:
        return 0, 0

    sorted_dates = sorted(by_date)
    as_of = today if today is not None else sorted_dates[-1]

    best = 0
    running = 0
    prev_date: dt.date | None = None
    for cur_date in sorted_dates:
        if cur_date > as_of:
            continue
        if by_date[cur_date] > 0:
            if prev_date is not None and (cur_date - prev_date).days == 1:
                running += 1
            else:
                running = 1
            best = max(best, running)
            prev_date = cur_date
        else:
            running = 0
            prev_date = None

    cursor = as_of
    if by_date.get(cursor, 0) == 0:
        # Grace period: today may still be in progress, so allow continuing from yesterday.
        cursor -= dt.timedelta(days=1)

    current = 0
    while by_date.get(cursor, 0) > 0:
        current += 1
        cursor -= dt.timedelta(days=1)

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
    as_of = dt.date.fromisoformat(data["today"]) if data.get("today") else None
    current_streak, _ = compute_streaks(data["weeks"], today=as_of)
    weeks = data["weeks"][-52:]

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
    """Render 880px-wide pilot profile bio card."""
    bio_lines = textwrap.wrap(data["bio"], width=66)[:3]
    extra_line = len(bio_lines) > 2
    height = 246 if extra_line else 230
    meta_y = 212 if extra_line else 190
    avatar_cy = height // 2

    bio_svg = []
    for idx, line in enumerate(bio_lines):
        by = 138 + idx * 24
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
    public_count = data["repoCount"]
    private_count = int(data.get("privateRepoCount") or 0)
    restricted_count = int(data.get("restrictedContributions") or 0)
    if private_count > 0:
        repo_word = "repo" if private_count == 1 else "repos"
        meta_parts.append(f"{public_count} public · {private_count} private {repo_word}")
    elif restricted_count > 0:
        meta_parts.append(f"{public_count} public · * private repos")
    else:
        repo_word = "repository" if public_count == 1 else "repositories"
        meta_parts.append(f"{public_count} public {repo_word}")
    meta_text = "  ·  ".join(meta_parts)

    initials = "".join(part[0].upper() for part in data["name"].split()[:2]) or data["login"][:2].upper()
    avatar_el = avatar_markup(782, avatar_cy, 62, "aboutAvatarClip", data["avatarDataUri"], initials)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" viewBox="0 0 880 {height}" role="img" aria-label="Profile overview for {html.escape(data['name'])}">
  <defs>
    {avatar_el.split('<image')[0] if '<clipPath' in avatar_el else ''}
  </defs>

  <rect x="0.5" y="0.5" width="879" height="{height - 1}" rx="18" fill="#05060f" stroke="#1e293b"/>

  <text x="36" y="52" fill="#22d3ee" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="700" letter-spacing=".2em">PILOT</text>
  <text x="36" y="104" fill="#e2e8f0" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',sans-serif" font-size="30" font-weight="800" letter-spacing="-.02em">{html.escape(data['name'])}</text>

  {"".join(bio_svg)}

  <text x="36" y="{meta_y}" fill="#94a3b8" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="13">{html.escape(meta_text)}</text>

  <circle cx="782" cy="{avatar_cy}" r="64" fill="none" stroke="#22d3ee" stroke-width="4"/>
  {('<image' + avatar_el.split('<image')[1]) if '<image' in avatar_el else avatar_el}
</svg>
"""


def compute_flight_stats(
    weeks: list[dict[str, Any]],
    as_of: dt.date | None = None,
) -> dict[str, Any]:
    """Compute non-duplicated flight log telemetry metrics and 14-day pulse bars."""
    by_date: dict[dt.date, tuple[int, int]] = {}
    for week in weeks:
        for day in week.get("contributionDays", []):
            raw_date = day.get("date")
            if not raw_date:
                continue
            parsed = dt.date.fromisoformat(raw_date)
            count = int(day.get("contributionCount", 0))
            level = LEVEL_MAP.get(day.get("contributionLevel", "NONE"), 0)
            prev = by_date.get(parsed)
            if prev is None or count > prev[0]:
                by_date[parsed] = (count, level)

    if not by_date:
        return {
            "activeDays30": 0,
            "weeklyAvg12": 0.0,
            "peakCount": 0,
            "peakDate": "—",
            "last14": [],
        }

    today = as_of or max(by_date)
    start_30 = today - dt.timedelta(days=29)
    active_days_30 = sum(
        1 for d, (cnt, _) in by_date.items() if start_30 <= d <= today and cnt > 0
    )

    start_84 = today - dt.timedelta(days=83)
    total_84 = sum(cnt for d, (cnt, _) in by_date.items() if start_84 <= d <= today)
    weekly_avg_12 = total_84 / 12.0

    peak_day, (peak_count, _) = max(
        ((d, val) for d, val in by_date.items() if d <= today),
        key=lambda item: (item[1][0], item[0]),
    )
    peak_date = peak_day.strftime("%b %d").replace(" 0", " ") if peak_count > 0 else "—"

    last_14 = []
    for offset in range(13, -1, -1):
        day = today - dt.timedelta(days=offset)
        cnt, lvl = by_date.get(day, (0, 0))
        last_14.append((day, cnt, lvl))

    return {
        "activeDays30": active_days_30,
        "weeklyAvg12": weekly_avg_12,
        "peakCount": peak_count,
        "peakDate": peak_date,
        "last14": last_14,
    }


def _truncate(text: str, max_len: int) -> str:
    """Truncate text cleanly with an ellipsis."""
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def render_flight_log_svg(data: dict[str, Any]) -> str:
    """Render 880x314 flight log card with latest 5 commits and distinct telemetry."""
    as_of = dt.date.fromisoformat(data["today"]) if data.get("today") else None
    _, best_streak = compute_streaks(data["weeks"], today=as_of)
    stats = compute_flight_stats(data["weeks"], as_of=as_of)
    commits = (data.get("recentCommits") or [])[:5]

    rows_svg: list[str] = []
    if commits:
        rail_end_y = 95 + (len(commits) - 1) * 42
        rows_svg.append(
            f'<line x1="48" y1="95" x2="48" y2="{rail_end_y}" stroke="#1e293b" stroke-width="2"/>'
        )
        for idx, commit in enumerate(commits):
            cy = 95 + idx * 42
            delay = 0.08 + idx * 0.1
            is_masked = bool(commit.get("masked"))
            if is_masked:
                dot_color = "#c084fc" if idx == 0 else "#a855f7"
                pill_fill = "#170f28"
                pill_stroke = "#4c1d95"
                pill_text = "#c084fc"
                repo_label = _truncate(commit.get("repo", "private"), 18)
                repo_width = max(72, min(148, len(repo_label) * 6.5 + 32))
                lock_svg = (
                    f'<g transform="translate(76, {cy - 5})" fill="none" stroke="#c084fc" stroke-width="1.3">'
                    f'<rect x="0.5" y="4" width="7" height="5.5" rx="1.2" fill="#c084fc" fill-opacity=".2"/>'
                    f'<path d="M2 4V2.5a2 2 0 0 1 4 0V4" stroke-linecap="round"/>'
                    f'</g>'
                )
                label_x = 68 + 16 + (repo_width - 16) / 2
            else:
                dot_color = "#22d3ee" if idx == 0 else "#4ade80"
                pill_fill = "#0b1020"
                pill_stroke = "#1e293b"
                pill_text = "#22d3ee"
                repo_label = _truncate(commit.get("repo", "repo"), 22)
                repo_width = max(56, min(168, len(repo_label) * 6.6 + 18))
                lock_svg = ""
                label_x = 68 + repo_width / 2

            additions = int(commit.get("additions") or 0)
            deletions = int(commit.get("deletions") or 0)
            show_diff = is_masked and (additions > 0 or deletions > 0)
            diff_svg = ""
            reserved_right = 56
            if show_diff:
                add_lbl = f"+{format_compact(additions)}"
                del_lbl = f"−{format_compact(deletions)}"
                diff_svg = (
                    f'<text x="478" y="{cy + 4}" text-anchor="end" '
                    f'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" font-size="10">'
                    f'<tspan fill="#4ade80" fill-opacity=".85">{html.escape(add_lbl)}</tspan>'
                    f'<tspan fill="#475569"> </tspan>'
                    f'<tspan fill="#f87171" fill-opacity=".85">{html.escape(del_lbl)}</tspan>'
                    f'</text>'
                )
                reserved_right = 122

            max_msg_chars = max(20, int((418 - repo_width - (reserved_right - 56)) / 6.5))
            msg = _truncate(commit.get("message", "commit"), max_msg_chars)
            date_lbl = commit.get("date", "")
            msg_x = 68 + repo_width + 10
            rows_svg.append(
                f'<g class="tx" style="animation-delay:{delay:.2f}s">'
                f'<circle cx="48" cy="{cy}" r="5" fill="{dot_color}"/>'
                f'<circle cx="48" cy="{cy}" r="9" fill="{dot_color}" fill-opacity=".16"/>'
                f'<rect x="68" y="{cy - 12}" width="{repo_width:.1f}" height="24" rx="6" '
                f'fill="{pill_fill}" stroke="{pill_stroke}"/>'
                f'{lock_svg}'
                f'<text x="{label_x:.1f}" y="{cy + 4}" text-anchor="middle" '
                f'fill="{pill_text}" font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" '
                f'font-size="10.5" font-weight="600">{html.escape(repo_label)}</text>'
                f'<text x="{msg_x:.1f}" y="{cy + 4}" fill="#e2e8f0" '
                f'font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'Helvetica Neue\',sans-serif" '
                f'font-size="13" font-weight="500">{html.escape(msg)}</text>'
                f'{diff_svg}'
                f'<text x="536" y="{cy + 4}" text-anchor="end" fill="#64748b" '
                f'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" '
                f'font-size="11">{html.escape(date_lbl)}</text>'
                f'</g>'
            )
    else:
        rows_svg.append(
            '<rect x="36" y="84" width="500" height="192" rx="12" fill="#0b1020" stroke="#1e293b" stroke-dasharray="4 4"/>'
            '<text x="286" y="172" text-anchor="middle" fill="#94a3b8" '
            'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" font-size="12">'
            'No recent commits found</text>'
            '<text x="286" y="196" text-anchor="middle" fill="#64748b" '
            'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" font-size="11">'
            'Ensure METRICS_TOKEN can read your active repositories</text>'
        )

    best_label = f"{best_streak} day" if best_streak == 1 else f"{best_streak} days"
    active_label = f"{stats['activeDays30']} / 30"
    avg_label = f"{stats['weeklyAvg12']:.1f}"
    peak_label = f"{stats['peakCount']:,}"
    peak_sub = stats["peakDate"]

    metric_cards = [
        (566, 76, "BEST RUN", best_label, ""),
        (710, 76, "ACTIVE · 30D", active_label, ""),
        (566, 146, "WEEKLY AVG", avg_label, "12-wk mean"),
        (710, 146, "PEAK DAY", peak_label, peak_sub),
    ]
    metrics_svg: list[str] = []
    for mx, my, label, value, sub in metric_cards:
        sub_svg = (
            f'<text x="{mx + 122}" y="{my + 49}" text-anchor="end" fill="#64748b" '
            f'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" font-size="9.5">{html.escape(sub)}</text>'
            if sub
            else ""
        )
        metrics_svg.append(
            f'<rect x="{mx}" y="{my}" width="134" height="60" rx="10" fill="#0b1020" stroke="#1e293b"/>'
            f'<text x="{mx + 12}" y="{my + 22}" fill="#64748b" '
            f'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace" font-size="9.5" letter-spacing=".12em">{label}</text>'
            f'<text x="{mx + 12}" y="{my + 48}" fill="#e2e8f0" '
            f'font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'Helvetica Neue\',sans-serif" font-size="18" font-weight="800">{html.escape(value)}</text>'
            f'{sub_svg}'
        )

    # 14-day pulse bar chart (distinct from Flight Deck's 52-week dot grid)
    bars_svg: list[str] = []
    last_14 = stats["last14"]
    max_cnt = max((cnt for _, cnt, _ in last_14), default=1) or 1
    chart_base_y = 266
    chart_max_h = 26
    for i, (_, cnt, lvl) in enumerate(last_14):
        bx = 582 + i * 18
        if cnt > 0:
            bh = max(5.0, (cnt / max_cnt) * chart_max_h)
            fill = CELL_COLORS[max(1, lvl)]
        else:
            bh = 3.0
            fill = "#1e293b"
        by = chart_base_y - bh
        delay = 0.25 + i * 0.04
        bars_svg.append(
            f'<rect class="tx" style="animation-delay:{delay:.2f}s" '
            f'x="{bx}" y="{by:.1f}" width="11" height="{bh:.1f}" rx="3" fill="{fill}"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="314" viewBox="0 0 880 314" role="img" aria-label="Flight log and latest commits for {html.escape(data['login'])}">
  <defs>
    <style>
      @keyframes logReveal {{
        0% {{ opacity: 0; transform: translateY(4px); }}
        100% {{ opacity: 1; transform: translateY(0); }}
      }}
      .tx {{
        opacity: 0;
        animation: logReveal 0.45s ease-out forwards;
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="313" rx="18" fill="#05060f" stroke="#1e293b"/>

  <!-- Header -->
  <text x="36" y="48" fill="#22d3ee" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="700" letter-spacing=".2em">FLIGHT LOG · LATEST TRANSMISSIONS</text>
  <text x="844" y="48" text-anchor="end" fill="#64748b" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="11" letter-spacing=".12em">LAST 5 COMMITS</text>

  <!-- Subtle Divider -->
  <line x1="550" y1="74" x2="550" y2="278" stroke="#1e293b" stroke-width="1"/>

  <!-- Latest 5 Commits -->
  <g>
    {"".join(rows_svg)}
  </g>

  <!-- Distinct Telemetry Cards -->
  <g>
    {"".join(metrics_svg)}
  </g>

  <!-- 14-Day Pulse Sparkline -->
  <rect x="566" y="216" width="278" height="62" rx="10" fill="#0b1020" stroke="#1e293b"/>
  <text x="578" y="234" fill="#64748b" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="9.5" letter-spacing=".12em">14-DAY PULSE</text>
  <text x="832" y="234" text-anchor="end" fill="#475569" font-family="ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace" font-size="9">UTC</text>
  <g>
    {"".join(bars_svg)}
  </g>
</svg>
"""


def format_shields_badge(label: str, color: str, logo: str = "", logo_color: str = "white") -> str:
    """Build a dark-cockpit for-the-badge shields.io markdown badge."""
    clean_color = color.lstrip("#") or "0b1020"
    encoded_label = urllib.parse.quote(label.replace("-", "--"), safe="")
    params = ["style=for-the-badge"]
    if logo:
        if logo.startswith("data:"):
            # Pre-encoded SVG data URIs must keep their encoding intact.
            params.append(f"logo={logo}")
        else:
            params.append(f"logo={urllib.parse.quote(logo, safe='')}")
            params.append(f"logoColor={urllib.parse.quote(logo_color.lstrip('#'), safe='')}")
    return f"![{label}](https://img.shields.io/badge/{encoded_label}-{clean_color}?{'&'.join(params)})"


def canonicalize_skill(raw: str) -> str:
    """Normalize a raw language/topic/manifest token to a BADGE_CATALOG key if known."""
    token = raw.strip().lower()
    if token in BADGE_CATALOG:
        return token
    return SKILL_ALIASES.get(token, token)


def parse_pushed_date(pushed_at: str) -> dt.date | None:
    """Parse an ISO-8601 pushedAt timestamp into a UTC date."""
    if not pushed_at:
        return None
    try:
        parsed = dt.datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
        return parsed.astimezone(dt.timezone.utc).date()
    except ValueError:
        return None


def select_active_repos(
    repos: list[dict[str, Any]],
    login: str,
    as_of: dt.date,
    *,
    active_days: int = 90,
    max_repos: int = 3,
    private_allowlist: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Select recently pushed non-profile, non-archived repos safe to display publicly."""
    allowlist = private_allowlist or set()
    allow_all_private = "*" in allowlist
    cutoff = as_of - dt.timedelta(days=active_days)
    selected: list[dict[str, Any]] = []

    for repo in repos:
        if repo.get("isArchived"):
            continue
        name = repo.get("name", "")
        if not name or name.lower() == login.lower():
            continue
        is_private = bool(repo.get("isPrivate"))
        if is_private and not (allow_all_private or name.lower() in allowlist):
            continue
        pushed_date = parse_pushed_date(repo.get("pushedAt", ""))
        if pushed_date is None or pushed_date < cutoff:
            continue
        selected.append(repo)

    selected.sort(key=lambda r: r.get("pushedAt", ""), reverse=True)
    return selected[:max_repos]


def discover_stack(
    repos: list[dict[str, Any]],
    manifests: dict[str, dict[str, Any]],
    as_of: dt.date,
    *,
    include_private: bool = False,
    active_days: int = 90,
) -> tuple[dict[str, list[tuple[str, str]]], list[str]]:
    """Discover categorized badges and recently active skill labels from repo metadata.

    Returns (category -> [(label, markdown_badge)], recent_labels).
    """
    cutoff = as_of - dt.timedelta(days=active_days)
    discovered: dict[str, dict[str, str]] = {CAT_LANG: {}, CAT_CLOUD: {}, CAT_TOOLS: {}}
    recent_labels: list[str] = []
    seen_recent: set[str] = set()

    def add_skill(raw_key: str, *, is_recent: bool, fallback_color: str = "") -> None:
        key = canonicalize_skill(raw_key)
        if key in IGNORED_LANGUAGES:
            return
        if key in BADGE_CATALOG:
            category, label, color, logo, logo_color = BADGE_CATALOG[key]
            discovered[category].setdefault(
                label.lower(), format_shields_badge(label, color, logo, logo_color)
            )
            if is_recent and label.lower() not in seen_recent:
                seen_recent.add(label.lower())
                recent_labels.append(label)
        elif fallback_color:
            label = raw_key.strip()
            if label and label.lower() not in discovered[CAT_LANG]:
                discovered[CAT_LANG][label.lower()] = format_shields_badge(label, fallback_color)
                if is_recent and label.lower() not in seen_recent:
                    seen_recent.add(label.lower())
                    recent_labels.append(label)

    for repo in repos:
        if repo.get("isArchived"):
            continue
        if repo.get("isPrivate") and not include_private:
            continue

        pushed_date = parse_pushed_date(repo.get("pushedAt", ""))
        is_recent = pushed_date is not None and pushed_date >= cutoff

        for lang in repo.get("languages", []):
            add_skill(lang["name"], is_recent=is_recent, fallback_color=lang.get("color", ""))

        for topic in repo.get("topics", []):
            add_skill(topic, is_recent=is_recent)

        manifest = manifests.get(repo["name"], {})
        if not manifest:
            continue

        tree_entries = {
            e["name"].lower()
            for e in (manifest.get("tree") or {}).get("entries", [])
            if e.get("name")
        }
        if "cargo.toml" in tree_entries:
            add_skill("rust", is_recent=is_recent)
            add_skill("cargo", is_recent=is_recent)
        if "dockerfile" in tree_entries or "docker-compose.yml" in tree_entries or "docker-compose.yaml" in tree_entries:
            add_skill("docker", is_recent=is_recent)
        if "go.mod" in tree_entries:
            add_skill("go", is_recent=is_recent)
        if "pubspec.yaml" in tree_entries:
            add_skill("flutter", is_recent=is_recent)
        if "build.gradle" in tree_entries or "build.gradle.kts" in tree_entries:
            add_skill("gradle", is_recent=is_recent)
        if any(name.endswith(".tf") for name in tree_entries):
            add_skill("terraform", is_recent=is_recent)
        if (manifest.get("workflows") or {}).get("entries"):
            add_skill("github actions", is_recent=is_recent)

        blob_texts = []
        for field in (
            "cargo",
            "tauriCargo",
            "pyproject",
            "backendPyproject",
            "reqs",
            "backendReqs",
            "pkg",
            "webPkg",
            "frontendPkg",
            "gradleKts",
            "gradle",
            "appGradleKts",
            "androidGradleKts",
            "pubspec",
            "gomod",
        ):
            blob = manifest.get(field)
            if isinstance(blob, dict) and blob.get("text"):
                blob_texts.append(blob["text"])
        combined = "\n".join(blob_texts)
        if combined:
            for skill_key, pattern in MANIFEST_PATTERNS:
                if pattern.search(combined):
                    add_skill(skill_key, is_recent=is_recent)

    ordered: dict[str, list[tuple[str, str]]] = {
        cat: [(label, badge) for label, badge in items.items()]
        for cat, items in discovered.items()
    }
    return ordered, recent_labels


def _replace_marker_block(content: str, marker: str, replacement: str) -> tuple[str, bool]:
    """Replace text between <!-- MARKER:START --> and <!-- MARKER:END --> comments."""
    pattern = re.compile(
        rf"(<!--\s*{re.escape(marker)}:START\s*-->)(.*?)(<!--\s*{re.escape(marker)}:END\s*-->)",
        re.DOTALL,
    )
    match = pattern.search(content)
    if not match:
        return content, False
    updated = (
        content[: match.end(1)]
        + "\n"
        + replacement.strip("\n")
        + "\n"
        + content[match.start(3) :]
    )
    return updated, True


def _extract_existing_badges(block: str) -> dict[str, list[tuple[str, str]]]:
    """Parse existing markdown badges per category inside FLIGHT_LOADOUT."""
    categories: dict[str, list[tuple[str, str]]] = {CAT_LANG: [], CAT_CLOUD: [], CAT_TOOLS: []}
    current_cat: str | None = None
    badge_re = re.compile(r"!\[([^\]]+)\]\(([^)]+)\)")
    for line in block.splitlines():
        stripped = line.strip()
        heading = stripped.strip("*").strip()
        if heading in categories:
            current_cat = heading
            continue
        if current_cat:
            for m in badge_re.finditer(stripped):
                categories[current_cat].append((m.group(1), m.group(0)))
    return categories


def _format_repo_list(repos: list[dict[str, Any]]) -> str:
    """Format active repositories as human-readable markdown items."""
    parts = []
    for repo in repos:
        if repo.get("isPrivate"):
            parts.append(f"**{repo['name']}**")
        else:
            parts.append(f"[{repo['name']}]({repo['url']})")
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f"{parts[0]} and {parts[1]}"
    return f"{', '.join(parts[:-1])}, and {parts[-1]}"


def update_readme(
    readme_path: Path,
    data: dict[str, Any],
    *,
    include_private_repos: bool = False,
    private_allowlist: set[str] | None = None,
    active_days: int = 90,
    max_active_repos: int = 3,
) -> bool:
    """Update marked README sections from live GitHub repo data."""
    if not readme_path.exists():
        print(f"README not found at {readme_path}; skipping README update.")
        return False

    content = readme_path.read_text(encoding="utf-8")
    original = content
    as_of = dt.date.fromisoformat(data["today"]) if data.get("today") else dt.datetime.now(dt.timezone.utc).date()

    # 1. ACTIVE_BUILD
    active_repos = select_active_repos(
        data.get("repos", []),
        data["login"],
        as_of,
        active_days=active_days,
        max_repos=max_active_repos,
        private_allowlist=private_allowlist,
    )
    if active_repos:
        building_line = (
            f"- 🔭 **Building:** {BASE_BUILDING_PREFIX.replace(', and ', ', ')} "
            f"— actively working on {_format_repo_list(active_repos)}"
        )
    else:
        building_line = f"- 🔭 **Building:** {BASE_BUILDING_PREFIX}"
    content, ok_build = _replace_marker_block(content, "ACTIVE_BUILD", building_line)
    if not ok_build:
        print("Warning: ACTIVE_BUILD markers not found in README.md")

    # 2. Discover stack across repos & manifests
    discovered_badges, recent_labels = discover_stack(
        data.get("repos", []),
        data.get("manifests", {}),
        as_of,
        include_private=include_private_repos,
        active_days=active_days,
    )

    # 3. EXPLORING (preserve curated line, append up to 3 newly active skills)
    exp_match = re.search(
        r"<!--\s*EXPLORING:START\s*-->(.*?)<!--\s*EXPLORING:END\s*-->",
        content,
        re.DOTALL,
    )
    if exp_match:
        existing_exp = exp_match.group(1).strip()
        if existing_exp:
            # Strip any previously generated suffix before checking duplicates.
            base = existing_exp.split(" · Recently using:", 1)[0].strip()
            base_lower = base.lower()
            new_items = [lbl for lbl in recent_labels if lbl.lower() not in base_lower][:3]
            updated_exp = f"{base} · Recently using: {', '.join(new_items)}" if new_items else base
            content, _ = _replace_marker_block(content, "EXPLORING", updated_exp)
    else:
        print("Warning: EXPLORING markers not found in README.md")

    # 4. FLIGHT_LOADOUT (preserve curated badges and append discovered badges)
    loadout_match = re.search(
        r"<!--\s*FLIGHT_LOADOUT:START\s*-->(.*?)<!--\s*FLIGHT_LOADOUT:END\s*-->",
        content,
        re.DOTALL,
    )
    if loadout_match:
        existing = _extract_existing_badges(loadout_match.group(1))
        sections: list[str] = []
        for category in (CAT_LANG, CAT_CLOUD, CAT_TOOLS):
            merged: list[str] = []
            seen: set[str] = set()
            for label, badge in existing.get(category, []):
                key = canonicalize_skill(label)
                if key not in seen:
                    seen.add(key)
                    merged.append(badge)
            for label_key, badge in discovered_badges.get(category, []):
                key = canonicalize_skill(label_key)
                if key not in seen:
                    seen.add(key)
                    merged.append(badge)
            sections.append(f"**{category}**  \n" + "\n".join(merged))
        content, _ = _replace_marker_block(content, "FLIGHT_LOADOUT", "\n\n".join(sections))
    else:
        print("Warning: FLIGHT_LOADOUT markers not found in README.md")

    if content != original:
        readme_path.write_text(content, encoding="utf-8")
        print(f"Updated {readme_path}")
        return True
    print(f"No README changes needed for {readme_path}")
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate profile SVG assets.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "SwarajJalkote"))
    parser.add_argument("--out-dir", default="assets")
    parser.add_argument("--readme", default=None, help="Optional README path to update marked telemetry sections.")
    parser.add_argument("--demo", action="store_true", help="Force local demo data generation.")
    args = parser.parse_args()

    metrics_token = os.environ.get("METRICS_TOKEN")
    token = metrics_token or os.environ.get("GITHUB_TOKEN")
    include_private = parse_bool_env(
        os.environ.get("INCLUDE_PRIVATE_REPOS"),
        default=False,
    )
    private_allowlist = parse_allowlist(os.environ.get("PRIVATE_REPO_ALLOWLIST"))
    private_commit_mode = (os.environ.get("PRIVATE_COMMIT_MODE") or "masked").strip().lower()
    power_ups_override = apply_power_ups_override(os.environ.get("POWER_UPS"))
    active_days = int(os.environ.get("ACTIVE_DAYS") or "90")
    max_active_repos = int(os.environ.get("MAX_ACTIVE_REPOS") or "3")

    if args.demo or not token:
        data = build_demo_data(args.username)
        mode = "demo"
    else:
        data = fetch_github_data(
            args.username,
            token,
            include_private_repos=include_private,
            private_allowlist=private_allowlist,
            private_commit_mode=private_commit_mode,
        )
        mode = "live"

    if power_ups_override:
        data["languages"] = power_ups_override

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "flight-grid.svg").write_text(render_flight_grid_svg(data), encoding="utf-8")
    (out_dir / "pilot-about.svg").write_text(render_pilot_about_svg(data), encoding="utf-8")
    (out_dir / "flight-log.svg").write_text(render_flight_log_svg(data), encoding="utf-8")
    print(f"Generated profile SVGs ({mode} mode) in {out_dir}")
    if mode == "live":
        lang_names = [l["name"] for l in data.get("languages", [])]
        private_label = str(data["privateRepoCount"]) if data.get("privateRepoCount", 0) > 0 else ("*" if data.get("restrictedContributions", 0) > 0 else "0")
        print(
            f"Telemetry: {data['repoCount']} public, {private_label} private repos | "
            f"private_contributions={data.get('restrictedContributions', 0)} | languages={lang_names}"
        )

    if args.readme:
        update_readme(
            Path(args.readme),
            data,
            include_private_repos=include_private or mode == "demo",
            private_allowlist=private_allowlist,
            active_days=active_days,
            max_active_repos=max_active_repos,
        )


if __name__ == "__main__":
    main()
