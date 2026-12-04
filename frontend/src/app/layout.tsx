import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "VoyageGraph — Agentic AI Travel Planner",
  description:
    "Multi-stop, weather-aware, budget-verified AI travel planning workspace.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
