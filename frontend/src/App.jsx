import { useState, useRef, useEffect } from "react";

export default function App() {
  const [files, setFiles] = useState([]);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const chatRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    chatRef.current?.scrollTo(0, chatRef.current.scrollHeight);
  }, [messages]);

  useEffect(() => {
    fetchFiles();
  }, []);

  async function uploadFiles(e) {
    const selected = Array.from(e.target.files);
    const fd = new FormData();
    selected.forEach(f => fd.append("files", f));

    await fetch("http://localhost:8000/upload-files", {
      method: "POST",
      body: fd
    });

    // Re-sync with backend so frontend reflects files actually saved on server
    const serverFiles = await fetchFiles();
    if (serverFiles && Array.isArray(serverFiles)) {
      setFiles(serverFiles);
    } else {
      // fallback to optimistic update if backend didn't return a list
      setFiles(prev => [...prev, ...selected.map(f => f.name)]);
    }
  }

  const handleResetSession = async () => {
    try {
      // 1️⃣ Call backend reset
      await fetch("http://127.0.0.1:8000/reset", {
        method: "POST",
      });

      // 2️⃣ Clear frontend state
      setUploadedFiles([]);
      setMessages([]);

      // 3️⃣ Clear file input
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      // 4️⃣ Re-sync from backend (now empty)
      await fetchFiles();
    } catch (err) {
      console.error(err);
    }
  };

  const fetchFiles = async () => {
    const res = await fetch("http://127.0.0.1:8000/files");
    const data = await res.json();
    setUploadedFiles(data);
    // keep the displayed file list in sync with the server
    setFiles(data);
    return data;
  };

  async function send() {
    const userMsg = { role: "user", content: input };
    setMessages(m => [...m, userMsg]);
    setInput("");

    const res = await fetch("http://localhost:8000/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: input })
    });
    const data = await res.json();

    setMessages(m => [...m, { role: "assistant", content: data.answer }]);
  }

  return (
    <div className="app">
      {/* LEFT PANEL */}
      <aside className="sidebar">
        <h3>Document Manager</h3>

        <label className="upload-box">
          Upload Files
          <input type="file" multiple ref={fileInputRef} onChange={uploadFiles} hidden />
        </label>

        <div className="file-list">
          {files.map((f, i) => (
            <div key={i} className="file-item">{f}</div>
          ))}
        </div>

        <button
        className="reset-btn"
        onClick={handleResetSession}
        >
        Remove all files
        </button>
      </aside>

      {/* CHAT */}
      <main className="chat">
        <div className="chat-box" ref={chatRef}>
          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              {m.content}
            </div>
          ))}
        </div>

        <div className="chat-input">
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === "Enter" && send()}
          />
          <button onClick={send}>Send</button>
        </div>
      </main>
    </div>
  );
}
