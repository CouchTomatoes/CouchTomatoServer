# Testing Screenshots

Visual evidence from manual/browser-driven testing sessions — captured with
headless Chromium via Playwright, per `TODO.md`'s testing guidance ("curl/import
success alone won't catch real bugs, drive the actual UI").

## Convention

- Name files `YYYY-MM-DD-what-was-tested.png` (e.g.
  `2026-07-10-wizard-welcome-general.png`).
- One screenshot per distinct thing verified, not every frame of a session —
  pick the shot that actually shows the result (a fixed error, a working page,
  a completed state), not intermediate steps.
- Commit screenshots in the same PR as the fix/feature they verify, so the
  before/after context is in the diff.
- This folder is evidence, not a test suite — it doesn't replace or duplicate
  `TODO.md`'s checkbox list; cross-reference from there/`TODO.md`'s progress
  log instead of re-explaining context here.

## 2026-07-10 — wizard fix + download-to-library pipeline (PR #8)

- `2026-07-10-wizard-welcome-general.png` — the wizard's Welcome/General steps
  rendering cleanly after the `Page.Wizard` `default_action` crash fix (previously
  threw a JS error before reaching this render).
- `2026-07-10-homepage-movie-downloaded.png` — homepage showing "Matrix, The 1999"
  under "Snatched & Available" with quality DVD-Rip highlighted, after a full
  add-movie → Transmission → renamer cycle completed against a real
  `transmission-daemon` running in the test sandbox.
- `2026-07-10-settings-downloaders-transmission.png` — Downloaders settings page
  with Transmission enabled and the host field showing the clean string
  `http://localhost:9091` (before the `settings.py` bytes-encoding fix, this field
  rendered the literal corrupted text `b'http://localhost:9091'`).
- `2026-07-10-settings-renamer.png` — Renamer settings page with clean `From`/`To`
  folder paths, same underlying fix.

## 2026-07-11 — full wizard click-through + live provider search

Full click-through sequence, in order:

- `2026-07-11-wizard-downloaders-transmission.png` — Downloaders step with
  Transmission enabled and its host/username/password fields filled via real
  clicks/typing (not API calls).
- `2026-07-11-wizard-providers-enabled.png` — Providers step with Binsearch,
  ThePirateBay, and YTS toggled on (the providers that don't need an account).
- `2026-07-11-wizard-renamer.png` — Renamer step with `From`/`To` folder paths
  filled in.
- `2026-07-11-wizard-completed-main-app.png` — the main app (`/wanted/`) reached by
  clicking all the way through to Finish with zero console errors, after fixing the
  `uniform.js` and `index.html` `domready` null-`document.body` crashes.
- `2026-07-11-search-add-dropdown.png` — typing "The Matrix" into the real
  search-and-add box and getting live TMDB results.
- `2026-07-11-search-add-quality-picker.png` — the quality-profile picker + Add
  button that appears after clicking a search result.
- `2026-07-11-movie-added-toast.png` — the "Successfully added" confirmation toast
  after clicking Add.
- `2026-07-11-live-search-matrix-added.png` — "Matrix, The (1999)" in the Wanted
  list after being added through the real UI and searched against Binsearch/
  ThePirateBay/KickAssTorrents/YTS enabled through the wizard, after fixing the
  `urlopen()` `Timeout` import bug and the five providers' bytes/str
  `correctProxy`/login-check crashes.
- `2026-07-11-movie-detail-page.png` — the movie detail page (trailer embed,
  IMDB/Refresh/Delete actions, quality profile dropdown).
- `2026-07-11-home-charts-working.png` — the Home page's "Blu-ray.com - New
  Releases" chart rendering real movies with posters, after fixing a real crash
  in `automation/base.py`'s `search()` (`name.decode('utf-8')` on an already-`str`
  value — the Py2-vs-Py3 bug in the opposite direction from the usual ones) that
  was silently emptying every chart provider's results.
- `2026-07-11-movie-poster-fixed.png` — "Matrix, The" now showing its real poster
  in the Wanted list, after fixing a routing-order bug in `runner.py`: the
  generic `ApiHandler` catch-all (registered before plugins load) was shadowing
  every plugin-registered static route under `/api/<key>/...`, including
  `file.py`'s cached-image server — so every locally-cached poster/backdrop in
  the entire app was silently broken (served the API's "doesn't seem to exist"
  error instead of the image) until this fix moved plugin loading before that
  catch-all is registered.

