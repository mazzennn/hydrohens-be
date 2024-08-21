from fastapi import WebSocket
from config.database import get_collection_for_uid, is_valid_uid, update_user_switch
from datetime import datetime
import json
from fuzzy.fuzzy_logic import calculate_potability
import asyncio
# from config.esp_utils import send_command_to_esp
from models.control_model import ControlSwitchUpdate
from typing import Dict, Optional

class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {} # Dictionary to store connections per UID

    async def connect(self, websocket: WebSocket, uid: str):
        await websocket.accept()
        if uid in self.active_connections:
            await self.disconnect(self.active_connections[uid][0], uid)  # Disconnect previous connection
        self.active_connections[uid] = [websocket]
        print(f"WebSocket connected for UID {uid}. Current active connections: {len(self.active_connections.get(uid, []))}")

    async def disconnect(self, websocket: WebSocket, uid: str):
        if uid in self.active_connections and websocket in self.active_connections[uid]:
            self.active_connections[uid].remove(websocket)
            if not self.active_connections[uid]:
                del self.active_connections[uid]
            print(f"WebSocket disconnected for UID {uid}. Remaining connections: {len(self.active_connections.get(uid, []))}")

    async def broadcast(self, message: str, uid: str):
        if uid in self.active_connections:
            for connection in self.active_connections[uid]:
                try:
                    await connection.send_text(message)
                except Exception as e:
                    print(f"Failed to send message to WebSocket: {e}")
                    
    def get_esp_websocket(self, uid: str) -> WebSocket:
        esp_websocket = self.active_connections.get(uid)
        if esp_websocket:
            print(f"Found WebSocket connection for UID {uid}")
        else:
            print(f"No WebSocket connection found for UID {uid}")
        return esp_websocket
    
    async def send_command_to_esp(self, data: str, uid: str):
        esp_websockets = self.get_esp_websocket(uid)
        print(f"Type of esp_websocket: {type(esp_websockets)}")  # Tambahkan ini untuk melihat tipe objek

        if esp_websockets:
            for esp_websocket in esp_websockets:  # Iterasi melalui setiap WebSocket dalam list
                try:
                    await esp_websocket.send_text(data)
                    print(f"Sent command to ESP32 with UID {uid}: {data}")
                except Exception as e:
                    print(f"Failed to send command to ESP32 with UID {uid}: {str(e)}")
        else:
            print(f"No WebSocket connection found for ESP32 with UID {uid}")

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

                    await websocket_manager.send_command_to_esp(data, uid)
                    
                    await websocket.send_text(json.dumps({"message": "Control command received and processed"}))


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
