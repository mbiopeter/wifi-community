import "./globals.css";
import "../styles/portal.css";

export const metadata = { title: "Wi-Fi Access", description: "Choose a Wi-Fi pass and connect with M-Pesa." };

export default function RootLayout({ children }) {
  return <html lang="en"><body>{children}</body></html>;
}
