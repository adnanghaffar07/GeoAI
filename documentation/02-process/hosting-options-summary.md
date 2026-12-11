# Hosting the backend: options and recommendation (2026-12-02, method added 2026-12-10)

## Status (2026-12-10)
Not decided. This page holds a recommendation and a ready kit. The Oracle route has **not been tried on a real server**. Waiting for the team lead's answers in "Decisions needed". Until then the live site works only while the laptop, Docker and the tunnel are running.

## Today
- Screens (frontend): Vercel, always online, updated by a push to GitHub.
- Backend, database and models: on one laptop in Docker, reached through a free Cloudflare quick tunnel.
- Weak points: the laptop must stay on and online; the tunnel address changes on every restart; on 2026-12-01 Cloudflare refused a new quick tunnel (HTTP 429 rate limit) and go-live was stuck for about 10 minutes.

## What has to be hosted (measured 2026-12-02)
| Item | Size |
|---|---|
| Databases (forecast 2.1 GB, app 0.4 GB) | about 2.5 GB |
| Forecast data folders | 3.95 GB |
| Models (photo model 0.16 GB, Chicago forecast models 0.6 GB) | 0.76 GB |
| Assistant model (qwen2.5:0.5b) | 0.4 GB |
| Memory: photo model in the worker | about 1.7 GB |
Everything is about 7 GB; the whole stack already runs inside 6.7 GB of memory on the laptop.

## Options
| Option | Cost | Laptop must stay on | Effort | Main catch |
|---|---|---|---|---|
| A. Keep the quick tunnel (now) | Free | Yes | None | Rate-limit blocks; address changes |
| B. Named Cloudflare tunnel | Free if a domain exists, else about $10 a year | Yes | About 15 minutes once | Needs a domain |
| C. Oracle Cloud Always Free server | Free | No | About half a day to a day, trial first | Card at sign-up; free capacity not always available; ARM compatibility to test; Oracle cut the free allowance to 2 cores and 12 GB in June 2026 |
| D. Paid VPS (for example Hetzner) | About $8-20 a month | No | Same as C, fewer unknowns (Intel/AMD) | Monthly cost |
Other free hosts do not fit: Render's free tier sleeps and has 512 MB, Fly.io has no free tier for new accounts, and the free managed databases (Neon 1 GB, Supabase 500 MB) are smaller than the 2.5 GB database.

## Recommendation
1. Now: try option C as a trial, with the laptop kept as the fallback. A kit is ready: production Compose file, one-click backup, restore script, step guide.
2. If the Oracle build fails or capacity is unavailable: option D, with the same files (set the PostGIS image to the standard one).
3. Option B is the cheap short-term fix if a domain is available.

## Decisions needed
- Approve a card for the Oracle account (identity check only; no charge within the free limits).
- Say whether a company domain exists.
- Say whether a small monthly cost is acceptable if the free server does not work out.

## Method: from account to a running server (option C)
Files in the project folder: `docker-compose.prod.yml`, `deploy/oracle/README.md`, `deploy/oracle/restore.sh`, `scripts\oracle-backup.bat`. Keep the laptop running as the fallback the whole time.

### 1. Back up the laptop (nothing is stopped)
1. Run `scripts\oracle-backup.bat`. It creates `_backups\oracle-move-<date>\` with `forecast.dump`, `app.dump`, `storage\` and `ml-files.tar.gz`.
2. If there is no SSH key, make one in PowerShell: `ssh-keygen -t ed25519`. The `.pub` file goes to Oracle.

### 2. Make the Oracle account
1. Go to cloud.oracle.com, choose Sign up, enter email, name and country.
2. Choose the home region carefully: it cannot be changed later, and free capacity differs by region.
3. Add the card for the identity check, verify email and phone. Activation can take minutes to hours.

### 3. Create the server (Oracle console)
1. Create instance: shape Ampere A1 (VM.Standard.A1.Flex), 2 OCPU, 12 GB memory.
2. Image Ubuntu 22.04 or 24.04, boot volume 100 GB, upload the `.pub` key.
3. Keep only SSH (port 22) open. The app needs no other open ports: the tunnel connects outward.
4. If the console says "out of host capacity", try again later or another availability domain. If it never works, use option D with the same steps.

### 4. Set up the server (over SSH: `ssh -i <key> ubuntu@<server-ip>`)
1. Install Docker, then log out and back in: `curl -fsSL https://get.docker.com | sudo sh && sudo usermod -aG docker $USER`
2. Get the code: `git clone <GitHub repo> app && cd app && git checkout development`
3. From PowerShell on the laptop: `scp -i <key> ".env" ubuntu@<ip>:~/app/.env` and `scp -i <key> -r "_backups\oracle-move-<date>" ubuntu@<ip>:~/`
4. On the server: `tar -xzf ~/oracle-move-<date>/ml-files.tar.gz -C ~/app`
5. Edit `~/app/.env` (nano): set a NEW strong `POSTGRES_PASSWORD` and the same password inside `DATABASE_URL` and `TEST_DATABASE_URL`; keep `PUBLIC_APP_URL` as the Vercel address; set `SESSION_COOKIE_SECURE=true`. On an Intel/AMD server add `POSTGIS_IMAGE=postgis/postgis:17-3.5`.
6. Run `bash deploy/oracle/restore.sh ~/oracle-move-<date>`. The first build takes 10-20 minutes on ARM.
7. Download the assistant model: `docker compose -f docker-compose.prod.yml exec ollama ollama pull qwen2.5:0.5b`
8. Open `<printed address>/api/health`. Put the address in `frontend/vercel.json` (both rewrites), commit and push. Vercel redeploys in 1-2 minutes.

### 5. Check, then switch over
1. On the live link: sign in, open Fayetteville and Chicago, run Update now, ask the assistant a question, upload one test photo.
2. Only when all of it works: stop the laptop's schedule so two systems do not update (`docker compose stop beat worker` on the laptop).
3. Keep the laptop backup folder until the server has run for a week.

### 6. Afterwards
- Updates: `git pull`, then `docker compose -f docker-compose.prod.yml up -d --build api worker beat`.
- The quick-tunnel address changes if the cloudflared container is recreated (then `vercel.json` must be updated again). For a fixed address use a named tunnel (needs a domain on Cloudflare): set `TUNNEL_TOKEN` in `.env` and change the cloudflared command as the comment in the compose file says.
- Keep running the backup regularly (one server is a single point of failure).

## Risks to watch
- The photo model and some Python packages (PyTorch CPU build, LightGBM, WeasyPrint) must run on ARM (to be tested in the trial). `imresamu/postgis` ARM support is marked experimental by its author; the restore needs Postgres 17 with PostGIS 3.5.
- Free servers can be reclaimed if idle (CPU under 20% for 7 days); the hourly schedule keeps some load.
- A single server is a single point of failure: keep the database backup script running.
