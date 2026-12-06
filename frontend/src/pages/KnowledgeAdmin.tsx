import React, { useEffect, useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  Mic,
  Plus,
  Search,
  Sparkles,
  Upload,
} from "lucide-react";

interface KbDoc {
  doc_id: string;
  title: string;
  category: string;
  source_language: string;
  content: string;
  chunks_count: number;
}

interface KbChunk {
  doc_id: string;
  clause: string;
  title: string;
  text: string;
  score: number;
  source_language: string;
}

interface PendingKbItem {
  pending_id: string;
  title: string;
  category: string;
  source_language: string;
  body: string;
  tags: string[];
  status: string;
}

export function KnowledgeAdmin() {
  const [docs, setDocs] = useState<KbDoc[]>([]);
  const [pending, setPending] = useState<PendingKbItem[]>([]);
  const [query, setQuery] = useState("meri gaadi ka engine paani se kharab ho gaya");
  const [results, setResults] = useState<KbChunk[]>([]);
  const [searching, setSearching] = useState(false);

  // Add text/file doc
  const [newTitle, setNewTitle] = useState("");
  const [newLang, setNewLang] = useState<"en" | "hi" | "gu">("en");
  const [newCategory, setNewCategory] = useState("operations");
  const [newText, setNewText] = useState("");
  const [addingDoc, setAddingDoc] = useState(false);

  // Voice-to-knowledge capture
  const [spokenTip, setSpokenTip] = useState("");
  const [listeningVoice, setListeningVoice] = useState(false);
  const [capturing, setCapturing] = useState(false);

  const loadAll = async () => {
    const [rD, rP] = await Promise.all([fetch("/api/kb"), fetch("/api/kb/pending")]);
    if (rD.ok) {
      const dd = await rD.json();
      setDocs(dd.items || []);
    }
    if (rP.ok) {
      const dp = await rP.json();
      setPending(dp.items || []);
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const search = async () => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const r = await fetch(`/api/kb/search?q=${encodeURIComponent(query)}`);
      const d = await r.json();
      setResults(d.results || []);
    } finally {
      setSearching(false);
    }
  };

  const addDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newText.trim()) return;
    setAddingDoc(true);
    await fetch("/api/kb/docs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: newTitle,
        category: newCategory,
        source_language: newLang,
        text: newText,
      }),
    });
    setNewTitle("");
    setNewText("");
    setAddingDoc(false);
    await loadAll();
  };

  const handleFileUpload = (file: File) => {
    const reader = new FileReader();
    reader.onload = () => {
      setNewTitle(file.name.replace(/\.[^.]+$/, ""));
      setNewText(String(reader.result || ""));
    };
    reader.readAsText(file);
  };

  const startBrowserVoiceDictation = () => {
    const SR =
      (window as unknown as Record<string, unknown>).SpeechRecognition ||
      (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (!SR) {
      setSpokenTip(
        "Ahmedabad monsoon claims mein underpass waterlogging ke liye customer ko towing photos zaroor upload karne ko bolein."
      );
      return;
    }
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const rec = new (SR as any)();
    rec.lang = "en-IN";
    rec.interimResults = false;
    setListeningVoice(true);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    rec.onresult = (ev: any) => {
      const text = ev.results?.[0]?.[0]?.transcript || "";
      setSpokenTip((prev) => (prev ? `${prev} ${text}` : text));
    };
    rec.onend = () => setListeningVoice(false);
    rec.onerror = () => setListeningVoice(false);
    rec.start();
  };

  const submitVoiceCapture = async () => {
    if (!spokenTip.trim()) return;
    setCapturing(true);
    await fetch("/api/kb/capture-voice", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ transcript: spokenTip, language: "hinglish" }),
    });
    setSpokenTip("");
    setCapturing(false);
    await loadAll();
  };

  const approvePending = async (pid: string) => {
    await fetch(`/api/kb/pending/${pid}/approve`, { method: "POST" });
    await loadAll();
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold flex items-center gap-2">
        <BookOpen className="w-6 h-6 text-indigo-400" />
        Knowledge Admin &amp; Voice-to-Knowledge Capture
      </h2>

      {/* Cross-Language Search Test */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
          Test Multilingual Retrieval (Cross-Language RAG)
        </h3>
        <div className="flex gap-2">
          <input
            className="flex-1 rounded-xl bg-slate-950 border border-slate-700 px-4 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            placeholder="Ask in Hinglish / Hindi / Gujarati / English..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && void search()}
          />
          <button
            type="button"
            onClick={() => void search()}
            disabled={searching}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold flex items-center gap-1.5 disabled:opacity-50"
          >
            <Search className="w-4 h-4" />
            Search Top-3
          </button>
        </div>

        {results.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {results.map((r, i) => (
              <div
                key={i}
                className="rounded-xl border border-slate-700 bg-slate-950/70 p-3.5 space-y-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-xs text-indigo-300">
                    {r.clause}: {r.title}
                  </span>
                  <span className="text-[11px] font-mono text-slate-400">
                    {r.score.toFixed(3)}
                  </span>
                </div>
                <div className="text-[10px] font-semibold px-2 py-0.5 inline-block rounded-full bg-sky-500/20 text-sky-300">
                  Source: {r.source_language.toUpperCase()} · {r.doc_id}
                </div>
                <p className="text-xs text-slate-300">{r.text}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Capture by Voice + Add by Text/File */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="rounded-2xl border border-purple-500/30 bg-purple-500/5 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-purple-200 flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-purple-400" />
              Capture Field Tip by Voice
            </h3>
            <button
              type="button"
              onClick={startBrowserVoiceDictation}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 ${
                listeningVoice
                  ? "bg-rose-600 text-white animate-pulse"
                  : "bg-purple-600 hover:bg-purple-500 text-white"
              }`}
            >
              <Mic className="w-3.5 h-3.5" />
              {listeningVoice ? "Listening..." : "Speak Tip"}
            </button>
          </div>
          <textarea
            rows={3}
            value={spokenTip}
            onChange={(e) => setSpokenTip(e.target.value)}
            placeholder="Speak a frontline SOP tip (or type it) — Gemini structures title, tags, and language for approval..."
            className="w-full rounded-xl bg-slate-950 border border-slate-700 p-3 text-xs text-slate-100"
          />
          <button
            type="button"
            disabled={!spokenTip.trim() || capturing}
            onClick={() => void submitVoiceCapture()}
            className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold disabled:opacity-40"
          >
            {capturing ? "Structuring with Gemini..." : "Structure & Send to Approval Queue"}
          </button>

          {/* Approval Queue */}
          <div className="pt-2 space-y-2">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Pending Approval Queue ({pending.length})
            </div>
            {pending.map((p) => (
              <div
                key={p.pending_id}
                className="rounded-xl border border-amber-500/40 bg-slate-950/80 p-3 text-xs space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-amber-200">{p.title}</span>
                  <button
                    type="button"
                    onClick={() => void approvePending(p.pending_id)}
                    className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-semibold flex items-center gap-1"
                  >
                    <CheckCircle2 className="w-3 h-3" />
                    Approve &amp; Index
                  </button>
                </div>
                <p className="text-slate-300">{p.body}</p>
                <div className="text-[10px] text-slate-400">
                  Tags: {p.tags?.join(", ")} · Lang: {p.source_language.toUpperCase()}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Add Doc by Text or File */}
        <form
          onSubmit={addDoc}
          className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3"
        >
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-200 flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-indigo-400" />
              Add Policy / SOP Document
            </h3>
            <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs text-slate-200 flex items-center gap-1.5">
              <Upload className="w-3.5 h-3.5" />
              Load .txt/.md
              <input
                type="file"
                accept=".txt,.md"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleFileUpload(f);
                }}
              />
            </label>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <input
              type="text"
              placeholder="Document Title"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              className="col-span-2 rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-slate-100"
            />
            <select
              value={newLang}
              onChange={(e) => setNewLang(e.target.value as "en" | "hi" | "gu")}
              className="rounded-xl bg-slate-950 border border-slate-700 px-2 py-2 text-xs text-slate-100"
            >
              <option value="en">English (en)</option>
              <option value="hi">Hindi (hi)</option>
              <option value="gu">Gujarati (gu)</option>
            </select>
          </div>
          <input
            type="text"
            placeholder="Category (e.g. motor_policy, claim_sop)"
            value={newCategory}
            onChange={(e) => setNewCategory(e.target.value)}
            className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-slate-100"
          />
          <textarea
            rows={4}
            placeholder="Paste clause wording or SOP text..."
            value={newText}
            onChange={(e) => setNewText(e.target.value)}
            className="w-full rounded-xl bg-slate-950 border border-slate-700 p-3 text-xs text-slate-100"
          />
          <button
            type="submit"
            disabled={addingDoc || !newTitle.trim() || !newText.trim()}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold disabled:opacity-40"
          >
            {addingDoc ? "Indexing..." : "Add & Embed Into Knowledge Index"}
          </button>
        </form>
      </div>

      {/* Document Inventory */}
      <div>
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">
          Indexed Knowledge Documents ({docs.length})
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {docs.map((d) => (
            <div
              key={d.doc_id}
              className="rounded-xl border border-slate-800 bg-slate-900/70 p-3 flex items-center justify-between gap-2"
            >
              <div className="min-w-0">
                <div className="text-xs font-semibold text-slate-200 truncate">
                  {d.title}
                </div>
                <div className="text-[11px] text-slate-400">
                  {d.doc_id} · {d.category} · {d.chunks_count} chunk(s)
                </div>
              </div>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-sky-500/20 text-sky-300 shrink-0">
                {d.source_language.toUpperCase()}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
