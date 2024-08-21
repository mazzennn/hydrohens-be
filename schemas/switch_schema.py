from pydantic import BaseModel
from typing import Dict

class SwitchStatus(BaseModel):
    switch1: bool
    switch2: bool
    switch3: bool
    switch4: bool
    switch5: bool
    switch6: bool