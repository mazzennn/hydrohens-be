from pydantic import BaseModel
from typing import Optional

class ControlSwitchUpdate(BaseModel):
    uid: str
    switch1: Optional[bool] = None
    switch2: Optional[bool] = None
    switch3: Optional[bool] = None
    switch4: Optional[bool] = None
    switch5: Optional[bool] = None
    switch6: Optional[bool] = None
