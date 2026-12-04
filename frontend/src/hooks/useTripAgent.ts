"use client";

import { useCallback, useEffect, useState } from "react";
import type {
  InterruptPayload,
  SavedTripSummary,
  TripPreferences,
  TripState,
  UserProfile,
} from "@/types/trip";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

function getByokHeaders(): Record<string, string> {
  try {
    const raw = localStorage.getItem("vg_byok");
    if (!raw) return {};
    const parsed = JSON.parse(raw) as Record<string, string>;
    const headers: Record<string, string> = {};
    if (parsed.gemini) headers["X-Gemini-Key"] = parsed.gemini;
    if (parsed.serpapi) headers["X-SerpApi-Key"] = parsed.serpapi;
    if (parsed.tavily) headers["X-Tavily-Key"] = parsed.tavily;
    return headers;
  } catch {
    return {};
  }
}

export function useTripAgent() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [serverReady, setServerReady] = useState<boolean>(false);
  const [trips, setTrips] = useState<SavedTripSummary[]>([]);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [tripState, setTripState] = useState<TripState>({});
  const [activeNode, setActiveNode] = useState<string | null>(null);
  const [completedNodes, setCompletedNodes] = useState<string[]>([]);
  const [interrupt, setInterrupt] = useState<InterruptPayload | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const saved = localStorage.getItem("vg_token");
    if (saved) setToken(saved);
  }, []);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((res) => setServerReady(res.ok))
      .catch(() => setServerReady(false));
  }, []);

  const fetchTrips = useCallback(async (authToken: string) => {
    try {
      const res = await fetch(`${API_BASE}/api/trips`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (res.ok) {
        setTrips(await res.json());
      }
    } catch {
      // Ignore transient load error
    }
  }, []);

  useEffect(() => {
    if (!token) {
      setUser(null);
      setTrips([]);
      return;
    }
    fetch(`${API_BASE}/api/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((u) => {
        if (u) {
          setUser(u);
          fetchTrips(token);
        } else {
          localStorage.removeItem("vg_token");
          setToken(null);
        }
      })
      .catch(() => {});
  }, [token, fetchTrips]);

  const consumeSSE = useCallback(async (res: Response) => {
    if (!res.ok || !res.body) {
      const text = await res.text();
      throw new Error(text || `Request failed (${res.status})`);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split("\n\n");
      buffer = frames.pop() ?? "";

      for (const frame of frames) {
        const lines = frame.split("\n");
        let eventName = "message";
        let dataStr = "";
        for (const line of lines) {
          if (line.startsWith("event:")) eventName = line.slice(6).trim();
          if (line.startsWith("data:")) dataStr += line.slice(5).trim();
        }
        if (!dataStr) continue;
        const data = JSON.parse(dataStr);

        if (eventName === "node_completed") {
          setActiveNode(data.node);
          setCompletedNodes((prev) =>
            prev.includes(data.node) ? prev : [...prev, data.node]
          );
        } else if (eventName === "state_update") {
          setTripState((prev) => ({ ...prev, ...data }));
        } else if (eventName === "interrupt") {
          setInterrupt(data as InterruptPayload);
        } else if (eventName === "done") {
          if (data?.state) setTripState(data.state as TripState);
          setActiveNode(null);
        } else if (eventName === "error") {
          setError(data?.detail || "Agent error");
        }
      }
    }
  }, []);

  const startTrip = useCallback(
    async (prompt: string, preferences?: Partial<TripPreferences>) => {
      if (!token) return;
      const newThreadId = crypto.randomUUID();
      setThreadId(newThreadId);
      setTripState({});
      setInterrupt(null);
      setCompletedNodes([]);
      setError(null);
      setIsStreaming(true);

      try {
        const res = await fetch(`${API_BASE}/api/trips/start`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            ...getByokHeaders(),
          },
          body: JSON.stringify({ thread_id: newThreadId, prompt, preferences }),
        });
        await consumeSSE(res);
        await fetchTrips(token);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to start trip");
      } finally {
        setIsStreaming(false);
      }
    },
    [token, consumeSSE, fetchTrips]
  );

  const resumeTrip = useCallback(
    async (resumePayload: Record<string, unknown>) => {
      if (!token || !threadId) return;
      setInterrupt(null);
      setError(null);
      setIsStreaming(true);

      try {
        const res = await fetch(`${API_BASE}/api/trips/${threadId}/resume`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ resume_payload: resumePayload }),
        });
        await consumeSSE(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to resume trip");
      } finally {
        setIsStreaming(false);
      }
    },
    [token, threadId, consumeSSE]
  );

  const sendRefinement = useCallback(
    async (message: string) => {
      if (!token || !threadId) return;
      setError(null);
      setIsStreaming(true);
      try {
        const res = await fetch(`${API_BASE}/api/trips/${threadId}/message`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            ...getByokHeaders(),
          },
          body: JSON.stringify({ message }),
        });
        await consumeSSE(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Refinement failed");
      } finally {
        setIsStreaming(false);
      }
    },
    [token, threadId, consumeSSE]
  );

  const loadTrip = useCallback(
    async (id: string) => {
      if (!token) return;
      setThreadId(id);
      setError(null);
      try {
        const res = await fetch(`${API_BASE}/api/trips/${id}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) {
          const data = await res.json();
          setTripState(data.state || {});
          setInterrupt(data.interrupt || null);
        }
      } catch {
        setError("Could not load saved trip");
      }
    },
    [token]
  );

  const saveToken = useCallback((nextToken: string | null) => {
    if (nextToken) {
      localStorage.setItem("vg_token", nextToken);
    } else {
      localStorage.removeItem("vg_token");
    }
    setToken(nextToken);
  }, []);

  return {
    apiBase: API_BASE,
    token,
    user,
    serverReady,
    trips,
    threadId,
    tripState,
    activeNode,
    completedNodes,
    interrupt,
    isStreaming,
    error,
    saveToken,
    startTrip,
    resumeTrip,
    sendRefinement,
    loadTrip,
  };
}
