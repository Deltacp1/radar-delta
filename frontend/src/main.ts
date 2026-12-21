import { lerContatos, mostrarContatos } from './contatos';
import { desenharRadar } from './radar';
import { enviarMarcacao, esquecerSenha, guardarSenha, lerFiltros, lerMarcacoes, lerSenha, salvarFiltros, salvarMarcacao } from './marcacoes';
import type { Categoria, CatKey, Item, Perfil, RespostaApi } from './types';
import { $, cor, diasAte, esc, fmtData, parseData, rotuloDias } from './util';

const script = document.getElementById('app-script') as HTMLScriptElement;
const API = script.dataset.api ?? '/api/oportunidades/';
const API_PERFIL = script.dataset.perfil ?? '/api/perfil/';
const API_MARCACOES = script.dataset.marcacoes ?? '/api/marcacoes/';
const URL_CURRICULO = script.dataset.curriculo ?? '/curriculo/CHAVE/';
const urlCurriculo = (chave: string) => URL_CURRICULO.replace('CHAVE', encodeURIComponent(chave));

const INSCRITOS = ['Inscrito', 'Em processo', 'Enviado', 'Aprovado', 'Aceito'];
/** Inscrição feita: a caixa "Já me inscrevi/Já enviei" marcada ou um status de quem já se candidatou. */
const realizada = (i: Item): boolean => i.feito || INSCRITOS.includes(i.status);
const FEITAS = 'feitas';
const INICIAIS = ['Nova', 'Interessado', 'Aguardando edital', 'Edital aberto', 'Aguardando chamada', 'Aberta'];

let dados: RespostaApi | null = null;
let cats: Categoria[] = [];
let nomeCat: Record<string, string> = {};
let itens: Item[] = [];
let atual = 'all';
let selecionado: Item | null = null;

const fstatus = $<HTMLSelectElement>('fstatus');
const fmod = $<HTMLSelectElement>('fmod');
const busca = $<HTMLInputElement>('q');
const det = $('det');

const filtros = lerFiltros();
if (filtros.cat) atual = filtros.cat;
if (filtros.st === 'inscrito') atual = FEITAS; // filtro antigo virou a aba própria
else if (filtros.st) fstatus.value = filtros.st;
if (filtros.mod) fmod.value = filtros.mod;

/** Vaga "Híbrido ou presencial" aparece tanto no filtro Híbrido quanto no Presencial. */
const temModalidade = (i: Item, m: string): boolean =>
  i.modalidade === m || (i.modalidade === 'Híbrido ou presencial' && (m === 'Híbrido' || m === 'Presencial'));

/** Mestrado e publicações não têm coluna de modalidade: sem informação, ficam sem selo. */
const mostraModalidade = (i: Item): boolean =>
  i.modalidade !== 'Não informado' || (i.categoria !== 'mes' && i.categoria !== 'pub');
const classeModalidade = (i: Item): string => `tag mod${i.modalidade === 'Não informado' ? ' vazio' : ''}`;
const rotuloModalidade = (i: Item): string =>
  i.modalidade === 'Não informado' ? 'Modalidade não informada' : i.modalidade;

/** Junta os dados da API com as marcações locais e calcula os dias restantes. */
function montar(): void {
  if (!dados) return;
  const marcas = lerMarcacoes();
  itens = dados.itens.map((base) => {
    // vale a marcação mais recente: a deste navegador ou a sincronizada pelo servidor
    const local = marcas[base.chave];
    const m = local && (!base.marcado_em || local.em > base.marcado_em) ? local : undefined;
    const status = m?.status ?? base.status;
    const feito = typeof m?.feito === 'boolean' ? m.feito : base.feito;
    const dias = diasAte(parseData(base.prazo));
    return {
      ...base,
      status,
      feito,
      marcada: !!m || !!base.marcado_em,
      dias,
      encerrada: dados!.status_encerrados.includes(status) || (dias !== null && dias < 0),
    };
  });
  render();
}

