from fastapi import WebSocket
from config.database import get_collection_for_uid, is_valid_uid, update_user_switch
from datetime import datetime
import json
from fuzzy.fuzzy_logic import calculate_potability
import asyncio
from config.esp_utils import send_command_to_esp
from models.control_model import ControlSwitchUpdate

class WebSocketManager:
    def __init__(self):
        self.active_connections = {}  # Dictionary to store connections per UID

    async def connect(self, websocket: WebSocket, uid: str):
        await websocket.accept()
        if uid not in self.active_connections:
            self.active_connections[uid] = []
        if websocket not in self.active_connections[uid]:
            self.active_connections[uid].append(websocket)
        print(f"WebSocket connected for UID {uid}. Current active connections: {len(self.active_connections.get(uid, []))}")

    async def disconnect(self, websocket: WebSocket, uid: str):
        if uid in self.active_connections:
            if websocket in self.active_connections[uid]:
                self.active_connections[uid].remove(websocket)
                if not self.active_connections[uid]:
                    del self.active_connections[uid]
                print(f"WebSocket disconnected for UID {uid}. Remaining connections: {len(self.active_connections.get(uid, []))}")
            else:
                print(f"WebSocket not found in connection list for UID {uid}.")
        else:
            print(f"UID {uid} not found in active connections")

    async def broadcast(self, message: str, uid: str):
        if uid in self.active_connections:
            for connection in self.active_connections[uid]:
                try:
                    await connection.send_text(message)
                except Exception as e:
                    print(f"Failed to send message to WebSocket: {e}")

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
        
        
async def websocket_control(websocket: WebSocket, uid: str):
    if not is_valid_uid(uid):
        await websocket.close(code=4001)
        print(f"Connection refused: Invalid UID {uid}")
        return

    await websocket_manager.connect(websocket, uid)

    try:
        while True:
            try:
                data = await websocket.receive_text()
                print(f"Control command received: {data}")

                try:
                    switch_updates = ControlSwitchUpdate.parse_raw(data)
                    update_dict = switch_updates.dict(exclude_unset=True)

                    if not update_dict:
                        await websocket.send_text("No valid control keys provided")
                        continue

                    # Update switches in MongoDB and send command to ESP32
                    result = await update_user_switch(uid, update_dict)
                    print(f"Switches updated in MongoDB for UID {uid}: {update_dict}")

                    await send_command_to_esp(data)
                    await websocket.send_text("Control command received and processed")

                except json.JSONDecodeError:
                    print("Invalid JSON data received")
                    await websocket.send_text("Invalid JSON data")
                except Exception as e:
                    error_message = f"Error processing control command: {str(e)}"
                    print(error_message)
                    await websocket.send_text(json.dumps({"error": error_message}))

            except RuntimeError as e:
                print(f"WebSocket disconnected: {e}")
                break
            except Exception as e:
                print(f"Unexpected error: {e}")
                break

    finally:
        await websocket_manager.disconnect(websocket, uid)
        print(f"WebSocket connection closed for UID {uid}")
