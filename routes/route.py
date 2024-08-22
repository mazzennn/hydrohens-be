from fastapi import APIRouter, HTTPException, Depends, status, WebSocket, WebSocketDisconnect, Request
from config.database import users_collection, collection_sensor, get_collection_for_uid, collection_control, is_valid_uid
from typing import List
from schemas.user_schema import UserCreate, UserResponse
from models.user_model import User
from schemas.switch_schema import SwitchStatus
from models.sensor_model import SensorData
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from routes.auth import authenticate_user, create_access_token, get_current_user, hash_password, verify_last_activity, validate_token
from datetime import timedelta, datetime
from websocket_manager import websocket_endpoint, websocket_control

router = APIRouter()

ACCESS_TOKEN_EXPIRE_MINUTES = 30
ACCESS_TOKEN_EXPIRE_DAYS = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
  
@router.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user

@router.get("/users", response_model=List[UserResponse])
async def get_users():
    users = users_collection.find()
    user_list = [{"id": str(user["_id"]), "name": user["name"], "email": user["email"]} for user in users]
    return user_list
  
#Register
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
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_DAYS)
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
    
@router.websocket("/ws/{uid}")
async def websocket_route(websocket: WebSocket, uid: str):
    await websocket_endpoint(websocket, uid)
        
@router.get("/data/{uid}")
async def get_data(uid: str):
    collection = get_collection_for_uid(uid)
    data = await collection.find({}).to_list(length=100)
    return data

@router.get("/validate")
async def validate_token_route(token: str = Depends(oauth2_scheme)):
    return await validate_token(token)

@router.websocket("/ws/control/{uid}")
async def websocket_route(websocket: WebSocket, uid: str):
    await websocket_control(websocket, uid)
    
@router.get("/api/switch-status/{uid}", response_model=SwitchStatus)
async def get_switch_status(uid: str):
    if not is_valid_uid(uid):
        raise HTTPException(status_code=400, detail="Invalid UID")

    # Mengambil data dari MongoDB
    document = collection_control.find_one({"uid": uid})

    # Mengembalikan status switch dengan nilai default jika tidak ditemukan
    switch_state = {
        "switch1": document.get("switch1", False),
        "switch2": document.get("switch2", False),
        "switch3": document.get("switch3", False),
        "switch4": document.get("switch4", False),
        "switch5": document.get("switch5", False),
        "switch6": document.get("switch6", False),
    }

    print(f"Switch state to be returned: {switch_state}")

    return SwitchStatus(**switch_state)

@router.get("/sensor-data/{uid}")
async def get_data(uid: str):
    collection = get_collection_for_uid(uid)
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=7)
    
    pipeline = [
        {"$match": {"timestamp": {"$gte": start_date, "$lte": end_date}}},
        {"$group": {
            "_id": None,
            "ph": {"$push": "$pH"},
            "tds": {"$push": "$TDS"},
            "turbidity": {"$push": "$turbidity"},
            "timestamps": {"$push": "$timestamp"}
        }},
        {"$project": {
            "_id": 0,
            "ph": 1,
            "tds": 1,
            "turbidity": 1,
            "timestamps": 1
        }}
    ]

    result = list(collection.aggregate(pipeline))
    if result:
        return result[0]
    else:
        return {"ph": [], "tds": [], "turbidity": [], "timestamps": []}