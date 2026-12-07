from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from pymongo import MongoClient
from gridfs import GridFSBucket
from bson import ObjectId
import os
#this is header section
 
app = Flask(__name__)
CORS(app)
 
client = MongoClient("mongodb://127.0.0.1:27017/")
 
client.admin.command("ping")
 
db = client["ImageDB"]
 
collection = db["images"]
 
fs = GridFSBucket(db)
 
print("MongoDB Connected Successfully!")
 
 
@app.route("/")
def home():
    return jsonify({"message": "Backend Working"})
 
 
# Upload YES and NO folders
@app.route("/upload", methods=["POST"])
def upload():
 
    try:
 
        files = request.files.getlist("images")
 
        if not files:
            return jsonify({"error": "Please select image folder"}), 400
 
        documents = []
        uploaded_ids = []
 
        # Read folder names and validate
        image_data = []
 
        for file in files:
 
            path = file.filename.replace("\\", "/")
            parts = path.split("/")
 
            if len(parts) < 3:
                continue
 
            category = parts[-2].lower()
            filename = parts[-1]
 
            if category not in ["yes", "no"]:
                continue
 
            if not filename.lower().endswith(
                (".jpg", ".jpeg", ".png", ".webp")
            ):
                continue
 
            image_data.append({
                "category": category,
                "filename": filename,
                "file": file
            })
 
        if not image_data:
            return jsonify({
                "error": "YES and NO folders with images not found"
            }), 400
 
        # Delete previous dataset
        collection.delete_many({})
 
        for old_file in fs.find({}):
            fs.delete(old_file._id)
 
        # Save images in MongoDB GridFS
        for item in image_data:
 
            file_id = fs.upload_from_stream(
                item["filename"],
                item["file"].stream,
                metadata={
                    "contentType": item["file"].mimetype
                    or "image/jpeg"
                }
            )
 
            uploaded_ids.append(file_id)
 
            documents.append({
                "category": item["category"],
                "image": item["filename"],
                "file_id": file_id
            })
 
        collection.insert_many(documents)
 
        return jsonify({
            "message": "Dataset uploaded successfully!",
            "saved_images": len(uploaded_ids),
            "saved_records": len(documents)
        })
 
    except Exception as e:
 
        print("UPLOAD ERROR:", str(e))
 
        return jsonify({"error": str(e)}), 500
 
 
# Get YES or NO images
@app.route("/images/<category>")
def get_images(category):
 
    category = category.lower()
 
    if category not in ["yes", "no"]:
        return jsonify({"error": "Invalid category"}), 400
 
    data = collection.find({
        "category": category
    })
 
    result = []
 
    for item in data:
 
        result.append({
            "category": item["category"],
            "image": item["image"],
            "file_id": str(item["file_id"])
        })
 
    return jsonify(result)
 
 
# Display image
@app.route("/image/<file_id>")
def get_image(file_id):
 
    try:
 
        file_data = fs.open_download_stream(
            ObjectId(file_id)
        )
 
        metadata = file_data.metadata or {}
 
        return Response(
            file_data.read(),
            mimetype=metadata.get(
                "contentType", "image/jpeg"
            )
        )
 
    except Exception as e:
 
        print("IMAGE ERROR:", str(e))
 
        return jsonify({"error": "Image not found"}), 404
 
 
if __name__ == "__main__":
    app.run(port=5000, debug=True)
a=20
b=22
