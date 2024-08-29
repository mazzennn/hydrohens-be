from pydantic import BaseModel

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    profileImage: str = 'default-profile.png'

class UserResponse(BaseModel):
    name: str
    email: str
    id: str
    profileImage: str = "default-profile.png"