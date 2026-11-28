# Unraid template

`couchtomato.xml` is the Unraid Docker template for the official image
(`ghcr.io/couchtomatoes/couchtomato`, amd64 + arm64).

**Install it before it is in Community Applications** — on the Unraid console:

```sh
wget -O /boot/config/plugins/dockerMan/templates-user/my-CouchTomato.xml \
  https://raw.githubusercontent.com/CouchTomatoes/CouchTomatoServer/main/packaging/unraid/couchtomato.xml
```

then Docker tab → *Add Container* → pick **CouchTomato** from the *Template* list.

| Setting | Container | Default on the host |
|---|---|---|
| Web UI | 5050 | 5050 |
| Config (settings, database, logs) | `/config` | `/mnt/user/appdata/couchtomato` |
| Finished downloads | `/downloads` | `/mnt/user/downloads` |
| Movie library | `/movies` | `/mnt/user/media/movies` |
| PUID / PGID | | 99 / 100 (Unraid's `nobody:users`) |

In the setup wizard use the **container** paths (`/downloads`, `/movies`). Map the same host downloads
folder into your download client, or CouchTomato cannot see the finished files.

Tested 2026-11-28 by building the `docker run` from this file's own fields: the app started as uid 99 /
gid 100, wrote its files as `99:100`, and saved settings
(`docs/screenshots/2026-11-28-unraid-template-wizard.png`).
