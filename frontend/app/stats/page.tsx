
"use client";

import Link from "next/link";
import { useState } from "react";

type DailyClick = {
  date: string;
  clicks: number;
};

export default function StatsPage() {
  const [code, setCode] = useState("");
  const [stats, setStats] = useState<DailyClick[] | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function fetchStats(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setStats(null);
    setLoading(true);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL;

      if (!apiUrl) {
        throw new Error("API URL is not configured.");
      }

      const response = await fetch(
        `${apiUrl}/stats/${encodeURIComponent(code.trim())}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to fetch statistics."
        );
      }

      setStats(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }

  const totalClicks =
    stats?.reduce((sum, item) => sum + item.clicks, 0) ?? 0;

  const maxClicks = Math.max(
    1,
    ...(stats?.map((item) => item.clicks) ?? [])
  );

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-12 sm:px-6 sm:py-16">
      <div className="mx-auto max-w-3xl">
        <Link
          href="/"
          className="text-sm font-semibold text-blue-600 hover:text-blue-800"
        >
          ← Back to URL Shortener
        </Link>

        <header className="mb-8 mt-6">
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
            Link Analytics
          </h1>
          <p className="mt-3 text-slate-600">
            Track daily clicks on your shortened URLs.
          </p>
        </header>

        <form
          onSubmit={fetchStats}
          className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row"
        >
          <input
            type="text"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="Enter short code, e.g. aB123"
            required
            className="min-w-0 flex-1 rounded-xl border border-slate-300 px-4 py-3 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
          />

          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? "Loading..." : "View Statistics"}
          </button>
        </form>

        {error && (
          <p
            role="alert"
            className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
          >
            {error}
          </p>
        )}

        {stats !== null && (
          <section className="mt-6 space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <p className="text-sm font-medium text-slate-500">
                Total recorded clicks
              </p>
              <p className="mt-2 text-4xl font-extrabold text-blue-600">
                {totalClicks.toLocaleString()}
              </p>
              <p className="mt-2 text-sm text-slate-500">
                Short code: {code.trim()}
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <h2 className="text-lg font-bold text-slate-900">
                Clicks per day
              </h2>

              {stats.length === 0 ? (
                <p className="mt-5 text-sm text-slate-500">
                  No clicks recorded yet. Open your shortened URL
                  and check again.
                </p>
              ) : (
                <div className="mt-6 space-y-5">
                  {stats.map((item) => (
                    <div key={item.date}>
                      <div className="mb-2 flex justify-between gap-4 text-sm">
                        <span className="text-slate-600">
                          {item.date}
                        </span>
                        <span className="font-semibold text-slate-900">
                          {item.clicks} clicks
                        </span>
                      </div>

                      <div className="h-3 overflow-hidden rounded-full bg-slate-100">
                        <div
                          className="h-full rounded-full bg-blue-600 transition-all duration-500"
                          style={{
                            width: `${(item.clicks / maxClicks) * 100}%`,
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}
