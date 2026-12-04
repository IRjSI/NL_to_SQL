import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Hello! I'm QueryMind. Ask me anything about your database."
    }
  ]);

  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState(null);
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);

  async function handleSend(e) {
    e.preventDefault();

    const question = input.trim();

    if (!question || loading) return;

    setMessages(prev => [
      ...prev,
      { role: "user", content: question }
    ]);

    setInput("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          message: question,
          conversation_id: conversationId
        })
      });

      if (!response.ok) {
        throw new Error("Something went wrong with the API.");
      }

      const data = await response.json();

      console.log("RAW API RESPONSE:", data.response);

      setConversationId(data.conversation_id);

      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content: data.response
        }
      ]);

    } catch (error) {
      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content: `Error: ${error.message}`
        }
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleNewChat() {
    setMessages([
      {
        role: "assistant",
        content: "Hello! I'm QueryMind. Ask me anything about your database."
      }
    ]);

    setConversationId(null);
    setInput("");
  }

  return (
    <div className="h-screen bg-[#0b0d12] text-white flex flex-col overflow-hidden">

      {/* Header */}
      <header className="border-b border-white/10 px-6 py-4">
        <div className="max-w-4xl mx-auto flex items-center justify-between">

          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              Query<span className="text-blue-400">Mind</span>
            </h1>
            <p className="text-xs text-gray-500">
              Conversational SQL Assistant
            </p>
          </div>

          <button
            onClick={handleNewChat}
            className="text-sm px-4 py-2 rounded-lg border border-white/10 hover:bg-white/10 transition"
          >
            + New Chat
          </button>

        </div>
      </header>

      {/* Chat messages */}
      <main className="flex-1 min-h-0 w-full overflow-y-auto">
        <div className="max-w-5xl mx-auto px-6 py-8">

          {messages.map((message, index) => (
            <div
              key={index}
              className={`flex ${
                message.role === "user"
                  ? "justify-end"
                  : "justify-start"
              } m-5`}
            >

              <div
                className={`max-w-[85%] rounded-2xl px-5 py-3 ${
                  message.role === "user"
                    ? "bg-blue-600 text-white"
                    : "bg-[#181c25] border border-white/5 text-gray-200"
                }`}
              >

                <div className="text-sm leading-7 wrap-break-word">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      table: ({ children }) => (
                        <div className="overflow-x-auto my-4">
                          <table className="w-full text-left border-collapse">
                            {children}
                          </table>
                        </div>
                      ),
                      th: ({ children }) => (
                        <th className="border-b border-white/20 px-3 py-2 font-semibold">
                          {children}
                        </th>
                      ),
                      td: ({ children }) => (
                        <td className="border-b border-white/10 px-3 py-2">
                          {children}
                        </td>
                      ),
                      code: ({ children }) => (
                        <code className="bg-black/30 rounded px-1.5 py-0.5 text-blue-300">
                          {children}
                        </code>
                      )
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                </div>
              </div>

            </div>
          ))}

          {loading && (
            <div className="flex justify-start">
              <div className="bg-[#181c25] rounded-2xl px-5 py-3 text-sm text-gray-400">
                QueryMind is thinking...
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />

        </div>
      </main>

      {/* Input */}
      <footer className="shrink-0 border-t border-white/10 px-4 py-5 bg-[#0b0d12]">
        <form
          onSubmit={handleSend}
          className="max-w-4xl mx-auto flex gap-3"
        >

          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder="Ask something about your database..."
            disabled={loading}
            className="flex-1 bg-[#181c25] border border-white/10 rounded-xl px-5 py-3 text-sm outline-none focus:border-blue-500 transition disabled:opacity-50"
          />

          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed px-6 rounded-xl text-sm font-medium transition"
          >
            Send
          </button>

        </form>

        <p className="text-center text-xs text-gray-600 mt-3">
          QueryMind can make mistakes. Verify important results.
        </p>
      </footer>

    </div>
  );
}

export default App;
