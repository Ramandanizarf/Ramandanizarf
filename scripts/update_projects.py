#!/usr/bin/env python3
"""Rewrite the Projects table in README.md with the most recently pushed repos."""
import json
import os
import re
import sys
import urllib.request

USER = os.environ.get("GH_USER", "Ramandanizarf")
README = os.environ.get("README_PATH", "README.md")
LIMIT = int(os.environ.get("PROJECT_LIMIT", "3"))
# Repos to never show, comma separated (the profile repo itself is always skipped).
EXCLUDE = {r.strip().lower() for r in os.environ.get("EXCLUDE_REPOS", "").split(",") if r.strip()}
EXCLUDE.add(USER.lower())

START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"


def fetch_repos():
    url = (
        f"https://api.github.com/users/{USER}/repos"
        "?type=owner&sort=pushed&direction=desc&per_page=50"
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "readme-projects-updater",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as resp:
        return json.load(resp)


def clean(text, limit=110):
    text = " ".join((text or "").split()).replace("|", "\\|")
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def build_table(repos):
    rows = ["| Project | Description | Stack |", "| :------ | :---------- | :---- |"]
    for repo in repos:
        stack = [repo["language"]] if repo.get("language") else []
        stack += [t for t in repo.get("topics", []) if t not in stack][:3]
        rows.append(
            "| [**{name}**]({url}) | {desc} | {stack} |".format(
                name=repo["name"],
                url=repo["html_url"],
                desc=clean(repo.get("description")) or "No description yet",
                stack=clean(", ".join(stack), 60) or "-",
            )
        )
    return "\n".join(rows)


def main():
    repos = [
        r
        for r in fetch_repos()
        if not r["fork"] and not r["archived"] and r["name"].lower() not in EXCLUDE
    ][:LIMIT]
    if not repos:
        print("No repos found, leaving README untouched.")
        return

    with open(README, encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(content):
        sys.exit(f"Markers {START} / {END} not found in {README}")

    block = f"{START}\n{build_table(repos)}\n{END}"
    updated = pattern.sub(lambda _: block, content)

    if updated == content:
        print("Projects already up to date.")
        return
    with open(README, "w", encoding="utf-8") as f:
        f.write(updated)
    print("Projects updated:", ", ".join(r["name"] for r in repos))


if __name__ == "__main__":
    main()
