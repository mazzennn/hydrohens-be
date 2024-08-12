from pydantic import BaseModel

class SensorData(BaseModel):
    user_id: str
    pH: float
    TDS: float
    turbidity: float