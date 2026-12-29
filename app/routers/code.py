
import logging

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from app.services.code_executor import execute_code
from app.utils.security import get_current_user
from app.models.user import User


router = APIRouter(
    prefix="/code",
    tags=["Code Execution"]
)


logger = logging.getLogger(__name__)


class CodeRunRequest(BaseModel):

    source_code: str = Field(
        min_length=1,
        max_length=100_000
    )

    language: str = Field(
        min_length=1,
        max_length=20
    )

    stdin: str = Field(
        default="",
        max_length=10_000
    )


# Judge0 language IDs
LANGUAGE_IDS = {
    "python": 71,
    "java": 62,
    "cpp": 54,
    "c": 50,
    "javascript": 63
}


@router.post("/run")
async def run_code(
    request: CodeRunRequest,
    current_user: User = Depends(get_current_user)
):

    language = request.language.lower().strip()

    # Validate programming language
    if language not in LANGUAGE_IDS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported programming language. "
                   "Supported languages: Python, Java, C, C++, JavaScript."
        )

    # Validate source code
    if not request.source_code.strip():
        raise HTTPException(
            status_code=400,
            detail="Source code cannot be empty."
        )

    try:

        result = await execute_code(
            source_code=request.source_code,
            language_id=LANGUAGE_IDS[language],
            stdin=request.stdin
        )

        return {
            "language": language,
            "status": result.get("status"),
            "stdout": result.get("stdout"),
            "stderr": result.get("stderr"),
            "compile_output": result.get("compile_output"),
            "execution_time": result.get("time"),
            "memory": result.get("memory")
        }

    except Exception:

        # Store actual error details in server logs
        logger.exception(
            "Code execution failed for language: %s",
            language
        )

        raise HTTPException(
            status_code=502,
            detail="Code execution service is temporarily unavailable."
        )
