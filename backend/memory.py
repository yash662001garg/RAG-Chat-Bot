from langchain.memory import ConversationBufferMemory

memory_store = {}

def get_memory(session_id):
    return memory_store.get(session_id, [])

def save_memory(session_id, q, a):
    history = memory_store.get(session_id, [])
    history.append(f"User: {q}")
    history.append(f"Assistant: {a}")
    memory_store[session_id] = history[-6:]

memory = ConversationBufferMemory(
    memory_key="chat_history",
    return_messages=True
)

def clear_memory():
    memory.clear()