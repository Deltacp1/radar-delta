/**
 * Contatos do currículo (cidade, e-mail, telefone). Ficam só no localStorage
 * do navegador, então não vão para o GitHub nem para o site público.
 */
const CHAVE = 'radar-delta:contatos';
export const CAMPOS = ['cidade', 'email', 'telefone'] as const;

export type Contatos = Partial<Record<(typeof CAMPOS)[number], string>>;

export function lerContatos(): Contatos {
  try {
    return JSON.parse(localStorage.getItem(CHAVE) ?? '{}') as Contatos;
  } catch {
    return {};
  }
}

export function salvarContatos(c: Contatos): void {
  try {
    localStorage.setItem(CHAVE, JSON.stringify(c));
  } catch {
    /* sem armazenamento: o contato vale só nesta visita */
  }
}

/** Escreve "Cidade | e-mail | telefone | " antes dos links no cabeçalho de cada currículo. */
export function mostrarContatos(raiz: ParentNode = document, c: Contatos = lerContatos()): void {
  const partes = CAMPOS.map((k) => (c[k] ?? '').trim()).filter(Boolean);
  raiz.querySelectorAll<HTMLElement>('[data-contato]').forEach((el) => {
    el.textContent = partes.length ? partes.join(' | ') + ' | ' : '';
  });
}
