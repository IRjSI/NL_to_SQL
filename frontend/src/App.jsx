
import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_URL = "http://127.0.0.1:8000";

const welcomeMessage = {
  role: "assistant",
  content: "Hello! I'm QueryMind. Ask me anything about your database."
};

function App() {
  const [messages, setMessages] = useState([welcomeMessage]);
  const [conversations, setConversations] = useState([]);
  const [conversationId, setConversationId] = useState(null);

  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef(null);

  // --------------------------------
  // LOAD CONVERSATION LIST
  // --------------------------------

  async function loadConversations() {
    try {
      const response = await fetch(`${API_URL}/conversations`);

      if (!response.ok) {
        throw new Error("Could not load conversations.");
      }

      const data = await response.json();
      setConversations(data);

    } catch (error) {
      console.error(error);
    }
  }

  useEffect(() => {
    loadConversations();
  }, []);

  // --------------------------------
  // AUTO SCROLL
  // --------------------------------

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);

  // --------------------------------
  // SELECT EXISTING CONVERSATION
  // --------------------------------

  async function selectConversation(id) {
    if (loading) return;

    try {
      const response = await fetch(
        `${API_URL}/conversations/${id}`
      );

      if (!response.ok) {
        throw new Error("Could not load conversation.");
      }

      const data = await response.json();

      setConversationId(data.id);
      setMessages(data.messages);

    } catch (error) {
      console.error(error);
      alert(error.message);
    }
  }

  // --------------------------------
  // START NEW CONVERSATION
  // --------------------------------

  function handleNewChat() {
    if (loading) return;

    setConversationId(null);
    setMessages([welcomeMessage]);
    setInput("");
  }

  // --------------------------------
  // SEND MESSAGE
  // --------------------------------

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

      setConversationId(data.conversation_id);

      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content: data.response
        }
      ]);

      await loadConversations();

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

  // --------------------------------
  // UI
  // --------------------------------

  return (
    <div className="h-screen flex bg-[#0b0d12] text-white overflow-hidden">

      {/* SIDEBAR */}

      <aside className="w-72 shrink-0 border-r border-white/10 flex flex-col">

        <div className="p-5 border-b border-white/10">
          <h1 className="text-xl font-semibold">
            Query<span className="text-blue-400">Mind</span>
          </h1>

          <p className="text-xs text-gray-500 mt-1">
            Conversational SQL Assistant
          </p>

          <button
            onClick={handleNewChat}
            disabled={loading}
            className="w-full mt-5 px-4 py-3 rounded-lg border border-white/10 hover:bg-white/10 text-sm transition disabled:opacity-40"
          >
            + New Chat
          </button>
        </div>

        <div className="flex-1 min-h-0 overflow-y-auto p-3">

          <p className="text-xs text-gray-500 uppercase tracking-wider px-3 py-2">
            Recent conversations
          </p>

          <div className="space-y-1">

            {conversations.map(conversation => (
              <button
                key={conversation.id}
                onClick={() => selectConversation(conversation.id)}
                disabled={loading}
                className={`w-full text-left px-3 py-3 rounded-lg text-sm transition ${
                  conversationId === conversation.id
                    ? "bg-white/10 text-white"
                    : "text-gray-400 hover:bg-white/5 hover:text-white"
                }`}
              >
                <p className="truncate">
                  {conversation.title}
                </p>
              </button>
            ))}

            {conversations.length === 0 && (
              <p className="text-xs text-gray-600 px-3 py-3">
                No conversations yet.
              </p>
            )}

          </div>
        </div>

        <div className="border-t border-white/10 p-4">
          <p className="text-xs text-gray-600">
            QueryMind · Natural Language to SQL
          </p>
        </div>

      </aside>

      {/* MAIN CHAT */}

      <div className="flex-1 min-w-0 flex flex-col">

        {/* HEADER */}

        <header className="shrink-0 border-b border-white/10 px-6 py-4">
          <p className="text-sm text-gray-400">
            {conversationId
              ? conversations.find(c => c.id === conversationId)?.title || "Conversation"
              : "New conversation"}
          </p>
        </header>

        {/* MESSAGES */}

        <main className="flex-1 min-h-0 w-full overflow-y-auto">

          <div className="max-w-5xl mx-auto px-6 py-8">

            <div className="flex flex-col gap-8">

              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`flex ${
                    message.role === "user"
                      ? "justify-end"
                      : "justify-start"
                  }`}
                >

                  <div
                    className={`max-w-[90%] rounded-2xl px-6 py-4 ${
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
                          code: ({ children, className }) => (
                            <code className={`rounded px-1.5 py-0.5 ${
                              className
                                ? "block overflow-x-auto bg-black/30 p-3"
                                : "bg-black/30 text-blue-300"
                            }`}>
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
                <div className="text-sm text-gray-400">
                  QueryMind is thinking...
                </div>
              )}

              <div ref={messagesEndRef} />

            </div>
          </div>
        </main>

        {/* INPUT */}

        <footer className="shrink-0 border-t border-white/10 px-6 py-5 bg-[#0b0d12]">

          <form
            onSubmit={handleSend}
            className="max-w-5xl mx-auto flex gap-3"
          >

            <input
              type="text"
              value={input}
              onChange={e => setInput(e.target.value)}
              placeholder="Ask something about your database..."
              disabled={loading}
              className="flex-1 min-w-0 bg-[#181c25] border border-white/10 rounded-xl px-5 py-3 text-sm outline-none focus:border-blue-500 transition"
            />

            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="bg-blue-600 hover:bg-blue-500 disabled:opacity-40 px-6 rounded-xl text-sm font-medium transition"
            >
              Send
            </button>

          </form>

          <p className="text-center text-xs text-gray-600 mt-3">
            QueryMind can make mistakes. Verify important results.
          </p>

        </footer>

      </div>
    </div>
  );
}

export default App;
