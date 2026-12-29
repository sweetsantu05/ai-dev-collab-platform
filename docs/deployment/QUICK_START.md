# Quick start and update

For a conditional ₹0 public **read-only synthetic portfolio** deployment, use the [zero-budget guide](ZERO_BUDGET_PORTFOLIO.md). It keeps this local/full setup intact. No Cloudflare, Render or Neon account was available during preparation, and Render Free's card requirement could not be verified from this Cloud environment; stop if signup requires billing.

Use a normal user-owned checkout. Install Git, Python 3.12–3.14, uv, Node.js 24 and npm for native mode. Docker is optional; the full mode needs Docker Engine/Desktop and Compose v2. From a new checkout:

```sh
git clone https://github.com/sweetsantu05/ai-dev-collab-platform.git
cd ai-dev-collab-platform
python3 scripts/doctor.py --mode native
sh scripts/start.sh --mode native --install
```

Windows PowerShell equivalents: `py -3.12 scripts\doctor.py --mode native` then `.\scripts\start.ps1 -Mode Native -Install`. The default launcher mode is native. After the first locked install, use `.\scripts\start.ps1` or `sh scripts/start.sh --mode native`. Open `http://127.0.0.1:5173/`. Register a personal account; native demo mail is captured locally. The launcher creates `.env.native` only when absent. Keep it private.

For a full Docker stack, run `python scripts/doctor.py --mode docker` and `python scripts/dev.py --mode docker` (Windows: `.\scripts\start.ps1 -Mode Docker`). Open `http://127.0.0.1:8080/`. To change a bound port, pass `--frontend-port 8081` and repeat that value for later Docker actions; Windows uses `-FrontendPort 8081`. Native supports `--backend-port` and `--frontend-port` together.

The launcher stays in the foreground. Ctrl+C stops its owned processes. In a second terminal use `python scripts/dev.py --action status|stop|restart`; add `--mode docker` for Docker. PowerShell wrappers are `status.ps1`, `stop.ps1`, `restart.ps1` with optional `-Mode Docker`. Docker stop preserves volumes. Logs are in ignored `.devcollab/logs/`.

To update, first run `git status --short --branch` and save any personal changes. Fetch with `git fetch origin`, then fast-forward the branch you intentionally use with `git pull --ff-only origin <branch>`. Review migration notes before starting. The launcher backs up an existing native SQLite file with SQLite's online backup API when a migration is pending; for full infrastructure, make a separate reviewed PostgreSQL backup before upgrade. Then start normally. Install updated locked dependencies explicitly with `-Install` or `--install` (the lockfiles are not rewritten). Never replace a private environment file with an example.

For a synthetic interview demonstration, pass `--seed-demo` on native startup or `-SeedDemo` on PowerShell. The fixture is idempotent and writes private generated credentials/captured mail under ignored local paths. Follow the [five-minute walkthrough](../DEMO_WALKTHROUGH.md). No real repository or paid provider is contacted by the seed.

Read the [native capabilities](DEVELOPMENT_CAPABILITIES.md), [database recovery](DATABASE_RECOVERY.md), [dependency recovery](DEPENDENCY_RECOVERY.md), and [troubleshooting](TROUBLESHOOTING.md). `python scripts/report.py --mode native` writes a sanitized diagnostic report; inspect it before sharing. Real AI/GitHub providers need explicit configuration in the [profile guide](CONFIGURATION_PROFILES.md).
