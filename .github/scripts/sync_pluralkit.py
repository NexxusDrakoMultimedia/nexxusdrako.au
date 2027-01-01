#!/usr/bin/env python3
"""Update the system pages from the public PluralKit API.

PluralKit is the source of truth for bios, names, pronouns, group text and group
membership. Only public data is read, so no token is needed. Changes this can't
make safely (new members, for example) are printed as notes for a person.
"""
import datetime
import html
import json
import re
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

API = "https://api.pluralkit.me/v2/systems/fprvoo"
ROOT = Path(__file__).resolve().parents[2]
SYSTEM, ABOUT, LLMS, SITEMAP = (
    "about/system/index.html", "about/index.html", "llms.txt", "sitemap.xml")
WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
         "fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()

SECTION = re.compile(r'      <section class="member-group".*?\n      </section>\n', re.S)
CARD = re.compile(r' {10}<li>\n {12}<article class="nd-card">.*?\n {10}</li>\n', re.S)
TITLE = re.compile(r'(<h4 class="nd-card-title">)(.*?)(</h4>)')
FULL = re.compile(r'(<p class="body-sm muted">)(.*?)(</p>)')
TAG = re.compile(r'(<span class="nd-tag">)(.*?)(</span>)')
DESC = re.compile(r'(?: {16}<p class="nd-card-desc">.*?</p>\n)+')


class SyncError(Exception):
    """The page or the API isn't in the expected shape, so nothing is written."""


