from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict


class InfoResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    service: str
    version: str
    description: str
    model_name: str
    model_version: str
    target: str
    max_points: int


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    database: Literal["ok", "error"]
