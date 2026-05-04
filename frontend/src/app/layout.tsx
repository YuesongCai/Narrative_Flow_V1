import "./globals.css";
import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "NarrativeFlow",
  description: "Narrative-driven investment intelligence.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-bg text-text font-sans">
        <header className="border-b border-border sticky top-0 bg-bg/80 backdrop-blur z-10">
          <div className="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
            <Link href="/" className="font-semibold tracking-tight text-lg">
              <span className="text-accent">●</span> NarrativeFlow
            </Link>
            <nav className="text-sm flex gap-5 text-textMuted">
              <Link href="/" className="hover:text-text">Discover</Link>
              <Link href="/board" className="hover:text-text">My Board</Link>
              <Link href="/feed" className="hover:text-text">Feed</Link>
            </nav>
          </div>
        </header>
        <main className="max-w-5xl mx-auto px-4 py-6">{children}</main>
        <footer className="max-w-5xl mx-auto px-4 py-10 text-xs text-textMuted">
          NarrativeFlow · For information synthesis only — not investment advice.
        </footer>
      </body>
    </html>
  );
}
