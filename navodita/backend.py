from flask import Flask, request, jsonify, send_from_directory
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from pymongo import MongoClient
from bson import ObjectId
import os
import uuid
import google.generativeai as genai
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv
load_dotenv()
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from pymongo import MongoClient
import os
from dotenv import load_dotenv
import os
import html
from flask import Flask, render_template 
from flask import Flask, request, jsonify, send_from_directory
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from pymongo import MongoClient
from bson import ObjectId
from email.header import Header
import os
import uuid
import google.generativeai as genai
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta

from email.mime.multipart import MIMEMultipart
load_dotenv()
import requests
from flask import Flask, jsonify
from pymongo import MongoClient
from datetime import datetime
from collections import defaultdict
from pymongo import MongoClient
from datetime import timezone

# Gemini API Configuration
# Gemini API Configuration
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Use valid model name
model = genai.GenerativeModel("gemini-2.5-flash")
app = Flask(__name__)
CORS(app)


# JWT Configuration
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'fallback_secret_key')
bcrypt = Bcrypt(app)
jwt = JWTManager(app)

MONGO_URI = os.getenv("MONGO_URI")
# MongoDB Configuration
client = MongoClient(MONGO_URI)
db = client.eatopia
users_collection = db.users
recipes_collection = db["recipes"]

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# === Add Recipe Endpoint ===
@app.route("/add_recipe", methods=["POST"])
def add_recipe():
    try:
        title = request.form.get("title")
        cuisine = request.form.get("cuisine")
        category = request.form.get("category")
        key_ingredients = request.form.get("key_ingredients")
        prep_time = request.form.get("prep_time")
        cook_time = request.form.get("cook_time")
        servings = request.form.get("servings")
        instructions = request.form.get("instructions")
        notes = request.form.get("notes", "")

        if not title or not cuisine or not category or not key_ingredients or not instructions:
            return jsonify({"error": "Missing required fields"}), 400

        # ✅ FIX: match frontend's field name ("photo")
        image_file = request.files.get("photo")
        filename = None
        if image_file and allowed_file(image_file.filename):
            filename = secure_filename(f"{uuid.uuid4()}_{image_file.filename}")
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image_file.save(image_path)

        # Save recipe in MongoDB
        recipe_data = {
            "title": title,
            "cuisine": cuisine,
            "category": category,
            "key_ingredients": key_ingredients,
            "prep_time": prep_time,
            "cook_time": cook_time,
            "servings": servings,
            "instructions": instructions,
            "notes": notes,
            "image": filename,
        }

        recipes_collection.insert_one(recipe_data)

        return jsonify({"message": "Recipe added successfully"}), 201

    except Exception as e:
        print("Error adding recipe:", e)
        return jsonify({"error": str(e)}), 500



# === Get Recipes Endpoint ===
@app.route("/get_recipes", methods=["GET"])
def get_recipes():
    try:
        recipes = list(recipes_collection.find())
        for recipe in recipes:
            recipe["_id"] = str(recipe["_id"])
        return jsonify(recipes), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# === Serve Uploaded Images ===
@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# USER AUTHENTICATION
@app.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()
    name, email, password = data.get("name"), data.get("email"), data.get("password")
    address = data.get("address")
    phone = data.get("phone")
    if not name or not email or not password:
        return jsonify({"error": "Missing required fields"}), 400

    if users_collection.find_one({"email": email}):
        return jsonify({"error": "Email already registered"}), 409

    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    users_collection.insert_one ({
        "name": name,
        "email": email,
        "password": hashed_password,
        "address": address,
        "phone": phone
    })

    access_token = create_access_token(identity=email)

    return jsonify({
        "message": "Signup successful!",
        "token": access_token,
        "name": name
    }), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email, password = data.get("email"), data.get("password")
    if not email or not password:
        return jsonify({"error": "Missing email or password"}), 400
    user = users_collection.find_one({"email": email})
    if user and bcrypt.check_password_hash(user["password"], password):
        access_token = create_access_token(identity=user["email"])
        return jsonify({"token": access_token, "message": "Login successful!", "name": user["name"]}), 200
    return jsonify({"error": "Invalid credentials"}), 401

@app.route('/protected', methods=['GET'])
@jwt_required()
def protected():
    return jsonify({"message": f"Hello, {get_jwt_identity()}"}), 200



@app.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    current_user = get_jwt_identity()  # Logged-in user's email
    user = users_collection.find_one({"email": current_user}, {"password": 0})  # exclude password

    if not user:
        return jsonify({"error": "User not found"}), 404

    # Convert ObjectId to string
    user["_id"] = str(user["_id"])

    # Return all user info except password
    return jsonify(user), 200



