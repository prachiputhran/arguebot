import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "ArgueBot — Think beyond the argument", description: "Evidence-aware argument analysis with PRO and CON reasoning." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
