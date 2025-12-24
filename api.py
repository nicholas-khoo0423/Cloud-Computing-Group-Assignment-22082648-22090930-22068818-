from flask import Flask, request, jsonify
from flask_cors import CORS
import boto3
import mysql.connector

app = Flask(__name__)
CORS(app)

# ==========================================
# ⚠️ UPDATE THIS SECTION
# ==========================================
S3_BUCKET = "market-storage-nick-new"  # <--- PASTE YOUR NEW BUCKET NAME HERE
DB_HOST = "themarket-db.c2lwyc2q2l69.us-east-1.rds.amazonaws.com" # <--- PASTE NEW RDS ENDPOINT HERE
DB_USER = "admin"
DB_PASS = "Password123!" # <--- PASTE YOUR PASSWORD HERE
DB_NAME = "themarket_db"
S3_REGION = "us-east-1"

s3_client = boto3.client('s3', region_name=S3_REGION)

def get_db_connection():
    return mysql.connector.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASS, database=DB_NAME
    )

@app.route('/')
def home():
    return "Backend Running!", 200

@app.route('/products', methods=['GET'])
def get_products():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        # Create table automatically if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255),
                price DECIMAL(10,2),
                description TEXT,
                s3_image_url VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("SELECT * FROM products ORDER BY created_at DESC")
        products = cursor.fetchall()
        conn.close()
        return jsonify(products), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/upload', methods=['POST'])
def upload_product():
    try:
        name = request.form['name']
        price = request.form['price']
        desc = request.form['description']
        file = request.files['image']

        s3_client.upload_fileobj(
            file, S3_BUCKET, file.filename,
            ExtraArgs={'ACL': 'public-read', 'ContentType': file.content_type}
        )
        image_url = f"https://{S3_BUCKET}.s3.amazonaws.com/{file.filename}"

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO products (name, price, description, s3_image_url) VALUES (%s, %s, %s, %s)", 
                       (name, price, desc, image_url))
        conn.commit()
        conn.close()
        return jsonify({"message": "Success", "url": image_url}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)