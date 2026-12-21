/**
 * Marcações de status e "já me inscrevi". Ficam no localStorage do navegador e,
 * num aparelho conectado com a senha de sincronização, também no servidor, que
 * as guarda no GitHub para o celular, o notebook e o widget verem o mesmo.
 * Sem a senha, o visitante só marca no próprio navegador.
 */
import type { Marcacao } from './types';

const CHAVE = 'radar-delta:marcacoes';
const CHAVE_FILTROS = 'radar-delta:filtros';
const CHAVE_SENHA = 'radar-delta:senha';

export function lerMarcacoes(): Record<string, Marcacao> {
  try {
    return JSON.parse(localStorage.getItem(CHAVE) ?? '{}') as Record<string, Marcacao>;
  } catch {
    return {};
  }
}

export function salvarMarcacao(chave: string, status: string, feito: boolean, em = new Date().toISOString()): Marcacao | null {
  const todas = lerMarcacoes();
  todas[chave] = { status, feito, em };
  try {
    localStorage.setItem(CHAVE, JSON.stringify(todas));
    return todas[chave];
  } catch {
    return null;
  }
}

export function lerSenha(): string {
  try { return localStorage.getItem(CHAVE_SENHA) ?? ''; } catch { return ''; }
}

export function guardarSenha(senha: string): void {
  try { localStorage.setItem(CHAVE_SENHA, senha); } catch { /* sem armazenamento: pede de novo na próxima vez */ }
}

export function esquecerSenha(): void {
  try { localStorage.removeItem(CHAVE_SENHA); } catch { /* nada a apagar */ }
}

/** Envia uma marcação ao servidor. Resolve com o status HTTP (0 se não houve rede). */
export async function enviarMarcacao(url: string, senha: string, corpo: object): Promise<number> {
  try {
    const r = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Radar-Senha': senha },
      body: JSON.stringify(corpo),
    });
    return r.status;
  } catch {
    return 0;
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
