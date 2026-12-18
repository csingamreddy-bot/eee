import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Google Maps AI — Intelligent Agent-Based Travel & Road Trip Planner",
  description:
    "AI-powered multi-agent road trip planning with Google ADK, Google Maps MCP, interactive route mapping, cost estimation, and conversational itinerary editing.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="font-sans antialiased bg-carto-grid selection:bg-brand-500/30 selection:text-white">
        {children}
      </body>
    </html>
  );
}
