# Quantum Sports Intelligence (QSI)

QSI is an experimental football forecasting system. It discovers fixtures through configured providers, ingests historical results, generates scoreline and 1X2 estimates, optionally researches verified team news with Gemini Search grounding, stores pre-kickoff forecasts, settles results, and evaluates its models.

**No prediction is guaranteed.** The dashboard reports probability estimates, not certainties or guaranteed betting returns.

## Production architecture
- FastAPI dashboard and API deployed on Vercel.
- Supabase Postgres stores fixtures, results, forecasts, research notes and training metrics.
- Daily Vercel Cron at 06:00 UTC ingests fixtures and recent results, forecasts upcoming matches, and settles finished forecasts.
- Monday cycle runs chronological walk-forward training/evaluation.
- Transparent Poisson scoreline model with Elo adjustment.
- Multinomial logistic 1X2 model trained on historical match data; forecasts blend this model when a trained model exists.
- Optional Gemini REST API with Google Search grounding for sourced team-news research.
- Optional TimesFM inference adapter via a separately hosted HTTP endpoint. TimesFM itself is not bundled into Vercel functions.

## Environment variables
Required for database persistence and scheduled runs:
- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`
- `CRON_SECRET` (same worker secret used by protected database RPCs)

At least one fixture/history provider is needed:
- `FOOTBALL_DATA_TOKEN`
- `API_FOOTBALL_KEY`

Optional:
- `GEMINI_API_KEY`
- `GEMINI_MODEL` (defaults to `gemini-2.5-flash`)
- `QSI_TIMESFM_URL` and optional `QSI_TIMESFM_TOKEN` for a compatible hosted TimesFM service
- `QSI_FIXTURE_LOOKAHEAD_DAYS` (default 7)
- `QSI_HISTORY_DAYS` (default 30)
- `QSI_GEMINI_MAX_MATCHES` (default 8)

Provider keys have not been supplied yet, so live fixture ingestion and Gemini research remain inactive until configured. A TimesFM endpoint also needs to be deployed and configured separately.

## Activate the external integrations\n\nThe production project already has Supabase connection settings and a generated protected worker secret. Add your own provider credentials as **Sensitive** Vercel Production environment variables, then redeploy:\n\n- `API_FOOTBALL_KEY` for broad fixture and recent-results ingestion (recommended).\n- `FOOTBALL_DATA_TOKEN` as an additional/alternative provider.\n- `GEMINI_API_KEY` for Google Search-grounded team-news research.\n- `QSI_TIMESFM_URL` and `QSI_TIMESFM_TOKEN` after deploying the standalone service in `timesfm-service/`.\n\nThe TimesFM service uses the open Apache-2.0 TimesFM 2.5 checkpoint. TimesFM 3.0 downloaded/self-hosted weights have separate non-commercial restrictions; use authorized Google Cloud services for production/commercial 3.0. TimesFM is only logged as an experimental contribution until it demonstrates measurable out-of-sample benefit.\n\n## Historical CSV import
Use the protected endpoint `POST /api/admin/import-history` with header `Authorization: Bearer <CRON_SECRET>` and a CSV body. Required columns:
`date,home_team,away_team,home_goals,away_goals`
Optional: `id,competition,country,season`.

Import at least 100 historical matches to enable the first supervised outcome-model training cycle. More seasons and broader league coverage improve the evidence base; avoid mixing competitions without considering their scoring differences.

## API
- `GET /api/health`
- `GET /api/status`
- `GET /api/fixtures`
- `GET /api/forecasts`
- `GET /api/performance`
- `GET /api/training/latest`
- `POST /api/forecast` (manual Poisson baseline)
- `GET /api/cron/run` (protected Vercel Cron)
- `GET /api/cron/train` (protected weekly route; the daily cycle invokes training on Mondays)
- `POST /api/admin/import-history` (protected CSV import)

## Run locally
Python 3.12+:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Model and data limitations
- Provider coverage and historical depth depend on the selected data plan and supplied credentials; no single provider covers every world league.
- TimesFM is an optional external inference adapter, not a bundled pretrained model.
- Gemini research is contextual evidence only; it does not directly override the statistical probabilities.
- Backtests are chronological and should be reviewed by competition and season before real-world use.
- The current Poisson score grid remains the source of correct-score probabilities; the trained multinomial model blends 1X2 probabilities only.
- Vercel Cron runs once daily on the current configuration. Use a dedicated always-on worker or a paid scheduler for more frequent polling.
