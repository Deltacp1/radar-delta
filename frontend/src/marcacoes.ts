/**
 * Marcações de status e "já me inscrevi". Ficam no localStorage do navegador:
 * o site é público, então cada visitante tem as próprias marcações e ninguém
 * altera os dados de outra pessoa.
 */
import type { Marcacao } from './types';

const CHAVE = 'radar-delta:marcacoes';
const CHAVE_FILTROS = 'radar-delta:filtros';

export function lerMarcacoes(): Record<string, Marcacao> {
  try {
    return JSON.parse(localStorage.getItem(CHAVE) ?? '{}') as Record<string, Marcacao>;
  } catch {
    return {};
  }
}

export function salvarMarcacao(chave: string, status: string, feito: boolean): boolean {
  const todas = lerMarcacoes();
  todas[chave] = { status, feito, em: new Date().toISOString() };
  try {
    localStorage.setItem(CHAVE, JSON.stringify(todas));
    return true;
  } catch {
    return false;
  }
}

export interface Filtros { cat: string; st: string; mod: string }

export function lerFiltros(): Partial<Filtros> {
  try {
    return JSON.parse(localStorage.getItem(CHAVE_FILTROS) ?? '{}') as Partial<Filtros>;
  } catch {
    return {};
  }
}

export function salvarFiltros(f: Filtros): void {
  try {
    localStorage.setItem(CHAVE_FILTROS, JSON.stringify(f));
  } catch {
    /* navegador sem armazenamento: segue sem lembrar os filtros */
  }
}
