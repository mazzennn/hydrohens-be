from pydantic import BaseModel
from bson import ObjectId
from typing import Optional

class User(BaseModel):
    id: Optional[str]
    name: str
    email: str
    password: str
    profileImage: str = 'default-profile.png'

    class Config:
        json_encoders = {
            ObjectId: str
        }
        
class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str