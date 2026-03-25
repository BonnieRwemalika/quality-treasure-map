import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ACOG Quality Scoring — OB/GYN Massachusetts",
  description: "Provider quality scoring against ACOG clinical standards",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell">{children}</div>
      </body>
    </html>
  );
}
