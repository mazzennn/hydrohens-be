from pymongo import MongoClient
from bson import ObjectId
from typing import Dict, Any
from datetime import datetime, timedelta

MONGODB_URL = "mongodb+srv://zaenulmuntaha00:LIIu1tHCI47UY1g7@hydrohens.jth54.mongodb.net/"

client = MongoClient(MONGODB_URL)

db = client.hydrohens_db

users_collection = db["users"]
collection_name = db["hydrohens"]
collection_sensor = db["sensor_readings"]
collection_control = db["controls"]
collection_switch = db["switchs"]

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

        # {"command_id": command_id},  # Filter untuk mencari dokumen yang ada
        # {"$set": command_dict},      # Update data dengan $set
        # upsert=True                  # Jika tidak ditemukan, buat dokumen baru


async def update_user_switch(uid: str, switch_updates: dict):
    # Filter untuk mencari dokumen dengan UID tertentu
    filter_criteria = {"uid": uid}
    
    # Update data dengan $set
    update_data = {"$set": switch_updates}
    
    # Perbarui dokumen yang sesuai dengan filter
    result = collection_control.update_one(filter_criteria, update_data, upsert=True)
    return result

def get_document_for_uid(uid: str):
    collection = db['controls']  # 'controls' adalah collection utama untuk menyimpan switch data
    return collection

# Function to get the initial switch state for a given uid from the 'controls' collection
async def get_initial_switch_state(uid: str):
    # Fetch data from MongoDB
    switch_data = collection_control.find_one({"user_id": uid}, {"_id": 0, "switchState": 1})
    if switch_data and "switchState" in switch_data:
        return switch_data["switchState"]
    else:
        return {}  # Return an empty dictionary if no data is found

def serialize_document(doc: Dict[str, Any]) -> Dict[str, Any]:
    """ Convert MongoDB document to serializable format """
    if '_id' in doc:
        doc['_id'] = str(doc['_id'])  # Convert ObjectId to string
    if 'timestamp' in doc and isinstance(doc['timestamp'], datetime):
        doc['timestamp'] = doc['timestamp'].isoformat()  # Convert datetime to ISO format
    return doc
