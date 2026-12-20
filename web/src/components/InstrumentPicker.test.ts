import { describe, it, expect, afterEach, beforeEach, vi } from 'vitest';
import { render, screen, cleanup, within } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import InstrumentPicker from './InstrumentPicker.svelte';
import { useRealCatalog } from '../test/catalog';
import { expectNoA11yViolations } from '../test/axe';

beforeEach(useRealCatalog);
afterEach(cleanup);

const registers = () => within(screen.getByRole('radiogroup', { name: 'Register' })).getAllByRole('radio');

describe('InstrumentPicker (erst Register, dann Stimme)', () => {
  it('offers the 10 registers of the catalog and no part row before a choice', async () => {
    render(InstrumentPicker, { props: { value: null, onchange: () => {} } });
    expect(registers()).toHaveLength(10);
    expect(screen.queryByRole('radiogroup', { name: 'Stimme' })).toBeNull();
    await expectNoA11yViolations();
  });

  it('choosing a register picks its first part and shows the numbers', async () => {
    const onchange = vi.fn();
    const { rerender } = render(InstrumentPicker, { props: { value: null, onchange } });
    await userEvent.click(screen.getByRole('radio', { name: 'Horn' }));
    expect(onchange).toHaveBeenLastCalledWith('Horn_1');
    await rerender({ value: 'Horn_1', onchange });
    const parts = within(screen.getByRole('radiogroup', { name: 'Stimme' })).getAllByRole('radio');
    expect(parts.map((p) => (p as HTMLInputElement).value)).toEqual(['Horn_1', 'Horn_2', 'Horn_3', 'Horn_4']);
    await userEvent.click(screen.getByRole('radio', { name: 'Horn 3' }));
    expect(onchange).toHaveBeenLastCalledWith('Horn_3');
  });

  it('a register with one part is picked directly, without numbers', async () => {
    const onchange = vi.fn();
    render(InstrumentPicker, { props: { value: null, onchange } });
    await userEvent.click(screen.getByRole('radio', { name: 'Fagott' }));
    expect(onchange).toHaveBeenLastCalledWith('Fagott_1');
  });

  it('shows the current value as checked register and part', () => {
    render(InstrumentPicker, { props: { value: 'Klarinette_Es', onchange: () => {} } });
    expect(screen.getByRole('radio', { name: 'Klarinette' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'Klarinette Es' })).toBeChecked();
  });

  it('offers only the registers and parts of the book lineup', () => {
    render(InstrumentPicker, { props: { value: 'Horn_1', onchange: () => {}, allowed: ['Horn_1', 'Horn_2'] } });
    expect(registers()).toHaveLength(1);
    const parts = within(screen.getByRole('radiogroup', { name: 'Stimme' })).getAllByRole('radio');
    expect(parts.map((p) => (p as HTMLInputElement).value)).toEqual(['Horn_1', 'Horn_2']);
  });
});
