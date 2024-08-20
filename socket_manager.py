# import socketio
# from config.database import collection_sensor
# from config.database import db
# from datetime import datetime

# sio = socketio.AsyncServer(cors_allowed_origins="*")

# @sio.event
# async def connect(sid, environ):
#     print(f"Client connected: {sid}")

# @sio.event
# async def disconnect(sid):
#     print(f"Client disconnected: {sid}")
    
# @sio.event
# async def sensor_data(sid, data):
#     user_id = data.get('user_id')
#     data_dict = {
#         'pH': data.get('pH'),
#         'TDS': data.get('TDS'),
#         'turbidity': data.get('turbidity'),
#         'timestamp': datetime.now()
#     }
    
#     # Simpan data dengan ID pengguna
#     collection_sensor.update_one(
#         {'user_id': user_id},
#         {'$push': {'sensor_readings': data_dict}},
#         upsert=True
#     )
#     print(f"Data received from {sid}: {data_dict}")

#     # Kirim data terbaru ke semua klien yang terhubung
#     await sio.emit('latest_data', data_dict)

