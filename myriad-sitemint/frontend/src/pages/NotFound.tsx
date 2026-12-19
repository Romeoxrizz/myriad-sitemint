import { Link } from 'react-router-dom';
import { buttonClass, Icon } from '../components/ui';

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-ink-950 px-6 text-center text-mist-100">
      <div className="font-mono text-xs uppercase tracking-[0.3em] text-electric-300">404</div>
      <h1 className="mt-3 text-3xl font-semibold tracking-tight text-white">This page does not exist.</h1>
      <p className="mt-2 max-w-md text-sm text-mist-400">Check the address, or go back to the audit workspace.</p>
      <div className="mt-6 flex gap-2">
        <Link to="/" className={buttonClass('secondary', 'md')}>Landing page</Link>
        <Link to="/app" className={buttonClass('primary', 'md')}>Open dashboard <Icon name="arrow" className="h-4 w-4" /></Link>
      </div>
    </div>
  );
}
