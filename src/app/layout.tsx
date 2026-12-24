import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MolaCalc — Engenharia de Molas (EN 13906 / DIN 2095)",
  description:
    "Cálculo, análise, desenho técnico cotado e otimização de molas industriais para ambientes de óleo e vapor.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen bg-[#e8f0f8] text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
        {children}
      </body>
    </html>
  );
}
