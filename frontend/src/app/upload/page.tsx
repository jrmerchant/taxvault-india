"use client";

import { useState } from "react";

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [pan, setPan] = useState("");
  const [dob, setDob] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setResult(null);
    setError(null);

    try {
      const form = new FormData();
      form.append("file", file);
      if (pan.trim()) form.append("pan", pan.trim().toUpperCase());
      if (dob.trim()) form.append("dob", dob.trim());

      const res = await fetch("/api/documents/upload", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Upload failed");
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-xl space-y-4 rounded-lg border border-slate-200 bg-white p-6">
      <h1 className="text-xl font-semibold">Upload Tax Document</h1>
      <p className="text-sm text-slate-600">
        Supported: Form 16 PDF, Salary Slip PDF/CSV, AIS JSON, Form 26AS, Bank CSV/XLSX, Crypto CSV, Deductions JSON.
      </p>

      <form onSubmit={onSubmit} className="space-y-4">
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">Document File</label>
          <input
            type="file"
            accept=".pdf,.csv,.json,.xlsx,.xls"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="w-full rounded border border-slate-300 p-2 text-sm"
            required
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">PAN (optional, for locked PDFs)</label>
          <input
            type="text"
            value={pan}
            onChange={(e) => setPan(e.target.value)}
            placeholder="ABCDE1234F"
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm uppercase"
            maxLength={10}
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-600">DOB (optional, DDMMYYYY for locked Form 16 / 26AS PDFs)</label>
          <input
            type="text"
            value={dob}
            onChange={(e) => setDob(e.target.value)}
            placeholder="25121990"
            className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
            maxLength={10}
          />
        </div>
        <button
          type="submit"
          disabled={!file || loading}
          className="rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
        >
          {loading ? "Parsing..." : "Upload & Parse"}
        </button>
      </form>

      {error && <p className="rounded bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {result && (
        <pre className="overflow-auto rounded bg-emerald-50 p-3 text-xs text-emerald-900">
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </div>
  );
}
