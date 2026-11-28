# Names that still say CouchPotato on purpose (board #29)

The rebrand renamed everything a user reads. These stay, each for a reason:

| Name | Where | Why it stays |
|---|---|---|
| Python package `couchpotato/` | whole codebase | Every existing database's generated index files (`<data>/database/_indexes/*.py`) run `from couchpotato.core.helpers.encoding import …` at load. Users' `custom_plugins` import it too. Renaming breaks every old install. |
| `CouchPotato.py` | repo root | A shim that runs `CouchTomato.py` in the same process, so old service files, init scripts and the Pi's systemd unit keep working. |
| `init/*` scripts, `init/couchpotato.service` | `init/` | Installed on people's machines under these names; they call `CouchPotato.py` (the shim). |
| `runCouchPotato()`, JS `CouchPotato` class, `window.App` | `runner.py`, `couchpotato.js` | Internal names, never shown. Renaming is churn with no user gain. |
| `CouchPotatoApi` info provider | `providers/info/couchpotatoapi.py` | Goes away with board #31 (drop the API). |
| `X-CP-*` request headers | `couchpotatoapi.py` | Wire format the API server reads. |
| `.cp(tt…)` file tag, "CP tag" | `scanner.py` | File-name format written into existing libraries. |
| "Classic: the old CouchPotato look" | Settings → Screens | Describes the original look by name. |
| Old-Trakt-app sign-in message | `trakt/main.py` | Names the old app the token came from. |
| Data dir / log fallbacks (`CouchPotato`, `CouchPotato.log`) | `helpers/variable.py` | Find and keep an old install's data. |
| Upstream repo names, license header, release notes | updater, `license.txt`, workflows | History and credit (GPLv3). |
| `couchpotato` example category, partner links `a_aid=couchpotato` | downloader settings, About/wizard | Existing users' category name; upstream's partner ids (donations = board #100). |
| "CouchPotato" in README / description / topics | GitHub | Search words, so people looking for CouchPotato find us (SickGear did the same). |
