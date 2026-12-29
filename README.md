# Real-Time Collaborative Code Editor

## About the Project

The Real-Time Collaborative Code Editor is a web-based project where multiple users can join the same coding room and work on code together.

Users can create a room, invite other users and share their code changes in real time. The application also allows users to run their code in different programming languages and see the execution results.

The main aim of this project is to make coding and learning easier through collaboration.

## Features

- User registration and login.
- Create and join coding rooms.
- Multiple users can work in the same room.
- Code changes are shared in real time.
- Code is saved in the database.
- Previously saved code is loaded when a user reconnects.
- Run code in different programming languages.
- Share code execution results with other room members.

## Technologies Used

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- JWT Authentication
- WebSockets
- Judge0 API

## Supported Programming Languages

Users can execute programs written in:

- Python
- Java
- C
- C++
- JavaScript

## How to Run the Project

### 1. Clone the Repository

```bash
git clone https://github.com/Vikaskr371/Real-Time-Collaborative-Code-Editor.git
```

### 2. Open the Project Folder

```bash
cd Real-Time-Collaborative-Code-Editor
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
venv\Scripts\activate
```

### 4. Install Required Packages

```bash
pip install fastapi uvicorn sqlalchemy "psycopg[binary]" python-jose passlib[bcrypt] python-multipart email-validator httpx python-dotenv websockets
```

### 5. Set Up Environment Variables

Create a `.env` file in the main project folder and add your configuration:

```env
DATABASE_URL=your_postgresql_database_url
SECRET_KEY=your_secret_key
JUDGE0_URL=https://ce.judge0.com
```

Add your own PostgreSQL database URL and a secure secret key.

**Note:** Do not share or upload your `.env` file to GitHub.

### 6. Start the Backend Server

Run the following command:

```bash
python -m uvicorn app.main:app --reload
```

The server will start at:

```text
http://127.0.0.1:8000
```

## API Testing

You can test the backend APIs using FastAPI Swagger UI.

Open the following URL after starting the server:

http://127.0.0.1:8000/docs

From Swagger UI, you can test user authentication, room management and code execution APIs.

## WebSocket Testing

The project uses WebSockets to connect multiple users to the same coding room.

Each user connects using their own authentication token and the room code.

To test the WebSocket connection, run:

```bash
python test_websocket.py
```

This test checks whether two users can connect to the same room, receive saved code and share code updates.

## Author

**Vikas Kumar Yadav**

GitHub: https://github.com/Vikaskr371