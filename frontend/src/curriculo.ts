/**
 * Página do currículo adaptado: guarda os contatos (e-mail, telefone, cidade)
 * no localStorage, mostra no cabeçalho do currículo e imprime/gera o PDF.
 * Os contatos nunca saem do navegador, então não ficam expostos no GitHub.
 */
const CHAVE = 'radar-delta:contatos';

type Contatos = Record<string, string>;

function ler(): Contatos {
  try {
    return JSON.parse(localStorage.getItem(CHAVE) ?? '{}') as Contatos;
  } catch {
    return {};
  }
}

function mostrar(c: Contatos): void {
  document.querySelectorAll<HTMLElement>('[data-mostra]').forEach((el) => {
    el.textContent = (c[el.dataset.mostra!] ?? '').trim();
  });
}

const contatos = ler();
document.querySelectorAll<HTMLInputElement>('input[data-campo]').forEach((input) => {
  const campo = input.dataset.campo!;
  input.value = contatos[campo] ?? '';
  input.addEventListener('input', () => {
    contatos[campo] = input.value;
    try {
      localStorage.setItem(CHAVE, JSON.stringify(contatos));
    } catch {
      /* sem armazenamento: o contato vale só nesta visita */
    }
    mostrar(contatos);
  });
});
mostrar(contatos);

document.getElementById('imprimir')?.addEventListener('click', () => window.print());
