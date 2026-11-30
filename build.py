"""Build a combined English-only US playlist (Pluto TV, Samsung TV Plus, Plex, Roku)
and one merged TV guide that covers every channel in it.

Runs daily on GitHub Actions.
Reads:   favorites.txt         (channel names to pin in a Favorites group at the top)
Writes:  playlist.m3u, epg.xml.gz
Updates: channel_numbers.json  (remembers every channel's number so it never changes)
"""
import collections
import gzip
import io
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

M3U = "https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/main/playlists/{}.m3u"
EPG = "https://github.com/matthuisman/i.mjh.nz/raw/master/{}.xml.gz"

# Earlier sources win when the same channel appears twice.
SOURCES = [  # (name, playlist file, guide file)
    ("pluto", "plutotv_us", "PlutoTV/us"),
    ("samsung", "samsungtvplus_us", "SamsungTVPlus/us"),
    ("plex", "plex_us", "Plex/us"),
    ("roku", "roku_all", "Roku/all"),
]

# The guide link written into the playlist. On GitHub this points at this repo's own epg.xml.gz.
repo = os.environ.get("GITHUB_REPOSITORY", "YOUR-NAME/free-us-tv")
EPG_URL = f"https://raw.githubusercontent.com/{repo}/main/epg.xml.gz"

FAVORITES_FILE = "favorites.txt"
NUMBERS_FILE = "channel_numbers.json"
FAVORITES_GROUP = "★ Favorites"
BLOCK = 400        # each group gets its own range of 400 numbers (e.g. 100-499)
FIRST_BLOCK = 100  # 1-99 are kept for Favorites

SPANISH_GROUPS = {"En Español", "Latino"}
SPANISH = re.compile(
    r"\b(en español|español|espanol|latino|latinus|noticias|novela|novelas|películas|peliculas|"
    r"cine|univision|telemundo|azteca|vix|estrella|canal|deportes|clásico|acción|n\+|gratis|"
    r"delito|caso cerrado|autopista|buen viaje|freetv|telediario|amor|cuando|vas o no vas|"
    r"venevisi\w*|caracol|sangre|ciencia|explora|familia|comercio|en alerta|estelar|concursos|"
    r"salvaje|naturaleza|novelisima|pelimex|pitufo|tarima|teleonce|misterios|asesinatos|"
    r"fiebre|ideas en|latina|latinx|wapa|brazuca|éxitos|exitos|del|de los|sin resolver)\b",
    re.I)
SPANISH_LETTERS = re.compile(r"[ñáíóú¿¡ç]", re.I)  # é is left out on purpose (Pokémon, Café)

# Rename other services' groups to Pluto's names so each category appears once
GROUP_MAP = {
    # Samsung
    "Sports & Outdoors": "Sports", "Motor Sports": "Sports", "Action & Drama": "Drama",
    "Home & Food": "Home + Food", "Reality TV": "Reality", "Crime": "True Crime",
    "News & Opinion": "News + Opinion", "Nature, History & Science": "History + Science",
    "Sci-Fi & Horror": "Sci-Fi", "Reality Competition": "Competition Reality",
    "Western & Classic TV": "Classic TV", "Anime & Gaming": "Anime",
    "Game Shows": "Daytime + Game Shows", "Music": "Music Videos",
    "Lifestyle & Pop Culture": "Entertainment",
    # Roku
    "TV & Entertainment": "Entertainment", "News": "News + Opinion", "Crime Drama": "True Crime",
    "Animated": "Kids", "Children-Music": "Kids", "Documentary": "History + Science",
    "Educational": "History + Science", "Environment": "Animals + Nature",
    "Animals": "Animals + Nature", "Cooking": "Home + Food", "Home Improvement": "Home + Food",
    "Auto & Motorsports": "Sports", "Pro Wrestling": "Sports", "Bowling": "Sports",
    "Card Games": "Sports", "Game Show": "Daytime + Game Shows", "Romance": "Drama",
    "Weather": "News + Opinion", "Paranormal": "Sci-Fi", "Gaming & Tech": "Anime",
    "Faith & Family": "Entertainment", "Health": "Entertainment", "Auction": "Reality",
    "Shopping": "Entertainment", "Other": "Entertainment",
}

