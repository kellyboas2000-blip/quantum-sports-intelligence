from app.main import app
from api.cron import router as cron_router
from api.train import router as train_router
app.include_router(cron_router)
app.include_router(train_router)
