import type { Metadata } from "next";
import Link from "next/link";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/source-serif-4/wght-italic.css";
import "./globals.css";
import { Brand, Header } from "@/components/header";
import { ThemeProvider } from "@/components/theme-provider";
import { LocalApp } from "@/components/local-app";

export const metadata: Metadata = {
  title: { default: "JobFinder Global — Find your next opportunity", template: "%s | JobFinder Global" },
  description: "Search reviewed jobs by company, location and work mode across India and worldwide.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <ThemeProvider>
      <body>
        <a className="skip" href="#main">
          Skip to content
        </a>
        <Header />
        <main id="main">{children}</main>
        <footer>
          <div className="wrap flex flex-wrap justify-between items-center gap-6">
            <Brand />
            <div className="flex flex-wrap gap-x-6 gap-y-3">
              <Link href="/jobs">All jobs</Link>
              <Link href="/companies">Companies</Link>
              <Link href="/about">About</Link>
              <Link href="/contact">Contact</Link>
              <Link href="/account">My career</Link>
              <Link href="/guides">Career guides</Link>
              <Link href="/admin">Local admin</Link><LocalApp />
            </div>
          </div>
        </footer>
      </body>
    </ThemeProvider>
  );
}
