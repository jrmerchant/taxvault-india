"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

type Suite = {
  sample_data_dir: string;
  files: Record<string, string>;
  notes: string;
};

export default function SampleDataPage() {
  const [suite, setSuite] = useState<Suite | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/sample-data/suite")
      .then((r) => r.json())
      .then(setSuite)
      .catch(() => setError("Could not reach /api/sample-data/suite"));
  }, []);

  return (
    <div className="max-w-2xl space-y-4 rounded-lg border border-slate-200 bg-white p-6">
      <h1 className="text-xl font-semibold">Sample Data Suite</h1>
      <p className="text-sm text-slate-600">
        Synthetic, anonymized files inside the repository&apos;s <code>sample_data/</code> folder for local testing.
      </p>

      {error && <p className="text-sm text-red-600">{error}</p>}
      {suite && (
        <>
          <ul className="divide-y divide-slate-200 rounded border border-slate-200 text-sm">
            {Object.entries(suite.files).map(([key, path]) => (
              <li key={key} className="flex items-center justify-between px-4 py-2.5">
                <span className="font-medium text-slate-800">{key}</span>
                <code className="text-xs text-slate-500">{path}</code>
              </li>
            ))}
          </ul>
          <p className="text-xs text-slate-500">{suite.notes}</p>
          <Link
            href="/upload"
            className="inline-block rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
          >
            Go to Upload
          </Link>
        </>
      )}
    </div>
  );
}