@app.route("/list_models", methods=["GET"])
def list_models():
    try:
        # List available models and convert the generator into a list
        models = list(genai.list_models())  # Convert the generator to a list
        print(models)  # Prints the list of available models to the console for debugging
        return jsonify(models)  # Returns the models as a JSON response to the client
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/send-message", methods=["POST"])
def send_message():
    try:
        name = request.form.get("name")
        email = request.form.get("email")
        message = request.form.get("message")

        # Log the received data for debugging
        app.logger.info(f"Received message from {name} ({email}): {message}")

        if not name or not email or not message:
            raise ValueError("Name, email, and message are required.")

        msg_body = f"""
        📬 New message from Eatopia:

        👤 Name: {name}
        📧 Email: {email}
        📝 Message:
        {message}
        """

        #  MY EMAIL
        sender_email = "welcome.to.eatopia@gmail.com"   # <-- your Gmail (same one used for login)
        receiver_email = "welcome.to.eatopia@gmail.com"  # <-- where you want to receive the messages
        app_password = "plcy apet eskw yrvq"  # <-- your Gmail app password

        msg = MIMEText(msg_body)
        msg["Subject"] = "New Contact Message"
        msg["From"] = sender_email
        msg["To"] = receiver_email

        # Attempt to send the email
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, app_password)  #  login secured
            server.send_message(msg)

        app.logger.info("Message sent successfully")
        return jsonify({"message": "Message sent successfully!"}), 200
    
    except Exception as e:
        app.logger.error(f"Error sending message: {e}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@app.route("/subscribe", methods=["POST"])
def subscribe():
    data = request.get_json()
    subscriber_email = data.get("email")

    if not subscriber_email:
        return jsonify({"error": "Email is required"}), 400
    SENDER_EMAIL = "welcome.to.eatopia@gmail.com"
    SENDER_PASSWORD = "plcy apet eskw yrvq"  # Use Gmail App Password
    RECEIVER_EMAIL = "welcome.to.eatopia@gmail.com"
   
    if not subscriber_email:
        return jsonify({"error": "Email is required"}), 400

    try:
        # --- Email to yourself ---
        msg_to_owner = MIMEMultipart()
        msg_to_owner['From'] = SENDER_EMAIL
        msg_to_owner['To'] = SENDER_EMAIL
        msg_to_owner['Subject'] = "New Newsletter Subscription"
        body_owner = f"New subscriber email: {subscriber_email}"
        msg_to_owner.attach(MIMEText(body_owner, 'plain'))

        # --- Email to subscriber ---
        msg_to_subscriber = MIMEMultipart()
        msg_to_subscriber['From'] = SENDER_EMAIL
        msg_to_subscriber['To'] = subscriber_email
        msg_to_subscriber['Subject'] = "Subscription Confirmed!"
        body_subscriber = f"Hello!\n\nThank you for subscribing to Eatopia newsletter. You'll now receive updates on recipes, events, and more."
        msg_to_subscriber.attach(MIMEText(body_subscriber, 'plain'))

        # Connect to Gmail SMTP server
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)

        # Send emails
        server.send_message(msg_to_owner)
        server.send_message(msg_to_subscriber)

        server.quit()

        return jsonify({"message": "Subscription successful! Confirmation email sent."}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@app.route('/rating', methods=['POST'])
@jwt_required()
def add_rating():
    try:
        data = request.get_json()
        user_id = get_jwt_identity()
        recipe_id = data.get("recipeId")
        rating = int(data.get("rating"))

        if not recipe_id or not rating:
            return jsonify({"error": "Missing recipeId or rating"}), 400

        # Ensure recipe exists
        recipe = recipes_collection.find_one({"_id": ObjectId(recipe_id)})
        if not recipe:
            return jsonify({"error": "Recipe not found"}), 404

        # ✅ Upsert user rating in ratings collection
        db.ratings.update_one(
            {"userId": user_id, "recipeId": recipe_id},
            {"$set": {"rating": rating}},
            upsert=True
        )

        # ✅ Compute average from all user ratings
        all_ratings = list(db.ratings.find({"recipeId": recipe_id}))
        avg_rating = round(sum(r["rating"] for r in all_ratings) / len(all_ratings), 1)
        num_ratings = len(all_ratings)

        # ✅ Update recipe collection summary
        recipes_collection.update_one(
            {"_id": ObjectId(recipe_id)},
            {"$set": {"avg_rating": avg_rating, "num_ratings": num_ratings}}
        )

        return jsonify({
            "message": "Rating saved successfully",
            "avg_rating": avg_rating,
            "num_ratings": num_ratings
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500



@app.route("/generate_recipe", methods=["POST"])
def generate_recipe():
    try:
        data = request.get_json()

        # Extract all 11 fields sent from the frontend
        ingredients = data.get("ingredients", "")
        dish_type = data.get("dish_type", "")
        cuisine = data.get("cuisine", "")
        diet = data.get("diet", "")
        servings = data.get("servings", "")
        time = data.get("time", "")
        spice = data.get("spice", "")
        method = data.get("method", "")
        allergies = data.get("allergies", "")
        nutrition = data.get("nutrition", "")
        instructions = data.get("instructions", "")

        # Safety check for essential fields
        if not ingredients or not dish_type or not diet or not servings:
            return jsonify({"error": "Missing required fields"}), 400

        # Prompt for Gemini
        prompt = f"""
       You are a professional chef. Create a high-quality, well-structured recipe based strictly on the details provided below.

Ingredients available: {ingredients}
Type of dish: {dish_type}
Preferred cuisine: {cuisine}
Dietary preference: {diet}
Serving size: {servings}
Maximum cooking time: {time} minutes
Spice level: {spice}
Preferred cooking method: {method}
Allergies or items to avoid: {allergies}
Include nutrition information: {nutrition}
Special instructions: {instructions}

Important:
- Do NOT use asterisks (*), hashtags (#), markdown headings, tables, or bullet symbols.
- Write everything in clean plain text.
- Use clear section titles followed by neatly formatted content.

Use this structure:

Recipe Name:
[Write a creative and appropriate recipe name]

Description:
[A short description of the dish, flavor profile, and suitability]

Ingredients:
[List ingredients clearly, one per line]

Instructions:
[Write step-by-step cooking instructions in numbered steps]

Time & Servings:
[State total time, cooking time, and servings]

Optional Tips:
[Give helpful improvements, substitutions, or serving ideas]

Nutrition Information:
[Include ONLY if the user requested it; otherwise leave this section out]
        """

        # Generate recipe via Gemini
        response =model.generate_content(prompt)

        generated_recipe = response.text if hasattr(response, "text") else "No recipe generated."

        return jsonify({"recipe": generated_recipe}), 200

    except Exception as e:
        print("Error generating recipe:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/analyze_nutrition", methods=["POST"])
def analyze_nutrition():
    try:
        data = request.get_json()

        dish = data.get("dish_name", "")
        ingredients = data.get("ingredients", "")
        serving_size = data.get("serving_desc", "")
        servings = data.get("servings", "")
        method = data.get("cooking_method", "")
        diet = data.get("diet_type", "")
        goal = data.get("fitness_goal", "")
        include_nutrition = data.get("include_nutrition", "No")

        if not dish or not ingredients or not serving_size:
            return jsonify({"error": "Missing required fields"}), 400

        prompt = f"""
You are a certified nutritionist. Analyze the nutrition content of the dish below.

Dish name: {dish}
Ingredients: {ingredients}
Serving size description: {serving_size}
Number of servings: {servings}
Cooking method: {method}
Diet type: {diet}
Fitness goal: {goal}
Return nutrition info: {include_nutrition}

Important:
Write everything in clean plain text.
Do not use bullet points, symbols, markdown, asterisks, or tables.

Use this structure:
Nutrition Breakdown:
Goal Suitability:
Additional Notes:
"""

        response = model.generate_content(prompt)
        text = response.text if hasattr(response, "text") else "No analysis generated."

        return jsonify({"analysis": text}), 200

    except Exception as e:
        print("Error:", e)
        return jsonify({"error": str(e)}), 500


@app.route("/generate_meal_plan", methods=["POST"])
def generate_meal_plan():
    try:
        data = request.get_json()

        diet = data.get("diet_type", "")
        age = data.get("age", "")
        gender = data.get("gender", "")
        goal = data.get("fitness_goal", "")
        activity = data.get("activity_level", "")
        meals = data.get("meals_per_day", "3")
        cuisine = data.get("cuisine", "")
        allergies = data.get("allergies", "")
        supplements = data.get("include_supplements", "No")

        if not age or not diet or not goal:
            return jsonify({"error": "Missing required fields"}), 400

        prompt = f"""
You are a professional meal planner. Create a full-day meal plan.

Age: {age}
Gender: {gender}
Diet type: {diet}
Cuisine preference: {cuisine}
Fitness goal: {goal}
Activity level: {activity}
Meals per day: {meals}
Allergies: {allergies}
Include supplements: {supplements}

Important:
Write in clean plain text.
Do not use bullets, asterisks, markdown, or tables.

Use this format:
Daily Meal Plan:
Calorie and Macro Targets:
Goal-Specific Notes:
"""

        response = model.generate_content(prompt)
        text = response.text if hasattr(response, "text") else "No meal plan generated."

        return jsonify({"meal_plan": text}), 200

    except Exception as e:
        print("Error:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/test_models")
def test_models():
    models = genai.list_models()
    return jsonify([m.name for m in models])

if __name__ == "__main__":
    app.run(debug=True)