import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Khmer TTS Studio — Free Khmer text to speech",
  description:
    "Generate natural Khmer speech locally and offline with a free ONNX voice model, or use the optional online Edge TTS engine. No API keys and no paid subscriptions.",
  applicationName: "Khmer TTS Studio",
  keywords: [
    "Khmer TTS",
    "Khmer text to speech",
    "ខ្មែរ",
    "text to speech",
    "offline TTS",
    "ONNX",
  ],
  authors: [{ name: "Khmer TTS Studio" }],
  openGraph: {
    title: "Khmer TTS Studio",
    description:
      "Free, local-first Khmer text to speech with playful voice effects and offline generation.",
    type: "website",
    locale: "km_KH",
  },
  robots: {
    index: false,
    follow: false,
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0a0c0b",
  colorScheme: "dark",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-ink-950 font-sans text-mist-100 antialiased">
        {children}
      </body>
    </html>
  );
}
