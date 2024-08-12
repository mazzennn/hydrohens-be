from pymongo import MongoClient
from bson import ObjectId

MONGODB_URL = "mongodb+srv://zaenulmuntaha00:LIIu1tHCI47UY1g7@hydrohens.jth54.mongodb.net/"

client = MongoClient(MONGODB_URL)

db = client.hydrohens_db

users_collection = db["users"]
collection_name = db["hydrohens"]
collection_sensor = db["sensor_readings"]

def get_collection_for_uid(uid: str):
    return db[uid]

def is_valid_uid(uid: str) -> bool:
    # Misalnya, periksa koleksi pengguna atau otentikasi
    try:
        # Convert uid to ObjectId if needed
        if ObjectId.is_valid(uid):
            user_exists = db['users'].count_documents({'_id': ObjectId(uid)}) > 0
        else:
            user_exists = False
    except Exception as e:
        print(f"Error checking UID: {e}")
        user_exists = False

    return user_exists