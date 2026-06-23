"use client";

import { useRef, useEffect, useState, useCallback } from "react";
import { motion } from "framer-motion";
import MessageBubble, { type Message } from "./MessageBubble";
import { sendQuery, ingestFile } from "@/lib/api";

// ---------------------------------------------------------------------------
// Icons
// ---------------------------------------------------------------------------

function IconSend({ className = "w-5 h-5" }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
    </svg>
  );
}

function IconPaperclip({ className = "w-5 h-5" }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M18.375 12.739l-7.693 7.693a4.5 4.5 0 01-6.364-6.364l10.94-10.94A3 3 0 1119.5 7.372L8.552 18.32m.009-.01l-.01.01m5.699-9.941l-7.81 7.81a1.5 1.5 0 002.112 2.13" />
    </svg>
  );
}

// ---------------------------------------------------------------------------
// Thinking dots
// ---------------------------------------------------------------------------

function ThinkingDots() {
  return (
    <div className="flex justify-start">
      <div className="bg-[#111827] border border-[#1e2a3a] rounded-xl px-5 py-4 flex items-center gap-3">
        <div className="flex gap-1">
          {[0, 1, 2].map((i) => (
            <motion.span
              key={i}
              className="w-2 h-2 rounded-full bg-blue-500/60"
              animate={{ opacity: [0.3, 1, 0.3] }}
              transition={{ repeat: Infinity, duration: 1.2, delay: i * 0.25, ease: "easeInOut" }}
            />
          ))}
        </div>
        <span className="text-sm text-[#555]">Searching & generating…</span>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// ChatPanel
// ---------------------------------------------------------------------------

interface ChatPanelProps {
  messages: Message[];
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  greeting: string;
  onQueryComplete: () => void;
  onIngestComplete: (result: { filename: string; chunks: number; doc_type: string }) => void;
}

export default function ChatPanel({
  messages,
  setMessages,
  greeting,
  onQueryComplete,
  onIngestComplete,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  // Auto-scroll
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isLoading]);

  // Auto-resize textarea
  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.style.height = "auto";
      inputRef.current.style.height = Math.min(inputRef.current.scrollHeight, 160) + "px";
    }
  }, [input]);

  const handleSubmit = useCallback(async () => {
    const q = input.trim();
    if (!q || isLoading) return;

    const userMsg: Message = { id: crypto.randomUUID(), role: "user", content: q };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsLoading(true);

    try {
      const data = await sendQuery(q);
      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.answer,
        sources: data.sources,
        model: data.model,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      onQueryComplete();
    } catch (err) {
      const errMsg = err instanceof Error ? err.message : "Something went wrong";
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "assistant", content: `**Error:** ${errMsg}` },
      ]);
    } finally {
      setIsLoading(false);
    }
  }, [input, isLoading, setMessages, onQueryComplete]);

  const handleFileUpload = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;

      // Show uploading message in chat
      const uploadMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `📎 Uploading **${file.name}**…`,
      };
      setMessages((prev) => [...prev, uploadMsg]);

      try {
        const result = await ingestFile(file);
        // Replace uploading message with success
        setMessages((prev) =>
          prev.map((m) =>
            m.id === uploadMsg.id
              ? {
                  ...m,
                  content: `✅ **${result.filename}** ingested — ${result.chunks} chunks stored. You can now ask questions about this document.`,
                }
              : m,
          ),
        );
        onIngestComplete(result);
      } catch (err) {
        const errMsg = err instanceof Error ? err.message : "Upload failed";
        setMessages((prev) =>
          prev.map((m) =>
            m.id === uploadMsg.id
              ? { ...m, content: `❌ Upload failed: ${errMsg}` }
              : m,
          ),
        );
      } finally {
        if (fileRef.current) fileRef.current.value = "";
      }
    },
    [setMessages, onIngestComplete],
  );

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const isEmpty = messages.length === 0 && !isLoading;

  return (
    <div className="flex-1 flex flex-col min-w-0">
      {/* Message area */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto"
        style={{
          background: "radial-gradient(ellipse at 50% 30%, #0d1117 0%, #0a0a0a 70%)",
        }}
      >
        <div className="max-w-3xl mx-auto px-6 py-8 space-y-4">
          {isEmpty && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="flex flex-col items-center justify-center h-[60vh] text-center"
            >
              <h2
                className="text-xl font-medium text-white mb-2"
                style={{ fontFamily: "var(--font-geist-sans)" }}
              >
                {greeting}
              </h2>
              <p className="text-sm text-[#555] max-w-md">
                Upload engineering docs and ask anything. Answers are grounded in your documents.
              </p>
            </motion.div>
          )}

          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25 }}
            >
              <MessageBubble message={msg} />
            </motion.div>
          ))}

          {isLoading && <ThinkingDots />}
        </div>
      </div>

      {/* Input bar */}
      <div className="shrink-0 border-t border-[#1e1e1e]" style={{ backgroundColor: "#111111" }}>
        <div className="max-w-3xl mx-auto px-6 py-3">
          <div
            className="flex items-end gap-2 rounded-xl border border-[#2a2a2a] px-4 py-2
                       focus-within:border-[#3b82f6]/40 focus-within:ring-1 focus-within:ring-[#3b82f6]/20
                       transition-all"
            style={{ backgroundColor: "#0f0f0f" }}
          >
            {/* Paperclip — attach files */}
            <button
              onClick={() => fileRef.current?.click()}
              className="shrink-0 p-1.5 text-[#555] hover:text-[#3b82f6] transition-colors"
              title="Attach file"
            >
              <IconPaperclip />
            </button>
            <input
              ref={fileRef}
              type="file"
              className="hidden"
              accept=".pdf,.md,.txt,.py,.js,.ts,.java,.go,.rs,.cpp,.c,.h,.yaml,.yml,.json,.toml,.html,.xml,.csv,.rst,.ini,.cfg"
              onChange={handleFileUpload}
            />

            <textarea
              ref={inputRef}
              rows={1}
              placeholder="Ask a question about your documents…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={isLoading}
              className="flex-1 bg-transparent text-sm text-white resize-none outline-none
                        placeholder:text-[#444] py-1.5 max-h-40 disabled:opacity-50"
              style={{ fontFamily: "var(--font-geist-sans)" }}
            />

            <button
              onClick={handleSubmit}
              disabled={!input.trim() || isLoading}
              className="shrink-0 p-2 rounded-lg text-[#555] transition-all
                       hover:text-[#3b82f6] hover:bg-[#3b82f6]/10
                       disabled:opacity-20 disabled:hover:text-[#555] disabled:hover:bg-transparent"
            >
              <IconSend />
            </button>
          </div>
          <p className="text-[10px] text-[#333] text-center mt-2">
            Hybrid retrieval · Cross-encoder re-ranking · Gemini 2.0 Flash
          </p>
        </div>
      </div>
    </div>
  );
}
