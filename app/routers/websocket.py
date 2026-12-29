
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from jose import jwt, JWTError

from app.database import SessionLocal
from app.models.room import Room, RoomMember
from app.models.code import Code
from app.utils.security import SECRET_KEY, ALGORITHM
from app.services.code_executor import execute_code


router = APIRouter(tags=["WebSocket"])


# Judge0 language IDs
LANGUAGE_IDS = {
    "python": 71,
    "java": 62,
    "cpp": 54,
    "c": 50,
    "javascript": 63
}


class ConnectionManager:

    def __init__(self):
        self.active_connections = {}

    async def connect(self, websocket: WebSocket, room_code: str):
        await websocket.accept()

        if room_code not in self.active_connections:
            self.active_connections[room_code] = []

        self.active_connections[room_code].append(websocket)

    def disconnect(self, websocket: WebSocket, room_code: str):

        if room_code in self.active_connections:

            if websocket in self.active_connections[room_code]:
                self.active_connections[room_code].remove(websocket)

            if not self.active_connections[room_code]:
                del self.active_connections[room_code]

    async def broadcast(
        self,
        message: dict,
        room_code: str,
        sender: WebSocket
    ):

        connections = self.active_connections.get(
            room_code, []
        ).copy()

        for connection in connections:

            if connection != sender:

                try:
                    await connection.send_json(message)

                except Exception:
                    self.disconnect(connection, room_code)


manager = ConnectionManager()


@router.websocket("/ws/{room_code}")
async def websocket_endpoint(
    websocket: WebSocket,
    room_code: str,
    token: str
):

    db = SessionLocal()
    connected = False

    try:

        # 1. Verify JWT token
        try:

            payload = jwt.decode(
                token,
                SECRET_KEY,
                algorithms=[ALGORITHM]
            )

            user_id = int(payload.get("sub"))

        except (JWTError, TypeError, ValueError):

            await websocket.close(code=1008)
            return

        # 2. Check whether room exists
        room = db.query(Room).filter(
            Room.room_code == room_code
        ).first()

        if not room:

            await websocket.close(code=1008)
            return

        # 3. Check room membership
        member = db.query(RoomMember).filter(
            RoomMember.room_id == room.id,
            RoomMember.user_id == user_id
        ).first()

        if not member:

            await websocket.close(code=1008)
            return

        # 4. Connect user
        await manager.connect(websocket, room_code)
        connected = True

        # 5. Retrieve previously saved code
        saved_code = db.query(Code).filter(
            Code.room_id == room.id
        ).first()

        # 6. Send existing code to newly connected user
        if saved_code:

            await websocket.send_json({
                "type": "code_sync",
                "room_code": room_code,
                "language": saved_code.language,
                "code": saved_code.code
            })

        else:

            await websocket.send_json({
                "type": "code_sync",
                "room_code": room_code,
                "language": "python",
                "code": ""
            })

        # 7. Receive messages
        while True:

            data = await websocket.receive_json()

            if not isinstance(data, dict):
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid message format."
                })
                continue

            # 8. Save code updates in PostgreSQL
            if data.get("type") == "code_update":

                language = data.get("language")
                code_content = data.get("code")

                if not isinstance(language, str) or not language.strip():
                    await websocket.send_json({
                        "type": "error",
                        "message": "Invalid programming language."
                    })
                    continue

                if not isinstance(code_content, str):
                    await websocket.send_json({
                        "type": "error",
                        "message": "Code must be a string."
                    })
                    continue

                saved_code = db.query(Code).filter(
                    Code.room_id == room.id
                ).first()

                if saved_code:

                    saved_code.language = language
                    saved_code.code = code_content

                else:

                    saved_code = Code(
                        room_id=room.id,
                        language=language,
                        code=code_content
                    )

                    db.add(saved_code)

                db.commit()

            # 9. Handle code execution
            elif data.get("type") == "run_code":

                language = data.get("language")
                source_code = data.get("code")
                stdin = data.get("stdin", "")

                if not isinstance(language, str) or not language.strip():

                    await websocket.send_json({
                        "type": "execution_error",
                        "message": "Programming language is required."
                    })
                    continue

                language = language.lower().strip()

                if language not in LANGUAGE_IDS:

                    await websocket.send_json({
                        "type": "execution_error",
                        "message": "Unsupported programming language."
                    })
                    continue

                if not isinstance(source_code, str) or not source_code.strip():

                    await websocket.send_json({
                        "type": "execution_error",
                        "message": "Source code cannot be empty."
                    })
                    continue

                if not isinstance(stdin, str):

                    await websocket.send_json({
                        "type": "execution_error",
                        "message": "Input must be a string."
                    })
                    continue

                try:

                    result = await execute_code(
                        source_code=source_code,
                        language_id=LANGUAGE_IDS[language],
                        stdin=stdin
                    )

                    execution_result = {
                        "type": "execution_result",
                        "user_id": user_id,
                        "room_code": room_code,
                        "language": language,
                        "status": result.get("status"),
                        "stdout": result.get("stdout"),
                        "stderr": result.get("stderr"),
                        "compile_output": result.get("compile_output"),
                        "execution_time": result.get("time"),
                        "memory": result.get("memory")
                    }

                    # Send result to the user who executed the code
                    await websocket.send_json(execution_result)

                    # Share result with other users in the room
                    await manager.broadcast(
                        execution_result,
                        room_code,
                        websocket
                    )

                except Exception:

                    await websocket.send_json({
                        "type": "execution_error",
                        "message": "Code execution service is temporarily unavailable."
                    })

                continue

            # 10. Broadcast other messages to room members
            await manager.broadcast(
                {
                    "user_id": user_id,
                    "room_code": room_code,
                    "data": data
                },
                room_code,
                websocket
            )

    except WebSocketDisconnect:
        pass

    except Exception:
        db.rollback()
        raise

    finally:

        if connected:
            manager.disconnect(websocket, room_code)

        db.close()