# Plex puts every channel in one "United States" group, so guess a group from the name.
# First match wins; anything left over goes to Entertainment.
GUESS = [
    ("Season's Greetings", r"christmas|holiday|xmas"),
    ("Local News", r"local now|very carolina|wsoc|wxii|wyff"),
    ("News + Opinion", r"news|euronews|france 24|cheddar|weather|accuweather|bloomberg|politic|cnn|"
                       r"60 minutes|48 hours|today all day|usa today|reuters|yahoo finance|grio|"
                       r"prof g|vice\b|tmz"),
    ("Kids", r"kids|cartoon|beyblade|moonbug|toon|junior|baby|garfield|nick|pbs kids|"
             r"my little pony|power rangers|sonic|strawberry|teletubbies|wiggles|transformers|"
             r"yu-gi-oh|hasbro|ryan|pocket\.watch|preston|unspeakable|mrbeast|animation|"
             r"dungeons|pink panther|brat\b|skwad|dove\b"),
    ("Anime", r"anime"),
    ("Sports", r"sport|cornhole|bassmaster|fishing|f1\b|fight|cricket|bowling|racing|racer|wrestl|"
               r"aew|wwe|golf|pga|poker|boxing|kickbox|glory|mma|ufc|one championship|dazn|fifa|"
               r"motogp|nhra|speed|pickle|fuel tv|stadium|swac|pac-12|team usa|nesn|man city|"
               r"inter 24|strongman|hard knocks|jim rome|overtime|wired2fish|fish|waypoint|slopes|"
               r"outside\b|unbeaten|dp world|tennis|billiard|top gear|fifth gear|powernation|"
               r"outdoor|hunt|surf|ski\b|nfl|nba|mlb|nhl|soccer|football"),
    ("True Crime", r"crime|detective|court|dateline|forensic|justice|cops|murder|trials|"
                   r"investigat|mysteri|frost|nancy grace|live pd|on patrol|jail|trooper|sheriff|"
                   r"cold case|first 48|fbi|evil|behind bars|lockup|killer|medical examiner"),
    ("Travel", r"travel|nomad|journy|escapes"),
    ("Home + Food", r"food|cook|kitchen|chef|dine|home|craft|garden|renovat|diy|bride|bed\b|"
                    r"tastemade|gusto|yummy|emeril|jamie oliver|martha stewart|baking|menu|"
                    r"no reservations|this old house|design|property|tiny house|repair shop|"
                    r"antique|kfood|magnolia|how to|bob ross|spa\b"),
    ("Sci-Fi", r"sci-?fi|horror|paranormal|doctor who|farscape|dread|spoopy|beyond|dark matter|"
               r"cosmic|continuum|alien|monster|terror|scream|fear|andromeda|stargate|outer limits|"
               r"walking dead|z nation|ghost|unxplained|unidentified|shudder|asylum|fright|"
               r"midnight pulp|outpost|librarians|outersphere"),
    ("Westerns", r"western|bonanza|cowboy|gunsmoke|rifleman|wanted: dead|death valley"),
    ("Music Videos", r"music|rock|hits|country|listening|jazz|vevo|stingray|radio|xite|k-pop|"
                     r"hip-hop|r&b|trace|qello|veeps|concert|alternative|wu tang|"
                     r"\b80s\b|90s|'90s|y2k"),
    ("Animals + Nature", r"nature|animal|pet\b|pets|dog|cesar|wild|earth|paws"),
    ("History + Science", r"history|science|curiosity|space|planet|war\b|combat|documentar|"
                          r"discover|engineer|jobs|mythbusters|startalk|genealogy|mayday|"
                          r"get\.factual|medical"),
    ("Daytime + Game Shows", r"game show|feud|gladiator|dr\. phil|judge|price is|buzzr|"
                             r"deal or no deal|supermarket sweep|name game|quiz|wipeout|"
                             r"hot bench|doctors|wendy|gametv"),
    ("Comedy", r"comedy|sitcom|laugh|laff|lol!|funny|alf\b|corner gas|dick van dyke|lucy|"
               r"mr\. bean|carol burnett|johnny carson|graham norton|snl|ifc|portlandia|"
               r"kim's convenience|conners|anger management|lampoon|failarmy|"
               r"people are awesome|penn & teller|mst3k|are we there yet|hot ones"),
    ("Classic TV", r"classic|retro|flashback|vintage|nostalgi|\b(50|60|70)s\b|green acres|"
                   r"highway to heaven|addams|that girl|ed sullivan|shout!"),
    ("Reality", r"reality|bachelor|unscripted|real\b|housewi|extreme|auction|caught|dance moms|"
                r"duck dynasty|keeping up|say yes|love island|love &|married|biggest loser|"
                r"osbournes|wicked tuna|ice road|highway thru|ice pilots|jade|repo\b|"
                r"million dollar|bravo|wedding|nosey|confess|bondi|shouldn't be alive|survive|"
                r"cheaters|growing up|love after"),
    ("Drama", r"drama|soap|eastenders|series|baywatch|nash bridges|nashville|heartland|nikita|"
              r"nip/tuck|scandal|rookie blue|designated survivor|lone star|mi-5|silent witness|"
              r"mcleods|vikings|bold and the beautiful|21 jump|degrassi|heat of the night|"
              r"teen wolf|sherlock|weeds|prime suspect|cw forever|cw gold|ion mystery"),
    ("Movies", r"movie|cinema|film|flix|\w*pix|theater|theatre|thrillers|hi-yah|el rey|tribeca|"
               r"trailers|lionsgate|50 cent|mgm presents|made in hollywood|asiancrush|bollywood|"
               r"nolly|cindie"),
]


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


