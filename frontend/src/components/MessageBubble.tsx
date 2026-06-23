"use client";

import ReactMarkdown from "react-markdown";
import { useState } from "react";
import SourcePills from "./SourcePills";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: string[];
  model?: string;
}

// ---------------------------------------------------------------------------
// Copy button for code blocks
// ---------------------------------------------------------------------------

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <button
      onClick={handleCopy}
      className="absolute top-2 right-2 px-2 py-1 text-[10px] font-mono rounded-md
                 bg-[#1a1a1a] border border-[#2a2a2a] text-[#888]
                 hover:text-white hover:border-[#3a3a3a] transition-all opacity-0
                 group-hover:opacity-100"
    >
      {copied ? "Copied!" : "Copy"}
    </button>
  );
}

// ---------------------------------------------------------------------------
// Code block renderer
// ---------------------------------------------------------------------------

function CodeBlock({
  className,
  children,
}: {
  className?: string;
  children?: React.ReactNode;
}) {
  const match = /language-(\w+)/.exec(className ?? "");
  const lang = match ? match[1] : "";
  const code = String(children).replace(/\n$/, "");

  if (!match) {
    // Inline code
    return (
      <code className="px-1.5 py-0.5 rounded-md bg-[#1a1a2e] text-blue-300 text-[13px] font-mono">
        {children}
      </code>
    );
  }

  return (
    <div className="relative group my-3 rounded-lg overflow-hidden border border-[#1e2a3a] bg-[#0d1117]">
      {/* Language label */}
      <div className="flex items-center justify-between px-4 py-1.5 bg-[#161b22] border-b border-[#1e2a3a]">
        <span className="text-[11px] font-mono text-[#666] uppercase tracking-wider">
          {lang}
        </span>
      </div>
      <CopyButton text={code} />
      <pre className="overflow-x-auto p-4 text-[13px] leading-relaxed">
        <code className={className} style={{ fontFamily: "var(--font-geist-mono)" }}>
          {children}
        </code>
      </pre>
    </div>
  );
}

// ---------------------------------------------------------------------------
// MessageBubble
// ---------------------------------------------------------------------------

interface MessageBubbleProps {
  message: Message;
}

export default function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[740px] rounded-xl px-5 py-4 ${
          isUser
            ? "bg-[#1a1a2e] border border-[#2a2a4a] text-white"
            : "bg-[#111827] border border-[#1e2a3a] text-[#d1d5db]"
        }`}
      >
        {isUser ? (
          <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.content}</p>
        ) : (
          <div className="prose-invert text-sm leading-relaxed max-w-none
                          [&>p]:mb-3 [&>p:last-child]:mb-0
                          [&>ul]:mb-3 [&>ol]:mb-3
                          [&>ul]:list-disc [&>ul]:pl-5
                          [&>ol]:list-decimal [&>ol]:pl-5
                          [&>li]:mb-1
                          [&>h1]:text-lg [&>h1]:font-semibold [&>h1]:mb-3 [&>h1]:mt-4
                          [&>h2]:text-base [&>h2]:font-semibold [&>h2]:mb-2 [&>h2]:mt-3
                          [&>h3]:text-sm [&>h3]:font-semibold [&>h3]:mb-2 [&>h3]:mt-3
                          [&>blockquote]:border-l-2 [&>blockquote]:border-[#3b82f6] [&>blockquote]:pl-4 [&>blockquote]:text-[#888]">
            <ReactMarkdown
              components={{
                code: ({ className, children }) => (
                  <CodeBlock className={className}>{children}</CodeBlock>
                ),
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        )}

        {/* Sources */}
        {!isUser && message.sources && <SourcePills sources={message.sources} />}

        {/* Model label */}
        {!isUser && message.model && (
          <p className="text-[10px] text-[#555] mt-2 flex items-center gap-1">
            <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
            </svg>
            {message.model}
          </p>
        )}
      </div>
    </div>
  );
}
