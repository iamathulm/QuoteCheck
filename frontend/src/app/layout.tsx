import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "QuoteCheck",
  description: "AI underwriting assistant for auto insurance quotes",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
