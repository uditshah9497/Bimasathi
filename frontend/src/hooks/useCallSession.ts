import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { VoiceAudioEngine } from "../audio/audioEngine";
import type {
  CallConnectionState,
  CallerMemory,
  DamageAssessment,
  EmailItem,
  EventLogEntry,
  MockSmsItem,
  NoisePreset,
  PendingConfirmation,
  RetrievalChunk,
  ToolCallItem,
  TranscriptEntry,
  TurnInsight,
  UsageTotals,
} from "../types/events";

function percentile(sorted: number[], p: number): number | null {
  if (sorted.length === 0) return null;
  const idx = Math.min(sorted.length - 1, Math.floor(p * (sorted.length - 1)));
  return Math.round(sorted[idx]);
}

function base64ToArrayBuffer(b64: string): ArrayBuffer {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) {
    bytes[i] = bin.charCodeAt(i);
  }
  return bytes.buffer;
}

export function useCallSession() {
  const [callState, setCallState] = useState<CallConnectionState>("idle");
  const [statusDetail, setStatusDetail] = useState<string>("Ready to start call");
  const [mode, setMode] = useState<"customer" | "assist">("customer");
  const [callId, setCallId] = useState<string | null>(null);
  const [micWarning, setMicWarning] = useState<string | null>(null);
  const [rateLimitMsg, setRateLimitMsg] = useState<string | null>(null);
  const [micMuted, setMicMuted] = useState<boolean>(false);
  const [assistMuted, setAssistMuted] = useState<boolean>(false);

  const [noisePreset, setNoisePreset] = useState<NoisePreset>("street");
  const [noiseVolume, setNoiseVolume] = useState<number>(0);
  const [phoneSim, setPhoneSim] = useState<boolean>(false);

  const [micLevel, setMicLevel] = useState<number>(0);
  const [agentLevel, setAgentLevel] = useState<number>(0);
  const [micPacketsSent, setMicPacketsSent] = useState<number>(0);
  const [agentAudioKb, setAgentAudioKb] = useState<number>(0);

  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);
  const [languageTimeline, setLanguageTimeline] = useState<
    { id: string; language: string; tsMs: number }[]
  >([]);
  const [latestInsight, setLatestInsight] = useState<TurnInsight | null>(null);
  const [clarificationMsg, setClarificationMsg] = useState<string | null>(null);

  const [toolCalls, setToolCalls] = useState<ToolCallItem[]>([]);
  const [retrievals, setRetrievals] = useState<RetrievalChunk[]>([]);
  const [pendingConfirmation, setPendingConfirmation] =
    useState<PendingConfirmation | null>(null);
  const [callerMemory, setCallerMemory] = useState<CallerMemory | null>(null);
  const [lastExecutedAction, setLastExecutedAction] = useState<Record<string, unknown> | null>(null);
  const [damageAssessments, setDamageAssessments] = useState<DamageAssessment[]>([]);
  const [postCallSummary, setPostCallSummary] = useState<Record<string, unknown> | null>(null);
  const [smsList, setSmsList] = useState<MockSmsItem[]>([]);
  const [emailList, setEmailList] = useState<EmailItem[]>([]);

  const [events, setEvents] = useState<EventLogEntry[]>([]);
  const [latencyHistory, setLatencyHistory] = useState<number[]>([]);
  const [interruptionCount, setInterruptionCount] = useState<number>(0);
  const [usage, setUsage] = useState<UsageTotals | null>(null);
  const [simulationActive, setSimulationActive] = useState<boolean>(false);
  const [handoffNotice, setHandoffNotice] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const engineRef = useRef<VoiceAudioEngine | null>(null);
  const micMutedRef = useRef<boolean>(false);
  const userSpeechEndTsRef = useRef<number | null>(null);
  const replayTimersRef = useRef<number[]>([]);

  micMutedRef.current = micMuted;

  const refreshNotifications = useCallback(async () => {
    try {
      const [rSms, rEml] = await Promise.all([
        fetch("/api/sms?limit=10"),
        fetch("/api/emails?limit=10"),
      ]);
      if (rSms.ok) {
        const d = await rSms.json();
        setSmsList(d.items || []);
      }
      if (rEml.ok) {
        const d = await rEml.json();
        setEmailList(d.items || []);
      }
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    void refreshNotifications();
  }, [refreshNotifications]);

  const pushEvent = useCallback(
    (type: string, summary: string, raw: Record<string, unknown>, tsMs?: number) => {
      setEvents((prev) => [
        {
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
          type,
          tsMs: tsMs || Date.now(),
          summary,
          raw,
        },
        ...prev.slice(0, 149),
      ]);
    },
    []
  );

  const recordLatencySample = useCallback(
    (ms: number, sendToServer = true) => {
      if (!Number.isFinite(ms) || ms < 0) return;
      const rounded = Math.round(ms);
      setLatencyHistory((prev) => [...prev.slice(-39), rounded]);
      if (sendToServer && wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({ type: "latency_sample", latency_ms: rounded })
        );
      }
      pushEvent("latency_sample", `Turn latency ${rounded} ms`, { latency_ms: rounded });
    },
    [pushEvent]
  );

  const appendTranscriptDelta = useCallback(
    (
      speaker: "user" | "agent",
      text: string,
      isFinal: boolean,
      tsMs: number,
      source: "voice" | "typed_debug" = "voice"
    ) => {
      if (!text) return;
      setTranscript((prev) => {
        const last = prev[prev.length - 1];
        if (
          last &&
          last.speaker === speaker &&
          !last.isFinal &&
          !last.interrupted &&
          source === "voice"
        ) {
          const updated = [...prev];
          const needsSpace =
            last.text.length > 0 &&
            !/\s$/.test(last.text) &&
            !/^[\s.,!?]/.test(text);
          updated[updated.length - 1] = {
            ...last,
            text: last.text + (needsSpace ? " " : "") + text,
            isFinal: isFinal || last.isFinal,
          };
          return updated;
        }
        return [
          ...prev,
          {
            id: `${tsMs}-${Math.random().toString(36).slice(2, 7)}`,
            speaker,
            text: text.trimStart(),
            isFinal,
            source,
            tsMs,
          },
        ];
      });
    },
    []
  );

  const handleServerJson = useCallback(
    (msg: Record<string, unknown>, isReplay = false) => {
      const type = String(msg.type || "unknown");
      const tsMs = Number(msg.ts_ms || Date.now());
      if (msg.call_id) {
        setCallId((prev) => prev || String(msg.call_id));
      }

      if (type === "flush_audio") {
        engineRef.current?.flushPlayback();
        return;
      }

      if (type === "status") {
        const st = String(msg.state || "live") as CallConnectionState;
        setCallState(isReplay && st === "live" ? "replaying" : st);
        setStatusDetail(String(msg.detail || st));
        pushEvent("status", `${st}: ${String(msg.detail || "")}`, msg, tsMs);
        return;
      }

      if (type === "rate_limit") {
        setRateLimitMsg(String(msg.message || "Rate limit hit — retrying..."));
        pushEvent("rate_limit", String(msg.message || "Rate limit"), msg, tsMs);
        return;
      }

      if (type === "error") {
        setCallState("error");
        setStatusDetail(String(msg.message || "Error in live session"));
        pushEvent("error", String(msg.message || "Live error"), msg, tsMs);
        return;
      }

      if (type === "transcript") {
        const speaker = msg.speaker === "user" ? "user" : "agent";
        const text = String(msg.text || "");
        const isFinal = Boolean(msg.is_final);
        const src = msg.source === "typed_debug" ? "typed_debug" : "voice";
        appendTranscriptDelta(speaker, text, isFinal, tsMs, src);
        return;
      }

      if (type === "turn_insight") {
        const insight: TurnInsight = {
          language: String(msg.language || "hinglish"),
          intent: String(msg.intent || "general_inquiry"),
          sentiment: Number(msg.sentiment ?? 0),
          confidence: Number(msg.confidence ?? 0.9),
          suggested_reply: msg.suggested_reply ? String(msg.suggested_reply) : undefined,
          next_best_action: msg.next_best_action ? String(msg.next_best_action) : undefined,
          relevant_clause: (msg.relevant_clause as RetrievalChunk) || null,
        };
        setLatestInsight(insight);
        setLanguageTimeline((prev) => [
          ...prev.slice(-19),
          { id: `${tsMs}-${Math.random()}`, language: insight.language, tsMs },
        ]);
        // Attach insight to the latest user transcript turn
        setTranscript((prev) => {
          const updated = [...prev];
          for (let i = updated.length - 1; i >= 0; i--) {
            if (updated[i].speaker === "user") {
              updated[i] = { ...updated[i], insight };
              break;
            }
          }
          return updated;
        });
        pushEvent(
          "turn_insight",
          `${insight.language} | ${insight.intent} | conf=${Math.round(insight.confidence * 100)}%`,
          msg,
          tsMs
        );
        return;
      }

      if (type === "clarification_suggestion") {
        if (msg.suggestion) {
          setClarificationMsg(String(msg.suggestion));
        }
        pushEvent("clarification", String(msg.suggestion || msg.message || ""), msg, tsMs);
        return;
      }

      if (type === "interrupted") {
        engineRef.current?.flushPlayback();
        setInterruptionCount((c) => Number(msg.interruption_count || c + 1));
        setTranscript((prev) => {
          const updated = [...prev];
          for (let i = updated.length - 1; i >= 0; i--) {
            if (updated[i].speaker === "agent") {
              updated[i] = { ...updated[i], interrupted: true, isFinal: true };
              break;
            }
          }
          return updated;
        });
        pushEvent("interrupted", "Caller interrupted agent — playback flushed", msg, tsMs);
        return;
      }

      if (type === "turn_complete") {
        setTranscript((prev) =>
          prev.map((item) => (item.isFinal ? item : { ...item, isFinal: true }))
        );
        pushEvent("turn_complete", "Agent turn complete", msg, tsMs);
        return;
      }

      if (type === "agent_first_audio") {
        if (typeof msg.latency_ms === "number" && userSpeechEndTsRef.current !== null) {
          const lat = Number(msg.latency_ms);
          userSpeechEndTsRef.current = null;
          recordLatencySample(lat, !isReplay);
        }
        pushEvent("agent_first_audio", "First agent audio chunk arrived", msg, tsMs);
        return;
      }

      if (type === "latency_sample") {
        if (isReplay && typeof msg.latency_ms === "number") {
          recordLatencySample(Number(msg.latency_ms), false);
        }
        return;
      }

      if (type === "tool_call_start") {
        const item: ToolCallItem = {
          id: String(msg.call_item_id || `${tsMs}-${msg.tool}`),
          tool: String(msg.tool || ""),
          args: (msg.args as Record<string, unknown>) || {},
          status: "running",
          tsMs,
        };
        setToolCalls((prev) => [item, ...prev]);
        pushEvent("tool_call_start", `Calling ${item.tool}`, msg, tsMs);
        return;
      }

      if (type === "tool_call_end") {
        const itemId = String(msg.call_item_id || "");
        const ok = Boolean(msg.ok);
        const durationMs = Number(msg.duration_ms || 0);
        setToolCalls((prev) =>
          prev.map((t) =>
            t.id === itemId || (t.tool === String(msg.tool) && t.status === "running")
              ? {
                  ...t,
                  status: ok ? "done" : "error",
                  durationMs,
                  result: (msg.result as Record<string, unknown>) || {},
                }
              : t
          )
        );
        pushEvent(
          "tool_call_end",
          `${String(msg.tool)} -> ${ok ? "OK" : "BLOCKED/ERR"} (${durationMs} ms)`,
          msg,
          tsMs
        );
        void refreshNotifications();
        return;
      }

      if (type === "caller_memory_updated") {
        setCallerMemory({
          customer_id: String(msg.customer_id || ""),
          customer_name: String(msg.customer_name || ""),
          policy_number: String(msg.policy_number || ""),
          dob_year: Number(msg.dob_year || 0),
          email_masked: msg.email_masked ? String(msg.email_masked) : undefined,
        });
        pushEvent(
          "caller_memory_updated",
          `Remembered ${String(msg.policy_number || "")} / DOB ${String(msg.dob_year || "")}`,
          msg,
          tsMs
        );
        return;
      }

      if (type === "retrieval") {
        const chunks = (msg.chunks as RetrievalChunk[]) || [];
        setRetrievals((prev) => [...chunks, ...prev].slice(0, 12));
        pushEvent("retrieval", `KB retrieved ${chunks.length} clause(s)`, msg, tsMs);
        return;
      }

      if (type === "confirmation_request") {
        setPendingConfirmation({
          token: String(msg.token || ""),
          action_type: String(msg.action_type || ""),
          summary: String(msg.summary || ""),
        });
        pushEvent("confirmation_request", `Pending caller YES: ${String(msg.action_type)}`, msg, tsMs);
        return;
      }

      if (type === "confirmation_cleared") {
        setPendingConfirmation(null);
        pushEvent("confirmation_cleared", "Action confirmed & persisted", msg, tsMs);
        void refreshNotifications();
        return;
      }

      if (type === "action_executed") {
        setLastExecutedAction(msg);
        pushEvent("action_executed", `Executed & notified: ${String(msg.action_type || "")}`, msg, tsMs);
        void refreshNotifications();
        return;
      }

      if (type === "email_sent") {
        pushEvent(
          "email_sent",
          `Gmail ${String(msg.document_type || "doc")} -> ${String(msg.recipient_masked || "")}`,
          msg,
          tsMs
        );
        void refreshNotifications();
        return;
      }

      if (type === "undo_completed") {
        setLastExecutedAction(null);
        pushEvent("undo_completed", `Undone: ${String(msg.undone_action || "")}`, msg, tsMs);
        void refreshNotifications();
        return;
      }

      if (type === "damage_assessment") {
        const da = msg as unknown as DamageAssessment;
        setDamageAssessments((prev) => [da, ...prev]);
        pushEvent("damage_assessment", `Vision intake: ${da.severity} (${da.parts_affected?.join(", ")})`, msg, tsMs);
        return;
      }

      if (type === "handoff") {
        setHandoffNotice(`Transferred to Human Agent (${String(msg.handoff_id || "Queued")})`);
        pushEvent("handoff", `Human handoff queued (${String(msg.handoff_id || "")})`, msg, tsMs);
        return;
      }

      if (type === "post_call_summary") {
        setPostCallSummary(msg);
        pushEvent("post_call_summary", "Post-call summary & QA score generated", msg, tsMs);
        return;
      }

      if (type === "usage_update") {
        setUsage(msg as unknown as UsageTotals);
        return;
      }

      pushEvent(type, type, msg, tsMs);
    },
    [appendTranscriptDelta, pushEvent, recordLatencySample, refreshNotifications]
  );

  const clearReplayTimers = () => {
    for (const tid of replayTimersRef.current) {
      window.clearTimeout(tid);
    }
    replayTimersRef.current = [];
  };

  const resetSessionState = useCallback(() => {
    setTranscript([]);
    setLanguageTimeline([]);
    setLatestInsight(null);
    setClarificationMsg(null);
    setToolCalls([]);
    setRetrievals([]);
    setPendingConfirmation(null);
    setCallerMemory(null);
    setLastExecutedAction(null);
    setDamageAssessments([]);
    setPostCallSummary(null);
    setEvents([]);
    setLatencyHistory([]);
    setInterruptionCount(0);
    setUsage(null);
    setMicWarning(null);
    setRateLimitMsg(null);
    setCallId(null);
    setMicPacketsSent(0);
    setAgentAudioKb(0);
    setSimulationActive(false);
    setHandoffNotice(null);
  }, []);

  const stopCall = useCallback(async () => {
    clearReplayTimers();
    if (wsRef.current) {
      try {
        if (wsRef.current.readyState === WebSocket.OPEN) {
          wsRef.current.send(JSON.stringify({ type: "end_call" }));
        }
        wsRef.current.close();
      } catch {
        // ignore
      }
      wsRef.current = null;
    }
    if (engineRef.current) {
      await engineRef.current.stop();
      engineRef.current = null;
    }
    setMicLevel(0);
    setAgentLevel(0);
    setCallState((prev) => (prev === "error" || prev === "idle" ? prev : "ended"));
    setStatusDetail("Call ended");
  }, []);

  const startCall = useCallback(
    async (
      selectedMode: "customer" | "assist" = mode,
      scenario: "inbound" | "outbound_renewal" = "inbound"
    ) => {
      await stopCall();
      resetSessionState();
      setMode(selectedMode);
      const shouldMutePlayback = selectedMode === "assist" && assistMuted;
      setCallState("connecting");
      setStatusDetail("Initializing audio & WebSocket...");

      const engine = new VoiceAudioEngine({
        onPcmChunk: (buf) => {
          if (
            !micMutedRef.current &&
            wsRef.current?.readyState === WebSocket.OPEN
          ) {
            wsRef.current.send(buf);
            setMicPacketsSent((c) => c + 1);
          }
        },
        onUserSpeechStart: () => {},
        onUserSpeechEnd: (tsMs) => {
          userSpeechEndTsRef.current = tsMs;
          if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify({ type: "user_speech_end", ts_ms: tsMs }));
          }
        },
        onMicLevel: (lvl) => setMicLevel(micMutedRef.current ? 0 : lvl),
        onAgentLevel: (lvl) => setAgentLevel(lvl),
        onFirstAudioPlayback: (tsMs) => {
          if (userSpeechEndTsRef.current !== null) {
            const lat = tsMs - userSpeechEndTsRef.current;
            userSpeechEndTsRef.current = null;
            recordLatencySample(lat);
          }
        },
        onAudioWarning: (msg) => setMicWarning(msg),
      });
      engine.setNoiseConfig(noisePreset, noiseVolume, phoneSim);
      engine.setPlaybackMuted(shouldMutePlayback);
      engineRef.current = engine;

      // Unlock playback context immediately while click gesture is active
      void engine.startPlaybackOnly();
      try {
        await engine.startMicCapture();
      } catch (err) {
        const message = err instanceof Error ? err.message : String(err);
        setMicWarning(message);
        await engine.startPlaybackOnly();
      }

      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      const wsUrl = `${proto}://${window.location.host}/ws/call?mode=${selectedMode}&scenario=${scenario}`;
      const ws = new WebSocket(wsUrl);
      ws.binaryType = "arraybuffer";
      wsRef.current = ws;

      ws.onopen = () => {
        setStatusDetail("WebSocket connected — opening Gemini Live...");
        pushEvent("ws_open", `Connected (${selectedMode} / ${scenario})`, {
          mode: selectedMode,
          scenario,
        });
        if (noiseVolume > 0) {
          ws.send(JSON.stringify({ type: "noise_update", volume: noiseVolume }));
        }
      };

      ws.onmessage = (evt: MessageEvent) => {
        if (evt.data instanceof ArrayBuffer) {
          setAgentAudioKb((kb) => Math.round((kb + evt.data.byteLength / 1024) * 10) / 10);
          engine.enqueuePcm24k(evt.data);
          return;
        }
        try {
          const msg = JSON.parse(evt.data as string) as Record<string, unknown>;
          handleServerJson(msg, false);
        } catch {
          // ignore malformed JSON
        }
      };

      ws.onerror = () => {
        setCallState("error");
        setStatusDetail("WebSocket connection error — check backend on port 8000");
        pushEvent("ws_error", "WebSocket error", {});
      };

      ws.onclose = () => {
        setCallState((prev) => (prev === "error" ? "error" : "ended"));
        pushEvent("ws_close", "WebSocket disconnected", {});
      };
    },
    [
      assistMuted,
      handleServerJson,
      mode,
      noisePreset,
      noiseVolume,
      phoneSim,
      pushEvent,
      recordLatencySample,
      resetSessionState,
      stopCall,
    ]
  );

  const startReplay = useCallback(async () => {
    await stopCall();
    resetSessionState();
    setCallState("replaying");
    setStatusDetail("Loading recorded session replay...");

    const engine = new VoiceAudioEngine({
      onPcmChunk: () => {},
      onAgentLevel: (lvl) => setAgentLevel(lvl),
    });
    await engine.startPlaybackOnly();
    engineRef.current = engine;

    const resp = await fetch("/api/replay/latest");
    const bundle = await resp.json();
    const frames = (bundle.frames || []) as {
      kind: "json" | "audio_b64";
      offset_ms: number;
      data: unknown;
    }[];

    setCallId(String(bundle.call_id || "REPLAY"));
    frames.forEach((f) => {
      const tid = window.setTimeout(() => {
        if (f.kind === "audio_b64" && typeof f.data === "string") {
          engine.enqueuePcm24k(base64ToArrayBuffer(f.data));
        } else if (f.kind === "json" && f.data && typeof f.data === "object") {
          handleServerJson(f.data as Record<string, unknown>, true);
        }
      }, Math.max(0, Number(f.offset_ms || 0)));
      replayTimersRef.current.push(tid);
    });
  }, [handleServerJson, resetSessionState, stopCall]);

  const sendTextDebug = useCallback(
    (text: string) => {
      const clean = text.trim();
      if (!clean) return;
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        pushEvent("error", "Cannot inject turn: start a live call first", {});
        return;
      }
      const now = Date.now();
      userSpeechEndTsRef.current = now;
      engineRef.current?.markExpectingFirstAudio();
      wsRef.current.send(JSON.stringify({ type: "text_input", text: clean }));
      pushEvent("text_input", `Injected turn: "${clean}"`, { text: clean }, now);
    },
    [pushEvent]
  );

  const sendDamagePhoto = useCallback(
    async (file: File) => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        setMicWarning("Start a live call before uploading a damage photo.");
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        const result = String(reader.result || "");
        wsRef.current?.send(
          JSON.stringify({
            type: "image_input",
            data: result,
            mime_type: file.type || "image/jpeg",
          })
        );
        pushEvent("image_input", `Uploaded damage photo (${file.name})`, {
          filename: file.name,
        });
      };
      reader.readAsDataURL(file);
    },
    [pushEvent]
  );

  const updateNoise = useCallback(
    (preset: NoisePreset, volume: number, sim: boolean) => {
      setNoisePreset(preset);
      setNoiseVolume(volume);
      setPhoneSim(sim);
      engineRef.current?.setNoiseConfig(preset, volume, sim);
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: "noise_update", volume }));
      }
    },
    []
  );

  const toggleAssistPlaybackMute = useCallback((muted: boolean) => {
    setAssistMuted(muted);
    engineRef.current?.setPlaybackMuted(muted);
  }, []);

  const undoLastAction = useCallback(() => {
    if (simulationActive) {
      setLastExecutedAction(null);
      handleServerJson(
        {
          type: "tool_call_end",
          tool: "undo_last_action",
          duration_ms: 12,
          ok: true,
          result: { ok: true, undone_action: "book_surveyor_slot" },
        },
        true
      );
      handleServerJson(
        {
          type: "transcript",
          speaker: "agent",
          text: "Theek hai, maine last surveyor slot booking undo kar di hai.",
          is_final: true,
        },
        true
      );
      return;
    }
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: "undo_last" }));
    pushEvent("undo_requested", "Requested undo of last action", {});
  }, [handleServerJson, pushEvent, simulationActive]);

  const transferToHuman = useCallback(
    async (reason = "Live Ops Supervisor Transfer requested") => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: "transfer_to_human", reason }));
        return;
      }
      try {
        const resp = await fetch("/api/handoffs", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            call_id: callId || "CALL-OPS-LIVE",
            customer_id: callerMemory?.customer_id || "CUST-001",
            policy_number: callerMemory?.policy_number || "BS-MOT-2025-1001",
            reason,
            urgency: "high",
          }),
        });
        if (resp.ok) {
          const data = await resp.json();
          setHandoffNotice(`Transferred to Human Agent (${data.handoff_id})`);
          pushEvent("handoff", `Manual transfer queued (${data.handoff_id})`, data);
        }
      } catch {
        // ignore
      }
    },
    [callId, callerMemory, pushEvent]
  );

  const confirmSimulatedReadback = useCallback(() => {
    if (!simulationActive) {
      sendTextDebug("Yes, please confirm this action.");
      return;
    }
    const simSteps: { delay: number; msg: Record<string, unknown> }[] = [
      {
        delay: 0,
        msg: {
          type: "transcript",
          speaker: "user",
          text: "Haan ji, confirm kar do. Saturday 11 baje theek rahega.",
          is_final: true,
          source: "typed_debug",
        },
      },
      {
        delay: 250,
        msg: {
          type: "turn_insight",
          speaker: "user",
          language: "hinglish",
          intent: "confirm_claim_and_surveyor",
          sentiment: 0.72,
          confidence: 0.96,
        },
      },
      {
        delay: 450,
        msg: {
          type: "tool_call_start",
          tool: "confirm_action",
          args: { token: "ACT-SIM2041" },
          call_item_id: "sim-confirm",
        },
      },
      {
        delay: 680,
        msg: {
          type: "tool_call_end",
          tool: "confirm_action",
          duration_ms: 140,
          ok: true,
          call_item_id: "sim-confirm",
          result: {
            ok: true,
            claim_id: "CLM-2041",
            status: "registered",
            sms_sent_mock: true,
          },
        },
      },
      {
        delay: 720,
        msg: { type: "confirmation_cleared", result: { claim_id: "CLM-2041" } },
      },
      {
        delay: 950,
        msg: {
          type: "tool_call_end",
          tool: "book_surveyor_slot",
          duration_ms: 210,
          ok: true,
          call_item_id: "sim-surv",
          result: {
            ok: true,
            slot_id: "SLOT-AHM-SAT-1100",
            surveyor_name: "Vikram Solanki",
            slot_window: "Saturday, 11:00 AM",
          },
        },
      },
      {
        delay: 1120,
        msg: {
          type: "action_executed",
          action_type: "create_claim + book_surveyor_slot",
          sms_sent_mock: true,
        },
      },
      {
        delay: 1200,
        msg: { type: "latency_sample", latency_ms: 780 },
      },
      {
        delay: 1320,
        msg: {
          type: "transcript",
          speaker: "agent",
          text: "Claim CLM-2041 register ho gaya hai aur surveyor Vikram Solanki ka slot Saturday subah 11:00 AM book kar diya gaya hai. SMS aur Gmail confirmation bhej diya gaya hai.",
          is_final: true,
        },
      },
      {
        delay: 1450,
        msg: {
          type: "status",
          state: "ended",
          detail: "Simulation complete — Claim CLM-2041 & Surveyor booked",
        },
      },
    ];
    simSteps.forEach((step) => {
      const tid = window.setTimeout(() => handleServerJson(step.msg, true), step.delay);
      replayTimersRef.current.push(tid);
    });
  }, [handleServerJson, sendTextDebug, simulationActive]);

  const startAccidentSimulation = useCallback(async () => {
    await stopCall();
    resetSessionState();
    setSimulationActive(true);
    setCallState("replaying");
    setCallId("CALL-OPS-2041");
    setStatusDetail("Interactive Hinglish Accident Simulation running...");

    const simFrames: { delay: number; msg: Record<string, unknown> }[] = [
      {
        delay: 120,
        msg: {
          type: "transcript",
          speaker: "user",
          text: "Kal gaadi ka accident ho gaya, claim kaise karu?",
          is_final: true,
        },
      },
      {
        delay: 350,
        msg: {
          type: "turn_insight",
          speaker: "user",
          language: "hinglish",
          intent: "claim_fnol",
          sentiment: -0.45,
          confidence: 0.91,
          suggested_reply: "Acknowledge calmly in Hinglish and ask for policy number.",
          next_best_action: "verify_customer",
        },
      },
      {
        delay: 600,
        msg: { type: "latency_sample", latency_ms: 800 },
      },
      {
        delay: 750,
        msg: {
          type: "transcript",
          speaker: "agent",
          text: "Chinta mat kijiye, main abhi claim register karti hoon. Policy number bataiye.",
          is_final: true,
        },
      },
      {
        delay: 1850,
        msg: {
          type: "transcript",
          speaker: "user",
          text: "GJ05... nahi ruko, pehle wali policy.",
          is_final: true,
        },
      },
      {
        delay: 2100,
        msg: {
          type: "turn_insight",
          speaker: "user",
          language: "hinglish",
          intent: "policy_verification_correction",
          sentiment: 0.1,
          confidence: 0.94,
          suggested_reply: "Verify policy MOT-4471 (BS-MOT-2025-1001) and retrieve Clause 4.2.",
          next_best_action: "search_knowledge",
        },
      },
      {
        delay: 2350,
        msg: {
          type: "tool_call_start",
          tool: "verify_customer",
          args: { policy_number: "MOT-4471", dob_year: "***" },
          call_item_id: "sim-ver",
        },
      },
      {
        delay: 2650,
        msg: {
          type: "tool_call_end",
          tool: "verify_customer",
          duration_ms: 400,
          ok: true,
          call_item_id: "sim-ver",
          result: { ok: true, verified: true, policy_number: "MOT-4471" },
        },
      },
      {
        delay: 2700,
        msg: {
          type: "caller_memory_updated",
          customer_id: "CUST-001",
          customer_name: "Rameshbhai Patel",
          policy_number: "MOT-4471 (BS-MOT-2025-1001)",
          dob_year: 1982,
          email_masked: "ra****@example.com",
        },
      },
      {
        delay: 2900,
        msg: {
          type: "tool_call_end",
          tool: "search_knowledge",
          duration_ms: 180,
          ok: true,
          call_item_id: "sim-rag",
          result: { ok: true },
        },
      },
      {
        delay: 2950,
        msg: {
          type: "retrieval",
          query: "motor own-damage accident claim",
          chunks: [
            {
              doc_id: "DOC-MOT-OD-01",
              clause: "Clause 4.2 (MOT-OD-01)",
              title: "Motor Own-Damage Coverage",
              text: "Section 1 (Own Damage) covers accidental external damage to the insured vehicle caused by road collision, overturning, flood, or inundation up to Insured Declared Value (IDV).",
              score: 0.94,
              source_language: "en",
            },
          ],
        },
      },
      {
        delay: 3250,
        msg: {
          type: "tool_call_end",
          tool: "propose_action",
          duration_ms: 120,
          ok: true,
          call_item_id: "sim-prop",
          result: { ok: true, token: "ACT-SIM2041", claim_draft: "CLM-2041" },
        },
      },
      {
        delay: 3300,
        msg: {
          type: "confirmation_request",
          token: "ACT-SIM2041",
          action_type: "create_claim + book_surveyor_slot",
          summary:
            "Create claim draft CLM-2041 on Policy MOT-4471 and book surveyor Vikram Solanki for Saturday, 11:00 AM.",
        },
      },
      {
        delay: 3500,
        msg: { type: "latency_sample", latency_ms: 800 },
      },
      {
        delay: 3600,
        msg: {
          type: "transcript",
          speaker: "agent",
          text: "Samajh gayi. Policy MOT-4471 mili hai aur Motor own-damage Clause 4.2 ke tahat cover hai. Claim draft CLM-2041 taiyar hai—surveyor Saturday 11 baje bhej dun? Confirm karein.",
          is_final: true,
        },
      },
    ];

    simFrames.forEach((f) => {
      const tid = window.setTimeout(() => handleServerJson(f.msg, true), f.delay);
      replayTimersRef.current.push(tid);
    });
  }, [handleServerJson, resetSessionState, stopCall]);

  // Warn if browser tab gets backgrounded during an active call
  useEffect(() => {
    const onVis = () => {
      if (
        document.visibilityState === "hidden" &&
        (callState === "live" || callState === "reconnecting")
      ) {
        pushEvent(
          "tab_hidden",
          "Browser tab hidden; audio worklet remains active",
          {}
        );
      }
    };
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, [callState, pushEvent]);

  useEffect(() => {
    return () => {
      void stopCall();
    };
  }, [stopCall]);

  const latencyStats = useMemo(() => {
    const latest =
      latencyHistory.length > 0 ? latencyHistory[latencyHistory.length - 1] : null;
    const sorted = [...latencyHistory].sort((a, b) => a - b);
    return {
      latest,
      p50: percentile(sorted, 0.5),
      p95: percentile(sorted, 0.95),
      samples: latencyHistory,
    };
  }, [latencyHistory]);

  return {
    callState,
    statusDetail,
    mode,
    setMode,
    callId,
    micWarning,
    rateLimitMsg,
    setRateLimitMsg,
    micMuted,
    setMicMuted,
    assistMuted,
    toggleAssistPlaybackMute,
    noisePreset,
    noiseVolume,
    phoneSim,
    updateNoise,
    micLevel,
    agentLevel,
    micPacketsSent,
    agentAudioKb,
    transcript,
    languageTimeline,
    latestInsight,
    clarificationMsg,
    toolCalls,
    retrievals,
    pendingConfirmation,
    callerMemory,
    lastExecutedAction,
    damageAssessments,
    postCallSummary,
    smsList,
    emailList,
    events,
    latencyStats,
    interruptionCount,
    usage,
    startCall,
    stopCall,
    startReplay,
    startAccidentSimulation,
    confirmSimulatedReadback,
    transferToHuman,
    simulationActive,
    handoffNotice,
    sendTextDebug,
    sendDamagePhoto,
    undoLastAction,
  };
}
