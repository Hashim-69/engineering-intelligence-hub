"use client";

import { motion, AnimatePresence } from "framer-motion";
import { useEffect, useState } from "react";

const GREETINGS = [
  "Ready to build?",
  "What's on the schedule today?",
  "Back at it.",
  "Happy coding.",
  "What are we solving today?",
];

interface SplashScreenProps {
  onComplete: (greeting: string) => void;
}

export default function SplashScreen({ onComplete }: SplashScreenProps) {
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setVisible(false), 2000);
    return () => clearTimeout(timer);
  }, []);

  return (
    <AnimatePresence
      onExitComplete={() => {
        const greeting = GREETINGS[Math.floor(Math.random() * GREETINGS.length)];
        onComplete(greeting);
      }}
    >
      {visible && (
        <motion.div
          key="splash"
          initial={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.6, ease: "easeInOut" }}
          className="fixed inset-0 z-[100] flex flex-col items-center justify-center"
          style={{ backgroundColor: "#0a0a0a" }}
        >
          {/* Glow ring */}
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.8, ease: "easeOut" }}
            className="relative"
          >
            <div className="absolute -inset-12 rounded-full bg-blue-500/5 blur-3xl" />
            <div className="absolute -inset-6 rounded-full bg-blue-500/8 blur-xl" />

            <motion.h1
              initial={{ y: 12, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ delay: 0.3, duration: 0.6, ease: "easeOut" }}
              className="relative text-3xl sm:text-4xl font-semibold tracking-tight text-white"
              style={{ fontFamily: "var(--font-geist-sans)" }}
            >
              Engineering Intelligence Hub
            </motion.h1>
          </motion.div>

          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.8, duration: 0.5 }}
            className="mt-6 flex gap-1.5"
          >
            {[0, 1, 2].map((i) => (
              <motion.span
                key={i}
                className="w-1.5 h-1.5 rounded-full bg-blue-500/60"
                animate={{ opacity: [0.3, 1, 0.3] }}
                transition={{
                  repeat: Infinity,
                  duration: 1.2,
                  delay: i * 0.2,
                  ease: "easeInOut",
                }}
              />
            ))}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
