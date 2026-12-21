import { describe, expect, it } from 'vitest';
import { compareVersions, appStatus } from './versions';

describe('compareVersions', () => {
  it('vergleicht Zahl für Zahl', () => {
    expect(compareVersions('2.6.0', '2.10.0')).toBeLessThan(0);
    expect(compareVersions('3.0.0', '2.9.9')).toBeGreaterThan(0);
    expect(compareVersions('2.7.0', '2.7.0')).toBe(0);
  });
});

describe('appStatus', () => {
  it('ohne Meldung: unbekannt', () => {
    expect(appStatus({ app_version: null }, '2.7.0')).toEqual({ text: 'App-Version unbekannt', outdated: false });
  });
  it('ältere App ist veraltet', () => {
    expect(appStatus({ app_version: '2.6.0' }, '2.7.0')).toEqual({ text: 'App 2.6.0', outdated: true });
  });
  it('gleiche oder neuere ist aktuell', () => {
    expect(appStatus({ app_version: '2.7.0' }, '2.7.0')).toEqual({ text: 'App 2.7.0', outdated: false });
  });
  it('Entwicklungsversion des Servers vergleicht nicht', () => {
    expect(appStatus({ app_version: '2.6.0' }, '0.0.0-dev')).toEqual({ text: 'App 2.6.0', outdated: false });
  });
});
