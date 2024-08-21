# async def send_command_to_esp(data: str, uid: str):
#     # Impor WebSocketManager di dalam fungsi
#     from websocket_manager import WebSocketManager

#     # Menginisialisasi WebSocketManager
#     websocket_manager = WebSocketManager()

#     esp_websocket = websocket_manager.get_esp_websocket(uid)
    
#     if esp_websocket:
#         try:
#             await esp_websocket.send_text(data)
#             print(f"Sent command to ESP32 with UID {uid}: {data}")
#         except Exception as e:
#             print(f"Failed to send command to ESP32 with UID {uid}: {str(e)}")
#     else:
#         print(f"No WebSocket connection found for ESP32 with UID {uid}")