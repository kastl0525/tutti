import { writable } from 'svelte/store';
import type { BookKind } from '../api';

/** Art der zuletzt geöffneten Sammlung: Die Adresse eines Buchs oder Stücks verrät sie nicht. */
export const section = writable<BookKind>('marsch');
