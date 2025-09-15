# main.py
# FastAPI app declaration and API endpoints

from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from typing import Annotated
from sqlalchemy.orm import Session
import os
import tempfile
import logging

try:
    # Normal imports when running via `uvicorn app.main:app`
    from app.schemas import IntakeResponse, PatientQueryOut, PatientQueryList
    from app.database import crud, models
    from app.database.database import SessionLocal, engine
except ModuleNotFoundError:
    # Allow running this file directly: `python app/main.py`
    import sys, pathlib
    project_root = pathlib.Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.append(str(project_root))
    from app.schemas import IntakeResponse, PatientQueryOut, PatientQueryList
    from app.database import crud, models
    from app.database.database import SessionLocal, engine

# Setup logging
logging.basicConfig(level=logging.INFO)

# Create the database tables
models.Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(title="Arogya Sahayak v2 API")


# Dependency to get a DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "Welcome to Arogya Sahayak v2"}


@app.post("/intake", response_model=IntakeResponse)
async def process_intake(
    db: Session = Depends(get_db),
    text_input: Annotated[str | None, Form()] = None,
    audio_file: UploadFile | None = File(None),
    image_file: UploadFile | None = File(None)
):
    # Lazy and conditional imports so unused modalities don't require heavy deps
    stt_service = None
    ocr_service = None
    nlu_service = None
    if audio_file is not None:
        try:
            from app.services import stt_service as _stt
            stt_service = _stt
        except ModuleNotFoundError as e:
            raise HTTPException(status_code=500, detail="Audio processing unavailable: install openai-whisper and ffmpeg.")
    if image_file is not None:
        try:
            from app.services import ocr_service as _ocr
            ocr_service = _ocr
        except ModuleNotFoundError as e:
            raise HTTPException(status_code=500, detail="Image OCR unavailable: install Pillow and pytesseract (and Tesseract engine).")
    # NLU is needed for any text; try to import and give helpful error
    try:
        from app.services import nlu_service as _nlu
        nlu_service = _nlu
    except ModuleNotFoundError:
        raise HTTPException(status_code=500, detail="NLU unavailable: install transformers, torch, and sentencepiece.")
    if not text_input and not audio_file and not image_file:
        raise HTTPException(status_code=400, detail="No input provided.")

    # 1. Process all inputs into text
    full_text_parts = []

    # Text input
    if text_input:
        full_text_parts.append(text_input)

    # Audio input
    if audio_file and stt_service:
        logging.info(f"✅ Received audio file: {audio_file.filename}, type={audio_file.content_type}")

        # Always force .wav suffix
        suffix = ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await audio_file.read())
            tmp_path = tmp.name

        try:
            text_from_audio = stt_service.transcribe_audio(tmp_path)
            full_text_parts.append(text_from_audio)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    # Image input
    if image_file and ocr_service:
        extracted_text = ocr_service.extract_text_from_image(image_file)
        full_text_parts.append(extracted_text)

    # Combine all extracted text
    combined_text = " ".join(part for part in full_text_parts if part)

    if not combined_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from inputs.")

    # 2. Run NLU analysis
    try:
        symptoms = nlu_service.extract_entities(combined_text)
    except Exception as e:
        logging.error(f"NER error: {e}")
        symptoms = []

    try:
        classification_result = nlu_service.classify_problem(combined_text)
    except Exception as e:
        logging.error(f"Classification error: {e}")
        classification_result = {"label": "unknown", "score": 0.0}
    
    # Debug logging
    logging.info(f"Classification result: {classification_result}")
    
    # Extract category and confidence with error handling
    category = classification_result.get("label", "unknown")
    confidence_raw = classification_result.get("score", 0.0)
    
    # Ensure confidence is a valid float
    try:
        confidence = float(confidence_raw)
    except (ValueError, TypeError) as e:
        logging.error(f"Error converting confidence to float: {e}, raw value: {confidence_raw}")
        confidence = 0.0

    # 3. Store the structured result in the database
    db_record = crud.create_patient_query(db, combined_text, symptoms, category, confidence)

    # 4. Return the structured response
    return IntakeResponse(
        message="Patient query processed and stored successfully.",
        database_record_id=int(db_record.id),
        timestamp=db_record.created_at,
        problem_category=str(db_record.problem_category),
        category_confidence=float(db_record.category_confidence),
        extracted_symptoms=symptoms,
        full_text=combined_text
    )


if __name__ == "__main__":
    import uvicorn
    # Run the API when executing `python app/main.py`
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)


# --------------------------
# Database query endpoints
# --------------------------
import json


@app.get("/queries", response_model=PatientQueryList)
def list_queries(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    records = crud.list_patient_queries(db, skip=skip, limit=limit)
    items: list[PatientQueryOut] = []
    for r in records:
        try:
            symptoms = json.loads(r.extracted_symptoms) if r.extracted_symptoms else []
        except Exception:
            symptoms = []
        try:
            confidence = float(r.category_confidence) if r.category_confidence is not None else None
        except Exception:
            confidence = None
        items.append(PatientQueryOut(
            id=int(r.id),
            created_at=r.created_at,
            raw_text=r.raw_text,
            extracted_symptoms=symptoms,
            problem_category=r.problem_category,
            category_confidence=confidence,
        ))
    return PatientQueryList(total=len(items), items=items)


@app.get("/queries/{query_id}", response_model=PatientQueryOut)
def get_query(query_id: int, db: Session = Depends(get_db)):
    r = crud.get_patient_query(db, query_id)
    if not r:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        symptoms = json.loads(r.extracted_symptoms) if r.extracted_symptoms else []
    except Exception:
        symptoms = []
    try:
        confidence = float(r.category_confidence) if r.category_confidence is not None else None
    except Exception:
        confidence = None
    return PatientQueryOut(
        id=int(r.id),
        created_at=r.created_at,
        raw_text=r.raw_text,
        extracted_symptoms=symptoms,
        problem_category=r.problem_category,
        category_confidence=confidence,
    )
