import { describe, it, expect, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup } from '@testing-library/svelte';
import InstrumentPicker from './InstrumentPicker.svelte';
import { useRealCatalog } from '../test/catalog';

beforeEach(useRealCatalog);
afterEach(cleanup);

describe('InstrumentPicker', () => {
  it('offers all parts without a lineup', () => {
    render(InstrumentPicker, { props: { value: null, onchange: () => {} } });
    expect(screen.getAllByRole('radio')).toHaveLength(30);
  });

  it('offers only the parts of the book lineup', () => {
    render(InstrumentPicker, { props: { value: null, onchange: () => {}, allowed: ['Horn_1', 'Horn_2'] } });
    expect(screen.getAllByRole('radio').map((r) => (r as HTMLInputElement).value)).toEqual(['Horn_1', 'Horn_2']);
    expect(screen.queryByText('Holzbläser')).toBeNull();
  });
});
