import "./globals.css";

export const metadata = { title: "QueryPilot" };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
