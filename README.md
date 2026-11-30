# free-us-tv

A free, English-only US TV playlist for TiviMate, TubPlayer or any other IPTV player, with a matching TV guide.

It combines **Pluto TV**, **Samsung TV Plus**, **Plex** and **Roku Channel** (about 1,200 channels), removes Spanish-language channels and duplicates, sorts everything into one set of categories, and merges all the guides into one file. GitHub Actions rebuilds everything every 2 hours.

## Favorites and channel numbers

- **Favorites:** channels listed in [`favorites.txt`](favorites.txt) appear first, in a **★ Favorites** group. They're arranged like a cable lineup, with each category starting on a round number: News 1, Local news 10, Drama 20, True crime 30, Reality 40, Comedy and entertainment 50, History and science 60, Animals and nature 70, Home and food 80, Kids 90. To change the list, open the file on GitHub, click the pencil icon, edit it, and click **Commit changes**. Names must match how they appear in your player.
- **Fixed channel numbers:** every channel keeps the same number from day to day. Each category has its own range of numbers (for example, News + Opinion starts at 6100), and new channels get the next free number in their category. The numbers are stored in `channel_numbers.json`; don't delete it, or every channel will be renumbered.

## Keeping your player up to date

- **Guide:** set your player to update the EPG automatically every few hours (in TiviMate: Settings → EPG → update interval; in TubPlayer, set the playlist/EPG auto-refresh to every 2 hours). Some sources only list about 6 hours ahead, so a guide that's only refreshed once a day goes blank on those channels by the afternoon.
- **Playlist:** TubPlayer can refresh the playlist automatically along with the guide. The free version of TiviMate has no playlist Update button. To pick up changes (new favorites, new channels), delete the playlist and add the same link again. Favorites and channel numbers live in this repo, so nothing is lost. TiviMate Premium can update the playlist automatically.

## Use it in your player

**Playlist** (in TiviMate: Add playlist → M3U playlist; in TubPlayer: add it as an M3U playlist URL):

```
https://raw.githubusercontent.com/Smore10/free-us-tv/main/playlist.m3u
```

**TV guide** (in TiviMate: Settings → EPG → Add EPG source). The playlist already includes this link, so many players (TiviMate included) pick it up automatically. If yours doesn't, add it as the EPG source:

```
https://raw.githubusercontent.com/Smore10/free-us-tv/main/epg.xml.gz
```

## How it works

- `build.py` downloads the channel lists and guides, filters them, sorts Plex channels into categories by name, and writes `playlist.m3u`, `epg.xml.gz` and `channel_numbers.json`.
- To keep the guide complete, channels with gaps in their listings are filled from the previous day's guide or, for Plex, straight from Plex's own guide.
- `.github/workflows/update.yml` runs `build.py` every 2 hours and commits the new files. Each automatic update replaces the previous automatic one, so old copies of the guide don't pile up in the repo. To update right away, open the **Actions** tab, choose **Update playlist and guide**, and click **Run workflow**.

To build it yourself, run `python3 build.py`. It needs Python 3 and nothing else.

## Sources

- Channel lists: [BuddyChewChew/app-m3u-generator](https://github.com/BuddyChewChew/app-m3u-generator)
- Guides: [matthuisman/i.mjh.nz](https://github.com/matthuisman/i.mjh.nz)

All streams belong to their respective services. This repo only links to them.
