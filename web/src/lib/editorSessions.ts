// Metadaten offener Editor-Sitzungen (nur im Speicher dieses Tabs).
import type { EditorSessionFromPage } from './api';

export interface EditorSessionInfo {
  sessionId: string;
  pageCount: number;
  filename?: string;
  bookId?: number;
  marchId?: number;
  instrument?: string;
  source?: EditorSessionFromPage['source'];
}

const sessions = new Map<string, EditorSessionInfo>();

export function rememberEditorSession(info: EditorSessionInfo): void {
  sessions.set(info.sessionId, info);
}

export function getEditorSession(sid: string): EditorSessionInfo | undefined {
  return sessions.get(sid);
}

export function forgetEditorSession(sid: string): void {
  sessions.delete(sid);
}
