
import os
import asyncio
import httpx
from dotenv import load_dotenv

load_dotenv()

JUDGE0_URL = os.getenv(
    "JUDGE0_URL",
    "https://ce.judge0.com"
).rstrip("/")


async def execute_code(
    source_code: str,
    language_id: int,
    stdin: str = ""
):
    async with httpx.AsyncClient(timeout=20.0) as client:

        # Submit code to Judge0
        try:
            response = await client.post(
                f"{JUDGE0_URL}/submissions/",
                params={
                    "base64_encoded": "false",
                    "wait": "false"
                },
                json={
                    "source_code": source_code,
                    "language_id": language_id,
                    "stdin": stdin
                }
            )

            if response.status_code != 201:
                raise RuntimeError(
                    f"Judge0 submission failed: "
                    f"HTTP {response.status_code}: {response.text}"
                )

            token = response.json().get("token")

            if not token:
                raise RuntimeError(
                    "Judge0 did not return a submission token."
                )

        except httpx.HTTPError as e:
            raise RuntimeError(
                f"Could not connect to Judge0: {str(e)}"
            ) from e

        # Poll for execution result
        for _ in range(30):

            await asyncio.sleep(1)

            try:
                result = await client.get(
                    f"{JUDGE0_URL}/submissions/{token}",
                    params={
                        "base64_encoded": "false"
                    }
                )

                result.raise_for_status()

                data = result.json()

            except httpx.HTTPError as e:
                raise RuntimeError(
                    f"Failed to retrieve Judge0 result: {str(e)}"
                ) from e

            status_id = data.get("status", {}).get("id")

            # Status 1 = In Queue
            # Status 2 = Processing
            if status_id not in (1, 2):
                return data

        return {
            "status": {
                "id": 0,
                "description": "Execution timed out."
            },
            "stdout": None,
            "stderr": None,
            "compile_output": None
        }
