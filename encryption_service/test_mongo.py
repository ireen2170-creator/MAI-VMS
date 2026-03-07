from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["test_database"]

print("Connected successfully!")