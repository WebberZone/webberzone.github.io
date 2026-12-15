#!/usr/bin/env python3
"""
Refresh webberzone.github.io hero aggregates and per-plugin GitHub meta
(stars/forks) for free plugins listed in scripts/free-plugins.json.

Data sources:
  - WordPress.org Plugins API (active_installs, downloaded)
  - GitHub REST API (stargazers_count, forks_count) via `gh api`

Usage (from repo root):
  python3 scripts/refresh-github-io-stats.py          # update index.html
  python3 scripts/refresh-github-io-stats.py --check  # print diff only
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = Path(__file__).resolve().parent / "free-plugins.json"
INDEX_PATH = REPO_ROOT / "index.html"
GITHUB_ORG = "WebberZone"
WP_API = "https://api.wordpress.org/plugins/info/1.2/"


def load_config() -> list[dict]:
    data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return data["plugins"]


def wp_plugin_info(slug: str) -> dict:
    query = urllib.parse.urlencode(
        {
            "action": "plugin_information",
            "request[slug]": slug,
            "request[fields][downloaded]": "1",
            "request[fields][active_installs]": "1",
        }
    )
    url = f"{WP_API}?{query}"
    with urllib.request.urlopen(url, timeout=60) as resp:
        body = json.load(resp)
    if body.get("error"):
        raise RuntimeError(f"wordpress.org: {slug}: {body['error']}")
    return body


def gh_repo_stats(repo: str) -> dict:
    cmd = ["gh", "api", f"repos/{GITHUB_ORG}/{repo}", "--jq", "."]
    try:
        out = subprocess.check_output(cmd, text=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"github: {repo}: gh api failed") from exc
    data = json.loads(out)
    return {
        "stargazers_count": int(data.get("stargazers_count", 0)),
        "forks_count": int(data.get("forks_count", 0)),
    }


def floor_to(n: int, step: int) -> int:
    return (n // step) * step


def fmt_hero_downloads(downloads: int) -> int:
    """Match index.html counter JS (uses raw count; fmt() renders e.g. 4.9M+)."""
    return downloads


def fmt_timeline_downloads(downloads: int) -> str:
    if downloads >= 1_000_000:
        label = f"{downloads / 1_000_000:.1f}".rstrip("0").rstrip(".")
        return f"{label}M+"
    if downloads >= 1_000:
        return f"{round(downloads / 1_000)}K+"
    return f"{downloads}+"


def fmt_timeline_sites(active_installs: int) -> str:
    rounded = floor_to(active_installs, 1_000)
    return f"{rounded:,}+"


def fmt_footer_millions(downloads: int) -> str:
    if downloads >= 1_000_000:
        return f"{downloads / 1_000_000:.1f}".rstrip("0").rstrip(".")
    return f"{downloads / 1_000:.0f}"


def build_repo_meta(gh: dict) -> str:
    parts: list[str] = []
    stars = gh["stargazers_count"]
    forks = gh["forks_count"]
    if stars > 0:
        parts.append(f"<span>⭐ {stars}</span>")
    if forks > 0:
        parts.append(f"<span>🍴 {forks}</span>")
    parts.append("<span>PHP</span>")
    return "\n            ".join(parts)


def replace_data_target(html: str, stat: str, value: int) -> str:
    pattern = re.compile(
        rf'(<div class="hero-stat-num" data-stat="{re.escape(stat)}" data-target=")(\d+)(")',
    )
    new_html, n = pattern.subn(rf"\g<1>{value}\g<3>", html, count=1)
    if n != 1:
        raise RuntimeError(f"Could not update hero stat data-stat={stat!r}")
    return new_html


def replace_inner_stat(html: str, stat: str, new_inner: str) -> str:
    pattern = re.compile(
        rf'(<[^>]+data-stat="{re.escape(stat)}"[^>]*>)(.*?)(</[^>]+>)',
        re.DOTALL,
    )
    new_html, n = pattern.subn(rf"\g<1>{new_inner}\g<3>", html, count=1)
    if n != 1:
        raise RuntimeError(f"Could not update element data-stat={stat!r}")
    return new_html


def replace_repo_meta(html: str, gh_repo: str, meta_html: str) -> str:
    # Card contains data-gh-repo on .repo-card; repo-meta is first match inside that card.
    card_pat = re.compile(
        rf'(<div class="repo-card[^"]*"[^>]*data-gh-repo="{re.escape(gh_repo)}"[^>]*>.*?)'
        rf'(<div class="repo-meta">\s*)(.*?)(\s*</div>)',
        re.DOTALL,
    )
    new_html, n = card_pat.subn(rf"\1\2{meta_html}\4", html, count=1)
    if n != 1:
        raise RuntimeError(f"Could not update repo-meta for data-gh-repo={gh_repo!r}")
    return new_html


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fetch live stats and print a summary without writing index.html",
    )
    args = parser.parse_args()

    plugins = load_config()
    wp_rows: list[dict] = []
    gh_rows: dict[str, dict] = {}

    total_downloads = 0
    total_active = 0

    for entry in plugins:
        slug = entry["slug"]
        gh_repo = entry["github_repo"]
        wp = wp_plugin_info(slug)
        gh = gh_repo_stats(gh_repo)
        downloads = int(wp["downloaded"])
        active = int(wp["active_installs"])
        total_downloads += downloads
        total_active += active
        wp_rows.append(
            {
                "slug": slug,
                "downloads": downloads,
                "active_installs": active,
            }
        )
        gh_rows[gh_repo] = gh

    hero_sites = floor_to(total_active, 1_000)
    hero_downloads = fmt_hero_downloads(total_downloads)
    plugin_count = len(plugins)

    timeline = f"{fmt_timeline_sites(total_active)} Sites — {fmt_timeline_downloads(total_downloads)} Downloads"
    footer_millions = fmt_footer_millions(total_downloads)

    print("WordPress.org (free plugins in #plugins)")
    for row in wp_rows:
        print(
            f"  {row['slug']}: {row['active_installs']:,} active, {row['downloads']:,} downloads"
        )
    print(f"  TOTAL: {total_active:,} active, {total_downloads:,} downloads")
    print()
    print("Hero / copy targets")
    print(f"  Active sites (floor 1k): {hero_sites:,}+  [data-target={hero_sites}]")
    print(f"  Total downloads: {hero_downloads:,}  [displays as timeline {fmt_timeline_downloads(total_downloads)}]")
    print(f"  Free plugin count: {plugin_count}")
    print(f"  Timeline: {timeline}")
    print(f"  Footer: … downloaded over {footer_millions} million times.")
    print()
    print("GitHub repo-meta")
    for entry in plugins:
        gh = gh_rows[entry["github_repo"]]
        print(
            f"  {entry['github_repo']}: ⭐ {gh['stargazers_count']}, 🍴 {gh['forks_count']}"
        )

    if args.check:
        return 0

    html = INDEX_PATH.read_text(encoding="utf-8")
    html = replace_data_target(html, "active-sites", hero_sites)
    html = replace_data_target(html, "total-downloads", hero_downloads)
    html = replace_data_target(html, "free-plugin-count", plugin_count)
    html = replace_inner_stat(html, "aggregate-headline", timeline)
    html = replace_inner_stat(
        html,
        "footer-download-copy",
        (
            f"A WordPress veteran since 2003 and plugin developer since 2005, Ajay has spent over two decades "
            f"crafting free, open-source tools that help WordPress site owners enhance user experience, improve "
            f"engagement, and grow their audiences. His plugins have been downloaded over {footer_millions} million times."
        ),
    )
    sites_label = fmt_timeline_sites(total_active).replace("+", "")
    html = replace_inner_stat(
        html,
        "footer-sites-tagline",
        (
            "Free, open-source WordPress plugins for user retention and engagement. "
            f"Trusted by {sites_label}+ sites since 2005."
        ),
    )

    for entry in plugins:
        html = replace_repo_meta(
            html,
            entry["github_repo"],
            build_repo_meta(gh_rows[entry["github_repo"]]),
        )

    INDEX_PATH.write_text(html, encoding="utf-8")
    print(f"Updated {INDEX_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())