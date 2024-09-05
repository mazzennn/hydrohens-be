from fastapi import WebSocket
from config.database import get_collection_for_uid, is_valid_uid, update_user_switch
from datetime import datetime
import json
from fuzzy.fuzzy_logic import calculate_potability
from models.control_model import ControlSwitchUpdate
from typing import Dict, Optional

class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}

    async def connect(self, websocket: WebSocket, uid: str, source: str):
        if uid not in self.active_connections:
            self.active_connections[uid] = {}
        self.active_connections[uid][source] = websocket

    def get_websocket(self, uid: str, source: str) -> Optional[WebSocket]:
        return self.active_connections.get(uid, {}).get(source)

    async def disconnect(self, websocket: WebSocket, uid: str):
        if uid in self.active_connections:
            for source, ws in self.active_connections[uid].items():
                if ws == websocket:
                    del self.active_connections[uid][source]
                    break
            if not self.active_connections[uid]:
                del self.active_connections[uid]

    async def broadcast(self, message: str, uid: str):
        if uid in self.active_connections:
            for source, connection in self.active_connections[uid].items():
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
        esp_websocket = self.get_websocket(uid, 'esp32')  # Mengambil WebSocket untuk source 'esp32'
        
        if esp_websocket:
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

    await websocket.accept() 
    await websocket_manager.connect(websocket, uid, 'monitoring')
    collection = get_collection_for_uid(uid)

    try:
        while True:
            try:
                data = await websocket.receive_text()
                print(f"Data received: {data}")

                try:
                    data_dict = json.loads(data)
                    
                    data_dict['timestamp'] = datetime.utcnow().isoformat()
                    
                    # Simpan data sensor utama ke MongoDB
                    main_sensors_data = data_dict.get("main_sensors", {})
                    # Ambil hanya data pH, TDS, turbidity, dan temperature
                    filtered_data = {
                        "TDS": main_sensors_data.get("TDS"),
                        "pH": main_sensors_data.get("pH"),
                        "turbidity": main_sensors_data.get("turbidity"),
                        "temperature": main_sensors_data.get("temperature"),
                        "timestamp": data_dict['timestamp'] 
                    }
                    collection.insert_one(filtered_data)
                    print(f"Data saved to MongoDB for UID {uid}: {filtered_data}")

                    ph = main_sensors_data.get('pH')
                    tds = main_sensors_data.get('TDS')
                    turbidity = main_sensors_data.get('turbidity')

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
        
        
async def websocket_control(websocket: WebSocket, uid: str, source: str):
    if not is_valid_uid(uid):
        await websocket.close(code=4001)
        print(f"Connection refused: Invalid UID {uid}")
        return

    await websocket.accept() 
    await websocket_manager.connect(websocket, uid, source)

    try:
        while True:
            try:
                data = await websocket.receive_text()
                print(f"Control command received from {source}: {data}")

                try:
                    switch_updates = ControlSwitchUpdate.parse_raw(data)
                    update_dict = switch_updates.dict(exclude_unset=True)

                    if not update_dict:
                        await websocket.send_text("No valid control keys provided")
                        continue

                    # Update switches in MongoDB
                    result = await update_user_switch(uid, update_dict)
                    print(f"Switches updated in MongoDB for UID {uid}: {update_dict}")

                    if source == 'esp32':
                        # Kirim data ke WebSocket dengan source 'aplikasi'
                        frontend_ws = websocket_manager.get_websocket(uid, 'aplikasi')
                        if frontend_ws:
                            await frontend_ws.send_text(json.dumps({"message": "Data received from ESP32", "data": update_dict}))
                        else:
                            print(f"No active WebSocket connection for UID {uid} with source 'aplikasi'")
                    elif source == 'aplikasi':
                        # Kirim perintah ke ESP32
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

