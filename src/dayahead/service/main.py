from fastapi import FastAPI

from dayahead.service import __version__
from dayahead.service.api import auth
from dayahead.service.api import system


def create_app() -> FastAPI:
    app = FastAPI(
        title="Day-Ahead price forecast",
        description="Прогноз цен рынка электроэнергии Day-Ahead. Годовой проект ВШЭ, команда 136.",
        version=__version__,
    )
    app.include_router(system.router)
    app.include_router(auth.router)
    # новые роутеры (forward, history) подключать здесь
    return app


app = create_app()
