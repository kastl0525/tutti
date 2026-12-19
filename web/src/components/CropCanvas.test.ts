import { describe, it, expect, afterEach, vi } from 'vitest';
import { render, screen, cleanup, fireEvent } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import CropCanvas from './CropCanvas.svelte';
import type { Crop } from '../lib/api';

afterEach(() => cleanup());

function setup(crop: Crop | null = null) {
  const onchange = vi.fn();
  render(CropCanvas, { props: { src: '/x.png', rotate: 0, crop, onchange } });
  const area = screen.getByRole('group', { name: 'Zuschnitt' });
  vi.spyOn(area, 'getBoundingClientRect').mockReturnValue({
    x: 0, y: 0, left: 0, top: 0, width: 200, height: 100, right: 200, bottom: 100, toJSON: () => ({}),
  });
  return { onchange, area };
}

describe('CropCanvas', () => {
  it('drag draws a new crop frame', async () => {
    const { onchange, area } = setup();
    await fireEvent.pointerDown(area, { clientX: 20, clientY: 10, pointerId: 1, button: 0 });
    await fireEvent.pointerMove(area, { clientX: 120, clientY: 60, pointerId: 1 });
    await fireEvent.pointerUp(area, { clientX: 120, clientY: 60, pointerId: 1 });
    expect(onchange).toHaveBeenLastCalledWith([0.1, 0.1, 0.6, 0.6]);
  });

  it('arrow keys move, shift+arrows resize', async () => {
    const { onchange, area } = setup([0.2, 0.2, 0.6, 0.6]);
    area.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(onchange).toHaveBeenLastCalledWith([0.21, 0.2, 0.61, 0.6]);
    await userEvent.keyboard('{Shift>}{ArrowDown}{/Shift}');
    expect(onchange).toHaveBeenLastCalledWith([0.2, 0.2, 0.6, 0.61]);
  });

  it('moving stops at the edge', async () => {
    const { onchange, area } = setup([0.5, 0, 1, 0.5]);
    area.focus();
    await userEvent.keyboard('{ArrowRight}{ArrowUp}');
    expect(onchange).toHaveBeenLastCalledWith([0.5, 0, 1, 0.5]);
  });

  it('keyboard on a full image starts with an inset frame', async () => {
    const { onchange, area } = setup(null);
    area.focus();
    await userEvent.keyboard('{Shift>}{ArrowLeft}{/Shift}');
    expect(onchange).toHaveBeenLastCalledWith([0, 0, 0.99, 1]);
  });

  it('reset clears the crop', async () => {
    const { onchange } = setup([0.2, 0.2, 0.6, 0.6]);
    await userEvent.click(screen.getByRole('button', { name: 'Zuschnitt zurücksetzen' }));
    expect(onchange).toHaveBeenLastCalledWith(null);
  });

  it('corner handle resizes', async () => {
    const { onchange, area } = setup([0.2, 0.2, 0.6, 0.6]);
    const handle = screen.getByTestId('handle-se');
    await fireEvent.pointerDown(handle, { clientX: 120, clientY: 60, pointerId: 1, button: 0 });
    await fireEvent.pointerMove(area, { clientX: 160, clientY: 80, pointerId: 1 });
    await fireEvent.pointerUp(area, { clientX: 160, clientY: 80, pointerId: 1 });
    expect(onchange).toHaveBeenLastCalledWith([0.2, 0.2, 0.8, 0.8]);
  });
});
