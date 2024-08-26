from fastapi import FastAPI
from routes.route import router
from fastapi.middleware.cors import CORSMiddleware
from websocket_manager import websocket_endpoint
from config.database import scheduler


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Ganti dengan domain frontend Anda jika perlu
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("shutdown")
def shutdown_event():
    # Hentikan scheduler saat aplikasi dimatikan
    scheduler.shutdown()