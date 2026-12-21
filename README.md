# Radar Delta

Radar pessoal de oportunidades para um estudante de Engenharia da Computação: estágios, bolsas de pesquisa, programas de verão no exterior, mestrado, congressos/revistas para publicação e desafios. Cada oportunidade vira um ponto num radar triangular, e **quanto mais perto do centro, mais perto do prazo final**.

Backend em **Django**, frontend em **TypeScript** (sem framework).

## Funcionalidades

- Radar em SVG com uma fatia por categoria, anéis de 7, 30, 90 dias e 6 meses, varredura animada e pulso nos prazos da semana
- Contagem regressiva do próximo prazo e lista dos cinco seguintes
- Indicadores: oportunidades abertas, prazos em 3 semanas, aderência alta, inscrições feitas
- Filtros por categoria, modalidade (presencial, híbrido, remoto) e status (em aberto, todas, inscritas, de interesse), com busca por texto
- Selo com a modalidade em cada card e na ficha de detalhe
- Ficha de detalhe com o motivo da aderência ao perfil, todos os campos da planilha e link oficial
- Marcação de status e "já me inscrevi", salva no navegador
- Seção de perfil com competências e trajetória
- **Currículo adaptado para cada vaga**, em português ou inglês, pronto para salvar em PDF

## Arquitetura

```
radar-delta/
├── manage.py
├── requirements.txt          # Django + WhiteNoise
├── radar_delta/              # projeto Django (settings, urls, wsgi)
├── radar/                    # app principal
│   ├── data/planilha.json    # exportação da planilha de oportunidades (fonte dos dados)
│   ├── data/palavras_chave.json  # palavras-chave extraídas das páginas das vagas
│   ├── services.py           # lê a planilha e normaliza cada aba num formato único
│   ├── perfil.py             # dados da seção de perfil
│   ├── curriculo.py          # currículo base e adaptação por vaga
│   ├── views.py              # página + API JSON
│   ├── management/commands/importar_planilha.py
│   ├── templates/radar/index.html
│   ├── static/radar/         # CSS, ícone e o JS compilado do TypeScript
│   └── tests.py
└── frontend/                 # código-fonte TypeScript
    ├── src/main.ts           # estado, filtros, cards, ficha de detalhe
    ├── src/radar.ts          # desenho do radar em SVG
    ├── src/marcacoes.ts      # marcações no localStorage e envio ao servidor
    ├── src/curriculo.ts      # contatos e PDF da página de currículo
    └── src/types.ts, util.ts
```

**Rotas**

| Rota | O que devolve |
| --- | --- |
| `/` | a página do radar |
| `/api/oportunidades/` | todas as oportunidades normalizadas, em JSON |
| `/api/perfil/` | os dados do perfil, em JSON |
| `/curriculo/<chave>/` | currículo adaptado para a vaga (`?lang=pt` ou `?lang=en`) |

### De onde vêm os dados

A planilha original tem uma aba por categoria, cada uma com colunas próprias. Ela fica exportada em `radar/data/planilha.json`, e `radar/services.py` transforma as linhas de todas as abas num formato único que a API entrega. Assim o site funciona em qualquer lugar sem depender de credenciais nem de serviço externo.

Uma rotina diária (8h, horário da Bahia) lê as abas da planilha pelo conector Claude Docs, salva cada leitura em uma pasta e roda:

```bash
python manage.py importar_claude_docs pasta_com_as_leituras/
python manage.py extrair_palavras_chave
```

O topo do site avisa quando a cópia da planilha passa de 2 dias sem atualização.

Também dá para atualizar a partir de um `.xlsx` exportado:

```bash
pip install openpyxl
python manage.py importar_planilha caminho/para/oportunidades.xlsx
```

Depois é só fazer commit e push.

### Currículo adaptado

O card de cada vaga tem o botão "Ver currículo para esta vaga", que abre o currículo ali mesmo, com o botão de baixar em PDF (também existe a página própria em `/curriculo/<chave>/`). O currículo segue o formato ATS: uma coluna, fonte padrão, títulos de seção em texto, sem tabelas nem ícones, cabendo em uma página A4. Ele parte do currículo base em `radar/curriculo.py` e usa as palavras-chave encontradas na página oficial da vaga:

- o texto é o seu currículo original, sem cargo-alvo no topo e sem menção ao TCC;
- uma frase só muda quando a vaga usa um termo equivalente a algo que você fez (por exemplo, "pipelines de dados (ETL)" no lugar de "processos de ETL" quando a vaga fala em engenharia de dados), e o resumo ganha uma frase sobre o que a vaga mais pede;
- dentro de cada grupo de habilidades, as que a vaga pede vêm primeiro; nenhuma lista solta de palavras-chave entra no currículo;
- o que a vaga pede e você ainda não tem aparece só na tela, como lacuna, e nunca entra no currículo;
- vagas no exterior saem em inglês (dá para trocar o idioma na página);
- e-mail, telefone e cidade são digitados na página e ficam só no navegador.

As palavras-chave ficam em `radar/data/palavras_chave.json`. Para extrair de novo depois de atualizar a planilha:

```bash
python manage.py extrair_palavras_chave
```

Páginas que não abrem caem no texto da própria planilha. Termos extras para uma vaga podem ir na lista `manuais` desse arquivo.

### Marcações

As marcações (status e "já me inscrevi") ficam no `localStorage` de cada navegador. Com a sincronia ligada, um aparelho conectado com a senha também as envia ao servidor, que as grava em `marcacoes.json` no branch `marcacoes` deste repositório (`radar/sincronia.py`). Assim o celular, o notebook e o widget mostram o mesmo, sem banco de dados, e quem visita o site sem a senha não altera nada. O branch fica separado do `main` para que uma marcação não gere um novo deploy.

Para ligar, defina no ambiente do servidor `GITHUB_TOKEN` (token com permissão de escrita no conteúdo deste repositório) e `RADAR_SENHA` (a senha que cada aparelho informa uma vez). Sem elas, o site funciona como antes, só com o `localStorage`.

## Rodando localmente

Requisitos: Python 3.12+ e Node 20+ (Node só para recompilar o TypeScript).

```bash
python -m venv .venv
.venv\Scripts\activate          # no Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver
```

Abra http://localhost:8000.

Para mexer no frontend:

```bash
cd frontend
npm install
npm run watch     # recompila a cada mudança
npm run build     # checa os tipos e gera o bundle minificado
```

O bundle (`radar/static/radar/js/`) fica versionado, então rodar o site não precisa de Node.

Testes:

```bash
python manage.py test
```

## Stack

Python 3.12 · Django 5.2 · WhiteNoise · TypeScript 5 · esbuild · Vercel
