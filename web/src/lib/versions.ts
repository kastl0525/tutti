import type { Device } from './api';

const SEMVER = /^(\d+)\.(\d+)\.(\d+)$/;

/** <0: a älter als b, 0: gleich, >0: neuer. Nur x.y.z. */
export function compareVersions(a: string, b: string): number {
  const pa = a.split('.').map(Number);
  const pb = b.split('.').map(Number);
  for (let i = 0; i < 3; i++) {
    const d = (pa[i] ?? 0) - (pb[i] ?? 0);
    if (d !== 0) return d;
  }
  return 0;
}

/** App-Version eines Geräts als Text; veraltet, wenn älter als der Server. */
export function appStatus(d: Pick<Device, 'app_version'>, serverVersion: string): { text: string; outdated: boolean } {
  const v = d.app_version;
  if (!v) return { text: 'App-Version unbekannt', outdated: false };
  const comparable = SEMVER.test(v) && SEMVER.test(serverVersion);
  return { text: `App ${v}`, outdated: comparable && compareVersions(v, serverVersion) < 0 };
}
