from fastapi import FastAPI, WebSocket
from routes.route import router
from fastapi.middleware.cors import CORSMiddleware
# import socketio
# from socket_manager import sio
import asyncio
from websocket_manager import websocket_endpoint


app = FastAPI()
# app_sio = socketio.ASGIApp(sio, app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Ganti dengan domain frontend Anda jika perlu
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.websocket("/ws")
async def websocket_endpoint_handler(websocket: WebSocket):
    await websocket_endpoint(websocket)


# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app_sio, host="0.0.0.0", port=8000)