function render(): void {
  // O que já foi feito sai do radar, dos prazos e das abas por categoria: fica só em "Inscrições realizadas".
  const abertas = itens.filter((i) => !i.encerrada && !realizada(i));
  desenharRadar($('radar') as unknown as SVGSVGElement, cats, abertas);

  const comData = abertas.filter((i) => i.dias !== null).sort((a, b) => a.dias! - b.dias!);
  const primeiro = comData[0];
  const fb = $<HTMLButtonElement>('first');
  if (primeiro) {
    fb.innerHTML = `<b>${primeiro.dias}</b><span><span class="t">${primeiro.dias === 1 ? 'dia' : 'dias'} para ${esc(primeiro.titulo)}</span><span class="o">${esc(primeiro.organizacao)} · prazo ${esc(fmtData(parseData(primeiro.prazo)))}</span></span>`;
    fb.dataset.k = primeiro.chave;
    fb.hidden = false;
  } else {
    fb.hidden = true;
  }

  $('list').innerHTML = comData.slice(1, 6).map((i) =>
    `<li><button type="button" data-k="${esc(i.chave)}"><span class="d" style="color:${cor(i.categoria)}">${i.dias}<small>d</small></span><span class="n">${esc(i.titulo)} <em>· ${esc(i.organizacao)}</em></span></button></li>`,
  ).join('');

  const stats: [number, string][] = [
    [abertas.filter((i) => i.categoria !== 'pub' && i.categoria !== 'mes').length, 'oportunidades abertas'],
    [comData.filter((i) => i.dias! <= 21).length, 'prazos em 3 semanas'],
    [abertas.filter((i) => i.aderencia === 'Alta').length, 'com aderência alta'],
    [itens.filter(realizada).length, 'inscrições realizadas'],
  ];
  $('stats').innerHTML = stats.map(([n, l]) => `<div><b>${n}</b>${l}</div>`).join('');

  const conta = (k: string) => abertas.filter((i) => k === 'all' || i.categoria === k).length;
  const chips: { chave: string; nome: string }[] = [{ chave: 'all', nome: 'Tudo' }, ...cats];
  const botao = (c: { chave: string; nome: string }) =>
    `<button class="chip" type="button" data-c="${c.chave}" aria-pressed="${atual === c.chave}">${c.chave !== 'all' ? `<i style="background:${cor(c.chave as CatKey)}"></i>` : ''}${esc(c.nome)} <b>${conta(c.chave)}</b></button>`;
  // "Inscrições realizadas" logo depois de "Tudo", para ficar visível sem rolar a faixa no celular.
  $('chips').innerHTML = botao(chips[0]) +
    `<button class="chip feitas" type="button" data-c="${FEITAS}" aria-pressed="${atual === FEITAS}"><span aria-hidden="true">✓</span>Inscrições realizadas <b>${itens.filter(realizada).length}</b></button>` +
    chips.slice(1).map(botao).join('');
  fstatus.disabled = atual === FEITAS;

  renderGrade();
}

