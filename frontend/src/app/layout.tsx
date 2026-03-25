import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Headnote AI",
  description: "A modern legal AI document processing system.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-white text-slate-900">{children}</body>
    </html>
  );
}