## 2026-07-11 — directory-browser popup repositioned (design tweak, not a bug fix)

- `2026-07-11-directory-popup-lower.png` — the folder-browser popup (Renamer
  "From" shown here) after increasing `.directory_list`'s top margin at the
  user's request, so it sits further below the field. Also fixed a pre-existing
  drift noticed along the way: the compiled `combined.min.css` actually served
  to the browser had `margin: 28px`, while the uncompiled `.scss` source said
  `75px` — the two had gone out of sync at some point with no working build
  pipeline to catch it. Both now say `90px`.

## 2026-11-20 — History page (board #21), real local boot

Seeded 51 events spread over 400 days, plus 2 real "added" events from `movie.add`.
- `2026-11-20-history-timeline-desktop-light.png` / `-desktop-dark.png` / `-phone-light.png` /
  `-phone-dark.png` — the dated timeline with quiet-day gaps, the failed day in red, the archive
  stop with "Change in Settings ›", and the new **History** menu entry (it was missing until
  `Page.History`'s own `load()` stopped overriding the base page's tab-creating `load()`).
- `2026-11-20-history-settings-archive-files.png` — Settings → General → History after
  "Archive now" at Keep = 90 days (4 block files, 24 events moved out) and an upload through
  "Import a file from elsewhere…".
- `2026-11-20-history-imported-archive.png` — one imported file on the page (ARCHIVE tags,
  "Remove from page"). The gap over files not imported says "in archive files, not on this page"
  and "History began here" shows the real first day, not the oldest live day.

## 2026-11-24 — Movie details views (board #95, PR 1), real local boot

Releases were seeded through a test-only plugin in the scratch data dir (never in the repo).
- `2026-11-24-details-poster-releases.png` — Poster view, no backdrop: The Matrix with one snatched
  release, steps ✓ Wanted ✓ Snatched → Downloading, Releases table under the actions.
- `2026-11-24-details-hero-full-releases.png` — Hero view, Full backdrop. The Releases table now sits on
  a dark panel: straight on the backdrop its middle columns were unreadable (found in this test).
- `2026-11-24-details-poster-dark-in-library.png` — dark theme, Oppenheimer done: all four steps ✓.
- `2026-11-24-details-phone-hero.png` — 390px wide, Hero + Full: switch clickable, no sideways scroll.
- `2026-11-24-details-hero-small.png`, `-classic-full.png` — Small band, and Classic (old look, untouched).
- `2026-11-24-details-more-menu.png`, `-trailer.png`, `-remove-confirm.png` — the ⋯ menu, the trailer
  pop-up, and Remove asking first.

## 2026-11-24 — Show NEW tags (board #95, part 4)

- `2026-11-24-new-tags-on.png` — NEW tags on the History menu entry and the Settings → Screens tab, and
  the new Labels → Show NEW tags box. Unticking it (a real click) hid both tags at once, saved
  `show_new_tags = 0` to settings.conf, and they stayed hidden after a reload; ticking it showed them again.

## 2026-11-28 — Radarr-compatible API for Overseerr / Jellyseerr (card #97)

Jellyseerr 2.7.3 + Jellyfin 10.10.7 in Docker, CouchTomato from source on the Mac.

- `2026-11-28-jellyseerr-radarr-server-test.png` — Jellyseerr's "Add Radarr Server" pointed at CouchTomato: Test
  loaded CouchTomato's quality profiles and root folder.
- `2026-11-28-jellyseerr-request-in-wanted.png` — Blade Runner 2049 requested in Jellyseerr, now in CouchTomato's
  Wanted (added 28 Nov, HD profile as picked in Jellyseerr).
- `2026-11-28-jellyseerr-matrix-available.png` — after Jellyseerr's Radarr scan, CouchTomato's downloaded The Matrix
  shows "Available" in Jellyseerr.
- `2026-11-28-restart-confirm.png` — the in-app Restart question (gear menu → Restart) on a local instance.
- `2026-11-28-restart-back-up.png` — the same page after confirming: the "Restarting…" overlay cleared by itself
  once the app answered again.
- `2026-11-28-category-add-search.png` — search result for Paddington 2 with the new "Family" category picked, just
  before Add (it was saved into Family).
- `2026-11-28-category-readd-ok.png` — the same movie added again while "Already in wanted list" (#36): no error.
