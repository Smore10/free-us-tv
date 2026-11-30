# free-us-tv

A free, English-only US TV playlist for TiviMate, TubPlayer or any other IPTV app (an app that plays live TV from an internet link), plus a matching TV guide (the on-screen schedule of what's on).

It combines **Pluto TV**, **Samsung TV Plus**, **Plex** and **Roku Channel** into about 1,200 channels. Spanish-language channels and duplicates are removed, everything is sorted into one set of categories, and all the guides are merged into one. It updates itself automatically every 2 hours.

## Use it in your player

**1. Add the playlist.** This is the channel list (an M3U file). In TiviMate: Add playlist → M3U playlist. In TubPlayer: add it as an M3U playlist URL.

```
https://raw.githubusercontent.com/Smore10/free-us-tv/main/playlist.m3u
```

**2. Add the TV guide, if needed.** The guide is also called the EPG. The playlist already includes this link, so most players (TiviMate included) find it on their own. If yours doesn't, add it as the EPG source (in TiviMate: Settings → EPG → Add EPG source):

```
https://raw.githubusercontent.com/Smore10/free-us-tv/main/epg.xml.gz
```

**3. Keep the guide fresh.** Set your player to update the guide every few hours (in TiviMate: Settings → EPG → update interval; in TubPlayer: set auto-refresh to every 2 hours). Some services only list about 6 hours ahead, so a guide that updates once a day goes blank on those channels by the afternoon.

**4. Pick up new channels.** TubPlayer and TiviMate Premium refresh the playlist on their own. Free TiviMate can't. To get new channels or favorites there, delete the playlist and add the same link again. You won't lose anything, because favorites and channel numbers are stored here, not in your player.

## Favorites and channel numbers

- **Favorites** appear first, in a **★ Favorites** group. They're numbered like a cable lineup, with each category starting on a round number: News and weather 1, Local news 10, Drama 20, True crime 30, Reality 40, Comedy and game shows 50, History and science 60, Animals and nature 70, Home and food 80, Kids 90. The list is in [`favorites.txt`](favorites.txt). See [Change your favorites](#2-change-your-favorites) to edit it.
- **Every other channel** keeps the same number from day to day. Each category has its own range (for example, News + Opinion starts at 6100), and new channels get the next free number in their category. The numbers are saved in `channel_numbers.json`. Don't delete it unless you want every channel renumbered.

## How it works

- `build.py` downloads the channel lists and guides, filters and sorts them, and writes `playlist.m3u`, `epg.xml.gz` and `channel_numbers.json`.
- If a channel's schedule has gaps, they're filled from yesterday's guide (or, for Plex, from Plex directly).
- A GitHub automation ([`.github/workflows/update.yml`](.github/workflows/update.yml)) runs `build.py` every 2 hours and saves the new files. Each update replaces the previous one, so old copies of the guide don't pile up.
- **To update right away:** open the **Actions** tab, choose **Update playlist and guide**, and click **Run workflow**.

To build it on your own computer, run `python3 build.py`. It needs Python 3 and nothing else.

## Make your own version

You can make your own copy and change the favorites, numbers, categories and services to suit you.

### 1. Copy the repo

1. Click **Fork** at the top of this page. This makes your own copy (you need a free GitHub account).
2. In your copy, open the **Actions** tab and click **I understand my workflows, go ahead and enable them**. GitHub keeps automatic updates off in new copies until you do this.
3. [Update right away](#how-it-works) once, so your copy builds its own files.
4. In your player, use your copy's links instead of the ones above, with your GitHub username in place of `YOUR-USERNAME`:

   ```
   https://raw.githubusercontent.com/YOUR-USERNAME/free-us-tv/main/playlist.m3u
   https://raw.githubusercontent.com/YOUR-USERNAME/free-us-tv/main/epg.xml.gz
   ```

   The guide link inside the playlist switches to your copy automatically.

You can make every change below on the GitHub website: open the file, click the pencil icon, edit it, and click **Commit changes**. Your playlist updates at the next automatic update, or right away if you run it yourself.

### 2. Change your favorites

Edit [`favorites.txt`](favorites.txt). The same instructions are at the top of the file:

- Put one channel name per line, spelled the way it appears in your player (capital letters don't matter).
- A line like `[20] Drama` starts a section: the channels below it are numbered 20, 21, 22 and so on. Each section has room for 10 channels. For more, raise the next section's number.
- Lines starting with `#` are notes and are ignored.
- Keep favorite numbers under 100, because 100 and up belong to the other channels.
- To rename the ★ Favorites group, change `FAVORITES_GROUP` near the top of `build.py`.

### 3. Change the other channel numbers

You rarely need to do this, but every channel outside Favorites gets its number from [`channel_numbers.json`](channel_numbers.json). The file has two parts:

- `groups`: the first number for each category, for example `"Animals + Nature": 500`. Each category has room for 400 channels.
- `channels`: the number for each channel. Names are stored in a simplified form: lowercase, with no spaces or punctuation, and words like "the", "tv" and "channel" left out. For example, `The Pet Collective` is stored as `petcollective`.

To move a channel, change its number in `channels`. Pick a number no other channel uses, or two channels will share it. To start over, delete the file. Every channel is then renumbered in alphabetical order by category, and the file is created again on the next build.

To change how much room each category gets, change `BLOCK` in `build.py`. That only affects categories that don't have a number yet, so delete `channel_numbers.json` too if you want everything renumbered.

### 4. Other settings in `build.py`

These are in the first 135 lines of the file:

| Setting | What it does |
| --- | --- |
| `SOURCES` | Which services to include, in order. When two services have the same channel, the one listed first is kept. Delete a line to drop that service. |
| `SPANISH_GROUPS`, `SPANISH` | Categories and words used to spot Spanish-language channels. Remove a word to keep channels with that word in their name. To keep all Spanish channels, change the `is_spanish` function so it only says `return False`. Don't empty the word list instead, or every channel gets removed. |
| `GROUP_MAP` | Renames Samsung and Roku categories to match Pluto's, so each category appears only once. Change the name on the right to group categories your own way. |
| `GUESS` | Plex doesn't put its channels in categories, so they're sorted by words in their names. The first category that matches wins. Add words to send a channel to a different category. |

To update more or less often, change the `cron` line (the schedule setting) in [`.github/workflows/update.yml`](.github/workflows/update.yml). `17 */2 * * *` means every 2 hours. Don't go much slower than every 6 hours, or the guide runs out on some channels.

### Let an AI assistant do it for you

If you'd rather not edit the files yourself, an AI coding assistant like Claude Code, Codex or Cursor can make the changes. Open your copy of the repo in one of them, or paste the files into a chat, and describe what you want in plain words. For example:

> Read the README first. This repo builds an IPTV playlist with `build.py`. Favorites are in `favorites.txt` and channel numbers are in `channel_numbers.json`. Please:
> - Make my favorites: Weather first, then sports at 10, then cooking shows at 20.
> - Keep the Spanish-language channels instead of removing them.
> - Drop the Roku channels.
>
> Then run `python3 build.py` to check that it still works.

## Sources

- Channel lists: [BuddyChewChew/app-m3u-generator](https://github.com/BuddyChewChew/app-m3u-generator)
- Guides: [matthuisman/i.mjh.nz](https://github.com/matthuisman/i.mjh.nz)

All streams belong to their respective services. This repo only links to them and isn't affiliated with Pluto TV, Samsung, Plex or Roku.
