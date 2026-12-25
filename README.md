## WebberZone on Github

[WebberZone](https://webberzone.com) is home to some of the best free WordPress plugins to help you enhance the experience of visitors to your site. WebberZone is run by Ajay D’Souza who has been a WordPress user from 2003 and a WordPress plugin developer since 2005.

### Refresh homepage stats

```bash
python3 scripts/refresh-github-io-stats.py --check
python3 scripts/refresh-github-io-stats.py
```

See `AGENTS.md` for scope (free `#plugins` listings only) and HTML hooks.


## Search discovery

The root sitemap index includes the directory, Kit Subscriber Audit and each project linked as an absolute GitHub Pages project homepage in index.html. Link new projects with a trailing slash and publish sitemap.xml in that project. For Astro, reference the URL sets directly in sitemap-index.xml and add further shards if Code Library outgrows sitemap-0.xml. Keep the public verification files at the host root.

Run `python3 scripts/indexnow.py` to check the live index without submitting. The IndexNow action runs every six hours and can also be dispatched manually. It compares HTML hashes with the last successful cached state. A first run or evicted cache sends all eligible pages. A single failed page keeps its old hash for recovery. Look for warnings about unavailable sitemaps, redirects, missing canonicals or indexing restrictions.
