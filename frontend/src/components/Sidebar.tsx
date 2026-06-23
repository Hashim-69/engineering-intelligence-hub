"use client";

import { useCallback, useRef } from "react";
import { motion } from "framer-motion";
import type { HistoryEntry } from "@/lib/api";
import { ingestFile } from "@/lib/api";

// ---------------------------------------------------------------------------
// Icons
// ---------------------------------------------------------------------------

function IconPlus({ className = "w-4 h-4" }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
    </svg>
  );
}

function IconUpload({ className = "w-4 h-4" }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
    </svg>
  );
}

function IconClock({ className = "w-3.5 h-3.5" }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  );
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const mins = Math.floor(diff / 60_000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

// ---------------------------------------------------------------------------
// Sidebar
// ---------------------------------------------------------------------------

interface SidebarProps {
  history: HistoryEntry[];
  onNewChat: () => void;
  onSelectEntry: (entry: HistoryEntry) => void;
  onIngestComplete: (result: { filename: string; chunks: number; doc_type: string }) => void;
}

export default function Sidebar({
  history,
  onNewChat,
  onSelectEntry,
  onIngestComplete,
}: SidebarProps) {
  const fileRef = useRef<HTMLInputElement>(null);

  const handleUpload = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;

      try {
        const result = await ingestFile(file);
        onIngestComplete({
          filename: result.filename,
          chunks: result.chunks,
          doc_type: result.doc_type,
        });
      } catch (err) {
        console.error("Upload failed:", err);
      } finally {
        if (fileRef.current) fileRef.current.value = "";
      }
    },
    [onIngestComplete],
  );

  return (
    <motion.aside
      initial={{ x: -260, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      transition={{ duration: 0.3, ease: "easeOut" }}
      className="w-[260px] h-full flex flex-col border-r border-[#1e1e1e] shrink-0"
      style={{ backgroundColor: "#0f0f0f" }}
    >
      {/* New Chat */}
      <div className="p-3">
        <button
          onClick={onNewChat}
          className="w-full flex items-center justify-center gap-2 px-3 py-2.5 text-sm font-medium
                     rounded-lg bg-[#dc2626]/10 text-[#f87171] border border-[#dc2626]/20
                     hover:bg-[#dc2626]/20 hover:border-[#dc2626]/30 transition-all"
        >
          <IconPlus />
          New Chat
        </button>
      </div>

      {/* History */}
      <div className="flex-1 overflow-y-auto px-2">
        <div className="flex items-center gap-1.5 px-2 py-2 text-[11px] font-medium text-[#555] uppercase tracking-wider">
          <IconClock />
          History
        </div>

        {history.length === 0 ? (
          <p className="px-3 py-4 text-xs text-[#444] text-center">No queries yet</p>
        ) : (
          <ul className="space-y-0.5">
            {history.map((entry) => (
              <li key={entry.id}>
                <button
                  onClick={() => onSelectEntry(entry)}
                  className="w-full text-left px-3 py-2.5 rounded-lg text-[13px] text-[#999]
                             hover:bg-[#1a1a1a] hover:text-white transition-colors group"
                >
                  <p className="line-clamp-2 leading-snug">{entry.question}</p>
                  <span className="text-[10px] text-[#444] group-hover:text-[#666] mt-1 block">
                    {formatTime(entry.created_at)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Upload */}
      <div className="p-3 border-t border-[#1e1e1e]">
        <label
          className="w-full flex items-center justify-center gap-2 px-3 py-2.5 text-sm font-medium
                     rounded-lg border border-[#2a2a2a] text-[#888] cursor-pointer
                     hover:bg-[#1a1a1a] hover:text-white hover:border-[#3a3a3a] transition-all"
        >
          <IconUpload />
          Upload Files
          <input
            ref={fileRef}
            type="file"
            className="hidden"
            accept=".pdf,.md,.txt,.py,.js,.ts,.java,.go,.rs,.cpp,.c,.h,.yaml,.yml,.json,.toml,.html,.xml,.csv,.rst,.ini,.cfg"
            onChange={handleUpload}
          />
        </label>
      </div>
    </motion.aside>
  );
}
