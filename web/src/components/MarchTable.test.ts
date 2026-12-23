import { describe, it, expect, afterEach, vi } from 'vitest';
import { render, screen, cleanup, within } from '@testing-library/svelte';
import type Sortable from 'sortablejs';
import MarchTable from './MarchTable.svelte';

// jsdom kann nicht ziehen: die Einstellungen abfangen und das Ende des Ziehens selbst melden
const made = vi.hoisted(() => ({ options: null as Sortable.Options | null }));
vi.mock('sortablejs', () => ({
  default: {
    create: (_el: HTMLElement, options: Sortable.Options) => {
      made.options = options;
      return { destroy: () => {}, option: () => {} };
    },
  },
}));

afterEach(() => cleanup());

const march = (id: number, name: string, page_count: number) => ({ id, book_id: 3, name, label: '', position: id, part_count: page_count, page_count });

describe('MarchTable', () => {
  it('reports the complete new order after dragging and leaves the table to Svelte', () => {
    const onreorder = vi.fn();
    const none = () => {};
    render(MarchTable, {
      props: {
        marches: [march(1, 'A', 1), march(2, 'B', 0), march(3, 'C', 1)],
        bookId: 3,
        sortable: true,
        onreorder,
        onmove: none,
        onlabel: none,
        onrename: async () => {},
        ondelete: none,
      },
    });
    const body = screen.getAllByRole('row')[1].parentElement!;
    const drag = (oldIndex: number | undefined, newIndex: number | undefined) => {
      const item = body.children[oldIndex ?? 0];
      if (newIndex !== undefined) {
        // so verschiebt SortableJS die Zeile
        item.remove();
        body.insertBefore(item, body.children[newIndex] ?? null);
      }
      made.options!.onEnd!({ oldIndex, newIndex, item, from: body } as unknown as Sortable.SortableEvent);
    };
    drag(0, 2);
    expect(onreorder).toHaveBeenLastCalledWith([2, 3, 1]);
    const names = () => within(body).getAllByRole('link').map((a) => a.textContent);
    expect(names()).toEqual(['A', 'B', 'C']);
    drag(2, 0);
    expect(onreorder).toHaveBeenLastCalledWith([3, 1, 2]);
    drag(1, 1);
    drag(undefined, undefined);
    expect(onreorder).toHaveBeenCalledTimes(2);
  });

  it('marks marches without notes', () => {
    const none = () => {};
    render(MarchTable, {
      props: { marches: [march(1, 'A', 1), march(2, 'B', 0)], bookId: 3, sortable: false, onreorder: none, onmove: none, onlabel: none, onrename: async () => {}, ondelete: none },
    });
    const [a, b] = screen.getAllByRole('row').slice(1);
    expect(a).not.toHaveTextContent('noch keine Noten');
    expect(b).toHaveTextContent('noch keine Noten');
  });
});