function renderGrade(): void {
  const q = busca.value.trim().toLowerCase();
  const st = fstatus.value;
  const feitas = atual === FEITAS;
  let l = feitas ? itens.filter(realizada) : itens.filter((i) => !realizada(i) && (atual === 'all' || i.categoria === atual));
  if (!feitas && st === 'ativas') l = l.filter((i) => !i.encerrada);
  if (!feitas && st === 'interesse') l = l.filter((i) => i.status === 'Interessado');
  if (fmod.value) l = l.filter((i) => temModalidade(i, fmod.value) && mostraModalidade(i));
  if (q) l = l.filter((i) => [i.titulo, i.organizacao, i.area, i.por_que, i.local].join(' ').toLowerCase().includes(q));
  l.sort((a, b) =>
    (feitas ? 0 : Number(a.encerrada) - Number(b.encerrada)) ||
    ((a.dias ?? 9999) - (b.dias ?? 9999)) ||
    (Number(b.aderencia === 'Alta') - Number(a.aderencia === 'Alta')));

  const g = $('grid');
  if (!l.length) {
    g.innerHTML = `<div class="empty">${feitas && !q && !fmod.value
      ? 'Nenhuma inscrição marcada ainda. Abra uma vaga e marque “Já me inscrevi” (ou “Já enviei”, nas publicações) para ela vir para cá.'
      : !itens.some((i) => i.categoria === atual) && atual !== 'all'
      ? 'Nenhuma oportunidade aberta nesta categoria agora. A varredura de sexta procura de novo.'
      : 'Nada com esses filtros.'}</div>`;
    return;
  }
  g.innerHTML = l.map((i) => {
    const quente = i.dias !== null && i.dias >= 0 && i.dias <= 7;
    const nome = nomeCat[i.categoria];
    const prazo = i.dias !== null
      ? `<span class="tag ${quente ? 'hot' : ''}">${esc(rotuloDias(i.dias))}</span>`
      : i.prazo_texto ? `<span class="tag">${esc(i.prazo_texto.length > 34 ? i.prazo_texto.slice(0, 32) + '…' : i.prazo_texto)}</span>` : '';
    const cv = i.categoria !== 'pub'
      ? `<button type="button" class="cv-link" data-cv="${esc(i.chave)}" aria-expanded="false">Ver currículo para esta vaga</button>` : '';
    return `<article class="card" data-k="${esc(i.chave)}" style="--c:${cor(i.categoria)}">
      <div class="top"><span class="cat"><i></i>${esc(nome)}</span><span>${esc(i.tipo !== nome ? i.tipo : '')}</span></div>
      <h3><button type="button" class="card-open" data-k="${esc(i.chave)}">${esc(i.titulo)}</button></h3><div class="org">${esc(i.organizacao)}</div>${i.por_que ? `<p class="why">${esc(i.por_que)}</p>` : ''}
      <div class="meta">${mostraModalidade(i) ? `<span class="${classeModalidade(i)}">${esc(rotuloModalidade(i))}</span>` : ''}
      ${prazo}
      ${i.aderencia ? `<span class="tag ${i.aderencia === 'Alta' ? 'alta' : ''}">Aderência ${esc(i.aderencia.toLowerCase())}</span>` : ''}
      <span class="tag st">${esc(i.status)}${i.feito ? ' ✓' : ''}</span></div>${cv}</article>`;
  }).join('');
}

/* ficha de detalhe */
function abrirFicha(chave: string): void {
  const it = itens.find((i) => i.chave === chave);
  if (!it) return;
  selecionado = it;
  $('dcat').innerHTML = `<i style="background:${cor(it.categoria)}"></i>${esc(nomeCat[it.categoria])}`;
  $('dt').textContent = it.titulo;
  $('dorg').textContent = it.organizacao;
  const dmod = $('dmod');
  dmod.hidden = !mostraModalidade(it);
  dmod.className = classeModalidade(it);
  dmod.textContent = rotuloModalidade(it);
  const linhas: [string, string][] = [['Por que combina', it.por_que], ...it.campos].filter(([, v]) => v && v !== '—') as [string, string][];
  $('dl').innerHTML = linhas.map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join('') +
    (it.dias !== null ? `<dt>Faltam</dt><dd><b style="color:var(--acc-t)">${esc(rotuloDias(it.dias))}</b></dd>` : '');

  const opcoes = it.status_possiveis.includes(it.status) ? it.status_possiveis : [it.status, ...it.status_possiveis];
  const ds = $<HTMLSelectElement>('dstatus');
  ds.innerHTML = opcoes.map((s) => `<option ${s === it.status ? 'selected' : ''}>${esc(s)}</option>`).join('');
  $<HTMLInputElement>('ddone').checked = it.feito;
  $('ddonel').textContent = it.rotulo_feito;
  mostrarSincronia();

  const cv = $<HTMLAnchorElement>('dcv');
  cv.hidden = it.categoria === 'pub';
  cv.href = urlCurriculo(it.chave);

  const go = $<HTMLAnchorElement>('dgo');
  go.hidden = !it.link;
  if (it.link) go.href = it.link;

  det.classList.add('open');
  det.setAttribute('aria-hidden', 'false');
  $('dx').focus();
}

function fecharFicha(): void {
  det.classList.remove('open');
  det.setAttribute('aria-hidden', 'true');
  selecionado = null;
}

