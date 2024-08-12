from fastapi import APIRouter, HTTPException, Depends, status, WebSocket, WebSocketDisconnect
from config.database import users_collection, collection_sensor, get_collection_for_uid
from typing import List
from schemas.user_schema import UserCreate, UserResponse
from models.user_model import User
from models.sensor_model import SensorData
from fastapi.security import OAuth2PasswordRequestForm
from routes.auth import authenticate_user, create_access_token, get_current_user, hash_password
from datetime import timedelta, datetime
from websocket_manager import websocket_endpoint

router = APIRouter()

ACCESS_TOKEN_EXPIRE_MINUTES = 30
  
@router.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user

@router.get("/users", response_model=List[UserResponse])
async def get_users():
    users = users_collection.find()
    user_list = [{"id": str(user["_id"]), "name": user["name"], "email": user["email"]} for user in users]
    return user_list
  
  # batas
@router.post("/user/register", response_model=UserResponse)
async def register_user(user: UserCreate):
    hashed_password = hash_password(user.password)
    user_data = {
        "name": user.name,
        "email": user.email,
        "password": hashed_password,
        "profileImage": user.profileImage
    }
    result = users_collection.insert_one(user_data)
    return UserResponse(name=user.name, email=user.email, id=str(result.inserted_id))

@router.post("/token", response_model=dict)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/protected-endpoint", response_model=UserResponse)
async def get_protected_data(current_user: User = Depends(get_current_user)):
    response_data = {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "profileImage": current_user.profileImage,
    }
    print(response_data) 
    return response_data

@router.get("/status")
async def get_status():
    return {"message": "Sensor status endpoint"}
  
@router.get("/test")
async def test_connection():
    return {"message": "Backend is connected"}

@router.get("/data-sensor")
async def get_sensor_data(user: User = Depends(get_current_user)):
    data = collection_sensor.find_one({'user_id': user.id})
    if data:
        return data.get('sensor_readings', [])
    else:
        raise HTTPException(status_code=404, detail="Data not found")
    
@router.post("/sensor-data")
async def create_sensor_data(sensor_data: SensorData):
    # Membuat dictionary dari data yang diterima
    data = {
        "user_id": sensor_data.user_id,
        "pH": sensor_data.pH,
        "TDS": sensor_data.TDS,
        "turbidity": sensor_data.turbidity,
        "timestamp": datetime.now()  # Tambahkan timestamp
    }

    # Menyimpan data ke MongoDB
    result = collection_sensor.insert_one(data)
    
    if result.inserted_id:
        return {"message": "Data successfully saved", "id": str(result.inserted_id)}
    else:
        raise HTTPException(status_code=500, detail="Data could not be saved")
    
@router.websocket("/ws/{uid}")
async def websocket_route(websocket: WebSocket, uid: str):
    await websocket_endpoint(websocket, uid)
        
@router.get("/data/{uid}")
async def get_data(uid: str):
    collection = get_collection_for_uid(uid)
    data = await collection.find({}).to_list(length=100)
    return data