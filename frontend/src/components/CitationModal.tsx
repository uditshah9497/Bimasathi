import React from "react";
import { BookOpen, X } from "lucide-react";
import type { RetrievalChunk } from "../types/events";

export function CitationModal({
  chunk,
  answerLang,
  onClose,
}: {
  chunk: RetrievalChunk | null;
  answerLang: string;
  onClose: () => void;
}) {
  if (!chunk) return null;
  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="max-w-xl w-full rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-indigo-400 shrink-0" />
            <div>
              <h3 className="font-bold text-slate-100">{chunk.title}</h3>
              <div className="text-xs text-slate-400 font-mono">
                {chunk.doc_id} · Clause {chunk.clause}
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          <span className="px-2.5 py-1 rounded-full bg-sky-500/15 text-sky-300 border border-sky-500/30 font-semibold">
            Source: {chunk.source_language.toUpperCase()} · Answer: {answerLang.toUpperCase()}
          </span>
          <span className="px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 font-mono">
            Similarity: {chunk.score.toFixed(3)}
          </span>
        </div>

        <div className="rounded-xl bg-amber-500/10 border border-amber-500/30 p-4 text-sm leading-relaxed text-slate-100">
          <span className="inline-block text-[10px] font-bold uppercase tracking-wider text-amber-300 mb-1">
            Highlighted Source Clause ({chunk.clause})
          </span>
          <p>{chunk.text}</p>
        </div>

        <div className="flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
