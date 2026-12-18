"use client";

import { useState } from "react";
import { Bot, Loader2, Send, Sparkles, User as UserIcon } from "lucide-react";
import type { TripMessage } from "@/types/travel";

interface ConversationalEditorProps {
  messages: TripMessage[];
  loading: boolean;
  onSendInstruction: (instruction: string) => Promise<void>;
}

const QUICK_EDITS = [
  "Make day 2 more adventurous",
  "Reduce total budget by 20%",
  "Add a scenic sunset coffee stop on day 1",
  "Extend the trip by 1 day",
  "Make the schedule more relaxed",
];

export function ConversationalEditor({
  messages,
  loading,
  onSendInstruction,
}: ConversationalEditorProps) {
  const [input, setInput] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const text = input.trim();
    setInput("");
    await onSendInstruction(text);
  };

  return (
    <div className="flex h-[390px] flex-col rounded-2xl border border-slate-800/90 bg-slate-900/75 shadow-2xl backdrop-blur-xl">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand-500/20 text-brand-400">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-white">Conversational AI Trip Editor</h3>
            <p className="text-[11px] text-slate-400">
              Ask the agent to modify stops, pace, days, or budget live
            </p>
          </div>
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-800 bg-slate-950/50 p-4 text-xs text-slate-400">
            Ask me to customize this itinerary — for example:
            <span className="mt-1 block text-slate-300">
              &ldquo;Add a coastal seafood stop on day 2&rdquo; or &ldquo;Cut costs by 20%&rdquo;
            </span>
          </div>
        ) : (
          messages.map((msg) => {
            const isUser = msg.role === "user";
            return (
              <div
                key={msg.id}
                className={`flex gap-2.5 ${isUser ? "justify-end" : "justify-start"}`}
              >
                {!isUser && (
                  <div className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-500/20 text-brand-400">
                    <Bot className="h-3.5 w-3.5" />
                  </div>
                )}
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                    isUser
                      ? "bg-brand-500 text-white"
                      : "border border-slate-800 bg-slate-950/90 text-slate-200"
                  }`}
                >
                  <p>{msg.content}</p>
                  {msg.changes_summary && msg.changes_summary.length > 0 && (
                    <ul className="mt-2 space-y-1 border-t border-slate-800 pt-2 text-[11px] text-emerald-300">
                      {msg.changes_summary.map((chg, idx) => (
                        <li key={idx}>✓ {chg}</li>
                      ))}
                    </ul>
                  )}
                </div>
                {isUser && (
                  <div className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-800 text-slate-300">
                    <UserIcon className="h-3.5 w-3.5" />
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Quick Suggestions + Input */}
      <div className="border-t border-slate-800 p-3">
        <div className="mb-2 flex gap-1.5 overflow-x-auto pb-1">
          {QUICK_EDITS.map((chip) => (
            <button
              key={chip}
              type="button"
              disabled={loading}
              onClick={() => onSendInstruction(chip)}
              className="shrink-0 rounded-full border border-slate-800 bg-slate-950 px-2.5 py-1 text-[11px] text-slate-300 transition hover:border-brand-400/50 hover:text-white disabled:opacity-40"
            >
              {chip}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Tell the AI how to refine your itinerary..."
            className="flex-1 rounded-xl border border-slate-700/80 bg-slate-950 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-brand-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="flex items-center gap-1.5 rounded-xl bg-brand-500 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-brand-400 disabled:opacity-50"
          >
            {loading ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Send className="h-3.5 w-3.5" />
            )}
            <span>Apply</span>
          </button>
        </form>
      </div>
    </div>
  );
}
