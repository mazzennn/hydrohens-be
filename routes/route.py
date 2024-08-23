from fastapi import APIRouter, HTTPException, Depends, status, WebSocket, WebSocketDisconnect, Request, Query
from config.database import users_collection, collection_sensor, get_collection_for_uid, collection_control, is_valid_uid, serialize_document
from typing import List
from schemas.user_schema import UserCreate, UserResponse
from models.user_model import User
from schemas.switch_schema import SwitchStatus
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from routes.auth import authenticate_user, create_access_token, get_current_user, hash_password, verify_last_activity, validate_token
from datetime import timedelta, datetime
from websocket_manager import websocket_endpoint, websocket_control
from pymongo import DESCENDING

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
    

@router.get("/latest-data-limit/{uid}")
async def get_data_with_limit(uid: str, limit: int = Query(200, ge=1, le=100000)):
    collection = get_collection_for_uid(uid)
    
    try:
        # Query to get the last 'limit' documents based on their natural order
        data = list(collection.find().sort("_id", -1).limit(limit))
        
        if data:
            serialized_data = [serialize_document(doc) for doc in data]
            return serialized_data
        else:
            return {"error": "No data found for the provided UID"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
    
@router.get("/report-data/{uid}")
async def get_report(uid: str):
    collection = get_collection_for_uid(uid)
    
    try:
        # Fetch the last 200 documents
        data = list(collection.find().sort("_id", DESCENDING).limit(1000))
        
        print(f"Number of documents retrieved: {len(data)}")
        
        if not data:
            return {"error": "No data found for the provided UID"}
        
        # Extract each parameter
        TDS_values = [doc['TDS'] for doc in data if isinstance(doc.get('TDS'), (int, float))]
        pH_values = [doc['pH'] for doc in data if isinstance(doc.get('pH'), (int, float))]
        turbidity_values = [doc['turbidity'] for doc in data if isinstance(doc.get('turbidity'), (int, float))]
        temperature_values = [doc['temperature'] for doc in data if isinstance(doc.get('temperature'), (int, float))]


        # Calculate statistics for each parameter
        report = {
            "TDS": {
                "average": sum(TDS_values) / len(TDS_values),
                "highest": max(TDS_values),
                "lowest": min(TDS_values)
            },
            "pH": {
                "average": sum(pH_values) / len(pH_values),
                "highest": max(pH_values),
                "lowest": min(pH_values)
            },
            "turbidity": {
                "average": sum(turbidity_values) / len(turbidity_values),
                "highest": max(turbidity_values),
                "lowest": min(turbidity_values)
            },
            "temperature": {
                "average": sum(temperature_values) / len(temperature_values),
                "highest": max(temperature_values),
                "lowest": min(temperature_values)
            }
        }
        
        return report
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@router.get("/report-data-limit/{uid}")
async def get_report_data(uid: str, filter: str):
    collection = get_collection_for_uid(uid)
    # Define a dictionary mapping filters to limits
    filter_limits = {
        'day': 200,
        'week': 1000,
    }
    
    # Get the limit based on the filter, default to 200 if filter is not recognized
    limit = filter_limits.get(filter, filter_limits['day'])

    try:
        # Query to get the last 'limit' documents based on their natural order
        data = list(collection.find().sort("_id", -1).limit(limit))  # Sort by _id in descending order, limit to the number based on filter
        print(f"Number of documents retrieved: {len(data)}")

        if data:
            # Process data to calculate average, highest, lowest for each sensor
            results = {}
            for entry in data:
                for key in ['TDS', 'pH', 'turbidity', 'temperature']:
                    if key not in results:
                        results[key] = {
                            'average': 0,
                            'highest': float('-inf'),
                            'lowest': float('inf'),
                            'count': 0
                        }
                    value = entry.get(key)
                    if value is not None:
                        results[key]['average'] += value
                        results[key]['highest'] = max(results[key]['highest'], value)
                        results[key]['lowest'] = min(results[key]['lowest'], value)
                        results[key]['count'] += 1

            # Calculate final averages
            for key in results:
                if results[key]['count'] > 0:
                    results[key]['average'] /= results[key]['count']

            return results
        else:
            return {"error": "No data found for the provided UID"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")


@router.get("/report-data-date/{uid}")
async def get_report_data_date(uid: str, filter: str):
    collection = get_collection_for_uid(uid)
    
    filter_range = {
        'day': timedelta(days=1),
        'week': timedelta(days=7),
        'month': timedelta(days=30),
    }
        
    # Define the date range for the last 30 days
    end_time = datetime.utcnow().isoformat()
    range_duration = filter_range.get(filter, filter_range['day'])
    start_time = (datetime.utcnow() - range_duration).isoformat()
    
    print(f"Fetching data from {start_time} to {end_time}")

    try:
        # Query to get documents within the last 30 days
        data = list(collection.find({
            "timestamp": {"$gte": start_time, "$lte": end_time}
        }).sort("timestamp", -1))  # Sort by timestamp in descending order

        print(f"Number of documents retrieved: {len(data)}")

        if data:
            # Process data to calculate average, highest, lowest for each sensor
            results = {}
            for entry in data:
                for key in ['TDS', 'pH', 'turbidity', 'temperature']:
                    if key not in results:
                        results[key] = {
                            'average': 0,
                            'highest': float('-inf'),
                            'lowest': float('inf'),
                            'count': 0
                        }
                    value = entry.get(key)
                    if value is not None:
                        results[key]['average'] += value
                        results[key]['highest'] = max(results[key]['highest'], value)
                        results[key]['lowest'] = min(results[key]['lowest'], value)
                        results[key]['count'] += 1

            # Calculate final averages
            for key in results:
                if results[key]['count'] > 0:
                    results[key]['average'] /= results[key]['count']

            return results
        else:
            return {"error": f"No data found for the provided UID within the last {filter_range.get(filter, '1 day')}"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")