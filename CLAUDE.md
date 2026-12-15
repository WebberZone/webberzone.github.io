# CLAUDE.md

Guidance for Claude Code and other AI agents working in the **webberzone.github.io** repository (GitHub Pages landing page for WebberZone).

## Refreshing free-plugin stats

Public numbers on `index.html` come from WordPress.org (active installs, lifetime downloads) and GitHub (stars, forks) for the nine plugins in the **Free WordPress Plugins** section (`#plugins`). Retired listings, utility connectors, and premium products are out of scope.

```bash
cd webberzone.github.io
python3 scripts/refresh-github-io-stats.py --check   # preview live totals
python3 scripts/refresh-github-io-stats.py         # rewrite index.html hooks
```

- Plugin list: `scripts/free-plugins.json` (add a slug and `data-gh-repo` on the new card when you add a free plugin to the page).
- Requires network access, `gh` authenticated for `repos/WebberZone/*`.
- **Active sites** in the hero uses the sum of `active_installs`, rounded down to the nearest 1,000 (matches conservative marketing copy).
- **Downloads** use the raw sum; the hero counter JS formats millions (e.g. `4856702` → `4.9M+`).
- **Plugin count** is the length of `free-plugins.json`, not all repos on the org.

HTML hooks updated by the script: `data-stat` on hero figures, timeline headline, footer bio and footer sites line; `data-gh-repo` + `.repo-meta` on each free plugin card.