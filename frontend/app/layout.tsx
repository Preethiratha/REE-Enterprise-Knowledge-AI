import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "REE Enterprise Knowledge AI",
  description:
    "Intelligent Search. Connected Knowledge. Trusted Answers. (Assignment AI-03)",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">{children}</body>
    </html>
  );
}
