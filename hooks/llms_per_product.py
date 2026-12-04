"""One plain-Markdown file per application, beside llms.txt and llms-full.txt.

llms-full.txt holds every page of the site, which is more than most AI assistants will take in
at once. This writes llms-full-<application>.txt for each application section of llms.txt (the
Overview section is left out), made of the Markdown copies of that section's pages, in the order
llms.txt lists them.

Runs after the llmstxt plugin, which writes llms.txt and the per-page index.md files this reads.
"""

from __future__ import annotations

import re
from pathlib import Path

LINK = re.compile(r"^- \[(?P<title>[^\]]+)\]\((?P<url>[^)]+)\)")


def on_post_build(config, **kwargs):
    site = Path(config["site_dir"])
    index = site / "llms.txt"
    if not index.exists():
        return
    base = (config.get("site_url") or "").rstrip("/") + "/"

    sections: dict[str, list[tuple[str, str]]] = {}
    current = None
    for line in index.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current and (match := LINK.match(line)):
            sections[current].append((match["title"], match["url"]))

    for name, pages in sections.items():
        if name == "Overview" or not pages:
            continue
        # The application's folder, from its first page's address: cert-alert, syncd, ...
        slug = pages[0][1].removeprefix(base).split("/", 1)[0]
        parts = [f"# {name}\n\n> Every page of the {name} documentation, from {base}\n"]
        for title, url in pages:
            page = site / url.removeprefix(base)
            if page.exists():
                parts.append(f"\n\n<!-- {url} -->\n\n" + page.read_text(encoding="utf-8").strip() + "\n")
        (site / f"llms-full-{slug}.txt").write_text("".join(parts), encoding="utf-8")
