import type { Metadata } from 'next';
import './globals.css';
import './extra.css';

export const metadata: Metadata = {
  title: 'PreKaur AI | Safety. Intelligence. Freedom.',
  description: 'A social platform exploring AI-assisted content moderation and healthier feeds.',
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
