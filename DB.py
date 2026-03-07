from pymongo import MongoClient
client = MongoClient()

DB = client["Zoldaa"]

# Create collections
users_collection = DB["users"]
logs_collection = DB["cycle_logs"]
profiles_collection = DB["zoldaa_profiles"]
