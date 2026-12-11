/**
 * Radar triangular em SVG: cada categoria ocupa um setor e cada oportunidade é
 * um ponto. Quanto mais perto do centro (o satélite), mais perto do prazo.
 */
import type { Categoria, Item } from './types';
import { HEX, esc } from './util';

const R0 = 46;
const R1 = 262;
const CX = 300, CY = 340, RT = 300, RI = 150;

/** Raio do ponto: escala de raiz quadrada até 180 dias; sem prazo fica na borda. */
const raio = (d: number | null): number =>
  d === null ? 283 : R0 + (R1 - R0) * Math.sqrt(Math.min(Math.max(d, 0), 180) / 180);

/** Distância do centro até a borda do triângulo na direção do ângulo a. */
function borda(a: number): number {
  let m = 0;
  for (const n of [-Math.PI / 6, Math.PI / 2, (-5 * Math.PI) / 6]) {
    const c = Math.cos(a - n);
    if (c > m) m = c;
  }
  return RI / m;
}

const ponto = (a: number, f: number): [number, number] => {
  const r = borda(a) * f;
  return [CX + r * Math.cos(a), CY + r * Math.sin(a)];
};

function triangulo(f: number): string {
  const p = [-90, 30, 150].map((g) => {
    const a = (g * Math.PI) / 180;
    return [CX + RT * f * Math.cos(a), CY + RT * f * Math.sin(a)];
  });
  return 'M' + p.map((q) => `${q[0].toFixed(1)} ${q[1].toFixed(1)}`).join(' L') + ' Z';
}

const F = (r: number): number => r / 296;

export function desenharRadar(svg: SVGSVGElement, cats: Categoria[], lista: Item[]): void {
  const aneis: [number, string][] = [[7, '7 dias'], [30, '30 dias'], [90, '90 dias'], [180, '6 meses']];
  const setor = 360 / cats.length;

  let s = `<defs><clipPath id="tclip"><path d="${triangulo(1)}"/></clipPath>
  <linearGradient id="sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7C4DFF" stop-opacity="0"/><stop offset="1" stop-color="#7C4DFF" stop-opacity=".38"/></linearGradient></defs>
  <path d="${triangulo(1)}" fill="#0E1A4A" stroke="#7C4DFF" stroke-width="5" stroke-linejoin="round"/>`;

  for (const [d, rot] of aneis) {
    const f = F(raio(d));
    s += `<path d="${triangulo(f)}" fill="none" stroke="#2C3A7A"/>`;
    const [x, y] = ponto(-Math.PI / 2, f);
    s += `<text x="${x + 6}" y="${y + 16}" fill="#8F9AC6" font-size="12">${rot}</text>`;
  }

  cats.forEach((c, i) => {
    const a = ((i * setor - 90) * Math.PI) / 180;
    const [x0, y0] = ponto(a, F(R0));
    const [x1, y1] = ponto(a, 1);
    s += `<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" stroke="#22306A"/>`;
    const m = (((i + 0.5) * setor - 90) * Math.PI) / 180;
    const [lx, ly] = ponto(m, 1.07);
    const ca = Math.cos(m);
    const anc = ca > 0.2 ? 'start' : ca < -0.2 ? 'end' : 'middle';
    s += `<text x="${lx}" y="${ly}" fill="${HEX[c.chave]}" font-size="14" font-weight="600" text-anchor="${anc}" dominant-baseline="middle">${esc(c.nome)}</text>`;
  });

  // varredura giratória e satélite no centro
  s += `<g clip-path="url(#tclip)"><g id="sweep"><path d="M${CX} ${CY} L${CX} ${CY - 320} A320 320 0 0 1 ${CX + 226.3} ${CY - 226.3} Z" fill="url(#sw)"/></g></g>`;
  s += `<circle cx="${CX}" cy="${CY}" r="${R0 - 10}" fill="#07080D" stroke="#7C4DFF" stroke-opacity=".7"/>
  <g transform="translate(${CX} ${CY}) rotate(-25)"><rect x="-30" y="-6" width="22" height="12" rx="1.5" fill="#7C4DFF"/><rect x="8" y="-6" width="22" height="12" rx="1.5" fill="#7C4DFF"/><path d="M-19 -6v12M19 -6v12" stroke="#07080D" stroke-width="1.2"/><rect x="-10" y="-1.5" width="20" height="3" fill="#F5F7FF"/><rect x="-7" y="-10" width="14" height="20" rx="3" fill="#F5F7FF"/><path d="M-4 -10 L0 -17 L4 -10" fill="none" stroke="#F5F7FF" stroke-width="1.8"/><circle cx="0" cy="-18" r="2.4" fill="#FFC83D"/></g>`;

  const porCat = new Map<string, Item[]>();
  for (const it of lista) {
    if (!porCat.has(it.categoria)) porCat.set(it.categoria, []);
    porCat.get(it.categoria)!.push(it);
  }

  cats.forEach((c, i) => {
    const arr = (porCat.get(c.chave) ?? []).sort((a, b) => (a.dias ?? 999) - (b.dias ?? 999));
    arr.forEach((it, j) => {
      const frac = (j + 1) / (arr.length + 1);
      const a = (((i + 0.12 + 0.76 * frac) * setor - 90) * Math.PI) / 180;
      const f = Math.min(F(raio(it.dias)), 0.93);
      const [x, y] = ponto(a, f);
      const tam = it.aderencia === 'Alta' ? 9 : 6.5;
      const urgente = it.dias !== null && it.dias <= 7;
      s += `<g class="blip" tabindex="0" role="button" data-k="${esc(it.chave)}" aria-label="${esc(it.titulo)}">` +
        (urgente ? `<circle class="urg" cx="${x}" cy="${y}" r="${tam}" fill="none" stroke="#FFC83D" stroke-width="2"/>` : '') +
        `<circle class="core" cx="${x}" cy="${y}" r="${tam}" fill="${HEX[c.chave]}" fill-opacity="${it.dias === null ? 0.45 : 1}" stroke="${urgente ? '#FFC83D' : '#07080D'}" stroke-width="${urgente ? 2.5 : 1.5}"/>` +
        `<title>${esc(it.titulo)}${it.dias !== null ? ` · ${it.dias} dias` : ''}</title></g>`;
    });
  });

  svg.innerHTML = s;
}
