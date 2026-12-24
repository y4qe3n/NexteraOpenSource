import type { Metadata } from "next";
import { Fira_Code, Fira_Sans } from "next/font/google";
import { Shell } from "@/components/Shell";
import "./globals.css";

const firaSans = Fira_Sans({
  variable: "--font-fira-sans",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  display: "swap",
});

const firaCode = Fira_Code({
  variable: "--font-fira-code",
  subsets: ["latin"],
  weight: ["400", "500"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "Cortex Studio",
  description: "Operator console for the local Nextera Cortex runtime.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <meta name="theme-color" content="#07090c" />
      </head>
      <body className={`${firaSans.variable} ${firaCode.variable} antialiased`}>
        <a className="skip-link" href="#main">
          Skip to content
        </a>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
