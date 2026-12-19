import { useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { Icon } from './ui';

const NAV = [
  { to: '/app', label: 'Dashboard', icon: 'dashboard', end: true },
  { to: '/app/new', label: 'New audit', icon: 'plus' },
  { to: '/app/history', label: 'Scan history', icon: 'history' },
  { to: '/app/settings', label: 'Settings', icon: 'settings' },
];

function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5" aria-label="MYRIAD SITEMINT home">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-electric-400 to-electric-600 text-white shadow-[0_0_24px_-6px_rgba(47,123,255,0.8)]">
        <Icon name="logo" className="h-4.5 w-4.5" strokeWidth={2} />
      </span>
      <span className="leading-tight">
        <span className="block text-[10px] font-semibold uppercase tracking-[0.22em] text-mist-400">Myriad</span>
        <span className="block text-sm font-semibold tracking-tight text-white">SITEMINT</span>
      </span>
    </Link>
  );
}

export default function Layout() {
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-screen bg-ink-950 text-mist-100">
      <div className="pointer-events-none fixed inset-0 bg-radial-hero opacity-70" aria-hidden="true" />
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-ink-700/60 bg-ink-950/85 px-4 py-3 backdrop-blur-md lg:hidden">
        <Logo />
        <button onClick={() => setOpen((v) => !v)} className="rounded-lg border border-ink-600 p-2 text-mist-200" aria-label="Toggle menu" aria-expanded={open}>
          <Icon name={open ? 'close' : 'menu'} className="h-5 w-5" />
        </button>
      </header>

      <div className="relative mx-auto flex max-w-[1500px]">
        <aside className={`fixed inset-y-0 left-0 z-40 w-64 shrink-0 border-r border-ink-700/60 bg-ink-900/95 p-5 backdrop-blur-xl transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 lg:bg-ink-900/60 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
          <div className="flex items-center justify-between">
            <Logo />
            <button onClick={() => setOpen(false)} className="rounded-lg p-1.5 text-mist-400 hover:text-white lg:hidden" aria-label="Close menu">
              <Icon name="close" className="h-4 w-4" />
            </button>
          </div>

          <nav className="mt-8 space-y-1" aria-label="Main navigation">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive ? 'bg-electric-500/12 text-white shadow-[inset_2px_0_0_#4d95ff]' : 'text-mist-300 hover:bg-ink-700/60 hover:text-white'
                  }`
                }
              >
                <Icon name={item.icon} className="h-4 w-4" />
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="mt-8 rounded-xl border border-ink-700/70 bg-ink-850/80 p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-electric-300">
              <Icon name="github" className="h-3.5 w-3.5" /> Open source · MIT
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-mist-400">Rule-based analysis. Works with no AI key. Your data stays local.</p>
            <a href="https://github.com/Romeoxrizz/myriad-sitemint" target="_blank" rel="noreferrer" className="mt-2.5 inline-flex items-center gap-1 text-xs font-medium text-mist-200 hover:text-white">
              View on GitHub <Icon name="external" className="h-3 w-3" />
            </a>
          </div>

          <div className="absolute bottom-5 left-5 right-5 flex items-center justify-between text-[11px] text-mist-400">
            <span>v1.0.0</span>
            <Link to="/" className="hover:text-mist-200">Landing page</Link>
          </div>
        </aside>

        {open && <div className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={() => setOpen(false)} aria-hidden="true" />}

        <main className="min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-10 lg:py-9">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
