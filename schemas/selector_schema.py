# Definisikan model data
from pydantic import BaseModel
from datetime import datetime


class SelectorData(BaseModel):
    uid: str
    selector: str
    timestamp: datetime