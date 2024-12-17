from pymongo import MongoClient
from bson import ObjectId
from typing import Dict, Any, List
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler

# MONGODB_URL = "mongodb+srv://zaenulmuntaha00:LIIu1tHCI47UY1g7@hydrohens.jth54.mongodb.net/"
MONGODB_URL = "mongodb+srv://zaenulmuntaha00:siunlKANHluUo24c@hydrohens.jth54.mongodb.net/?retryWrites=true&w=majority&appName=Hydrohens"
# URL MongoDB untuk database lokal
# MONGODB_URL = "mongodb://localhost:27017"

client = MongoClient(MONGODB_URL)

db = client.hydrohens_db

users_collection = db["users"]
collection_name = db["hydrohens"]
collection_sensor = db["sensor_readings"]
collection_control = db["controls"]
collection_switch = db["switchs"]
collection_selector = db["selector"]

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


async def update_user_switch(uid: str, switches: List[dict]):
    # Filter untuk mencari dokumen dengan UID tertentu
    filter_criteria = {"uid": uid}
    
    # Update data dengan $set
    update_data = {"$set": {"switches": switches}}
    print(f"Switches updated in database {uid}: {update_data}")
    
    # Perbarui dokumen yang sesuai dengan filter
    result = collection_control.update_one(filter_criteria, update_data, upsert=True)
    return result

async def update_user_selector(uid: str, selector: str):
    # Waktu saat data disimpan
    timestamp = datetime.utcnow().isoformat()

    # Data yang akan disimpan/diupdate
    data_to_save = {
        "uid": uid,
        "selector": selector,
        "timestamp": timestamp
    }

    try:
        # Operasi upsert: cari berdasarkan UID, jika ditemukan, lakukan update; jika tidak, lakukan insert
        collection_selector.update_one(
            {"uid": uid},  # Kondisi pencarian: mencari berdasarkan UID
            {"$set": data_to_save},  # Data yang akan diupdate
            upsert=True  # Jika tidak ditemukan, maka insert data baru
        )

    except Exception as e:
        print(f"Error while saving/updating data for UID {uid}: {e}")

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


def is_valid_by_name_uid(collection_name: str) -> bool:
    return collection_name.isalnum() and len(collection_name) == 24

# Fungsi untuk menghapus data yang lebih lama dari 30 hari berdasarkan timestamp string
def delete_old_data():
    # Menghitung batas tanggal (30 hari sebelumnya)
    cutoff_date = datetime.utcnow() - timedelta(days=30)

    # Dapatkan semua koleksi yang relevan (misalnya yang namanya berdasarkan `uid`)
    collection_names = db.list_collection_names()  # Dapatkan semua nama koleksi

    for collection_name in collection_names:
        # Hanya proses koleksi yang sesuai dengan pola UID
        if is_valid_by_name_uid(collection_name):
            collection = db[collection_name]
            
            # Hapus data dari koleksi yang lebih lama dari cutoff_date
            result = collection.delete_many({
                "timestamp": {
                    "$lt": cutoff_date.isoformat()  # Menggunakan cutoff_date dalam format ISO 8601
                }
            })
            print(f"Deleted {result.deleted_count} documents from collection {collection_name}")

# Buat scheduler background
scheduler = BackgroundScheduler()  # Set ke WIB
scheduler.add_job(delete_old_data, 'cron', hour=5, minute=0)  # Setiap hari pukul 05:00
scheduler.start()