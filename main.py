import os
import io
import tensorflow as tf
from PIL import Image
import numpy as np
import requests
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends, status
from fastapi.responses import JSONResponse
from typing import Optional
from tensorflow.keras.applications.resnet import preprocess_input as resnet_preprocess
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from auth import create_access_token
from schemas import User, Token, UserInDB
from dependencies import get_current_user
from users import UserModel, get_password_hash, authenticate_user
from database import get_db

# Set TensorFlow to use CPU
tf.config.set_visible_devices([], 'GPU')

app = FastAPI()

# Define class names
CLASS_NAMES = [
    "/a/abbey", "/a/airport_terminal", "/a/amusement_park", "/a/apartment_building/outdoor",
    "/b/bakery/shop", "/b/bar", "/b/bathroom", "/b/beach", "/b/beauty_salon", "/b/bedroom",
    "/b/booth/indoor", "/b/bridge", "/c/canal/urban", "/c/casino/indoor", "/c/castle",
    "/c/cathedral/outdoor", "/c/cemetery", "/c/church/outdoor", "/c/coast", "/c/cockpit",
    "/c/conference_room", "/c/construction_site", "/c/covered_bridge/exterior", "/c/creek",
    "/d/dining_room", "/d/doorway/outdoor", "/f/forest_path", "/g/gazebo/exterior",
    "/g/golf_course", "/h/highway", "/h/hotel_room", "/h/house", "/k/kitchen", "/l/living_room",
    "/m/market/outdoor", "/m/mosque/outdoor", "/m/mountain", "/m/mountain_snowy", "/p/pantry",
    "/p/pasture", "/p/playground", "/r/restaurant", "/s/shopfront", "/s/skyscraper",
    "/s/staircase", "/s/subway_station/platform", "/t/tower", "/v/vegetable_garden",
    "/w/waiting_room", "/w/warehouse/indoor"
]

MODEL_DIR = "models/"
INPUT_SHAPE = (224, 224) 

# Load models
models = {}
try:
    models["resnet50"] = tf.keras.models.load_model(os.path.join(MODEL_DIR, "resnet50_K50_U50_best.keras"))
except Exception as e:
    raise RuntimeError(f"Error loading ResNet50 model: {e}")


def preprocess_image_resnet(image: Image.Image) -> np.ndarray:
    image = image.convert("RGB")
    image = image.resize(INPUT_SHAPE)
    image_array = np.array(image).astype(np.float32)
    image_array = resnet_preprocess(image_array)
    image_array = np.expand_dims(image_array, axis=0)
    return image_array

@app.get("/")
async def read_root():
    return {"message": "Welcome to the Image Classification API. Use /classify to get predictions."}

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

@app.post("/users/createUsers")
async def create_user(user: User, db: Session = Depends(get_db)):
    existing_user = db.query(UserModel).filter(UserModel.username == user.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )
    
    hashed_password = get_password_hash(user.password)
    new_user = UserModel(username=user.username, email=user.email, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "User created successfully", "user_id": new_user.id}

@app.post("/classify")
async def classify_image(
    model_name: str = Form(..., description="Name of the model to use (currently only resnet50 is supported)"),
    file: Optional[UploadFile] = File(None, description="Upload an image file"),
    image_url: Optional[str] = Form(None, description="Provide a public image URL"),
    current_user: User = Depends(get_current_user) # Protect this endpoint
):
    if not file and not image_url:
        raise HTTPException(status_code=400, detail="Either upload an image file or provide an image URL.")
    if file and image_url:
        raise HTTPException(status_code=400, detail="Provide either an image file or an image URL, not both.")

    if model_name != "resnet50":
        raise HTTPException(status_code=400, detail=f"Model '{model_name}' not found. Currently only 'resnet50' is supported.")

    image_content = None
    if file:
        image_content = await file.read()
    elif image_url:
        try:
            response = requests.get(image_url)
            response.raise_for_status()
            image_content = response.content
        except requests.exceptions.RequestException as e:
            raise HTTPException(status_code=400, detail=f"Could not fetch image from URL: {e}")

    try:
        image = Image.open(io.BytesIO(image_content)).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not process image: {e}")

    processed_image = preprocess_image_resnet(image)

    model = models[model_name]
    predictions = model.predict(processed_image)
    predicted_class_index = np.argmax(predictions, axis=1)[0]
    predicted_class_name = CLASS_NAMES[predicted_class_index]
    confidence = float(predictions[0][predicted_class_index])

    return JSONResponse(content={
        "model_used": model_name,
        "predicted_class": predicted_class_name,
        "confidence": confidence
    })
