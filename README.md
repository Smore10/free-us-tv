# free-us-tv

A free, English-only US TV playlist for TiviMate (or any IPTV player), with a matching TV guide.

It combines **Pluto TV** and **Samsung TV Plus**, removes Spanish-language channels and duplicates, and merges both guides into one file. GitHub Actions rebuilds everything every day at about 4am New York time.

## Use it in TiviMate

**Playlist** (Add playlist → M3U playlist):

```
https://raw.githubusercontent.com/Smore10/free-us-tv/main/playlist.m3u
```

**TV guide** (Settings → EPG → Add EPG source). The playlist already includes this link, so TiviMate usually adds it for you:

```
https://raw.githubusercontent.com/Smore10/free-us-tv/main/epg.xml.gz
```

## How it works

- `build.py` downloads the channel lists and guides, filters them, and writes `playlist.m3u` and `epg.xml.gz`.
- `.github/workflows/update.yml` runs `build.py` daily and commits the new files. To update right away, open the **Actions** tab, choose **Update playlist and guide**, and click **Run workflow**.

To build it yourself, run `python3 build.py`. It needs Python 3 and nothing else.

## Sources

- Channel lists: [BuddyChewChew/app-m3u-generator](https://github.com/BuddyChewChew/app-m3u-generator)
- Guides: [matthuisman/i.mjh.nz](https://github.com/matthuisman/i.mjh.nz)

All streams belong to their respective services. This repo only links to them.
