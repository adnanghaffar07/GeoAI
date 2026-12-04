# Hosting the backend: options and recommendation (2026-12-02)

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

## Risks to watch
- The photo model and some Python packages must run on ARM (to be tested in the trial).
- Free servers can be reclaimed if idle for 7 days; the hourly schedule keeps some load.
- A single server is a single point of failure: keep the database backup script running.
