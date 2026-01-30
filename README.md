
# Lean RAG Assistant

A simple full-stack RAG project with UI.

## Features
- Upload documents
- Ask questions
- Local LLM using Ollama
- FAISS vector search
- Conversational memory

## Run Locally

### 1. Install Ollama
https://ollama.com
ollama pull llama3

### 2. Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload

### 3. Frontend
cd frontend
npm run dev