def fetch(path=""):
    request = urllib.request.Request(API + path, headers={"User-Agent": "pluralkit-site-sync/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def esc(text):
    return html.escape(text.strip(), quote=False)


def paragraphs(text):
    parts = re.split(r"\n\s*\n", (text or "").replace("\r", ""))
    return [esc(p).replace("\n", "<br>") for p in parts if p.strip()]


def put(pattern, text, value):
    """Replace the middle group of a pattern that must match exactly once."""
    pattern = re.compile(pattern, re.S) if isinstance(pattern, str) else pattern
    new, count = pattern.subn(lambda m: m[1] + value + m[3], text)
    if count != 1:
        raise SyncError(f"expected one match, found {count}: {pattern.pattern}")
    return new


def block(paras, indent):
    return "".join(f"{' ' * indent}<p>{p}</p>\n" for p in paras)


def sync(files, system, members, groups):
    """Return (updated files, notes). `files` maps repo paths to their text."""
    files, notes = dict(files), []
    if not members or not groups:
        raise SyncError("PluralKit returned no public members or groups")
    label = lambda x: (x.get("display_name") or x["name"]).strip()
    by_name = {label(m): m for m in members}
    if len(by_name) != len(members):
        raise SyncError("two PluralKit members share a display name")
    by_uuid = {m["uuid"]: label(m) for m in members}
    page = files[SYSTEM]

    # System bio. The trailing link back to this site is only useful on PluralKit.
    bio = [p for p in paragraphs(system.get("description"))
           if p.rstrip("/") != "https://nexxusdrako.au"]
    if bio:
        page = put(r'(<div class="system-bio">\n)(.*?)( {6}</div>)', page, block(bio, 8))
    else:
        notes.append("The system description is empty or private, so the site's text was kept.")

    # Update each card in place, keeping its avatar and alt text.
    cards, full_names = {}, {}
    for card in CARD.findall(page):
        name = html.unescape(TITLE.search(card)[2])
        old_full = FULL.search(card)[2]
        member = by_name.get(name)
        if member is None:
            full_names[old_full] = None
            notes.append(f"Removed {name}: no longer a public PluralKit member. "
                         "Their avatar file is still in the repo.")
            continue
        full_names[old_full] = member
        card = put(FULL, card, esc(member["name"]))
        if member.get("pronouns"):
            card = put(TAG, card, esc(member["pronouns"]))
        else:
            notes.append(f"{name} has no public pronouns, so the site's were kept.")
        desc = paragraphs(member.get("description"))
        if desc:
            text = "".join(f'{" " * 16}<p class="nd-card-desc">{p}</p>\n' for p in desc)
            card, count = DESC.subn(lambda _: text, card)
            if count != 1:
                raise SyncError(f"unexpected bio markup for {name}")
        else:
            notes.append(f"{name}'s description is empty or private, so the site's text was kept.")
        cards[name] = card
    if not cards:
        raise SyncError("no site profile matches a PluralKit member")
    for name in by_name:
        if name not in cards:
            notes.append(f"{name} is on PluralKit but has no site profile. "
                         "Add a card with an avatar and alt text by hand.")

    # Rebuild each group's card list from PluralKit membership.
    placed, matched = set(), set()

    def update_section(match):
        section = match[0]
        title = html.unescape(re.search(r"<h3[^>]*>(.*?)</h3>", section)[1])
        found = [g for g in groups if label(g) in title]
        if len(found) != 1:
            raise SyncError(f"site group '{title}' matches {len(found)} PluralKit groups")
        group = found[0]
        matched.add(group["id"])
        desc = paragraphs(group.get("description"))
        if desc:
            section = put(r'(<div class="group-desc">\n)(.*?)( {8}</div>)', section, block(desc, 10))
        else:
            notes.append(f"The {title} description is empty or private, so the site's text was kept.")
        current = [html.unescape(TITLE.search(c)[2]) for c in CARD.findall(section)]
        wanted = [by_uuid[u] for u in group.get("members") or [] if u in by_uuid]
        order = ([n for n in current if n in wanted]
                 + sorted(n for n in wanted if n not in current))
        order = [n for n in order if n in cards and n not in placed]
        placed.update(order)
        return put(r'(<ul class="card-grid">\n)(.*?)( {8}</ul>)', section,
                   "".join(cards[n] for n in order))

    page = SECTION.sub(update_section, page)
    lost = [n for n in cards if n not in placed]
    if lost:
        raise SyncError("in no PluralKit group shown on the site: " + ", ".join(lost))
    for group in groups:
        if group["id"] not in matched:
            notes.append(f"The PluralKit group {label(group)} isn't on the site.")

    # Counts, and the list of names on the About page.
    number = WORDS[len(cards)] if len(cards) < len(WORDS) else str(len(cards))
    count = lambda text: re.sub(r"\b[\w-]+(?= alters, one body)", number, text)
    files[SYSTEM], files[LLMS] = count(page), count(files[LLMS])
    about = put(r"(There are )([\w-]+)( of us right now)", files[ABOUT], number)
    for old_full, member in full_names.items():
        item = re.compile(r"          <li>" + re.escape(old_full) + r" \([^)]*\)(.*?)</li>\n")
        if len(item.findall(about)) != 1:
            raise SyncError(f"{html.unescape(old_full)} isn't listed once on the About page")

        def line(m):
            if member is None:
                return ""
            pronouns = member.get("pronouns")
            if not pronouns:
                return m[0].replace(old_full, esc(member["name"]), 1)
            return f"          <li>{esc(member['name'])} ({esc(pronouns)}){m[1]}</li>\n"
        about = item.sub(line, about)
    files[ABOUT] = about
    return files, notes


def main():
    paths = (SYSTEM, ABOUT, LLMS, SITEMAP)
    old = {p: (ROOT / p).read_text(encoding="utf-8") for p in paths}
    new, notes = sync(old, fetch(), fetch("/members"), fetch("/groups?with_members=true"))
    today = datetime.datetime.now(ZoneInfo("Australia/Brisbane")).date().isoformat()
    for page, url in ((SYSTEM, "about/system/"), (ABOUT, "about/")):
        if new[page] != old[page]:
            new[SITEMAP] = put(
                rf"(<loc>https://nexxusdrako\.au/{url}</loc>\n\s*<lastmod>)([\d-]+)(</lastmod>)",
                new[SITEMAP], today)
    for path in paths:
        if new[path] != old[path]:
            (ROOT / path).write_text(new[path], encoding="utf-8")
            print(f"updated {path}", file=sys.stderr)
    for note in notes:
        print(f"- {note}")


if __name__ == "__main__":
    try:
        main()
    except SyncError as error:
        sys.exit(f"PluralKit sync stopped, nothing written: {error}")
