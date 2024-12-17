from fastapi import APIRouter, HTTPException, Depends, status, WebSocket, WebSocketDisconnect, Request, Query
from config.database import users_collection, get_collection_for_uid, collection_control, is_valid_uid, serialize_document, collection_switch, collection_selector
from typing import List
from schemas.user_schema import UserCreate, UserResponse
from models.user_model import User, ChangePasswordRequest
from schemas.switch_schema import SwitchStatus, SwitchResponse
from schemas.selector_schema import SelectorData
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from routes.auth import authenticate_user, create_access_token, get_current_user, hash_password, validate_token, refresh_access_token, verify_password, validate_password
from routes.report_data import calculate_weekly_averages, calculate_daily_averages, calculate_hourly_averages
from datetime import timedelta, datetime
from websocket_manager import websocket_endpoint
import csv
import io
from fastapi.responses import StreamingResponse

router = APIRouter()

ACCESS_TOKEN_EXPIRE_MINUTES = 30
ACCESS_TOKEN_EXPIRE_DAYS = 1

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


@router.post("/change-password")
async def change_password(request: ChangePasswordRequest, current_user: User = Depends(get_current_user)):
    # Verifikasi password lama
    if not verify_password(request.current_password, current_user.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
        
    validate_password(request.new_password)
    
    # Hash password baru
    hashed_password = hash_password(request.new_password)
    
    # Update password di database
    users_collection.update_one({"email": current_user.email}, {"$set": {"password": hashed_password}})
    
    return {"message": "Password updated successfully"}
  
@router.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user

@router.get("/users", response_model=List[UserResponse])
async def get_users():
    users = users_collection.find()
    user_list = [{"id": str(user["_id"]), "name": user["name"], "email": user["email"], "profileImage": user["profileImage"]} for user in users]
    return user_list
  
#Register
@router.post("/user/register", response_model=UserResponse)
async def register_user(user: UserCreate):

    validate_password(user.password)
    existing_user = users_collection.find_one({"email": user.email})
    
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    formatted_username = " ".join([word.capitalize() for word in user.name.split()])
    hashed_password = hash_password(user.password)
    user_data = {
        "name": formatted_username,
        "email": user.email,
        "password": hashed_password,
        "profileImage": user.profileImage
    }
    result = users_collection.insert_one(user_data)
    return UserResponse(name=user.name, email=user.email, id=str(result.inserted_id))

@router.post("/user/login", response_model=dict)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Buat token baru dengan masa kedaluwarsa 1 hari
    access_token_expires = timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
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
  
@router.get("/test")
async def test_connection():
    return {"message": "Backend is connected"}
    
@router.websocket("/ws/{uid}")
async def websocket_route(websocket: WebSocket, uid: str, source: str):
    await websocket_endpoint(websocket, uid, source)

        
@router.get("/data/{uid}")
async def get_data(uid: str):
    collection = get_collection_for_uid(uid)
    data = await collection.find({}).to_list(length=100)
    return data

@router.get("/validate")
async def validate_token_route(token: str = Depends(oauth2_scheme)):
    return await validate_token(token)

@router.get("/refresh-token")
async def refresh_token(token: str = Depends(oauth2_scheme)):
    # Validate the token first
    await validate_token(token)
    # Refresh the token if valid
    new_token = refresh_access_token(token)
    return {"new_token": new_token}
    
@router.get("/switch-status-2/{uid}", response_model=SwitchResponse)
async def get_switch_status(uid: str):
    if not is_valid_uid(uid):
        raise HTTPException(status_code=400, detail="Invalid UID")

    # Mengambil data dari MongoDB
    switch_data  = collection_control.find_one({"uid": uid})
    
    if switch_data is None:
        raise HTTPException(status_code=404, detail="Data not found")
    
    if switch_data:
        return {"switches": switch_data["switches"]}
    else:
        return {"switches": []}
    
@router.get("/selector/{uid}", response_model=SelectorData)
async def get_switch_selector(uid: str):
    if not is_valid_uid(uid):
        raise HTTPException(status_code=400, detail="Invalid UID")

    # Mengambil data dari MongoDB
    selector_data  = collection_selector.find_one({"uid": uid})
    
    if selector_data is None:
        raise HTTPException(status_code=404, detail="Data not found")
    
    # Mengonversi data ke format yang sesuai
    data = SelectorData(
        uid=selector_data["uid"],
        selector=selector_data["selector"],
        timestamp=selector_data["timestamp"]
    )
    
    return data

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


@router.get("/report-data-date/{uid}")
async def get_report_data_by_date(uid: str, filter: str):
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
    
    
@router.get("/get-data-date/{uid}")
async def get_all_data_by_date(uid: str, filter: str):
    collection = get_collection_for_uid(uid)
    
    filter_range = {
        'day': timedelta(days=1),
        'week': timedelta(days=7),
        'month': timedelta(days=30),
    }
    
    # Define the date range based on the filter
    range_duration = filter_range.get(filter, filter_range['day'])
    start_time = (datetime.utcnow() - range_duration).isoformat()
    end_time = datetime.utcnow().isoformat()
    
    print(f"Fetching data for UID: {uid} from {start_time} to {end_time} with filter: {filter}")
    
    try:
        data = list(collection.find({
            "timestamp": {"$gte": start_time, "$lte": end_time}
        }).sort("timestamp", -1))

        print(f"Number of documents retrieved: {len(data)}")

        if data:
            serialized_data = [serialize_document(doc) for doc in data]
            return serialized_data
        else:
            return {"error": f"No data found for the provided UID within the last {range_duration}"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
    
@router.get("/report-data-graph/{uid}")
async def get_report_data_for_graph(uid: str, filter: str):
    collection = get_collection_for_uid(uid)
    
    filter_range = {
        'day': timedelta(days=1),
        'week': timedelta(days=7),
        'month': timedelta(days=30),
    }
    
    end_time = datetime.utcnow().isoformat()
    range_duration = filter_range.get(filter, filter_range['day'])
    start_time = (datetime.utcnow() - range_duration).isoformat()
    
    print(f"Fetching data from {start_time} to {end_time}")

    try:
        data = list(collection.find({
            "timestamp": {"$gte": start_time, "$lte": end_time}
        }).sort("timestamp", -1))

        print(f"Number of documents retrieved: {len(data)}")

        if data:
            if filter == 'day':
                # Calculate hourly averages
                result = calculate_hourly_averages(data)
            elif filter == 'week':
                # Calculate daily averages for week
                result = calculate_daily_averages(data)
            elif filter == 'month':
                # Calculate daily averages for month
                result = calculate_daily_averages(data)
            else:
                return {"error": "Invalid filter value"}

            return result
        else:
            return {"error": f"No data found for the provided UID within the last {filter_range.get(filter, '1 day')}"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

    
@router.get("/download-data/{uid}")
async def download_data(uid: str, start_date: str, end_date: str):
    collection = get_collection_for_uid(uid)
    try:
        # Konversi string tanggal menjadi datetime
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")

        # Mengubah datetime menjadi format ISO 8601
        start_iso = start.isoformat()
        end_iso = end.isoformat()
        
        # Ambil data yang sesuai dengan query
        data = list(collection.find(
            {"timestamp": {"$gte": start_iso, "$lte": end_iso}}
        ))
        
        print(f"Fetching data from {start_iso} to {end_iso}")

        # Cek apakah data ditemukan
        if not data:
            return {"message": "No data found for the given date range."}
        
        # Transformasikan data jika perlu
        transformed_data = [
            {
                "TDS": item["TDS"],
                "pH": item["pH"],
                "turbidity": item["turbidity"],
                "temperature": item["temperature"],
                "timestamp": item["timestamp"]
            }
            for item in data
        ]

        # Buat file CSV
        csv_file = io.StringIO()
        writer = csv.DictWriter(csv_file, fieldnames=["timestamp", "TDS", "pH", "turbidity", "temperature"])
        writer.writeheader()
        for row in transformed_data:
            writer.writerow(row)

        # Kirimkan file sebagai response
        response = StreamingResponse(
            iter([csv_file.getvalue()]), 
            media_type="text/csv"
        )
        response.headers["Content-Disposition"] = "attachment; filename=historical_data.csv"
        return response
    except Exception as e:
        return {"error": str(e)}