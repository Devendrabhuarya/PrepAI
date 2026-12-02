import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PrepPilot AI — Interview Practice",
  description: "An adaptive technical interview coach powered by RAG and LangGraph.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
