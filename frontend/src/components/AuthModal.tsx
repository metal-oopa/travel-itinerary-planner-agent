"use client";

import { useState } from "react";

interface AuthModalProps {
  apiBase: string;
  onSuccess: (token: string) => void;
  onClose?: () => void;
}

export function AuthModal({ apiBase, onSuccess, onClose }: AuthModalProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [geminiKey, setGeminiKey] = useState("");
  const [serpApiKey, setSerpApiKey] = useState("");
  const [tavilyKey, setTavilyKey] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (geminiKey || serpApiKey || tavilyKey) {
        localStorage.setItem(
          "vg_byok",
          JSON.stringify({
            gemini: geminiKey.trim(),
            serpapi: serpApiKey.trim(),
            tavily: tavilyKey.trim(),
          })
        );
      }
      const endpoint =
        mode === "login" ? "/api/auth/login" : "/api/auth/register";
      const payload =
        mode === "login" ? { email, password } : { email, username, password };
      const res = await fetch(`${apiBase}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Authentication failed");
      }
      onSuccess(data.access_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
      <div className="w-full max-w-md rounded-2xl border border-stone-200 bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-900">
            {mode === "login" ? "Sign in to VoyageGraph" : "Create Account"}
          </h2>
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              className="text-sm text-stone-500 hover:text-stone-800"
            >
              Close
            </button>
          )}
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">
              Email
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-teal-700 focus:outline-none"
              placeholder="traveler@example.com"
            />
          </div>

          {mode === "register" && (
            <div>
              <label className="mb-1 block text-xs font-medium text-stone-600">
                Username
              </label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-teal-700 focus:outline-none"
                placeholder="alex"
              />
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium text-stone-600">
              Password
            </label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-teal-700 focus:outline-none"
              placeholder="At least 6 characters"
            />
          </div>

          <details className="rounded-lg border border-stone-200 bg-stone-50 px-3 py-2 text-xs">
            <summary className="cursor-pointer font-medium text-stone-700">
              Optional: Bring Your Own API Keys (BYOK)
            </summary>
            <div className="mt-2 space-y-2">
              <input
                type="password"
                value={geminiKey}
                onChange={(e) => setGeminiKey(e.target.value)}
                placeholder="Gemini API Key (bypasses daily cap)"
                className="w-full rounded border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
              />
              <input
                type="password"
                value={serpApiKey}
                onChange={(e) => setSerpApiKey(e.target.value)}
                placeholder="SerpApi Key (live flights/hotels)"
                className="w-full rounded border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
              />
              <input
                type="password"
                value={tavilyKey}
                onChange={(e) => setTavilyKey(e.target.value)}
                placeholder="Tavily Key (web search)"
                className="w-full rounded border border-stone-300 bg-white px-2.5 py-1.5 text-xs"
              />
            </div>
          </details>

          {error && (
            <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-teal-800 py-2.5 text-sm font-medium text-white transition hover:bg-teal-900 disabled:opacity-50"
          >
            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Sign In"
                : "Create Account"}
          </button>
        </form>

        <div className="mt-4 text-center text-xs text-stone-600">
          {mode === "login" ? (
            <>
              Need an account?{" "}
              <button
                type="button"
                onClick={() => setMode("register")}
                className="font-medium text-teal-800 hover:underline"
              >
                Register
              </button>
            </>
          ) : (
            <>
              Already have an account?{" "}
              <button
                type="button"
                onClick={() => setMode("login")}
                className="font-medium text-teal-800 hover:underline"
              >
                Sign In
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
