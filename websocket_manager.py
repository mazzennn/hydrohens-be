from fastapi import WebSocket
from config.database import get_collection_for_uid, is_valid_uid
from datetime import datetime
import json
from fuzzy.fuzzy_logic import calculate_potability
import asyncio

class WebSocketManager:
    def __init__(self):
        self.active_connections = {}  # Dictionary to store connections per UID

    async def connect(self, websocket: WebSocket, uid: str):
        await websocket.accept()
        if uid not in self.active_connections:
            self.active_connections[uid] = []
        self.active_connections[uid].append(websocket)

    async def disconnect(self, websocket: WebSocket, uid: str):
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
    if not is_valid_uid(uid):
        await websocket.close(code=4001)
        print(f"Connection refused: Invalid UID {uid}")
        return

    await websocket_manager.connect(websocket, uid)
    collection = get_collection_for_uid(uid)

    try:
        while True:
            try:
                data = await websocket.receive_text()
                print(f"Data received: {data}")

                try:
                    data_dict = json.loads(data)

                    if 'timestamp' not in data_dict:
                        data_dict['timestamp'] = datetime.utcnow().isoformat()

                    result = collection.insert_one(data_dict)
                    print(f"Data saved to MongoDB for UID {uid}: {data_dict}")

                    ph = data_dict.get('pH')
                    tds = data_dict.get('TDS')
                    turbidity = data_dict.get('turbidity')

                    if ph is not None and tds is not None and turbidity is not None:
                        try:
                            quality = calculate_potability(ph, tds, turbidity)
                            data_dict['quality'] = quality

                            serialized_data = json.dumps(data_dict, default=str)
                            await websocket_manager.broadcast(serialized_data, uid)
                            print(f"Data sent to client: {serialized_data}")

                        except Exception as fuzzy_error:
                            print(f"Fuzzy logic error: {fuzzy_error}")
                            await websocket.send_text("Fuzzy logic processing error")
                    else:
                        await websocket.send_text("Incomplete data received")

                except json.JSONDecodeError:
                    print("Invalid JSON data received")
                    await websocket.send_text("Invalid JSON data")

                await websocket.send_text("Data received and processed")

            except RuntimeError as e:
                # Handle WebSocket disconnect error
                print(f"WebSocket disconnected: {e}")
                break

    except Exception as e:
        print(f"Unexpected error: {e}")

    finally:
        await websocket_manager.disconnect(websocket, uid)
        print(f"WebSocket connection closed for UID {uid}")

