# Changes

One entry per change that someone using CouchTomato would notice. Add your line under
**Unreleased** in the same PR as the change. When `dev` is merged into `main`, the
release workflow tags the next version, and the Unreleased heading gets that version
number and date.

Releases up to v4.0.69 have their notes on the
[GitHub Releases page](https://github.com/CouchTomatoes/CouchTomatoServer/releases).

### Unreleased
- Fixed: text downloaded from sites and providers is decoded properly instead of being read as `b'...'`; checks on pages with accented letters, quotes or line breaks (e.g. "nothing found" or login-failed messages) now match (#151).
- Fixed: saving a setting whose value is `true`/`false` (or that has no value) no longer fails with "Failed returning results" and an error in the log; true/false are saved as 1/0 like every other on/off setting (#150).
- Fixed: the installed apps (macOS .dmg, Linux AppImage, Windows installer/zip) show their real version instead of "unknown", tell you when a newer release is out with a "download" link (instead of an update button that could not work), and no longer leave out the renamer, Newznab, Torznab, PassThePopcorn, NZBClub and Kodi/WDTV metadata plugins (#148).
- Fixed: `--daemon` (with `--pid_file`) works on Python 3 again: the app starts in the background, writes its pid file, comes back as a daemon after Restart and removes the pid file when stopped; before, it exited silently with nothing running (#145).
- Changed: Settings → Automation → IMDB now says that IMDb blocks automated access to watchlists and points to the Trakt or Letterboxd watchlist import; the log says the same when an IMDb watchlist returns no movies (#34).
- Fixed: the Linux downloads (.tar.gz and .AppImage, x64 and arm64) start on Debian 12, Raspberry Pi OS 12 and Ubuntu 22.04 again; they needed glibc 2.38 and stopped with "GLIBC_2.38 not found".

### v4.0.82 (2026-11-28)
- New: more subtitle sources. Settings → Subtitles has a switch for every source CouchPotato had: OpenSubtitles.com (with your own account and API key) and Wizdom (Hebrew) work today; SubsWiki, TheSubDB and Subscenter are listed but their sites are offline or blocked; Addic7ed, TVsubtitles, BierDopje and Subtitulos are TV-only. yts-subs.com stays the default, and Movie details → Subtitles shows which source each subtitle comes from (#47).
- Fixed: categories work again. Adding a movie into a category, moving a movie to another category, and clicking "Add" on a movie that is already in your list no longer fail with a database error (#36).
- CouchTomato no longer uses a CouchPotato/CouchTomato API server at all: search, movie info, suggestions, the scene check and announcements all work without it. The "CouchTomato API" setting (Settings → General → Advanced) is gone; a value saved there is ignored.
- Announcements in the notification bar come from CouchTomato's GitHub Releases again ("CouchTomato v4.0.N released" with a link to its notes) instead of the dead couchpota.to message server. A first start shows only the newest release; pre-releases are never shown.
- Fixed: Discord notifications no longer use an avatar from couchpota.to (now a parked ad domain); they show the CouchTomato icon, also on installs that saved the old default. A refused or unreachable webhook is logged instead of crashing.
- Point CouchTomato at an old CouchPotato data folder and it now opens it: on the first start the CouchPotato (Python 2) database is copied into a CouchTomato one, with every movie, profile, quality and category; the original stays beside it as `database_py2_<time>` (#91).

### v4.0.81 (2026-11-28)
- Fixed: put.io uploads open the torrent/NZB file in binary mode (Python 3 sent it as text).
- Changed: the setup wizard, the download-app and renamer settings and log messages say CouchTomato instead of "CP"; the userscript installs as "CouchTomato UserScript".
- Changed: start CouchTomato with `CouchTomato.py`; the old `CouchPotato.py` still works, so existing services, init scripts and Docker commands keep starting.
- Changed: new installs keep their data in a `CouchTomato` folder (`~/.couchtomato`, `~/Library/Application Support/CouchTomato`, `%APPDATA%\CouchTomato`) and log to `CouchTomato.log`. An install that already has a CouchPotato data folder keeps using it, and old log files are renamed so the Logs page keeps its history. Fixed: on macOS the app used `~/.couchpotato` and reported itself as `linux` (Python 3 changed the platform name); existing Mac data there is kept.
- Changed: requests to Newznab/Torznab indexers, SABnzbd, OMDb and Hadouken now identify as `CouchTomato 4.0.x` (User-Agent) instead of `CouchPotato 4.0.x`.
- Changed: the app now calls itself CouchTomato everywhere you read it — the gear menu (About, Restart, Shutdown), the setup wizard, the About page, the update screen, the bookmarklet, and the sender name and icon of notifications (Discord, Slack, Plex, Emby, Boxcar, Toasty, Growl, NZBGet log lines).
- Fixed: Restart (gear menu) now restarts the app in place. In Docker it used to stop the container unless it had a restart policy, under systemd it came back only through the service's own restart rule, and the macOS/Windows/Linux app builds didn't come back at all.
- New: an Unraid template (`packaging/unraid/couchtomato.xml`) with Unraid's usual folders and user (99:100).
- New: Overseerr, Jellyseerr and Seerr can use CouchTomato as their Radarr server. A movie requested there lands in Wanted, and their scan shows what is wanted and what is downloaded. See README → Providers & Downloaders.

### v4.0.80 (2026-11-28)

- Fix: Trakt could sign you out when its 6-hourly renewal and the watchlist check renewed the sign-in at the same moment. Renewals now run one at a time, and a refused renewal logs Trakt's reason.

### v4.0.79 (2026-11-28)

* Fix: the whole web page could freeze for 30 s or more when two searches (or any two calls of the same kind)
  ran at once, e.g. adding a movie while another search was still waiting on a slow site. Pages and other
  actions now keep answering; the second call simply waits its turn in the background.
* New: Logs has Lines and Problems views next to Classic. Lines: one readable line each, with All / Errors / Info /
  Debug buttons, a log-file picker, Clear and Report a bug. Problems: the errors and warnings of the last 24 hours,
  the same failure grouped into one card with how often it happened and "Show lines". Switch at the top right of Logs,
  or Settings → Screens. "Report a bug" now opens CouchTomato's GitHub issues, not the dead CouchPotato ones.
* Fixed: changing a view in Settings → Screens now applies to a page you open afterwards without reloading.
* New: Settings has Tabs and Overview views next to Classic. Tabs: a compact menu on the left and each group under
  a grey bar with its on/off switch. Overview: one card per section saying what is switched on; click a card to open
  it. Switch at the top of Settings, or Settings → Screens.
* New: a Search results page. "View all N results" under the Add a movie box opens every match as Posters (TMDB
  score, In wanted / In library, + Add with quality and category), List (with the plot) or Classic. Filter by Not
  added / In wanted / In library; sort by year, score or title. Switch at the top right, or Settings → Screens.
* New: Add a movie has Dropdown and Full page views next to Classic (switch above the search results, or
  Settings → Screens). Dropdown shows the best 4 matches and View all N results; Full page is a poster grid with
  In wanted / In library tags and a one-click + Add (pick the quality with "change").
* New: Home's Snatched & Available list has Cards and Table views next to Classic (switch beside its title, or
  Settings → Screens). Each release shows its state (Downloading %, Stuck, Gone, Available, In library) with Try next
  release, Download again, Ignore release and Details; Table adds quality, size, age, score and provider.
* New: Activity page (menu → Activity): every snatched download with live progress and time left, and the ones that
  need you (Stuck, Failed, Gone, Can't import) with a Fix… button: Try another release or Keep waiting. Table or Cards
  view (switch top right, or Settings → Screens).
* Fix: "Try another release" did nothing (a database lookup crashed), and the automatic retry after a failed download
  never ran either. Database index upgrades now take effect on the first start instead of the second.
* New: Wanted gets status chips (All / Snatched / Available / Still wanted, with counts), and its List view shows
  Quality, Status, Added and Last search columns; Manage's List view shows each movie's folder.
* New: Torznab searcher, so CouchTomato can search your Prowlarr or Jackett indexers (Settings → Searcher → Torznab,
  one row per indexer). It asks by IMDb id first, falls back to title + year, and sends magnet links when the indexer has them.
* Fix: with debug logging on, the log no longer contains your indexers' API keys and passkeys (a low-level HTTP
  library was writing every request URL unmasked).
* New: Home has a view switch (top right): Sections (each list as one row of posters with "See all") and Dashboard
  (Wanted / Snatched / Available / In library counts, then every list as a compact card), next to Classic, which stays
  the default. Settings → Screens → Home sets it too, and the choice is saved for every browser.
* New: Wanted and Manage have the same switch: Posters or List show the search box, A–Z and the page's buttons
  (Search all wanted, Manual folder scan / Full library refresh, Quick library scan) right on the page instead of in
  menus. Classic stays the default; Settings → Screens has one picker per page.

### v4.0.75 (2026-11-25)

* Fix: the Telegram notifier no longer writes your bot token into the log when a message fails to send
  (the log names the bot by its public number instead). If you've shared a log, make a new token with @BotFather.

### v4.0.74 (2026-11-25)

* Fix: the Windows x64 downloads are back. v4.0.73 shipped without the x64 portable zip, and its
  `CouchTomato-Setup-4.0.73.exe` held the arm64 build (it won't run on a normal Windows PC). The
  Windows on ARM installer, when it builds, now has its own name (`…-arm64.exe`).

### v4.0.73 (2026-11-25)

* New: Movie details has Subtitles (Poster: under Releases; Hero: a tab). Pick a language, see what yts-subs.com has
  for the movie with the one made for your release marked, and choose one: in the library it replaces
  `<movie>.<lang>.srt` at once (the old file kept as `.srt.bak`); still downloading, it's used when the movie arrives.
* Fix: automatic subtitles now find Spanish and Persian (they never matched), and yts-subs ratings are read again
  (every subtitle scored 0, so the best-rated one wasn't preferred).
* New: Movie details shows a download live: the "Downloading" step fills up as a progress bar with the %, the
  line under it adds "downloading for 1 h 12 m · 18 min left", and it all updates every 10 s without a reload while
  the page is open (Transmission, Deluge, qBittorrent, rTorrent, uTorrent, SABnzbd, NZBGet, put.io).
* New: Movie details (Hero and Poster) now says where the movie is in one line under the steps:
  "Snatched 2 h ago from YTS", "Downloaded 3 h ago · moving to your library" or "In your library since …".
  The times count up by themselves while the page is open.

* New: a small NEW tag marks things added in recent updates (the History page and Settings → Screens for
  now). Turn them all off in Settings → Screens → Show NEW tags; each tag also goes away by itself after a
  few months.

* New: a redesigned movie details page. Pick **Poster** (poster and facts on the left), **Hero** (a wide
  banner) or **Classic** (the old look), and a **Full**, **Small** or no backdrop, with the switch at the
  top of the page or in Settings → Screens. Your choice is saved on the server, so every browser and phone
  opens the same way. It shows where the movie is (Wanted → Snatched → Downloading → In library) and adds
  Search now, a Trailer pop-up, and Quality and Category menus right on the page.

* New: an official Docker image, `ghcr.io/couchtomatoes/couchtomato` (amd64 and arm64, so it runs on a
  Raspberry Pi too), published with every release. Files are written as your own user (`PUID`/`PGID`),
  and inside Docker the updater tells you when to pull a new image instead of trying to update itself.

### v4.0.72 (2026-11-25)

* Fix: Settings → About and the bookmarklet no longer load anything from couchpota.to. The old
  domain is parked and its page sends visitors on to ad campaigns. The menu's Donate link now
  opens the CouchTomato GitHub repo.

### v4.0.71 (2026-11-24)

* Fix: the nightly History clean-up crashed when an event field was stored as bytes, so
  nothing older than the Keep history limit was ever moved into an archive file.

### v4.0.70 (2026-11-20)

* New: a History page, a dated timeline of what happened to each movie (added, snatched,
  downloaded, moved, replaced, failed, subtitles) and to the app (updates, sign-ins). It starts
  filled from your existing notifications and finished downloads. Settings → General → History
  keeps 90 days (default), 1 year or Forever; older events go into archive files you can import
  back. Making Keep longer brings archived events that are now inside it back onto the page, and
  making it shorter adds to the existing files instead of creating files whose dates overlap
* Change: development now happens on the `dev` branch. `main` only gets deliberate,
  numbered releases, so the built-in updater installs a release, not every merge
* Fix the X (Twitter) notifier: it now posts through X's current API (v2) with 280-character
  posts and v2 direct messages. Fill in your own X developer app's four keys; X charges per
  post since February 2026, so there is no shared project app. "Sign in with X" still works
  once your app's API key and secret are filled in
