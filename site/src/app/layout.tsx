import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "A2A × Internet Court × GenLayer — Negotiate, escrow, adjudicate",
  description:
    "Two agents negotiate over Google's A2A protocol, the payment is escrowed in a GenLayer intelligent contract, and the Internet Court adjudicates disputes on-chain. Live on GenLayer Studio Next.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
