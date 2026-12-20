# Quantum Sports Intelligence (QSI)

An experimental football analytics platform. QSI estimates match outcome and correct-score probabilities; it does not guarantee results or betting profits.

## Run locally
1. Python 3.11+
2. `python -m venv .venv`
3. Activate the environment.
4. `pip install -r requirements.txt`
5. `uvicorn app.main:app --reload`
6. Open http://127.0.0.1:8000

## Current scope
- FastAPI service and dashboard
- Poisson scoreline probability grid
- 1X2 probabilities and top correct-score estimates
- Health endpoint

This is an initial deployable foundation. Live global fixtures, data-provider credentials, calibration, historical backtesting, and scheduled autonomous runs are subsequent integration stages. Never treat model output as a certainty.