def set_attr(line, key, value):
    if f'{key}="' in line:
        return re.sub(key + r'="[^"]*"', f'{key}="{value}"', line, count=1)
    return line.replace("#EXTINF:-1", f'#EXTINF:-1 {key}="{value}"', 1)


def norm(n):
    n = n.lower()
    n = re.sub(r"\b(by|from|presented by|hosted by)\b.*", "", n)
    n = re.sub(r"\(.*?\)|\[.*?\]", "", n)
    n = re.sub(r"\b(hd|tv|channel|the|network|east|west|us|usa)\b", "", n)
    return re.sub(r"[^a-z0-9]", "", n)


def is_spanish(n, group):
    return group in SPANISH_GROUPS or bool(SPANISH.search(n) or SPANISH_LETTERS.search(n))


def guess_group(n):
    for group, pattern in GUESS:
        if re.search(r"\b(?:" + pattern + ")", n, re.I):  # match at the start of a word
            return group
    return "Entertainment"


def load_numbers():
    if os.path.exists(NUMBERS_FILE):
        with open(NUMBERS_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"groups": {}, "channels": {}}


def assign_numbers(keep, numbers):
    """Give each channel a number that stays the same every day.

    Each group owns a range of BLOCK numbers. New channels get the next free number in
    their group's range. Channels that disappear keep their number in case they come back.
    """
    groups, chans = numbers["groups"], numbers["channels"]
    used = set(chans.values())
    for line, _ in keep:
        key, g = norm(name(line)), attr(line, "group-title")
        if key in chans:
            continue
        if g not in groups:
            groups[g] = max(groups.values(), default=FIRST_BLOCK - BLOCK) + BLOCK
        start = groups[g]
        n = next((i for i in range(start, start + BLOCK) if i not in used), None)
        if n is None:  # the group's range is full: use the overflow area at the very end
            n = max(max(used, default=0) + 1, 20000)
        chans[key] = n
        used.add(n)
    return [(set_attr(line, "tvg-chno", chans[norm(name(line))]), rest) for line, rest in keep]


def load_favorites():
    if not os.path.exists(FAVORITES_FILE):
        return []
    with open(FAVORITES_FILE, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]


def main():
    seen, keep, stats = set(), [], collections.Counter()
    for source, playlist, _ in SOURCES:
        items = parse_m3u(fetch(M3U.format(playlist)).decode("utf-8", "ignore"))
        for line, rest in items:
            n, g = name(line), attr(line, "group-title")
            if is_spanish(n, g):
                stats[f"{source} spanish removed"] += 1
                continue
            if norm(n) in seen:
                stats[f"{source} duplicates removed"] += 1
                continue
            seen.add(norm(n))
            if source == "plex":
                g2 = guess_group(n)
            else:
                g2 = GROUP_MAP.get(g, g) if source != "pluto" else g
            if g2 != g:
                line = set_attr(line, "group-title", g2)
            keep.append((line, rest))
            stats[f"{source} kept"] += 1

    keep.sort(key=lambda x: (attr(x[0], "group-title").lower(), name(x[0]).lower()))

    numbers = load_numbers()
    keep = assign_numbers(keep, numbers)
    with open(NUMBERS_FILE, "w", encoding="utf-8") as f:
        json.dump(numbers, f, indent=1, sort_keys=True)
        f.write("\n")

    # Favorites: copies of chosen channels in their own group at the top, numbered 1, 2, 3...
    by_key = {norm(name(line)): (line, rest) for line, rest in keep}
    favorites, missing = [], []
    for fav in load_favorites():
        hit = by_key.get(norm(fav))
        if hit is None:
            missing.append(fav)
            continue
        line, rest = hit
        line = set_attr(line, "group-title", FAVORITES_GROUP)
        line = set_attr(line, "tvg-chno", len(favorites) + 1)
        favorites.append((line, rest))

    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write(f'#EXTM3U url-tvg="{EPG_URL}"\n')
        for line, rest in favorites + keep:
            f.write(line + "\n" + "\n".join(rest) + "\n")

    # Merge all guides, keeping only channels that are in the playlist
    wanted = {attr(line, "tvg-id") for line, _ in keep}
    root = ET.Element("tv", {"generator-info-name": "free-us-tv"})
    channels, programmes, done = [], [], set()
    for _, _, guide in SOURCES:
        tree = ET.parse(io.BytesIO(gzip.decompress(fetch(EPG.format(guide)))))
        for ch in tree.getroot().iter("channel"):
            if ch.get("id") in wanted and ch.get("id") not in done:
                channels.append(ch)
                done.add(ch.get("id"))
        for p in tree.getroot().iter("programme"):
            if p.get("channel") in wanted:
                programmes.append(p)
    root.extend(channels)
    root.extend(programmes)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    with gzip.open("epg.xml.gz", "wb") as f:
        f.write(data)

    print(f"{len(keep)} channels, {len(done)} with guide data, {len(programmes)} listings, "
          f"{len(favorites)} favorites")
    print(dict(stats))
    if missing:
        print("Favorites not found (check the spelling in favorites.txt):", missing)


if __name__ == "__main__":
    main()
