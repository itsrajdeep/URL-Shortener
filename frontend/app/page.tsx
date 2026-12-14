
"use client";

import Link from "next/link";
import { useState } from "react";

export default function Home() {
  const [url, setUrl] = useState("");
  const [shortUrl, setShortUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  async function handleSubmit(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setError("");
    setShortUrl("");
    setCopied(false);
    setLoading(true);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL;

      if (!apiUrl) {
        throw new Error("API URL is not configured.");
      }

      const response = await fetch(`${apiUrl}/shorten`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ url }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to shorten URL");
      }

      const result =
        data.short_url ??
        data.short_code ??
        data.shortened_url ??
        "";

      if (!result) {
        throw new Error(
          "The API response did not contain a short URL."
        );
      }

      setShortUrl(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong"
      );
    } finally {
      setLoading(false);
    }
  }

  async function copyUrl() {
    try {
      await navigator.clipboard.writeText(shortUrl);
      setCopied(true);
      setError("");
    } catch {
      setError("Unable to copy URL. Please copy it manually.");
      setCopied(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-12 sm:px-6 sm:py-20">
      <div className="mx-auto w-full max-w-2xl">
        <header className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600 text-2xl font-bold text-white shadow-lg shadow-blue-200">
            U
          </div>

          <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
            URL Shortener
          </h1>

          <p className="mx-auto mt-4 max-w-md text-sm leading-6 text-slate-600 sm:text-base">
            Turn long URLs into short, shareable links and
            track their performance.
          </p>
        </header>

        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xl shadow-slate-200/60 sm:p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            <label
              htmlFor="url"
              className="block text-sm font-semibold text-slate-700"
            >
              Enter your long URL
            </label>

            <input
              id="url"
              type="url"
              required
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com/long-url"
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3.5 text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
            />

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-blue-600 px-5 py-3.5 font-semibold text-white shadow-sm transition hover:bg-blue-700 focus:outline-none focus:ring-4 focus:ring-blue-200 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? "Shortening..." : "Shorten URL →"}
            </button>
          </form>

          {error && (
            <p
              role="alert"
              className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"
            >
              {error}
            </p>
          )}

          {shortUrl && (
            <div className="mt-6 rounded-xl border border-blue-100 bg-blue-50/70 p-4 sm:p-5">
              <p className="mb-3 text-sm font-semibold text-slate-700">
                Your shortened URL is ready!
              </p>

              <a
                href={shortUrl.startsWith("http")
                  ? shortUrl
                  : `${process.env.NEXT_PUBLIC_API_URL}/${shortUrl}`}
                target="_blank"
                rel="noopener noreferrer"
                className="block break-all rounded-lg border border-blue-100 bg-white p-3 text-sm font-medium text-blue-700 hover:text-blue-900"
              >
                {shortUrl}
              </a>

              <button
                type="button"
                onClick={copyUrl}
                className="mt-3 w-full rounded-lg bg-slate-900 px-4 py-3 font-semibold text-white transition hover:bg-slate-700 focus:outline-none focus:ring-4 focus:ring-slate-300 sm:w-auto"
              >
                {copied ? "✓ Copied!" : "Copy URL"}
              </button>
            </div>
          )}
        </section>

        <footer className="mt-6 flex flex-wrap justify-center gap-5 text-sm">
          <Link
            href="/stats"
            className="font-medium text-blue-700 hover:text-blue-900"
          >
            View link statistics →
          </Link>
        </footer>

        <p className="mt-8 text-center text-xs text-slate-400">
          Simple links. Useful insights.
        </p>
      </div>
    </main>
  );
}
