# Radar Delta

Radar pessoal de oportunidades para um estudante de Engenharia da Computação: estágios, bolsas de pesquisa, programas de verão no exterior, mestrado, congressos/revistas para publicação e desafios. Cada oportunidade vira um ponto num radar triangular, e **quanto mais perto do centro, mais perto do prazo final**.

Backend em **Django**, frontend em **TypeScript** (sem framework), pronto para deploy no **Vercel**.

## Funcionalidades

- Radar em SVG com uma fatia por categoria, anéis de 7, 30, 90 dias e 6 meses, varredura animada e pulso nos prazos da semana
- Contagem regressiva do próximo prazo e lista dos cinco seguintes
- Indicadores: oportunidades abertas, prazos em 3 semanas, aderência alta, inscrições feitas
- Filtros por categoria, busca por texto e filtro por status (em aberto, todas, inscritas, de interesse)
- Ficha de detalhe com o motivo da aderência ao perfil, todos os campos da planilha e link oficial
- Marcação de status e "já me inscrevi", salva no navegador
- Seção de perfil com competências e trajetória

## Arquitetura

```
radar-delta/
├── manage.py
├── requirements.txt          # Django + WhiteNoise (o que o Vercel instala)
├── radar_delta/              # projeto Django (settings, urls, wsgi)
├── radar/                    # app principal
│   ├── data/planilha.json    # exportação da planilha de oportunidades (fonte dos dados)
│   ├── services.py           # lê a planilha e normaliza cada aba num formato único
│   ├── perfil.py             # dados da seção de perfil
│   ├── views.py              # página + API JSON
│   ├── management/commands/importar_planilha.py
│   ├── templates/radar/index.html
│   ├── static/radar/         # CSS, ícone e o JS compilado do TypeScript
│   └── tests.py
└── frontend/                 # código-fonte TypeScript
    ├── src/main.ts           # estado, filtros, cards, ficha de detalhe
    ├── src/radar.ts          # desenho do radar em SVG
    ├── src/marcacoes.ts      # marcações no localStorage
    └── src/types.ts, util.ts
```

**Rotas**

| Rota | O que devolve |
| --- | --- |
| `/` | a página do radar |
| `/api/oportunidades/` | todas as oportunidades normalizadas, em JSON |
| `/api/perfil/` | os dados do perfil, em JSON |

### De onde vêm os dados

A planilha original tem uma aba por categoria, cada uma com colunas próprias. Ela fica exportada em `radar/data/planilha.json`, e `radar/services.py` transforma as linhas de todas as abas num formato único que a API entrega. Assim o site funciona em qualquer lugar sem depender de credenciais nem de serviço externo.

Para atualizar, exporte a planilha em `.xlsx` e rode:

```bash
pip install openpyxl
python manage.py importar_planilha caminho/para/oportunidades.xlsx
```

Depois é só fazer commit e push: o Vercel publica a nova versão sozinho.

### Marcações

O site é público, então as marcações (status e "já me inscrevi") ficam no `localStorage` de cada navegador. Ninguém consegue alterar os dados de outra pessoa, e não é preciso banco de dados.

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

O bundle (`radar/static/radar/js/app.js`) fica versionado, então o deploy não precisa de Node.

Testes:

```bash
python manage.py test
```

## Deploy no Vercel

O Vercel detecta projetos Django sozinho (pelo `manage.py`), instala o `requirements.txt`, roda o `collectstatic` e serve os arquivos estáticos pela CDN.

1. Em [vercel.com/new](https://vercel.com/new), importe o repositório `radar-delta`.
2. Em **Environment Variables**, adicione `DJANGO_SECRET_KEY` com um valor aleatório e longo.
3. Clique em **Deploy**.

Para usar um domínio próprio, adicione-o em `DJANGO_ALLOWED_HOSTS` (separado por vírgula). Domínios `*.vercel.app` já são aceitos.

## Stack

Python 3.12 · Django 5.2 · WhiteNoise · TypeScript 5 · esbuild · Vercel
