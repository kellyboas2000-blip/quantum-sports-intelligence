# QFI repository rules for Google Antigravity

You are working in the existing Quantum Sports Intelligence repository. Upgrade it in place; do not scaffold a replacement application.

## Product constraints
- Global football coverage is the target. Coverage is provider-dependent; never claim every league is covered unless the active provider catalog proves it.
- Budget is zero. Prefer open datasets, free public endpoints, and open-source packages. Never add a paid API, paid hosting requirement, or paid model as a mandatory dependency.
- Fully autonomous ingestion, forecasting, settlement, evaluation and retraining are desired, but model promotion must be guarded by chronological out-of-sample validation.
- Correct-score forecasting is a first-class objective. Preserve full probability distributions and calibrated uncertainty.
- Never fabricate fixtures, odds, injuries, lineups, results, model metrics or citations.
- Never rewrite a forecast after kickoff. Forecast records must be immutable snapshots with a timestamp and model version.
- Keep secrets in environment variables. Never commit keys, tokens, service-role secrets or real .env files.

## Engineering rules
- Inspect existing code and database contracts before changing them.
- Keep the existing FastAPI, Python modules, Supabase REST integration, Vercel API entry point and static dashboard unless a tested migration is justified.
- Keep the lightweight core installable on free CPU infrastructure. Heavy model integrations must be optional adapters.
- TimesFM 2.5 is the default open-weight integration candidate; do not download or self-host TimesFM 3.0 weights under their non-commercial license.
- Treat TimesFM as an experimental feature source until walk-forward tests prove incremental predictive value for football data.
- Gemini and all external research are optional. Do not make a paid Gemini key a requirement for core forecasts.
- Use deterministic tests and synthetic fixtures only in tests. Mark synthetic data clearly.
- Prevent temporal leakage: every feature for a historical match must be computed only from information available before its kickoff.
- Evaluate per competition, season and market. Compare against simple baselines.
- Do not promote a model solely because accuracy improved. Require proper scoring rules, calibration and minimum sample sizes.
- Validate inputs, provider freshness, duplicate fixtures and missing fields.
- Prefer small, composable changes. Run compileall and pytest after every meaningful change.
- Document setup steps that a user can execute in Google Antigravity.

## Definition of done
A feature is not complete until implementation, tests, documentation and operational failure behavior are present. Report unconfigured external credentials honestly; do not claim live integrations are active merely because an adapter exists.
