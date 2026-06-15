import type { Metadata } from "next";
import { Manrope } from "next/font/google";
import "./globals.css";

const manrope = Manrope({
  subsets: ["latin"],
  variable: "--font-manrope",
});

export const metadata: Metadata = {
  title: "MRL Travel IA — Extração Inteligente",
  description:
    "Plataforma interna da MRL Travel para extração de dados e geração de mensagens comerciais para WhatsApp a partir de orçamentos e cartões de embarque.",
  keywords: [
    "MRL Travel",
    "extração",
    "viagens",
    "WhatsApp",
    "orçamentos",
    "check-in",
    "OCR",
  ],
  robots: "noindex, nofollow",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className={`${manrope.variable} bg-[#07111F] text-slate-100 antialiased`}>
        {children}
      </body>
    </html>
  );
}
