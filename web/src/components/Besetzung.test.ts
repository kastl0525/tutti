import { describe, it, expect, afterEach, beforeAll } from 'vitest';
import { render, screen, cleanup } from '@testing-library/svelte';
import Besetzung from './Besetzung.svelte';
import { setCatalog } from '../lib/catalog';
import catalog from '../../../shared/instruments.json';
import { expectNoA11yViolations } from '../test/axe';

beforeAll(() => setCatalog(catalog as never));
afterEach(() => cleanup());

describe('Besetzung', () => {
  it('shows all 30 parts grouped, filled ones with page count, missing ones linking to upload', async () => {
    render(Besetzung, {
      props: { bookId: 3, marchId: 10, parts: [{ instrument: 'Horn_1', page_count: 2 }, { instrument: 'Klarinette_Es', page_count: 1 }] },
    });
    expect(screen.getAllByRole('link')).toHaveLength(30);
    const horn = screen.getByRole('link', { name: /Horn 1/ });
    expect(horn).toHaveTextContent('2 Seiten');
    expect(horn).toHaveAttribute('href', '#/maersche/10?buch=3');
    const trp = screen.getByRole('link', { name: /Trp\. 1/ });
    expect(trp).toHaveTextContent('fehlt');
    expect(trp).toHaveAttribute('href', '#/hochladen?buch=3&marsch=10');
    const holz = screen.getByRole('heading', { name: /Holz/ });
    expect(holz).toHaveTextContent('7 fehlen');
    expect(screen.getByRole('heading', { name: /Schlagwerk/ })).toHaveTextContent('3 fehlen');
    await expectNoA11yViolations();
  });

  it('says complete when nothing is missing in a group', () => {
    const parts = catalog.instruments.filter((i) => i.group === 'schlagwerk').map((i) => ({ instrument: i.id, page_count: 1 }));
    render(Besetzung, { props: { bookId: 3, marchId: 10, parts } });
    expect(screen.getByRole('heading', { name: /Schlagwerk/ })).toHaveTextContent('vollständig');
  });

  it('shows only the parts of the book lineup', () => {
    render(Besetzung, {
      props: { bookId: 3, marchId: 10, parts: [{ instrument: 'Horn_1', page_count: 1 }], instruments: ['Horn_1', 'Horn_2'] },
    });
    expect(screen.getAllByRole('link')).toHaveLength(2);
    expect(screen.queryByRole('heading', { name: /Holz/ })).toBeNull();
    expect(screen.getByRole('heading', { name: /Blech/ })).toHaveTextContent('1 fehlt');
  });
});
