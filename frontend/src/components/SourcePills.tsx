"use client";

interface SourcePillsProps {
  sources: string[];
}

export default function SourcePills({ sources }: SourcePillsProps) {
  if (!sources.length) return null;

  return (
    <div className="flex flex-wrap gap-1.5 mt-3 pt-3 border-t border-[#1e2a3a]">
      {sources.map((src) => (
        <span
          key={src}
          className="inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-mono
                     rounded-full border border-[#2a2a2a] text-[#888] bg-[#1a1a1a]
                     transition-colors hover:border-[#3a3a3a] hover:text-[#aaa]"
        >
          <svg className="w-3 h-3 shrink-0 opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
          </svg>
          {src}
        </span>
      ))}
    </div>
  );
}
