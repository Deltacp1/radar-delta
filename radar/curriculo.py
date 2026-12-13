"""Currículo base do Delta e a adaptação dele para cada vaga.

A regra é simples: nada é inventado. O currículo adaptado usa só o que está no
currículo base. O que muda de uma vaga para outra é a ordem das experiências,
o resumo, as competências que aparecem primeiro e os termos destacados, que
seguem as palavras-chave encontradas na página da vaga. O que a vaga pede e o
Delta não tem aparece só na tela, como lacuna, e nunca vai para o currículo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from django.utils.html import escape
from django.utils.safestring import mark_safe


@dataclass(frozen=True)
class Termo:
    pt: str
    en: str
    padroes: tuple[str, ...]
    no_curriculo: bool = True  # False: só serve para mostrar lacunas


def _t(pt, en, *padroes, tem=True):
    return Termo(pt, en, tuple(padroes), tem)


# Dicionário de palavras-chave. A chave é o identificador usado nas tags do
# currículo base; os padrões (regex, sem diferenciar maiúsculas) são procurados
# no texto da página da vaga, em português e em inglês.
TERMOS: dict[str, Termo] = {
    # dados
    "analise_dados": _t("Análise de Dados", "Data Analysis", r"an[aá]lise de dados", r"analista de dados", r"data analy[sz]", r"\banalytics\b"),
    "ciencia_dados": _t("Ciência de Dados", "Data Science", r"ci[eê]ncia de dados", r"cientista de dados", r"data scien"),
    "eng_dados": _t("Engenharia de Dados", "Data Engineering", r"engenharia de dados", r"engenheir[oa] de dados", r"data engineer"),
    "bi": _t("Business Intelligence", "Business Intelligence", r"\bbi\b", r"business intelligence", r"intelig[eê]ncia de neg[oó]cios"),
    "etl": _t("ETL", "ETL", r"\betl\b", r"pipelines? de dados", r"data pipelines?", r"tratamento de dados", r"data wrangling"),
    "dashboards": _t("Dashboards", "Dashboards", r"dashboards?", r"pain[eé]is", r"relat[oó]rios gerenciais"),
    "python": _t("Python", "Python", r"\bpython\b"),
    "pandas": _t("Pandas", "Pandas", r"\bpandas\b"),
    "sql": _t("SQL", "SQL", r"\bsql\b", r"banco de dados", r"bancos de dados", r"databases?"),
    "postgresql": _t("PostgreSQL", "PostgreSQL", r"postgre"),
    "mysql": _t("MySQL", "MySQL", r"\bmysql\b"),
    "powerbi": _t("Power BI", "Power BI", r"power\s?bi"),
    "excel": _t("Excel", "Excel", r"\bexcel\b", r"planilhas?", r"spreadsheets?"),
    "ml": _t("Machine Learning", "Machine Learning", r"machine learning", r"aprendizado de m[aá]quina", r"\bml\b", r"modelos preditivos", r"predictive model"),
    "ia": _t("Inteligência Artificial", "Artificial Intelligence", r"intelig[eê]ncia artificial", r"artificial intelligence", r"\bia\b", r"\bai\b", r"ia generativa", r"generative ai"),
    "visao": _t("Visão Computacional", "Computer Vision", r"vis[aã]o computacional", r"computer vision", r"processamento de imagens?", r"image processing"),
    "jupyter": _t("Jupyter / Google Colab", "Jupyter / Google Colab", r"jupyter", r"\bcolab\b", r"notebooks?"),
    "automacao": _t("Automação com Python", "Python Automation", r"automa[cç][aã]o", r"automati[zs]", r"\brpa\b"),
    "pesquisa": _t("Pesquisa", "Research", r"projetos? de pesquisa", r"pesquisa cient[ií]fica", r"inicia[cç][aã]o cient[ií]fica", r"\bresearch\b"),
    # desenvolvimento
    "javascript": _t("JavaScript", "JavaScript", r"javascript"),
    "typescript": _t("TypeScript", "TypeScript", r"typescript"),
    "react": _t("React", "React", r"\breact(?!\s*native)\b", r"react\.js", r"reactjs"),
    "react_native": _t("React Native", "React Native", r"react\s*native"),
    "node": _t("Node.js", "Node.js", r"node\.?js", r"\bnode\b"),
    "nextjs": _t("Next.js", "Next.js", r"next\.?js"),
    "laravel": _t("Laravel", "Laravel", r"laravel", r"\bphp\b"),
    "flutter": _t("Flutter", "Flutter", r"flutter", r"\bdart\b"),
    "html_css": _t("HTML/CSS", "HTML/CSS", r"\bhtml", r"\bcss\b"),
    "cpp": _t("C++", "C++", r"c\+\+"),
    "web": _t("Desenvolvimento Web", "Web Development", r"desenvolvimento web", r"web development", r"front-?end", r"full-?stack", r"aplica[cç][oõ]es web", r"web applications?"),
    "mobile": _t("Desenvolvimento Mobile", "Mobile Development", r"desenvolvimento mobile", r"mobile development", r"aplicativos? m[oó]veis", r"\bandroid\b", r"\bios\b", r"mobile apps?"),
    "apis": _t("APIs", "APIs", r"\bapis?\b", r"\brest\b", r"integra[cç][aã]o de sistemas"),
    "figma": _t("Figma", "Figma", r"figma", r"\bux\b", r"\bui\b", r"prototip"),
    "dev_software": _t("Desenvolvimento de Software", "Software Development", r"desenvolvimento de software", r"software development", r"desenvolvimento de sistemas", r"programa[cç][aã]o", r"programming"),
    # organização e pessoas
    "git": _t("Git/GitHub", "Git/GitHub", r"\bgit\b", r"github", r"versionamento", r"version control"),
    "scrum": _t("Scrum / Métodos Ágeis", "Scrum / Agile", r"scrum", r"[aá]geis", r"\bagile\b", r"kanban"),
    "notion": _t("Notion", "Notion", r"notion"),
    "trello": _t("Trello", "Trello", r"trello"),
    "lideranca": _t("Liderança", "Leadership", r"lideran[cç]a", r"leadership", r"liderar", r"\blead\b"),
    "gestao_projetos": _t("Gestão de Projetos", "Project Management", r"gest[aã]o de projetos", r"project management", r"gerenciamento de projetos"),
    "comunicacao": _t("Comunicação", "Communication", r"comunica[cç][aã]o", r"communication"),
    "trabalho_equipe": _t("Trabalho em Equipe", "Teamwork", r"trabalho em equipe", r"teamwork", r"colabora[cç][aã]o", r"collaborat"),
    "ensino": _t("Ensino de Programação", "Programming Education", r"ensino de programa", r"ensino de computa", r"\bensinar\b", r"\bteaching\b", r"\btutor(ia|es)?\b", r"monitoria"),
    "aeroespacial": _t("Dados Aeroespaciais", "Aerospace Data", r"aeroespacial", r"aerospace", r"sat[eé]lites?", r"satellites?", r"cubesat", r"espacial", r"\bspace\b"),
    "ingles": _t("Inglês avançado", "Advanced English", r"ingl[eê]s", r"english"),
    "espanhol": _t("Espanhol intermediário", "Intermediate Spanish", r"espanhol", r"spanish"),
    # pedidos com frequência que o Delta ainda não tem: viram lacuna, não currículo
    "estatistica": _t("Estatística", "Statistics", r"estat[ií]stic", r"statistic", tem=False),
    "econometria": _t("Econometria", "Econometrics", r"econometr", tem=False),
    "cloud": _t("Cloud (AWS, Azure, GCP)", "Cloud (AWS, Azure, GCP)", r"\bcloud\b", r"nuvem", r"\baws\b", r"azure", r"\bgcp\b", r"google cloud", tem=False),
    "java": _t("Java", "Java", r"\bjava\b(?!script)", tem=False),
    "docker": _t("Docker / Kubernetes", "Docker / Kubernetes", r"docker", r"kubernetes", r"containers?", tem=False),
    "spark": _t("Spark / Big Data", "Spark / Big Data", r"\bspark\b", r"big data", r"hadoop", r"databricks", tem=False),
    "linguagem_r": _t("Linguagem R", "R language", r"linguagem r\b", r"\br studio", r"rstudio", tem=False),
    "sap": _t("SAP", "SAP", r"\bsap\b", tem=False),
    "fisica": _t("Física", "Physics", r"f[ií]sica de part[ií]culas", r"particle physics", r"\bphysics\b", tem=False),
}


@dataclass
class Experiencia:
    cargo: dict[str, str]
    lugar: dict[str, str]
    periodo: dict[str, str]
    itens: list[tuple[dict[str, str], tuple[str, ...]]] = field(default_factory=list)


def _pe(pt, en):
    return {"pt": pt, "en": en}


# Currículo base: tudo aqui vem do perfil do Delta (radar/perfil-e-regras.md).
# Cada item de experiência leva as tags dos termos que ele comprova.
BASE = {
    "nome": "Rafael Hernanni",
    "apelido": "Delta",
    "titulo": _pe("Estudante de Engenharia da Computação", "Computer Engineering Student"),
    "links": [
        ("LinkedIn", "https://www.linkedin.com/in/rafael-hernanni/", "linkedin.com/in/rafael-hernanni"),
        ("GitHub", "https://github.com/Deltacp1", "github.com/Deltacp1"),
    ],
    "formacao": [
        {
            "curso": _pe("Bacharelado em Engenharia da Computação", "B.Sc. in Computer Engineering"),
            "lugar": _pe("Universidade Federal do Vale do São Francisco (UNIVASF)", "Federal University of Vale do São Francisco (UNIVASF), Brazil"),
            "periodo": _pe("Conclusão prevista em 2027", "Expected graduation: 2027"),
            "detalhe": _pe("TCC em Visão Computacional.", "Undergraduate thesis in Computer Vision."),
            "tags": ("visao", "pesquisa", "dev_software"),
        }
    ],
    "experiencias": [
        Experiencia(
            _pe("Estagiário em Análise de Dados", "Data Analysis Intern"),
            _pe("UNIVASF — Comissão Própria de Avaliação (CPA)", "UNIVASF — Institutional Assessment Committee (CPA)"),
            _pe("jan/2025 – atual", "Jan 2025 – present"),
            [
                (_pe("Construí processos de ETL em Python e Pandas com dados de mais de 500 docentes, discentes e funcionários.",
                     "Built ETL processes in Python and Pandas with data from 500+ faculty, students and staff."),
                 ("etl", "python", "pandas", "analise_dados", "eng_dados", "automacao")),
                (_pe("Desenvolvi dashboards institucionais para acompanhar os indicadores de avaliação da universidade.",
                     "Developed institutional dashboards to track the university's assessment indicators."),
                 ("dashboards", "bi", "analise_dados", "comunicacao")),
                (_pe("Apliquei modelos de machine learning para predição sobre os dados institucionais.",
                     "Applied machine learning models for prediction on institutional data."),
                 ("ml", "ia", "ciencia_dados", "python")),
            ],
        ),
        Experiencia(
            _pe("Tutor de Programação", "Programming Tutor"),
            _pe("Carreta Digital (Governo Federal)", "Carreta Digital (Brazilian Federal Government)"),
            _pe("jul–out/2026", "Jul – Oct 2026"),
            [
                (_pe("Ensinei Python e ciência de dados a mais de 300 alunos de escolas públicas.",
                     "Taught Python and data science to 300+ public school students."),
                 ("ensino", "python", "ciencia_dados", "comunicacao")),
                (_pe("Conduzi as aulas práticas em Google Colab e Jupyter.",
                     "Ran hands-on classes in Google Colab and Jupyter."),
                 ("jupyter", "python", "ensino")),
            ],
        ),
        Experiencia(
            _pe("Fundador e Coordenador do Setor de Satélites", "Founder and Coordinator of the Satellite Division"),
            _pe("Cactus Rockets Design", "Cactus Rockets Design (university rocketry team)"),
            _pe("nov/2024 – set/2026", "Nov 2024 – Sep 2026"),
            [
                (_pe("Fundei e coordenei uma equipe de 35 membros.",
                     "Founded and led a team of 35 members."),
                 ("lideranca", "gestao_projetos", "trabalho_equipe", "comunicacao")),
                (_pe("Organizei o trabalho com Scrum e Notion.",
                     "Organized the work with Scrum and Notion."),
                 ("scrum", "notion", "gestao_projetos")),
                (_pe("Desenvolvi rotinas em Python para tratar dados aeroespaciais.",
                     "Developed Python routines to process aerospace data."),
                 ("aeroespacial", "python", "automacao", "analise_dados")),
            ],
        ),
        Experiencia(
            _pe("Desenvolvedor Web/Mobile", "Web/Mobile Developer"),
            _pe("Mobiliano / Campus Mobile", "Mobiliano / Campus Mobile"),
            _pe("2025", "2025"),
            [
                (_pe("Desenvolvi um aplicativo em React integrado a APIs, com interface prototipada no Figma. Projeto finalista.",
                     "Developed a React app integrated with APIs, with the interface prototyped in Figma. Finalist project."),
                 ("react", "javascript", "apis", "figma", "web", "mobile", "dev_software")),
            ],
        ),
        Experiencia(
            _pe("Bolsista em Desenvolvimento de Software", "Software Development Fellow"),
            _pe("CEPEDI / RESTIC", "CEPEDI / RESTIC"),
            _pe("2024", "2024"),
            [
                (_pe("Desenvolvi um aplicativo em React Native.",
                     "Developed a React Native mobile app."),
                 ("react_native", "mobile", "javascript", "dev_software")),
            ],
        ),
    ],
    "projetos": [
        (_pe("Projetos de dados com dados de satélite e dados biomecânicos, usando Python, SQL, BI e Google Colab.",
             "Data projects on satellite and biomechanical data, using Python, SQL, BI and Google Colab."),
         ("aeroespacial", "python", "sql", "bi", "jupyter", "analise_dados", "pesquisa")),
        (_pe("NASA Space Apps Challenge 2024: reconhecido como Galactic Problem Solver.",
             "NASA Space Apps Challenge 2024: recognized as Galactic Problem Solver."),
         ("aeroespacial", "trabalho_equipe", "dev_software")),
        (_pe("Radar Delta: site em Django e TypeScript que organiza oportunidades num radar de prazos.",
             "Radar Delta: Django and TypeScript web app that organizes opportunities on a deadline radar."),
         ("python", "typescript", "web", "dev_software", "git")),
    ],
    "competencias": [
        (_pe("Dados", "Data"), ["python", "pandas", "sql", "postgresql", "mysql", "powerbi", "excel", "etl", "ml", "dashboards", "visao", "jupyter"]),
        (_pe("Desenvolvimento", "Development"), ["javascript", "typescript", "react", "react_native", "node", "nextjs", "laravel", "flutter", "html_css", "cpp"]),
        (_pe("Ferramentas e métodos", "Tools and methods"), ["git", "scrum", "notion", "trello"]),
        (_pe("Comportamentais", "Soft skills"), ["lideranca", "gestao_projetos", "comunicacao", "trabalho_equipe"]),
    ],
    "certificacoes": [
        _pe("Intensivão de Dados (2026)", "Data Intensive Course (2026)"),
        _pe("Tutor de Python — Carreta Digital (2026)", "Python Tutor — Carreta Digital (2026)"),
        _pe("Avanti Bootcamp Ciência de Dados (2025)", "Avanti Data Science Bootcamp (2025)"),
        _pe("NASA Space Apps — Galactic Problem Solver (2024)", "NASA Space Apps — Galactic Problem Solver (2024)"),
        _pe("Minicurso de Python — Agência Espacial Brasileira (2024)", "Python Short Course — Brazilian Space Agency (2024)"),
    ],
    "idiomas": [
        _pe("Português: nativo", "Portuguese: native"),
        _pe("Inglês: avançado", "English: advanced"),
        _pe("Espanhol: intermediário", "Spanish: intermediate"),
    ],
}

# Títulos de seção no padrão que os sistemas ATS reconhecem.
ROTULOS = {
    "pt": {
        "resumo": "Resumo Profissional", "chave": "Principais Competências", "experiencia": "Experiência Profissional",
        "formacao": "Formação Acadêmica", "projetos": "Projetos", "competencias": "Habilidades Técnicas",
        "certificacoes": "Certificações", "idiomas": "Idiomas",
    },
    "en": {
        "resumo": "Professional Summary", "chave": "Core Competencies", "experiencia": "Professional Experience",
        "formacao": "Education", "projetos": "Projects", "competencias": "Technical Skills",
        "certificacoes": "Certifications", "idiomas": "Languages",
    },
}

_COMPILADOS = {k: re.compile("|".join(t.padroes), re.I) for k, t in TERMOS.items()}


def encontrar_termos(texto: str) -> list[str]:
    """Termos do dicionário que aparecem no texto, na ordem de frequência."""
    contagem = {k: len(rx.findall(texto)) for k, rx in _COMPILADOS.items()}
    return [k for k, n in sorted(contagem.items(), key=lambda kv: -kv[1]) if n]


def termos_do_curriculo() -> set[str]:
    tags: set[str] = set()
    for f in BASE["formacao"]:
        tags.update(f["tags"])
    for e in BASE["experiencias"]:
        for _, t in e.itens:
            tags.update(t)
    for _, t in BASE["projetos"]:
        tags.update(t)
    for _, lista in BASE["competencias"]:
        tags.update(lista)
    tags.update({"ingles", "espanhol"})
    return {t for t in tags if TERMOS[t].no_curriculo}


def _destacar(texto: str, termos: list[str]) -> str:
    """Escapa o texto e põe em negrito os trechos que batem com os termos da vaga."""
    if not termos:
        return escape(texto)
    # \w* completa a palavra quando o padrão é um prefixo ("data scien" -> "data science")
    rx = re.compile("|".join(f"(?:{p})\\w*" for k in termos for p in TERMOS[k].padroes), re.I)
    partes, pos = [], 0
    for m in rx.finditer(texto):
        if not m.group(0).strip():
            continue
        partes.append(escape(texto[pos:m.start()]))
        partes.append(f"<strong>{escape(m.group(0))}</strong>")
        pos = m.end()
    partes.append(escape(texto[pos:]))
    return "".join(partes)


COMPORTAMENTAIS = {"comunicacao", "trabalho_equipe", "lideranca", "gestao_projetos", "ingles", "espanhol", "pesquisa"}


def _resumo(lang: str, item: dict, chave: list[str]) -> str:
    # no resumo, as competências técnicas vêm antes das comportamentais
    ordem = [k for k in chave if k not in COMPORTAMENTAIS] + [k for k in chave if k in COMPORTAMENTAIS]
    nomes = [getattr(TERMOS[k], lang) for k in ordem[:4]]
    lista = ", ".join(nomes[:-1]) + (f" {'e' if lang == 'pt' else 'and'} " + nomes[-1] if len(nomes) > 1 else (nomes[0] if nomes else ""))
    alvo = item["titulo"]
    org = item["organizacao"].split(" (")[0]
    if lang == "en":
        base = ("Computer Engineering student at UNIVASF (Brazil), graduating in 2027, with a thesis in Computer Vision "
                "and hands-on experience in data analysis since 2025.")
        foco = f" Strengths most relevant to this role: {lista}." if lista else ""
        return f"{base}{foco} Applying for: {alvo} ({org})."
    base = ("Estudante de Engenharia da Computação na UNIVASF, com conclusão prevista em 2027, TCC em Visão Computacional "
            "e experiência prática em análise de dados desde 2025.")
    foco = f" Pontos fortes para esta vaga: {lista}." if lista else ""
    return f"{base}{foco} Candidatura: {alvo} ({org})."


def idioma_padrao(item: dict) -> str:
    return "en" if item["categoria"] == "ext" else "pt"


def adaptar(item: dict, extracao: dict | None, lang: str) -> dict:
    """Monta o currículo adaptado para uma oportunidade."""
    tenho = termos_do_curriculo()
    vaga = list((extracao or {}).get("termos") or [])
    vaga += [t for t in (extracao or {}).get("manuais", []) if t in TERMOS and t not in vaga]
    chave = [t for t in vaga if t in tenho]  # o que a vaga pede e o Delta tem
    lacunas = [t for t in vaga if t not in tenho]
    peso = {t: len(vaga) - i for i, t in enumerate(vaga)}

    def pontos(tags):
        return sum(peso.get(t, 0) for t in tags)

    experiencias = []
    for ordem, e in enumerate(BASE["experiencias"]):
        itens = sorted(e.itens, key=lambda it: -pontos(it[1]))
        experiencias.append({
            "cargo": e.cargo[lang], "lugar": e.lugar[lang], "periodo": e.periodo[lang],
            "itens": [mark_safe(_destacar(txt[lang], [t for t in tags if t in chave])) for txt, tags in itens],
            "_pontos": sum(pontos(t) for _, t in e.itens), "_ordem": ordem,
        })
    # as duas experiências mais aderentes sobem; o resto mantém a ordem cronológica
    topo = sorted(experiencias, key=lambda x: (-x["_pontos"], x["_ordem"]))[:2]
    topo = sorted(topo, key=lambda x: x["_ordem"]) if not any(x["_pontos"] for x in topo) else topo
    experiencias = topo + [x for x in experiencias if x not in topo]

    projetos = sorted(BASE["projetos"], key=lambda p: -pontos(p[1]))
    competencias = []
    for grupo, lista in BASE["competencias"]:
        ordenada = sorted(lista, key=lambda t: (t not in chave, lista.index(t)))
        competencias.append({
            "grupo": grupo[lang],
            "itens": [{"nome": getattr(TERMOS[t], lang), "destaque": t in chave} for t in ordenada],
        })

    return {
        "lang": lang,
        "r": ROTULOS[lang],
        "nome": BASE["nome"],
        "titulo": BASE["titulo"][lang],
        "links": BASE["links"],
        "resumo": _resumo(lang, item, chave),
        "chave": [getattr(TERMOS[t], lang) for t in chave],
        "lacunas": [getattr(TERMOS[t], lang) for t in lacunas],
        "formacao": [{
            "curso": f["curso"][lang], "lugar": f["lugar"][lang], "periodo": f["periodo"][lang],
            "detalhe": mark_safe(_destacar(f["detalhe"][lang], [t for t in f["tags"] if t in chave])),
        } for f in BASE["formacao"]],
        "experiencias": experiencias,
        "projetos": [mark_safe(_destacar(p[0][lang], [t for t in p[1] if t in chave])) for p in projetos],
        "competencias": competencias,
        "certificacoes": [c[lang] for c in BASE["certificacoes"]],
        "idiomas": [i[lang] for i in BASE["idiomas"]],
    }
