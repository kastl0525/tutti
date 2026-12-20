import type { Device } from './api';
import { shortSerial } from './format';

export const platformLabel = (d: Pick<Device, 'platform'>) => (d.platform === 'android' ? 'Tablet' : 'PocketBook');

/** Anzeigename eines Geräts: eigener Name, sonst Art und Modell. */
export function deviceLabel(d: Device): string {
  if (d.name) return d.name;
  const kind = platformLabel(d);
  if (!d.model) return kind;
  // „PocketBook Era“ bringt die Art schon mit
  return d.model.toLowerCase().startsWith(kind.toLowerCase()) ? d.model : `${kind} ${d.model}`;
}

export const deviceSerial = (d: Device) => `Seriennummer ${shortSerial(d.serial)}`;
