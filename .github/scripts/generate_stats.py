#!/usr/bin/env python3

import html
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path


API_URL = "https://api.github.com"
ACCENT = "#a3e635"
BACKGROUND = "#0d1117"
FOREGROUND = "#c9d1d9"
MUTED = "#8b949e"
LANGUAGE_COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "CSS": "#563d7c",
    "Go": "#00add8",
    "HTML": "#e34c26",
    "Java": "#b07219",
    "JavaScript": "#f1e05a",
    "Python": "#3572a5",
    "Rust": "#dea584",
    "Shell": "#89e051",
    "TypeScript": "#3178c6",
}


def api_get(path, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats-generator",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"{API_URL}{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def get_repositories(username, token):
    repositories = []
    page = 1
    while True:
        query = urllib.parse.urlencode(
            {"type": "owner", "per_page": 100, "page": page, "sort": "updated"}
        )
        batch = api_get(f"/users/{username}/repos?{query}", token)
        repositories.extend(repository for repository in batch if not repository["fork"])
        if len(batch) < 100:
            return repositories
        page += 1


def svg_start(title, width=430, height=165):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title, quote=True)}">',
        f'<rect width="{width}" height="{height}" rx="8" fill="{BACKGROUND}" stroke="#30363d"/>',
        f'<text x="24" y="30" fill="{ACCENT}" font-family="Verdana, sans-serif" font-size="16" font-weight="600">{html.escape(title)}</text>',
    ]


def write_stats(username, repositories, user, output_dir):
    total_stars = sum(repository["stargazers_count"] for repository in repositories)
    total_forks = sum(repository["forks_count"] for repository in repositories)
    metrics = [
        ("Repositories", len(repositories)),
        ("Stars", total_stars),
        ("Forks", total_forks),
        ("Followers", user["followers"]),
    ]
    svg = svg_start(f"GitHub Stats - {username}")
    for index, (label, value) in enumerate(metrics):
        x = 24 + (index % 2) * 210
        y = 75 + (index // 2) * 57
        svg.append(
            f'<text x="{x}" y="{y}" fill="{MUTED}" font-family="Verdana, sans-serif" font-size="12">{label}</text>'
        )
        svg.append(
            f'<text x="{x}" y="{y + 23}" fill="{FOREGROUND}" font-family="Verdana, sans-serif" font-size="19" font-weight="600">{value:,}</text>'
        )
    svg.append("</svg>")
    (output_dir / "github-stats.svg").write_text("\n".join(svg), encoding="utf-8")


def write_languages(username, repositories, token, output_dir):
    totals = {}
    for repository in repositories:
        languages = api_get(
            f"/repos/{username}/{repository['name']}/languages", token
        )
        for language, size in languages.items():
            totals[language] = totals.get(language, 0) + size

    top_languages = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:5]
    total_bytes = sum(totals.values())
    svg = svg_start(f"Top Languages - {username}")
    if not top_languages:
        svg.append(
            f'<text x="24" y="88" fill="{MUTED}" font-family="Verdana, sans-serif" font-size="13">No language data yet</text>'
        )
    else:
        max_bytes = top_languages[0][1]
        for index, (language, size) in enumerate(top_languages):
            y = 58 + index * 21
            percentage = size * 100 / total_bytes
            bar_width = max(4, round(size * 205 / max_bytes))
            color = LANGUAGE_COLORS.get(language, ACCENT)
            label = html.escape(language)
            svg.append(
                f'<text x="24" y="{y + 10}" fill="{FOREGROUND}" font-family="Verdana, sans-serif" font-size="11">{label}</text>'
            )
            svg.append(
                f'<rect x="150" y="{y}" width="205" height="8" rx="4" fill="#30363d"/>'
            )
            svg.append(
                f'<rect x="150" y="{y}" width="{bar_width}" height="8" rx="4" fill="{color}"/>'
            )
            svg.append(
                f'<text x="400" y="{y + 9}" text-anchor="end" fill="{MUTED}" font-family="Verdana, sans-serif" font-size="10">{percentage:.1f}%</text>'
            )
    svg.append("</svg>")
    (output_dir / "top-langs.svg").write_text("\n".join(svg), encoding="utf-8")


def main():
    username = os.environ["GITHUB_REPOSITORY_OWNER"]
    token = os.environ.get("GITHUB_TOKEN", "")
    output_dir = Path(os.environ.get("OUTPUT_DIR", "dist"))
    output_dir.mkdir(parents=True, exist_ok=True)

    user = api_get(f"/users/{username}", token)
    repositories = get_repositories(username, token)
    write_stats(username, repositories, user, output_dir)
    write_languages(username, repositories, token, output_dir)


if __name__ == "__main__":
    main()
