import streamlit as st
from pymongo import MongoClient


#MongoDB access
db_access = st.secrets.mongo_db_key
client = MongoClient(db_access)

DB = client["Sierra-Nevada"]

# Create collections
users_collection = DB["users"]
logs_collection = DB["cycle_logs"]
profiles_collection = DB["zoldaa_profiles"]

