import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "TaxVault India — TY 2026-27",
  description: "Local-first Indian Income Tax filing workbench (TY 2026-27)",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
            <Link href="/" className="text-lg font-bold tracking-tight text-slate-900">
              TaxVault India <span className="text-xs font-normal text-slate-500">TY 2026-27</span>
            </Link>
            <nav className="flex items-center gap-5 text-sm font-medium text-slate-600">
              <Link href="/" className="hover:text-slate-900">Dashboard</Link>
              <Link href="/upload" className="hover:text-slate-900">Upload</Link>
              <Link href="/sample_data" className="hover:text-slate-900">Sample Data</Link>
              <a
                href="http://localhost:8008/docs"
                target="_blank"
                rel="noreferrer"
                className="rounded border border-slate-300 px-2.5 py-1 text-xs hover:bg-slate-50"
              >
                API Docs
              </a>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-5xl px-4 py-6">{children}</main>
      </body>
    </html>
  );
}
