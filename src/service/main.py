from fastapi import FastAPI

from service import __version__
from service.api import auth
from service.api import forward
from service.api import history
from service.api import system


def create_app() -> FastAPI:
    app = FastAPI(
        title="Day-Ahead price forecast",
        description="Прогноз цен рынка электроэнергии Day-Ahead. Годовой проект ВШЭ, команда 136.",
        version=__version__,
    )
    app.include_router(system.router)
    app.include_router(auth.router)
    app.include_router(forward.router)
    app.include_router(history.router)
    return app


app = create_app()
