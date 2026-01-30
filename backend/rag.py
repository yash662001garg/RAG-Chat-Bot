import os
import shutil
import uuid

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_ollama import ChatOllama
from typing import Optional

from memory import get_memory, save_memory

embeddings = SentenceTransformerEmbeddings(
    model_name="all-MiniLM-L6-v2"
)

llm = ChatOllama(model="llama3")

splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=200
)

VECTOR_DB_PATH = "vectorstore"
vector_store = None
sources = []   # track uploaded sources

def ingest_text(text: str, source: Optional[str] = None) -> int:
    """Ingest text into the FAISS vector store.

    Args:
        text: raw text to split and index
        source: optional source identifier (filename or URL)

    Returns:
        Number of chunks ingested.
    """
    global vector_store
    chunks = splitter.split_text(text)
    metadata_value = source if source is not None else "unknown"
    metadatas = [{"source": metadata_value}] * len(chunks)

    if vector_store is None:
        vector_store = FAISS.from_texts(chunks, embeddings, metadatas)
    else:
        vector_store.add_texts(chunks, metadatas)

    if source:
        sources.append(source)

    return len(chunks)

def load_vectorstore(embeddings):
    global vector_store
    if os.path.exists(VECTOR_DB_PATH):
        vector_store = FAISS.load_local(VECTOR_DB_PATH, embeddings)
    return vector_store

def reset_vectorstore():
    global vector_store
    vector_store = None
    if os.path.exists(VECTOR_DB_PATH):
        shutil.rmtree(VECTOR_DB_PATH)

def answer_question(question: str, session_id: Optional[str]):
    if vector_store is None:
        return {"error": "No documents uploaded yet"}

    session_id = session_id or str(uuid.uuid4())
    history = get_memory(session_id)

    docs = vector_store.similarity_search(question, k=3)
    context = "\n".join(d.page_content for d in docs)
    memory = "\n".join(history)

    prompt = f"""
You are a helpful assistant.

Conversation History:
{memory}

Context:
{context}

Question: {question}
Answer:
"""

    response = llm.invoke(prompt)
    answer = response.content

    save_memory(session_id, question, answer)

    return {
        "answer": answer,
        "session_id": session_id
    }
