from fastapi import WebSocket
from config.database import get_collection_for_uid, is_valid_uid, update_user_switch
from datetime import datetime
import json
from fuzzy.fuzzy_logic import calculate_potability
from models.control_model import ControlSwitchUpdate
from typing import Dict, Optional

class WebSocketManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    # Menghubungkan websocket berdasarkan UID dan source
    async def connect(self, websocket: WebSocket, uid: str, source: str):
        # Menyimpan koneksi berdasarkan kombinasi uid dan source
        self.active_connections[(uid, source)] = websocket
        await websocket.accept()

    # Memutuskan koneksi berdasarkan UID dan source
    async def disconnect(self, uid: str, source: str):
        if (uid, source) in self.active_connections:
            del self.active_connections[(uid, source)]

    # Mengirim pesan ke klien berdasarkan UID dan source
    async def send_to_client(self, uid: str, source: str, message: str):
        websocket = self.active_connections.get((uid, source))
        if websocket:
            await websocket.send_text(message)

    # Mendapatkan websocket berdasarkan UID dan source
    def get_websocket(self, uid: str, source: str):
        return self.active_connections.get((uid, source))

websocket_manager = WebSocketManager()

async def websocket_endpoint(websocket: WebSocket, uid: str, source: str):
    if not is_valid_uid(uid):
        await websocket.close(code=4001)
        print(f"Connection refused: Invalid UID {uid}")
        return

    # Menghubungkan websocket dengan UID dan source
    await websocket_manager.connect(websocket, uid, source)
    collection = get_collection_for_uid(uid)

    try:
        while True:
            try:
                data = await websocket.receive_text()
                print(f"Data received from {source}: {data}")

                try:
                    data_dict = json.loads(data)

                    # Proses berdasarkan tipe pesan
                    message_type = data_dict.get("type")
                    
                    if message_type == "monitoring":
                        await handle_monitoring(data_dict, uid, collection, source)
                    elif message_type == "control":
                        await handle_control(data_dict, uid, source)  # Pastikan source dikirim di sini
                    else:
                        await websocket.send_text("Unknown message type")

                except json.JSONDecodeError:
                    print("Invalid JSON data received")
                    await websocket.send_text("Invalid JSON data")

            except RuntimeError as e:
                print(f"WebSocket disconnected: {e}")
                break

    except Exception as e:
        print(f"Unexpected error: {e}")

    finally:
        await websocket_manager.disconnect(uid, source)
        print(f"WebSocket connection closed for UID {uid}, source {source}")


async def handle_monitoring(data_dict, uid: str, collection, source: str):
    """
    Handle monitoring data from IoT device.
    """
    data_dict['timestamp'] = datetime.utcnow().isoformat()

    # Simpan data sensor utama ke MongoDB
    main_sensors_data = data_dict.get("main_sensors", {})
    filtered_data = {
        "TDS": main_sensors_data.get("TDS"),
        "pH": main_sensors_data.get("pH"),
        "turbidity": main_sensors_data.get("turbidity"),
        "temperature": main_sensors_data.get("temperature"),
        "timestamp": data_dict['timestamp']
    }
    collection.insert_one(filtered_data)
    print(f"Data saved to MongoDB for UID {uid}: {filtered_data}")

    # Proses fuzzy logic untuk kualitas air
    ph = main_sensors_data.get('pH')
    tds = main_sensors_data.get('TDS')
    turbidity = main_sensors_data.get('turbidity')

    if ph is not None and tds is not None and turbidity is not None:
        try:
            quality = calculate_potability(ph, tds, turbidity)
            data_dict['quality'] = quality

            serialized_data = json.dumps(data_dict, default=str)
            
            # Kirim data monitoring kembali ke aplikasi atau ESP32 berdasarkan source
            if source == 'aplikasi':
                await websocket_manager.send_to_client(uid, 'esp32', serialized_data)
                print(f"Monitoring data sent to ESP32 for UID {uid}: {serialized_data}")
            elif source == 'esp32':
                await websocket_manager.send_to_client(uid, 'aplikasi', serialized_data)
                print(f"Monitoring data sent to aplikasi for UID {uid}: {serialized_data}")
            
        except Exception as fuzzy_error:
            print(f"Fuzzy logic error: {fuzzy_error}")
    else:
        print("Incomplete monitoring data received")

async def handle_control(data_dict, uid: str, source: str):
    """
    Handle control commands from client or server.
    """
    controls = data_dict.get("switches", [])
    if not controls:
        print(f"No valid control keys provided for UID {uid}")
        return

    # Update switches in MongoDB
    try:
        result = await update_user_switch(uid, controls)
        print(f"Switches updated in MongoDB for UID {uid}: {controls}")

        # Kirim perintah kontrol kembali ke ESP32 atau aplikasi
        if source == 'aplikasi':
            esp_websocket = websocket_manager.get_websocket(uid, 'esp32')
            if esp_websocket:
                await esp_websocket.send_text(json.dumps({"message": "Control command executed", "data": controls}))
                print(f"Control command sent to ESP32 for UID {uid}: {controls}")
            else:
                print(f"No active WebSocket connection for UID {uid} with source 'esp32'")

        elif source == 'esp32':
            app_websocket = websocket_manager.get_websocket(uid, 'aplikasi')
            if app_websocket:
                await app_websocket.send_text(json.dumps({"message": "Control command received and processed", "data": controls}))
                print(f"Control command sent to aplikasi for UID {uid}: {controls}")
            else:
                print(f"No active WebSocket connection for UID {uid} with source 'aplikasi'")

    except Exception as e:
        print(f"Error updating switches for UID {uid}: {e}")