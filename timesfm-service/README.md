# QSI TimesFM 2.5 service

This is a separate container service because the pretrained PyTorch model is too heavy for the QSI Vercel serverless function. It uses the Apache-2.0 TimesFM 2.5 checkpoint, not the TimesFM 3.0 non-commercial checkpoint.

## Deploy
Deploy this directory as a Docker service on a container host with at least 2 GB RAM (more is preferable). Set:
- `QSI_TIMESFM_TOKEN`: a long random secret shared with QSI.
- `TIMESFM_MODEL_ID=google/timesfm-2.5-200m-pytorch` (optional).

The first startup downloads the model weights from Hugging Face and may take several minutes. Keep the service running; scale CPU/GPU based on throughput.

After deployment, set these Vercel production variables:
- `QSI_TIMESFM_URL=https://YOUR-SERVICE/forecast`
- `QSI_TIMESFM_TOKEN` to the same secret used by the service.

The QSI caller posts `{history:[...],horizon:1}` with a Bearer token. The service returns point forecasts and quantiles. QSI currently records these as contextual model contributions; it does not blend TimesFM values into goal probabilities until a separate calibration/backtesting stage proves they improve out-of-sample performance.

## Important modelling note
TimesFM is a general time-series foundation model, not a football-specific goal model. Use it as an experimental feature only. It should not independently generate betting picks or override calibrated score probabilities.
