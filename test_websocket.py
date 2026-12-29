
import asyncio
import websockets
import json

# Use a fresh JWT token for each user.
TOKEN_A = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZXhwIjoxNzk4NTUwMTQ3fQ.piRbCb85zERNFrqYNiNm33lUB1jCcy3uuw4acpg1MsU"
TOKEN_B = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwiZXhwIjoxNzk4NTUwNTM0fQ.wnU1pnAvmtTeHmopPN7T4vD8bwTJBE7Pfo92oE06EYk"

ROOM_CODE = "EP2LWJ03"

URI_A = f"ws://127.0.0.1:8000/ws/{"EP2LWJ03"}?token={"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZXhwIjoxNzk4NTUwMTQ3fQ.piRbCb85zERNFrqYNiNm33lUB1jCcy3uuw4acpg1MsU"}"
URI_B = f"ws://127.0.0.1:8000/ws/{"EP2LWJ03"}?token={"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwiZXhwIjoxNzk4NTUwNTM0fQ.wnU1pnAvmtTeHmopPN7T4vD8bwTJBE7Pfo92oE06EYk"}"

async def test_code_sync():

    async with websockets.connect(URI_A) as client_a:

        print("User A connected!")
        print("User A initial sync:", await client_a.recv())

        async with websockets.connect(URI_B) as client_b:

            print("\nUser B connected!")
            print("User B initial sync:", await client_b.recv())

            # User A updates the code
            update = {
                "type": "code_update",
                "language": "python",
                "code": "print('Updated by User A!')"
            }

            await client_a.send(json.dumps(update))

            print("\nUser A sent a code update!")

            # User B receives the update
            response_b = await client_b.recv()

            print("\nUser B received:")
            print(json.dumps(json.loads(response_b), indent=4))


asyncio.run(test_code_sync())
