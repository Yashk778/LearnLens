import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, HttpUrl

from backend.ingestion.pdf import extract_pdf
from backend.ingestion.text import extract_text
from backend.ingestion.youtube import extract_vid_text
from backend.processing.translation import translate_to_eng
from backend.rag.integrate_student import index_student_document
from backend.rag.vectorstore import collection


router = APIRouter(prefix="/api/materials", tags=["Student Materials"])

MAX_FILE_SIZE = 15 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".txt"}


class YouTubeImportRequest(BaseModel):
    learner_id: str
    url: HttpUrl


def validate_learner_id(learner_id: str) -> str:
    learner_id = learner_id.strip()

    if not learner_id:
        raise HTTPException(
            status_code=400,
            detail="Learner ID is required.",
        )

    return learner_id


@router.post("/upload")
async def upload_material(
    learner_id: str = Form(...),
    file: UploadFile = File(...),
):
    learner_id = validate_learner_id(learner_id)

    filename = file.filename or "uploaded_file"
    suffix = Path(filename).suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported.",
        )

    temp_path = None

    try:
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size must not exceed 15 MB.",
            )

        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False,
        ) as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name

        if suffix == ".pdf":
            document = extract_pdf(temp_path)
        else:
            document = extract_text(temp_path)

        document.metadata["filename"] = filename

        result = index_student_document(
            document=document,
            learner_id=learner_id,
        )

        return {
            "ok": True,
            "message": "Material uploaded and indexed successfully.",
            **result,
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not process the uploaded file: {exc}",
        ) from exc
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        await file.close()


@router.post("/youtube")
def import_youtube_material(request: YouTubeImportRequest):
    learner_id = validate_learner_id(request.learner_id)

    try:
        document = extract_vid_text(str(request.url))

        if not document.text.strip():
            raise HTTPException(
                status_code=400,
                detail="No readable captions were found for this video.",
            )

        if document.metadata.get("needs_translation", False):
            document.text = translate_to_eng(document.text)
            document.metadata["needs_translation"] = False
            document.metadata["translated_to"] = "English"

        result = index_student_document(
            document=document,
            learner_id=learner_id,
        )

        return {
            "ok": True,
            "message": "YouTube transcript imported and indexed successfully.",
            **result,
            "url": document.url,
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not import the YouTube transcript: {exc}",
        ) from exc


@router.get("/status")
def material_status(learner_id: str):
    learner_id = validate_learner_id(learner_id)

    try:
        result = collection.get(
            where={
                "$and": [
                    {"knowledge_scope": "student_material"},
                    {"learner_id": learner_id},
                ]
            },
            include=["metadatas"],
        )

        metadatas = result.get("metadatas") or []

        sources = {}

        for metadata in metadatas:
            if not metadata:
                continue

            source_id = metadata.get("source_id")

            # Ignore old materials that were indexed before source_id
            # existed. They cannot be safely selected for a session.
            if not source_id:
                continue

            sources[source_id] = {
                "source_id": source_id,
                "source_name": metadata.get(
                    "source_name",
                    "Uploaded material",
                ),
                "source_type": metadata.get(
                    "source_type",
                    "unknown",
                ),
                "title": metadata.get(
                    "title",
                    "Uploaded material",
                ),
                "url": metadata.get("url") or None,
            }

        return {
            "learner_id": learner_id,
            "has_material": len(sources) > 0,
            "sources": list(sources.values()),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not check material status: {exc}",
        ) from exc