async function salvarFicha(): Promise<void> {
  if (!selecionado) return;
  const status = $<HTMLSelectElement>('dstatus').value;
  const feito = $<HTMLInputElement>('ddone').checked;
  const chave = selecionado.chave;
  const marca = salvarMarcacao(chave, status, feito);
  montar();
  selecionado = itens.find((i) => i.chave === chave) ?? null;
  if (!marca) {
    $('dnote').textContent = 'Não consegui salvar: o navegador bloqueou o armazenamento local.';
    return;
  }
  if (!conectado()) {
    $('dnote').textContent = 'Salvo neste navegador.';
    return;
  }
  $('dnote').textContent = 'Salvando em todos os aparelhos…';
  const r = await enviarMarcacao(API_MARCACOES, lerSenha(), { chave, ...marca });
  if (r === 403) esquecerSenha();
  $('dnote').textContent = r === 200 ? 'Salvo no celular, no notebook e no widget.'
    : r === 403 ? 'A senha mudou: conecte este aparelho de novo. A marcação ficou salva só aqui.'
    : 'Salvo neste navegador. Não consegui sincronizar agora: tento de novo quando a página abrir.';
  mostrarSincronia(false);
}

/* sincronia entre aparelhos */
const conectado = (): boolean => !!dados?.sincronia && !!lerSenha();

function mostrarSincronia(nota = true): void {
  $('dsync').hidden = !dados?.sincronia || !!lerSenha();
  if (nota) {
    $('dnote').textContent = conectado()
      ? 'Suas marcações aparecem no celular, no notebook e no widget.'
      : 'Suas marcações ficam salvas neste navegador.';
  }
}

/** Manda ao servidor as marcações deste navegador mais novas que as sincronizadas (feitas offline ou antes de conectar). */
async function enviarPendentes(): Promise<void> {
  if (!dados || !conectado()) return;
  const marcas = lerMarcacoes();
  let mudou = false;
  for (const base of dados.itens) {
    const m = marcas[base.chave];
    if (m && (!base.marcado_em || m.em > base.marcado_em)) {
      const r = await enviarMarcacao(API_MARCACOES, lerSenha(), { chave: base.chave, ...m });
      if (r === 403) { esquecerSenha(); break; }
      if (r === 200) mudou = true;
    }
  }
  if (mudou) await buscarDados();
}

async function conectar(): Promise<void> {
  const campo = $<HTMLInputElement>('dsenha');
  const senha = campo.value;
  if (!senha) { campo.focus(); return; }
  $('dnote').textContent = 'Conferindo a senha…';
  const r = await enviarMarcacao(API_MARCACOES, senha, { verificar: true });
  if (r !== 200) {
    $('dnote').textContent = r === 403 ? 'Senha incorreta.' : 'Não consegui falar com o servidor agora. Tente de novo.';
    return;
  }
  guardarSenha(senha);
  campo.value = '';
  mostrarSincronia(false);
  $('dnote').textContent = 'Aparelho conectado. Enviando o que você já tinha marcado aqui…';
  await enviarPendentes();
  $('dnote').textContent = 'Aparelho conectado: suas marcações aparecem no celular, no notebook e no widget.';
}

/* currículo dentro do card */
async function alternarCurriculo(btn: HTMLButtonElement): Promise<void> {
  const card = btn.closest<HTMLElement>('.card')!;
  const aberto = card.querySelector('.cv-embed');
  if (aberto) {
    aberto.remove();
    card.classList.remove('cv-open');
    btn.textContent = 'Ver currículo para esta vaga';
    btn.setAttribute('aria-expanded', 'false');
    return;
  }
  const url = urlCurriculo(btn.dataset.cv!);
  btn.textContent = 'Montando o currículo…';
  try {
    const r = await fetch(`${url}?parte=bloco`);
    if (!r.ok) throw new Error(String(r.status));
    const html = await r.text();
    const semContato = !Object.values(lerContatos()).some((v) => v && v.trim());
    const div = document.createElement('div');
    div.className = 'cv-embed';
    div.innerHTML = `<div class="cv-acts">
        <a class="btn main" href="${esc(url)}?imprimir=1" target="_blank" rel="noopener">Baixar PDF</a>
        <a class="btn" href="${esc(url)}">${semContato ? 'Adicionar e-mail e telefone' : 'Abrir em página inteira'}</a>
      </div>${html}`;
    card.appendChild(div);
    mostrarContatos(div);
    card.classList.add('cv-open');
    btn.textContent = 'Fechar currículo';
    btn.setAttribute('aria-expanded', 'true');
    card.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } catch {
    btn.textContent = 'Não consegui montar o currículo. Tente de novo.';
  }
}

const guardarFiltros = () => salvarFiltros({ cat: atual, st: fstatus.value, mod: fmod.value });

