"use client";

import { useState } from "react";

interface RefinementBarProps {
  disabled: boolean;
  onSend: (message: string) => void;
}

export function RefinementBar({ disabled, onSend }: RefinementBarProps) {
  const [text, setText] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim() || disabled) return;
    onSend(text.trim());
    setText("");
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex items-center gap-2 border-t border-stone-200 bg-white px-5 py-3"
    >
      <input
        type="text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        disabled={disabled}
        placeholder="Ask for a tweak (e.g. 'Swap Day 2 afternoon for a street food market')..."
        className="flex-1 rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-teal-700 focus:outline-none disabled:bg-stone-100"
      />
      <button
        type="submit"
        disabled={disabled || !text.trim()}
        className="rounded-lg bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900 disabled:opacity-50"
      >
        Refine
      </button>
    </form>
  );
}
