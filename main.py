from fastapi import FastAPI, Request, WebSocket
from routes.route import router
from fastapi.middleware.cors import CORSMiddleware
from socket_manager import sio
import asyncio
from websocket_manager import websocket_endpoint
from pymongo import MongoClient
from config.database import collection_switch, db


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Ganti dengan domain frontend Anda jika perlu
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app_sio, host="0.0.0.0", port=8000)