/* eventos */
document.addEventListener('click', (e) => {
  const alvo = e.target as Element;
  const chip = alvo.closest<HTMLElement>('[data-c]');
  if (chip) {
    atual = chip.dataset.c!;
    guardarFiltros();
    render();
    return;
  }
  if (alvo.closest('a') || alvo.closest('.cv-embed')) return; // links e o currículo aberto não abrem a ficha
  const cvBtn = alvo.closest<HTMLButtonElement>('[data-cv]');
  if (cvBtn) {
    alternarCurriculo(cvBtn);
    return;
  }
  const k = alvo.closest<HTMLElement>('[data-k]');
  if (k && !det.contains(k)) abrirFicha(k.dataset.k!);
});
$('radar').addEventListener('keydown', (e) => {
  const b = (e.target as Element).closest<HTMLElement>('.blip');
  if (b && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    abrirFicha(b.dataset.k!);
  }
});
busca.addEventListener('input', renderGrade);
fstatus.addEventListener('change', () => { guardarFiltros(); renderGrade(); });
fmod.addEventListener('change', () => { guardarFiltros(); renderGrade(); });
$('dx').addEventListener('click', fecharFicha);
$('scrim').addEventListener('click', fecharFicha);
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && det.classList.contains('open')) fecharFicha(); });
$('dstatus').addEventListener('change', salvarFicha);
$('dsenhab').addEventListener('click', conectar);
$('dsenha').addEventListener('keydown', (e) => { if (e.key === 'Enter') conectar(); });
// ao voltar para a aba, traz o que foi marcado em outro aparelho
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible' && dados?.sincronia && !det.classList.contains('open')) buscarDados().catch(() => {});
});
$<HTMLInputElement>('ddone').addEventListener('change', (e) => {
  const marcado = (e.target as HTMLInputElement).checked;
  if (marcado && selecionado) {
    const ds = $<HTMLSelectElement>('dstatus');
    if (INICIAIS.includes(ds.value)) ds.value = selecionado.categoria === 'pub' ? 'Enviado' : 'Inscrito';
  }
  salvarFicha();
});

/* status no cabeçalho */
function pill(tipo: '' | 'live' | 'warn', texto: string): void {
  const p = $('sync');
  p.className = 'pill ' + tipo;
  p.querySelector('span')!.textContent = texto;
}

function renderPerfil(p: Perfil): void {
  $('crew-title').textContent = p.titulo;
  $('crew-text').innerHTML = p.resumo.map((t) => `<p>${esc(t)}</p>`).join('');
  $('crew-links').innerHTML = p.links.map((l) => `<a class="btn" href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.rotulo)}</a>`).join('');
  $('skills').innerHTML = p.competencias.map((c) =>
    `<div><h3>${esc(c.grupo)}</h3><ul>${c.itens.map((s) => `<li class="${c.destaques.includes(s) ? 'k' : ''}">${esc(s)}</li>`).join('')}</ul></div>`,
  ).join('');
  $('tl').innerHTML = p.trajetoria.map(([a, b]) => `<div><b>${esc(a)}</b><span>${esc(b)}</span></div>`).join('');
}

async function buscarDados(): Promise<void> {
  const r = await fetch(API, { cache: 'no-store' });
  if (!r.ok) throw new Error(String(r.status));
  dados = (await r.json()) as RespostaApi;
  cats = dados.categorias;
  nomeCat = Object.fromEntries(cats.map((c) => [c.chave, c.nome]));
  montar();
}

async function iniciar(): Promise<void> {
  fetch(API_PERFIL).then((r) => r.json()).then(renderPerfil).catch(() => { /* perfil é opcional */ });
  try {
    await buscarDados();
    const quando = fmtData(parseData(dados!.atualizado_em));
    // aviso visível quando a cópia da planilha passou de 2 dias sem atualização (a rotina é diária)
    const idade = diasAte(parseData(dados!.atualizado_em));
    if (idade !== null && idade < -2) pill('warn', `Planilha de ${quando}: desatualizada`);
    else pill('live', `Planilha de ${quando}`);
    $('stamp').textContent = `Dados da planilha de ${quando}`;
    enviarPendentes();
  } catch {
    pill('warn', 'Não consegui carregar os dados');
    $('grid').innerHTML = '<div class="empty">Não consegui carregar as oportunidades. Recarregue a página.</div>';
  }
}

iniciar();
