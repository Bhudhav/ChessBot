import type React from "react"
import type { Metadata, Viewport } from "next"
import "./globals.css"

export const metadata: Metadata = {
  title: "Timelines — The moves that never happened",
  description: "Replay a world championship chess match and explore engine-verified alternative histories.",
}

export const viewport: Viewport = {
  themeColor: "#f4f3ec",
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" className="bg-background"><body>{children}</body></html>
}
