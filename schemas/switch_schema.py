from pydantic import BaseModel
from typing import Dict

class SwitchStatus(BaseModel):
    switchState: Dict[str, bool] 