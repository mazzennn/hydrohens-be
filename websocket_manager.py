from fastapi import WebSocket
from config.database import get_collection_for_uid, is_valid_uid
from datetime import datetime
import json

class WebSocketManager:
    def __init__(self):
        self.active_connections = {}  # Dictionary to store connections per UID

    async def connect(self, websocket: WebSocket, uid: str):
        await websocket.accept()
        if uid not in self.active_connections:
            self.active_connections[uid] = []
        self.active_connections[uid].append(websocket)

    def disconnect(self, websocket: WebSocket, uid: str):
        if uid in self.active_connections:
            self.active_connections[uid].remove(websocket)
            if not self.active_connections[uid]:
                del self.active_connections[uid]

    async def broadcast(self, message: str, uid: str):
        if uid in self.active_connections:
            for connection in self.active_connections[uid]:
                await connection.send_text(message)

websocket_manager = WebSocketManager()

async def websocket_endpoint(websocket: WebSocket, uid: str):
        # Verifikasi apakah UID valid
    if not is_valid_uid(uid):
        await websocket.close(code=4001)  # Close with a custom code to indicate invalid UID
        print(f"Connection refused: Invalid UID {uid}")
        return
    await websocket_manager.connect(websocket, uid)
    collection = get_collection_for_uid(uid)
    try:
        while True:
            data = await websocket.receive_text()
            print(f"Data received: {data}")

            try:
                data_dict = json.loads(data)

                # Check if 'timestamp' is missing
                if 'timestamp' not in data_dict:
                    data_dict['timestamp'] = datetime.utcnow().isoformat()

                # Insert data into the user's collection in MongoDB
                result = collection.insert_one(data_dict)
                print(f"Data saved to MongoDB for UID {uid}: {data_dict}")

                # Send data back to the client associated with the specific UID
                saved_document = collection.find_one({'_id': result.inserted_id})
                if saved_document:
                    serialized_data = json.dumps(saved_document, default=str)
                    await websocket_manager.broadcast(serialized_data, uid)
                    await websocket.send_text("Data received and saved to MongoDB")

            except json.JSONDecodeError:
                print("Invalid JSON data received")

            await websocket.send_text("Data received and saved to MongoDB")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        websocket_manager.disconnect(websocket, uid)
