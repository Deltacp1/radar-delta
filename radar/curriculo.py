"""Currículo base do Delta e a adaptação dele para cada vaga.

A regra é simples: nada é inventado. O currículo adaptado é o original, com
uma frase trocada só quando a página da vaga usa um termo equivalente a algo
que o Delta fez (por exemplo "pipelines de dados" no lugar de "processos de
ETL"). Não há cargo-alvo no topo, menção ao TCC nem lista solta de
palavras-chave. O que a vaga pede e o Delta não tem aparece só na tela, como
lacuna, e nunca vai para o currículo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field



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
class Item:
    """Uma frase do currículo original, com as versões que só entram quando a vaga pede.

    Cada versão é a mesma informação dita com o termo que a vaga usa. Nenhuma
    versão acrescenta algo que o Delta não fez.
    """
    texto: dict[str, str]
    tags: tuple[str, ...]
    versoes: tuple[tuple[tuple[str, ...], dict[str, str]], ...] = ()


@dataclass
class Experiencia:
    cargo: dict[str, str]
    lugar: dict[str, str]
    periodo: dict[str, str]
    itens: list[Item] = field(default_factory=list)


def _pe(pt, en):
    return {"pt": pt, "en": en}


def _i(pt, en, tags, *versoes):
    """versoes: (termos que ativam, texto pt, texto en)."""
    return Item(_pe(pt, en), tuple(tags), tuple((tuple(gatilhos), _pe(vpt, ven)) for gatilhos, vpt, ven in versoes))


# Currículo original do Delta. Cada frase leva as tags dos termos que ela comprova.
BASE = {
    "nome": "Rafael Hernanni",
    "links": [
        ("LinkedIn", "https://www.linkedin.com/in/rafael-hernanni/", "linkedin.com/in/rafael-hernanni"),
        ("GitHub", "https://github.com/Deltacp1", "github.com/Deltacp1"),
    ],
    "resumo": _i(
        "Estudante de Engenharia da Computação na UNIVASF, com conclusão prevista em 2027. Trabalho com dados desde 2025 "
        "na Comissão Própria de Avaliação da universidade, onde transformo dados brutos de mais de 500 pessoas em indicadores "
        "que a gestão acompanha. Também ensinei Python a mais de 300 alunos de escolas públicas e coordenei uma equipe de 35 pessoas.",
        "Computer Engineering student at UNIVASF (Brazil), graduating in 2027. I have worked with data since 2025 at the "
        "university's Institutional Assessment Committee, turning raw data from 500+ people into indicators that management "
        "follows. I also taught Python to 300+ public school students and led a team of 35 people.",
        (),
    ),
    # frase que fecha o resumo, conforme o que a vaga mais pede (só fatos do currículo)
    "foco": [
        (("ml", "ia", "ciencia_dados", "visao"),
         _pe("Tenho experiência prática com machine learning e IA aplicados a dados reais.",
             "I have hands-on experience with machine learning and AI applied to real data.")),
        (("eng_dados", "etl", "automacao", "pandas"),
         _pe("No dia a dia, cuido do ETL em Python e Pandas até os dados ficarem prontos para análise.",
             "Day to day, I handle ETL in Python and Pandas until the data is ready for analysis.")),
        (("dashboards", "bi", "analise_dados", "powerbi"),
         _pe("Levo a análise até quem decide, em dashboards fáceis de acompanhar.",
             "I take the analysis all the way to decision makers through easy-to-follow dashboards.")),
        (("web", "react", "javascript", "typescript", "apis", "mobile", "react_native", "dev_software", "node"),
         _pe("Fora dos dados, desenvolvo aplicações web e mobile em React e React Native integradas a APIs.",
             "Beyond data, I build web and mobile apps in React and React Native integrated with APIs.")),
    ],
    "formacao": [
        {
            "curso": _pe("Bacharelado em Engenharia da Computação", "B.Sc. in Computer Engineering"),
            "lugar": _pe("Universidade Federal do Vale do São Francisco (UNIVASF)", "Federal University of Vale do São Francisco (UNIVASF), Brazil"),
            "periodo": _pe("Conclusão prevista em 2027", "Expected graduation: 2027"),
            "tags": ("dev_software",),
        }
    ],
    "experiencias": [
        Experiencia(
            _pe("Estagiário em Análise de Dados", "Data Analysis Intern"),
            _pe("UNIVASF — Comissão Própria de Avaliação (CPA)", "UNIVASF — Institutional Assessment Committee (CPA)"),
            _pe("jan/2025 – atual", "Jan 2025 – present"),
            [
                _i("Construí processos de ETL em Python e Pandas com dados de mais de 500 docentes, discentes e funcionários.",
                   "Built ETL processes in Python and Pandas with data from 500+ faculty, students and staff.",
                   ("etl", "python", "pandas", "analise_dados", "eng_dados", "automacao"),
                   (("eng_dados",), "Construí pipelines de dados (ETL) em Python e Pandas com dados de mais de 500 docentes, discentes e funcionários.",
                    "Built data pipelines (ETL) in Python and Pandas with data from 500+ faculty, students and staff."),
                   (("automacao",), "Automatizei em Python e Pandas os processos de ETL com dados de mais de 500 docentes, discentes e funcionários.",
                    "Automated ETL processes in Python and Pandas with data from 500+ faculty, students and staff.")),
                _i("Desenvolvi dashboards institucionais para acompanhar os indicadores de avaliação da universidade.",
                   "Developed institutional dashboards to track the university's assessment indicators.",
                   ("dashboards", "bi", "analise_dados", "comunicacao"),
                   (("bi",), "Desenvolvi dashboards de BI para acompanhar os indicadores de avaliação da universidade.",
                    "Developed BI dashboards to track the university's assessment indicators."),
                   (("analise_dados",), "Analisei os dados de avaliação e desenvolvi dashboards institucionais para acompanhar os indicadores da universidade.",
                    "Analyzed assessment data and developed institutional dashboards to track the university's indicators.")),
                _i("Apliquei modelos de machine learning para predição sobre os dados institucionais.",
                   "Applied machine learning models for prediction on institutional data.",
                   ("ml", "ia", "ciencia_dados", "python"),
                   (("ia",), "Apliquei modelos de IA (machine learning) para predição sobre os dados institucionais.",
                    "Applied AI (machine learning) models for prediction on institutional data."),
                   (("ciencia_dados",), "Apliquei ciência de dados e modelos de machine learning para predição sobre os dados institucionais.",
                    "Applied data science and machine learning models for prediction on institutional data.")),
            ],
        ),
        Experiencia(
            _pe("Tutor de Programação", "Programming Tutor"),
            _pe("Carreta Digital (Governo Federal)", "Carreta Digital (Brazilian Federal Government)"),
            _pe("jul–out/2026", "Jul – Oct 2026"),
            [
                _i("Ensinei Python e ciência de dados a mais de 300 alunos de escolas públicas.",
                   "Taught Python and data science to 300+ public school students.",
                   ("ensino", "python", "ciencia_dados", "comunicacao"),
                   (("comunicacao",), "Expliquei Python e ciência de dados de forma acessível a mais de 300 alunos de escolas públicas.",
                    "Explained Python and data science in an accessible way to 300+ public school students.")),
                _i("Conduzi as aulas práticas em Google Colab e Jupyter.",
                   "Ran hands-on classes in Google Colab and Jupyter.",
                   ("jupyter", "python", "ensino"),
                   (("jupyter",), "Conduzi as aulas práticas em notebooks Jupyter e Google Colab.",
                    "Ran hands-on classes in Jupyter notebooks and Google Colab.")),
            ],
        ),
        Experiencia(
            _pe("Fundador e Coordenador do Setor de Satélites", "Founder and Coordinator of the Satellite Division"),
            _pe("Cactus Rockets Design", "Cactus Rockets Design (university rocketry team)"),
            _pe("nov/2024 – set/2026", "Nov 2024 – Sep 2026"),
            [
                _i("Fundei e coordenei uma equipe de 35 membros.",
                   "Founded and led a team of 35 members.",
                   ("lideranca", "gestao_projetos", "trabalho_equipe", "comunicacao"),
                   (("lideranca",), "Fundei o setor e liderei uma equipe de 35 membros.",
                    "Founded the division and led a team of 35 members.")),
                _i("Organizei o trabalho com Scrum e Notion.",
                   "Organized the work with Scrum and Notion.",
                   ("scrum", "notion", "gestao_projetos"),
                   (("scrum",), "Organizei o trabalho com métodos ágeis (Scrum) e Notion.",
                    "Organized the work with agile methods (Scrum) and Notion."),
                   (("gestao_projetos",), "Fiz a gestão dos projetos com Scrum e Notion.",
                    "Managed the projects with Scrum and Notion.")),
                _i("Desenvolvi rotinas em Python para tratar dados aeroespaciais.",
                   "Developed Python routines to process aerospace data.",
                   ("aeroespacial", "python", "automacao", "analise_dados"),
                   (("automacao",), "Automatizei em Python o tratamento de dados aeroespaciais.",
                    "Automated the processing of aerospace data in Python."),
                   (("analise_dados",), "Desenvolvi rotinas em Python para tratar e analisar dados aeroespaciais.",
                    "Developed Python routines to process and analyze aerospace data.")),
            ],
        ),
        Experiencia(
            _pe("Desenvolvedor Web/Mobile", "Web/Mobile Developer"),
            _pe("Mobiliano / Campus Mobile", "Mobiliano / Campus Mobile"),
            _pe("2025", "2025"),
            [
                _i("Desenvolvi um aplicativo em React integrado a APIs, com interface prototipada no Figma. Projeto finalista.",
                   "Developed a React app integrated with APIs, with the interface prototyped in Figma. Finalist project.",
                   ("react", "javascript", "apis", "figma", "web", "mobile", "dev_software"),
                   (("web",), "Desenvolvi uma aplicação web em React integrada a APIs, com interface prototipada no Figma. Projeto finalista.",
                    "Developed a React web application integrated with APIs, with the interface prototyped in Figma. Finalist project."),
                   (("figma",), "Desenvolvi um aplicativo em React integrado a APIs, com a interface (UI) prototipada no Figma. Projeto finalista.",
                    "Developed a React app integrated with APIs, with the user interface (UI) prototyped in Figma. Finalist project.")),
            ],
        ),
        Experiencia(
            _pe("Bolsista em Desenvolvimento de Software", "Software Development Fellow"),
            _pe("CEPEDI / RESTIC", "CEPEDI / RESTIC"),
            _pe("2024", "2024"),
            [
                _i("Desenvolvi um aplicativo em React Native.",
                   "Developed a React Native mobile app.",
                   ("react_native", "mobile", "javascript", "dev_software"),
                   (("mobile",), "Desenvolvi um aplicativo mobile em React Native.",
                    "Developed a mobile app in React Native.")),
            ],
        ),
    ],
    "projetos": [
        _i("Projetos de dados com dados de satélite e dados biomecânicos, usando Python, SQL, BI e Google Colab.",
           "Data projects on satellite and biomechanical data, using Python, SQL, BI and Google Colab.",
           ("aeroespacial", "python", "sql", "bi", "jupyter", "analise_dados", "pesquisa"),
           (("ciencia_dados",), "Projetos de ciência de dados com dados de satélite e dados biomecânicos, usando Python, SQL, BI e Google Colab.",
            "Data science projects on satellite and biomechanical data, using Python, SQL, BI and Google Colab."),
           (("analise_dados",), "Projetos de análise de dados com dados de satélite e dados biomecânicos, usando Python, SQL, BI e Google Colab.",
            "Data analysis projects on satellite and biomechanical data, using Python, SQL, BI and Google Colab.")),
        _i("NASA Space Apps Challenge 2024: reconhecido como Galactic Problem Solver.",
           "NASA Space Apps Challenge 2024: recognized as Galactic Problem Solver.",
           ("aeroespacial", "trabalho_equipe", "dev_software")),
        _i("Radar Delta: site em Django e TypeScript que organiza oportunidades num radar de prazos.",
           "Radar Delta: Django and TypeScript web app that organizes opportunities on a deadline radar.",
           ("python", "typescript", "web", "dev_software", "git", "apis"),
           (("apis",), "Radar Delta: site em Django e TypeScript, com uma API JSON própria, que organiza oportunidades num radar de prazos.",
            "Radar Delta: Django and TypeScript web app, with its own JSON API, that organizes opportunities on a deadline radar."),
           (("web",), "Radar Delta: aplicação web em Django e TypeScript que organiza oportunidades num radar de prazos.",
            "Radar Delta: Django and TypeScript web application that organizes opportunities on a deadline radar.")),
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
        "resumo": "Resumo Profissional", "experiencia": "Experiência Profissional",
        "formacao": "Formação Acadêmica", "projetos": "Projetos", "competencias": "Habilidades Técnicas",
        "certificacoes": "Certificações", "idiomas": "Idiomas",
    },
    "en": {
        "resumo": "Professional Summary", "experiencia": "Professional Experience",
        "formacao": "Education", "projetos": "Projects", "competencias": "Technical Skills",
        "certificacoes": "Certifications", "idiomas": "Languages",
    },
}

_COMPILADOS = {k: re.compile("|".join(t.padroes), re.I) for k, t in TERMOS.items()}


def encontrar_termos(texto: str) -> list[str]:
    """Termos do dicionário que aparecem no texto, na ordem de frequência."""
    contagem = {k: len(rx.findall(texto)) for k, rx in _COMPILADOS.items()}
    return [k for k, n in sorted(contagem.items(), key=lambda kv: -kv[1]) if n]


def _itens_base():
    for e in BASE["experiencias"]:
        yield from e.itens
    yield from BASE["projetos"]


def termos_do_curriculo() -> set[str]:
    tags: set[str] = set()
    for f in BASE["formacao"]:
        tags.update(f["tags"])
    for it in _itens_base():
        tags.update(it.tags)
        for gatilhos, _ in it.versoes:
            tags.update(gatilhos)
    for gatilhos, _ in BASE["foco"]:
        tags.update(gatilhos)
    for _, lista in BASE["competencias"]:
        tags.update(lista)
    tags.update({"ingles", "espanhol"})
    return {t for t in tags if TERMOS[t].no_curriculo}


def _escolher(item: Item, posicao: dict[str, int], lang: str) -> str:
    """Texto original, ou a versão com o termo que a vaga mais repete."""
    melhor, rank = item.texto, None
    for gatilhos, texto in item.versoes:
        r = min((posicao[g] for g in gatilhos if g in posicao), default=None)
        if r is not None and (rank is None or r < rank):
            melhor, rank = texto, r
    return melhor[lang]


def _resumo(posicao: dict[str, int], lang: str) -> str:
    texto = BASE["resumo"].texto[lang]
    candidatos = [(min(posicao[g] for g in gatilhos if g in posicao), frase)
                  for gatilhos, frase in BASE["foco"] if any(g in posicao for g in gatilhos)]
    if candidatos:
        texto += " " + min(candidatos, key=lambda c: c[0])[1][lang]
    return texto


def idioma_padrao(item: dict) -> str:
    return "en" if item["categoria"] == "ext" else "pt"


def adaptar(item: dict, extracao: dict | None, lang: str) -> dict:
    """Monta o currículo para uma oportunidade.

    O texto é o currículo original. Uma frase só muda quando a vaga usa um termo
    equivalente a algo que o Delta fez; aí entra a versão com o termo da vaga.
    Nada é acrescentado como lista de palavras-chave, e o que a vaga pede e ele
    não tem aparece só na tela, como lacuna.
    """
    tenho = termos_do_curriculo()
    vaga = list((extracao or {}).get("termos") or [])
    vaga += [t for t in (extracao or {}).get("manuais", []) if t in TERMOS and t not in vaga]
    chave = [t for t in vaga if t in tenho]  # o que a vaga pede e o Delta tem
    lacunas = [t for t in vaga if t not in tenho]
    posicao = {t: i for i, t in enumerate(chave)}

    competencias = []
    for grupo, lista in BASE["competencias"]:
        # o que a vaga pede vem primeiro dentro do grupo; nada entra ou sai
        ordenada = sorted(lista, key=lambda t: (posicao.get(t, len(lista) + 99), lista.index(t)))
        competencias.append({"grupo": grupo[lang], "itens": [getattr(TERMOS[t], lang) for t in ordenada]})

    return {
        "lang": lang,
        "r": ROTULOS[lang],
        "nome": BASE["nome"],
        "links": BASE["links"],
        "resumo": _resumo(posicao, lang),
        "chave": [getattr(TERMOS[t], lang) for t in chave],
        "lacunas": [getattr(TERMOS[t], lang) for t in lacunas],
        "formacao": [{"curso": f["curso"][lang], "lugar": f["lugar"][lang], "periodo": f["periodo"][lang]}
                     for f in BASE["formacao"]],
        "experiencias": [{
            "cargo": e.cargo[lang], "lugar": e.lugar[lang], "periodo": e.periodo[lang],
            "itens": [_escolher(it, posicao, lang) for it in e.itens],
        } for e in BASE["experiencias"]],
        "projetos": [_escolher(p, posicao, lang) for p in BASE["projetos"]],
        "competencias": competencias,
        "certificacoes": [c[lang] for c in BASE["certificacoes"]],
        "idiomas": [i[lang] for i in BASE["idiomas"]],
    }
