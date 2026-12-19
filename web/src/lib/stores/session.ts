import { writable } from 'svelte/store';
import * as api from '../api';
import { ApiError } from '../api';

export type Session =
  | { status: 'loading' }
  | { status: 'authed'; username: string }
  | { status: 'anon' }
  | { status: 'not_configured' }
  | { status: 'offline'; message: string };

export const session = writable<Session>({ status: 'loading' });

export async function checkSession(): Promise<Session> {
  let s: Session;
  try {
    const me = await api.me();
    s = { status: 'authed', username: me.username };
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) s = { status: 'anon' };
    else if (e instanceof ApiError && e.code === 'not_configured') s = { status: 'not_configured' };
    else s = { status: 'offline', message: e instanceof Error ? e.message : String(e) };
  }
  session.set(s);
  return s;
}
