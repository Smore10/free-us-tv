"""Build a combined English-only US playlist (Pluto TV + Samsung TV Plus)
and one merged TV guide that covers every channel in it.

Runs daily on GitHub Actions. Outputs: playlist.m3u and epg.xml.gz
"""
import collections
import gzip
import io
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

M3U = "https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/main/playlists/{}.m3u"
EPG = "https://github.com/matthuisman/i.mjh.nz/raw/master/{}/us.xml.gz"

# The guide link written into the playlist. On GitHub this points at this repo's own epg.xml.gz.
repo = os.environ.get("GITHUB_REPOSITORY", "YOUR-NAME/free-us-tv")
EPG_URL = f"https://raw.githubusercontent.com/{repo}/main/epg.xml.gz"

SPANISH = re.compile(
    r"\b(en español|español|espanol|latino|noticias|novela|novelas|películas|peliculas|cine|"
    r"univision|telemundo|azteca|vix|estrella|canal|deportes|clásico|acción|n\+)\b", re.I)

# Rename Samsung's groups to Pluto's names so each category appears once
GROUP_MAP = {
    "Sports & Outdoors": "Sports", "Motor Sports": "Sports", "Action & Drama": "Drama",
    "Home & Food": "Home + Food", "Reality TV": "Reality", "Crime": "True Crime",
    "News & Opinion": "News + Opinion", "Nature, History & Science": "History + Science",
    "Sci-Fi & Horror": "Sci-Fi", "Reality Competition": "Competition Reality",
    "Western & Classic TV": "Classic TV", "Anime & Gaming": "Anime",
    "Game Shows": "Daytime + Game Shows", "Music": "Music Videos",
    "Lifestyle & Pop Culture": "Entertainment",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def parse_m3u(text):
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        if line.startswith("#EXTINF"):
            j = i + 1
            while j < len(lines) and lines[j].startswith("#"):
                j += 1
            out.append([line, lines[i + 1:j + 1]])
    return out


def name(line):
    return line.rsplit(",", 1)[-1].strip()


def attr(line, key):
    m = re.search(key + r'="([^"]*)"', line)
    return m.group(1) if m else ""


def norm(n):
    n = n.lower()
    n = re.sub(r"\b(by|from)\b.*", "", n)
    n = re.sub(r"\(.*?\)|\[.*?\]", "", n)
    n = re.sub(r"\b(hd|tv|channel|the|network|east|west|us|usa)\b", "", n)
    return re.sub(r"[^a-z0-9]", "", n)


def main():
    pluto = parse_m3u(fetch(M3U.format("plutotv_us")).decode("utf-8", "ignore"))
    samsung = parse_m3u(fetch(M3U.format("samsungtvplus_us")).decode("utf-8", "ignore"))

    seen, keep, stats = set(), [], collections.Counter()
    for source, items in (("pluto", pluto), ("samsung", samsung)):
        for line, rest in items:
            n, g = name(line), attr(line, "group-title")
            if g in ("En Español", "Latino") or SPANISH.search(n):
                stats[f"{source} spanish removed"] += 1
                continue
            if norm(n) in seen:
                stats[f"{source} duplicates removed"] += 1
                continue
            seen.add(norm(n))
            if source == "samsung" and g in GROUP_MAP:
                line = line.replace(f'group-title="{g}"', f'group-title="{GROUP_MAP[g]}"')
            keep.append((line, rest))

    keep.sort(key=lambda x: (attr(x[0], "group-title").lower(), name(x[0]).lower()))
    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write(f'#EXTM3U url-tvg="{EPG_URL}"\n')
        for line, rest in keep:
            f.write(line + "\n" + "\n".join(rest) + "\n")

    # Merge both guides, keeping only channels that are in the playlist
    wanted = {attr(line, "tvg-id") for line, _ in keep}
    root = ET.Element("tv", {"generator-info-name": "free-us-tv"})
    channels, programmes = [], []
    for svc in ("PlutoTV", "SamsungTVPlus"):
        tree = ET.parse(io.BytesIO(gzip.decompress(fetch(EPG.format(svc)))))
        for ch in tree.getroot().iter("channel"):
            if ch.get("id") in wanted:
                channels.append(ch)
        for p in tree.getroot().iter("programme"):
            if p.get("channel") in wanted:
                programmes.append(p)
    root.extend(channels)
    root.extend(programmes)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    with gzip.open("epg.xml.gz", "wb") as f:
        f.write(data)

    covered = {c.get("id") for c in channels}
    print(f"{len(keep)} channels, {len(covered)} with guide data, {len(programmes)} listings")
    print(dict(stats))


if __name__ == "__main__":
    main()
