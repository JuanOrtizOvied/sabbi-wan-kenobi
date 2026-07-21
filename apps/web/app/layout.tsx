import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Chat Assistant",
  description: "A conversational assistant built with LangGraph and assistant-ui.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  // NOTE: AuthProvider wiring is added in slice 8 (chat-frontend auth/login,
  // T24-T26) once components/auth/AuthProvider.tsx exists. Wrapping children
  // with it here would break the build with an unresolved import.
  return (
    <html lang="en" className={inter.variable}>
      <body>{children}</body>
    </html>
  );
}
