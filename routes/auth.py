from fastapi import Depends, HTTPException, status, Request, FastAPI
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from datetime import datetime, timedelta
from config.database import users_collection
from models.user_model import User
import bcrypt
from typing import Union
import secrets

SECRET_KEY = secrets.token_urlsafe(32)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
ACCESS_TOKEN_EXPIRE_DAYS = 30

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

def authenticate_user(email: str, password: str) -> Union[User, None]:
    user = users_collection.find_one({"email": email})
    if user and verify_password(password, user['password']):
        user['id'] = str(user['_id'])
        del user['_id']
        return User(**user)
    return None

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        user = users_collection.find_one({"email": email})
        if user is None:
            raise credentials_exception
        
        user['id'] = str(user['_id'])
        del user['_id'] 

        return User(**user)
    except JWTError:
        raise credentials_exception
    
def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    
    # Atur waktu kedaluwarsa token
    expire = datetime.utcnow() + (expires_delta or timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS))

    
    last_activity = datetime.utcnow().isoformat()  # Waktu terakhir aktivitas
    to_encode.update({"exp": expire, "last_activity": last_activity})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def verify_last_activity(request: Request):
    token = request.headers.get("Authorization")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    try:
        token = token.split(" ")[1]
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        last_activity = datetime.fromisoformat(payload.get("last_activity"))
        expire = datetime.fromisoformat(payload.get("exp"))
        
        now = datetime.utcnow()

        # Cek apakah pengguna tidak aktif lebih lama dari yang diizinkan (misalnya 30 menit)
        if (now - last_activity).total_seconds() > 30 * 60:  # 30 menit tidak aktif
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired due to inactivity")
        
        # Cek jika token sudah kadaluwarsa
        if now > expire:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")

        # Perbarui last_activity
        payload["last_activity"] = now.isoformat()
        request.state.token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

@app.middleware("http")
async def add_last_activity_middleware(request: Request, call_next):
    await verify_last_activity(request)
    response = await call_next(request)
    
    # Tambahkan token yang diperbarui ke header response
    if hasattr(request.state, "token"):
        response.headers["Authorization"] = f"Bearer {request.state.token}"
    
    return response

async def validate_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"message": "Token is valid"}
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")