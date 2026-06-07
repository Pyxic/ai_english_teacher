import { renderToString } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';

import { describe, expect, it, vi } from 'vitest';

import { NavBar } from '@/components/navigation/NavBar';

vi.mock('@/hooks/useAuth', () => ({
  useAuth: () => ({
    user: {
      first_name: 'Michael',
      last_name: 'Kalita',
      profile: { onboarding_done: true },
    },
    logout: vi.fn(),
  }),
}));

describe('NavBar', () => {
  it('uses Learning plan as the primary destination and moves profile actions into the user menu', () => {
    const html = renderToString(
      <MemoryRouter>
        <NavBar />
      </MemoryRouter>,
    );

    expect(html).toContain('Learning plan');
    expect(html).toContain('Vocabulary');
    expect(html).toContain('Michael Kalita');
    expect(html).toContain('Profile settings');
    expect(html).toContain('Log out');
    expect(html).not.toContain('>Dashboard<');
    expect(html).not.toContain('>Profile<');
  });
});
