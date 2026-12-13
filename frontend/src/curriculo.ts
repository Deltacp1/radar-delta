/** Página própria do currículo: campos de contato e geração do PDF. */
import { lerContatos, mostrarContatos, salvarContatos } from './contatos';

const contatos = lerContatos();
document.querySelectorAll<HTMLInputElement>('input[data-campo]').forEach((input) => {
  const campo = input.dataset.campo as keyof typeof contatos;
  input.value = contatos[campo] ?? '';
  input.addEventListener('input', () => {
    contatos[campo] = input.value;
    salvarContatos(contatos);
    mostrarContatos(document, contatos);
  });
});
mostrarContatos(document, contatos);

document.getElementById('imprimir')?.addEventListener('click', () => window.print());

// vindo do botão "Baixar PDF" do card: abre direto a janela de impressão
const script = document.querySelector<HTMLScriptElement>('script[data-imprimir]');
if (script) window.addEventListener('load', () => setTimeout(() => window.print(), 300));
