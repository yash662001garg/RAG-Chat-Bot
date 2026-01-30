
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rag import ingest_text, answer_question, reset_vectorstore
from typing import Optional
from fastapi import HTTPException
from pypdf import PdfReader
import io
import os
import shutil
from memory import clear_memory
import re

app = FastAPI()
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class AskRequest(BaseModel):
    question: str
    session_id: Optional[str] = None

@app.post("/upload")
def upload(file: UploadFile = File(...)):
    try:
        filename = file.filename.lower()
        raw = file.file.read()

        # ---------- TXT FILE ----------
        if filename.endswith(".txt"):
            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                raise HTTPException(
                    status_code=400,
                    detail="Text file must be UTF-8 encoded"
                )

        # ---------- PDF FILE ----------
        elif filename.endswith(".pdf"):
            reader = PdfReader(io.BytesIO(raw))
            pages = []

            for page in reader.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)

            if not pages:
                raise HTTPException(
                    status_code=400,
                    detail="Could not extract text from PDF"
                )

            content = "\n".join(pages)

        # ---------- UNSUPPORTED ----------
        else:
            raise HTTPException(
                status_code=400,
                detail="Only .txt and .pdf files are supported"
            )

        # try to save the raw uploaded file so the /files endpoint can list it
        try:
            save_path = os.path.join(UPLOAD_DIR, file.filename)
            with open(save_path, "wb") as out_f:
                out_f.write(raw)
        except Exception:
            # non-fatal; continue even if we can't write the file
            pass

        chunks = ingest_text(content)

        return {
            "filename": file.filename,
            "chunks_added": chunks
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

@app.post("/ask")
def ask(req: AskRequest):
    result = answer_question(req.question, req.session_id)

    # If the result is a dict with an 'answer' field, format the LLM response
    try:
        if isinstance(result, dict) and "answer" in result and isinstance(result["answer"], str):
            result["answer"] = format_llm_response(result["answer"])
    except Exception:
        # If formatting fails for any reason, return the original result unchanged
        pass

    return result

@app.post("/reset")
def reset_session():
    if os.path.exists(UPLOAD_DIR):
        shutil.rmtree(UPLOAD_DIR)
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    reset_vectorstore()
    clear_memory()

    return {"message": "Session reset successfully"}


@app.post("/upload-files")
def upload_files(files: list[UploadFile] = File(...)):
    for file in files:
        raw = file.file.read()
        if file.filename.endswith(".pdf"):
            reader = PdfReader(io.BytesIO(raw))
            text = "\n".join(p.extract_text() for p in reader.pages if p.extract_text())
        else:
            text = raw.decode("utf-8")

        # save uploaded file to uploads directory so /files can list it
        try:
            save_path = os.path.join(UPLOAD_DIR, file.filename)
            with open(save_path, "wb") as out_f:
                out_f.write(raw)
        except Exception:
            pass

        ingest_text(text)

    return {"uploaded": len(files)}

def format_llm_response(text: str) -> str:
    """
    Improves readability of LLM output by adding spacing
    """
    # Add spacing before numbered points
    text = re.sub(r"(\d+)\.\s*", r"\n\n\1. ", text)

    # Add spacing before bullet points
    text = re.sub(r"\*\s*", r"\n• ", text)

    return text.strip()

@app.get("/files")
def list_files():
    if not os.path.exists(UPLOAD_DIR):
        return []

    return os.listdir(UPLOAD_DIR)