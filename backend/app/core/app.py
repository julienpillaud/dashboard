import json
import logging.config

import logfire

from app.api.app import create_fastapi_app
from app.api.dependencies.app import get_settings
from app.core.settings import AppEnvironment, Settings


def apply_log_config_for_fastapi_cloud(settings: Settings) -> None:
    """Workaround: FastAPI Cloud starts the app with its own command and
    ignores the --log-config of the Dockerfile, so the INFO logs never reach
    Logfire. The production log config is applied here instead.
    To remove if FastAPI Cloud supports a log config one day."""
    if settings.environment != AppEnvironment.PRODUCTION:
        return

    path = settings.paths.app_path / "core" / "logging" / "config.json"
    logging.config.dictConfig(json.loads(path.read_text()))


settings = get_settings()
logfire.configure(
    send_to_logfire="if-token-present",
    token=settings.logfire_token,
    service_name="app",
    environment=settings.environment,
    console=False,
)
apply_log_config_for_fastapi_cloud(settings)
logfire.instrument_pymongo(capture_statement=True)
app = create_fastapi_app(settings=settings)
logfire.instrument_fastapi(app, capture_headers=True, extra_spans=True)
