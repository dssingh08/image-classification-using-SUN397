# FastAPI Image Classification API with OAuth2/JWT Authentication

This project implements a FastAPI application for image classification with added user authentication using OAuth2 and JSON Web Tokens (JWT). It allows users to register, log in, and then use a protected endpoint to classify images.

## Features

*   **Image Classification:** Classifies images using a pre-trained `resnet50` model.
*   **Image Input:** Supports image uploads and public image URLs.
*   **User Authentication:** Secure user registration and login using OAuth2 and JWT.
*   **Protected Endpoints:** The image classification endpoint requires a valid JWT for access.
*   **Database:** Uses SQLite for user management (can be configured for MySQL).

## Setup Instructions

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/dssingh08/image-classification-using-SUN397.git
    cd image-classification-using-SUN397
    ```

2.  **Create a Python virtual environment:**
    ```bash
    python -m venv venv
    ```

3.  **Activate the virtual environment:**
    *   **Windows:**
        ```bash
        .\venv\Scripts\activate
        ```

4.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

5.  **Create a `.env` file:**
    Create a file named `.env` in the root directory of the project with the following content:
    ```
    SECRET_KEY=your_super_secret_key_here
    ACCESS_TOKEN_EXPIRE_MINUTES=30
    DATABASE_URL="sqlite:///./sql_app.db"
    ```
    **Important:** Replace `your_super_secret_key_here` with a strong, randomly generated key. You can generate one using:
    ```bash
    python -c "import secrets; print(secrets.token_urlsafe(32))"
    ```

6.  **Place your model files:**
    Ensure your `resnet50_K50_U50_best.keras` model file is located in the `models/` directory.

## Running the Application

1.  **Activate your virtual environment** (if not already active).
2.  **Start the FastAPI application:**
    ```bash
    uvicorn main:app --host 0.0.0.0 --port 8000
    ```
    The application will be accessible at `http://localhost:8000`.
    The API documentation (Swagger UI) will be available at `http://localhost:8000/docs`.

## API Endpoints

*   **`/` (GET):** Welcome message.
*   **`/users/createUsers` (POST):** Register a new user.
    *   Request Body: `{"username": "testuser", "email": "test@example.com", "password": "securepassword"}`
*   **`/token` (POST):** Login and obtain an access token.
    *   Form Data: `username=testuser`, `password=securepassword`
    *   Response: `{"access_token": "...", "token_type": "bearer"}`
*   **`/users/me` (GET):** Get information about the current authenticated user.
    *   Requires `Authorization: Bearer <access_token>` header.
*   **`/classify` (POST):** Classify an image.
    *   Requires `Authorization: Bearer <access_token>` header.
    *   Form Data: `model_name=resnet50`, `file=@path/to/image.jpg` OR `image_url=http://example.com/image.jpg`