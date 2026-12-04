# Moving the backend to a server (Oracle Cloud Always Free, Ubuntu on ARM)

Status: prepared, NOT yet tried on a real server. Test it as a trial first and keep the laptop running as the fallback until the server works.

Files: `docker-compose.prod.yml` (project root), `deploy/oracle/restore.sh`, `scripts/oracle-backup.bat`.

## Size check (measured 2026-12-02)
Databases about 2.5 GB (forecast 2.1 GB, app 0.4 GB), forecast data 3.95 GB, models 0.76 GB, assistant model 0.4 GB. About 7 GB in all. Free server: 2 ARM cores, 12 GB memory, 200 GB storage.

## A. Before the server exists (on the laptop)
1. Run `scripts\oracle-backup.bat`. It makes `_backups\oracle-move-<date>\` with `forecast.dump`, `app.dump`, `storage\` and `ml-files.tar.gz`. Nothing is stopped.
2. Make an SSH key if you have none: `ssh-keygen -t ed25519` (PowerShell).

## B. Create the server (Oracle console)
1. Create instance: shape Ampere A1 (VM.Standard.A1.Flex), 2 OCPU, 12 GB, image Ubuntu 22.04 or 24.04, boot volume 100 GB, upload your `.pub` key.
2. Keep only SSH (port 22) open. The app needs no open ports: the tunnel connects outward.

## C. Set up the server (over SSH: `ssh -i <key> ubuntu@<server-ip>`)
1. Install Docker: `curl -fsSL https://get.docker.com | sudo sh && sudo usermod -aG docker $USER`, then log out and back in.
2. Get the code: `git clone <your GitHub repo> app && cd app && git checkout development`
3. Copy the laptop files up (run in PowerShell on the laptop, one line each):
   - `scp -i <key> ".env" ubuntu@<ip>:~/app/.env`
   - `scp -i <key> -r "_backups\oracle-move-<date>" ubuntu@<ip>:~/`
4. On the server: `tar -xzf ~/oracle-move-<date>/ml-files.tar.gz -C ~/app`
5. Edit `~/app/.env` (nano): set a NEW strong `POSTGRES_PASSWORD` and put the same password inside `DATABASE_URL` and `TEST_DATABASE_URL`; keep `PUBLIC_APP_URL` as your Vercel address; set `SESSION_COOKIE_SECURE=true`. If the server is Intel/AMD, add `POSTGIS_IMAGE=postgis/postgis:17-3.5`.
6. Run: `bash deploy/oracle/restore.sh ~/oracle-move-<date>` (first build takes 10-20 minutes on ARM).
7. Download the assistant model: `docker compose -f docker-compose.prod.yml exec ollama ollama pull qwen2.5:0.5b`
8. Read the public address printed at the end of step 6, open `<address>/api/health`, then put the address in `frontend/vercel.json` (both rewrites use it), commit and push. Vercel redeploys in 1-2 minutes.

## D. Check, then switch over
- On the live link: sign in, open Fayetteville and Chicago, run Update now, ask the assistant a question, upload one test photo.
- Only when it all works: stop the laptop copy of the schedule so two systems do not update (`docker compose stop beat worker` on the laptop).
- Keep the laptop backup folder until the server has run for a week.

## E. Known unknowns (check during the trial)
- ARM: the PyTorch CPU build, LightGBM and WeasyPrint need ARM wheels or system libraries. If the image build fails, send me the error.
- `imresamu/postgis` ARM support is marked experimental by its author. The restore needs PostGIS 3.5 and Postgres 17.
- Free capacity ("out of host capacity") and idle reclaim (CPU under 20% for 7 days): the hourly schedule keeps some activity.
- The quick tunnel address changes if the cloudflared container is recreated. For a fixed address, use a named tunnel (needs a domain on Cloudflare): set `TUNNEL_TOKEN` in `.env` and change the cloudflared command as the comment in the compose file says.
- Server updates: `git pull`, then `docker compose -f docker-compose.prod.yml up -d --build api worker beat`.
