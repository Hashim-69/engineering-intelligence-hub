"use client";

import { useState, useCallback, useEffect } from "react";
import SplashScreen from "@/components/SplashScreen";
import Sidebar from "@/components/Sidebar";
import ChatPanel from "@/components/ChatPanel";
import { type Message } from "@/components/MessageBubble";
import { fetchHistory, type HistoryEntry } from "@/lib/api";

export default function Home() {
  const [splashDone, setSplashDone] = useState(false);
  const [greeting, setGreeting] = useState("Ready to build?");
  const [messages, setMessages] = useState<Message[]>([]);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [toast, setToast] = useState<string | null>(null);

  // Fetch history on mount + after queries
  const refreshHistory = useCallback(async () => {
    const data = await fetchHistory();
    setHistory(data);
  }, []);

  useEffect(() => {
    if (splashDone) refreshHistory();
  }, [splashDone, refreshHistory]);

  // Handlers
  const handleSplashComplete = useCallback((g: string) => {
    setGreeting(g);
    setSplashDone(true);
  }, []);

  const handleNewChat = useCallback(() => {
    setMessages([]);
  }, []);

  const handleSelectEntry = useCallback((entry: HistoryEntry) => {
    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: entry.question,
    };
    const assistantMsg: Message = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: entry.answer,
      sources: entry.sources,
      model: entry.model ?? undefined,
    };
    setMessages([userMsg, assistantMsg]);
  }, []);

  const handleIngestComplete = useCallback(
    (result: { filename: string; chunks: number; doc_type: string }) => {
      setToast(`✓ ${result.filename} — ${result.chunks} chunks ingested`);
      setTimeout(() => setToast(null), 4000);
    },
    [],
  );

  return (
    <>
      {/* Splash */}
      {!splashDone && <SplashScreen onComplete={handleSplashComplete} />}

      {/* Main UI */}
      {splashDone && (
        <div className="flex h-full">
          <Sidebar
            history={history}
            onNewChat={handleNewChat}
            onSelectEntry={handleSelectEntry}
            onIngestComplete={handleIngestComplete}
          />
          <ChatPanel
            messages={messages}
            setMessages={setMessages}
            greeting={greeting}
            onQueryComplete={refreshHistory}
            onIngestComplete={handleIngestComplete}
          />
        </div>
      )}

      {/* Toast */}
      {toast && (
        <div
          className="fixed bottom-6 right-6 z-50 px-4 py-3 rounded-lg text-sm font-medium
                     border border-[#1e3a1e] bg-[#0f1f0f] text-[#4ade80]
                     animate-[fadeIn_0.3s_ease-out]"
        >
          {toast}
        </div>
      )}
    </>
  );
}
