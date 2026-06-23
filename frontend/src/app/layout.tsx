import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import "./globals.css";

export const metadata: Metadata = {
  title: "Engineering Intelligence Hub",
  description:
    "Ask questions about your engineering documents — powered by RAG + Gemini 2.0 Flash",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${GeistSans.variable} ${GeistMono.variable} h-full antialiased`}
    >
      <body className="h-full flex flex-col bg-[#0a0a0a] text-[#e5e5e5]">
        {children}
      </body>
    </html>
  );
}
