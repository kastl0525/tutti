import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup } from '@testing-library/svelte';
import { tick } from 'svelte';
import Topbar from './Topbar.svelte';
import { section } from '../lib/stores/section';
import { syncFromLocation } from '../lib/router';

afterEach(() => cleanup());

const current = () => screen.getByRole('navigation').querySelector('[aria-current="page"]')?.textContent;

describe('Topbar', () => {
  it('marks the list a book or piece belongs to', async () => {
    window.location.hash = '#/buecher/3';
    syncFromLocation();
    section.set('konzert');
    render(Topbar);
    expect(current()).toBe('Konzertmappen');
    section.set('marsch');
    await tick();
    expect(current()).toBe('Marschbücher');
    window.location.hash = '#/maersche/3';
    syncFromLocation();
    section.set('konzert');
    await tick();
    expect(current()).toBe('Konzertmappen');
  });
});
