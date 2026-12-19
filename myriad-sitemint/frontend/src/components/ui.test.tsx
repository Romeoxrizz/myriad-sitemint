import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { SeverityBadge, ScoreRing, StatusPill, ScoreBar } from './ui';
import NotFound from '../pages/NotFound';

describe('UI components', () => {
  it('renders a severity badge with its label', () => {
    render(<SeverityBadge severity="critical" />);
    expect(screen.getByText('Critical')).toBeInTheDocument();
  });

  it('renders a score ring with a rounded score', () => {
    render(<ScoreRing score={82.6} label="Overall" />);
    expect(screen.getByText('83')).toBeInTheDocument();
    expect(screen.getByText('Overall')).toBeInTheDocument();
  });

  it('renders status pills', () => {
    render(<StatusPill status="running" />);
    expect(screen.getByText('Scanning')).toBeInTheDocument();
  });

  it('renders a score bar with clamped width', () => {
    render(<ScoreBar score={150} />);
    expect(screen.getByTestId('score-bar-fill').style.width).toBe('100%');
  });

  it('renders the not found page', () => {
    render(
      <MemoryRouter>
        <NotFound />
      </MemoryRouter>,
    );
    expect(screen.getByText('This page does not exist.')).toBeInTheDocument();
  });
});
