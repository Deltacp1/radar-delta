import type { CatKey } from './types';

export const HEX: Record<CatKey, string> = {
  est: '#A98BFF', bol: '#3fd6b0', ext: '#ff8fbf', mes: '#6EA8FF', pub: '#F5F7FF', des: '#7ee0ff',
};
export const cor = (k: CatKey): string => `var(--${k})`;

const ESC: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const esc = (s: unknown): string => String(s ?? '').replace(/[&<>"']/g, (c) => ESC[c]);

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

export function parseData(iso: string | null | undefined): Date | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso ?? '');
  return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null;
}

export const fmtData = (d: Date | null): string =>
  d ? `${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}` : '';

function hoje(): Date {
  const n = new Date();
  return new Date(n.getFullYear(), n.getMonth(), n.getDate());
}

export function diasAte(d: Date | null): number | null {
  return d ? Math.round((d.getTime() - hoje().getTime()) / 864e5) : null;
}

export function rotuloDias(d: number | null): string {
  if (d === null) return '';
  if (d < 0) return 'Encerrado';
  if (d === 0) return 'Hoje';
  if (d === 1) return 'Amanhã';
  return `${d} dias`;
}

export const $ = <T extends HTMLElement = HTMLElement>(id: string): T => {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Elemento #${id} não encontrado`);
  return el as T;
};
