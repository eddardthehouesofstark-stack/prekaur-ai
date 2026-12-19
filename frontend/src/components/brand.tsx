import Link from 'next/link';

export function Mark({ size = 34 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 40 44" fill="none" aria-hidden="true">
    <path d="M20 2 36 8v12c0 10-7 17-16 22C11 37 4 30 4 20V8L20 2Z" stroke="currentColor" strokeWidth="2.2" />
    <path d="M13 29V13h9a6 6 0 0 1 0 12h-5v4m0-8h5a2 2 0 0 0 0-4h-5v4Z" fill="currentColor" />
  </svg>;
}

export function Brand() {
  return <Link className="brand" href="/" aria-label="PreKaur AI home"><Mark /><span>PreKaur <b>AI</b></span></Link>;
}
