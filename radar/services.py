"""Leitura da planilha exportada e normalização das oportunidades.

A planilha original tem uma aba por categoria, e cada aba tem um layout de
colunas diferente. Aqui cada linha vira um dicionário com os mesmos campos,
pronto para o frontend desenhar o radar, os cards e a ficha de detalhe.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

DATA_FILE = Path(__file__).resolve().parent / "data" / "planilha.json"


@dataclass(frozen=True)
class Categoria:
    chave: str
    nome: str
    aba: str
    tipo: str  # "opp", "mes" ou "pub": define o layout de colunas da aba


CATEGORIAS = (
    Categoria("est", "Estágios", "Estágios", "opp"),
    Categoria("bol", "Bolsas", "Bolsas e Pesquisa", "opp"),
    Categoria("ext", "Exterior e verão", "Exterior e Summer", "opp"),
    Categoria("mes", "Mestrado", "Mestrado", "mes"),
    Categoria("pub", "Publicações", "Calendário de Submissões", "pub"),
    Categoria("des", "Desafios", "Desafios", "opp"),
)

STATUS_OPORTUNIDADE = ["Nova", "Interessado", "Inscrito", "Em processo", "Aprovado", "Recusado", "Encerrada", "Descartada"]
STATUS_MESTRADO = ["Aguardando edital", "Edital aberto", "Interessado", "Inscrito", "Em processo", "Aprovado", "Recusado", "Descartada"]
STATUS_PUBLICACAO = ["Aguardando chamada", "Aberta", "Enviado", "Aceito", "Recusado", "Encerrada"]
STATUS_ENCERRADOS = ["Encerrada", "Descartada", "Recusado"]

_DATA_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "TRUE" if valor else "FALSE"
    return str(valor).lstrip("'").strip()


def data_iso(valor: Any) -> str | None:
    """Devolve AAAA-MM-DD quando a célula é uma data; texto livre vira None."""
    m = _DATA_ISO.match(texto(valor))
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None


def booleano(valor: Any) -> bool:
    return valor is True or texto(valor).upper() in {"TRUE", "SIM", "VERDADEIRO"}


def data_br(iso: str | None) -> str:
    if not iso:
        return ""
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    a, m, d = iso.split("-")
    return f"{int(d)} {meses[int(m) - 1]} {a}"


def link_seguro(valor: Any) -> str | None:
    t = texto(valor)
    return t if t.startswith("https://") else None


def _chave(cat: str, titulo: str, org: str) -> str:
    return f"{cat}-" + hashlib.sha1(f"{titulo}|{org}".encode()).hexdigest()[:10]


def _campos(pares: list[tuple[str, str]]) -> list[list[str]]:
    return [[rotulo, valor] for rotulo, valor in pares if valor and valor != "—"]


def _linha_oportunidade(g) -> dict:
    prazo = data_iso(g(9))
    return {
        "titulo": texto(g(3)),
        "organizacao": texto(g(4)),
        "tipo": texto(g(2)),
        "area": texto(g(5)),
        "aderencia": texto(g(6)),
        "local": texto(g(7)),
        "remuneracao": texto(g(8)),
        "prazo": prazo,
        "prazo_texto": data_br(prazo) if prazo else texto(g(9)),
        "link": link_seguro(g(11)),
        "por_que": texto(g(12)),
        "status": texto(g(13)) or "Nova",
        "feito": booleano(g(14)),
        "status_possiveis": STATUS_OPORTUNIDADE,
        "rotulo_feito": "Já me inscrevi",
        "campos": _campos([
            ("Tipo", texto(g(2))),
            ("Área", texto(g(5))),
            ("Aderência", texto(g(6))),
            ("Modalidade e local", texto(g(7))),
            ("Remuneração", texto(g(8))),
            ("Prazo final", data_br(prazo) if prazo else texto(g(9))),
            ("Início", data_br(data_iso(g(10))) or texto(g(10))),
            ("Data da inscrição", data_br(data_iso(g(15))) or texto(g(15))),
            ("Observações", texto(g(16))),
            ("Encontrada em", data_br(data_iso(g(1))) or texto(g(1))),
        ]),
    }


def _linha_mestrado(g) -> dict:
    prazo = data_iso(g(10))
    return {
        "titulo": texto(g(0)),
        "organizacao": " · ".join(x for x in (texto(g(1)), texto(g(2))) if x),
        "tipo": "Mestrado",
        "area": texto(g(5)),
        "aderencia": texto(g(3)),
        "local": texto(g(2)),
        "remuneracao": texto(g(8)),
        "prazo": prazo,
        "prazo_texto": data_br(prazo) if prazo else texto(g(10)) or texto(g(9)),
        "link": link_seguro(g(11)),
        "por_que": texto(g(12)) or "Programa prioritário para o mestrado com ingresso em 2028.1.",
        "status": texto(g(13)) or "Aguardando edital",
        "feito": booleano(g(14)),
        "status_possiveis": STATUS_MESTRADO,
        "rotulo_feito": "Já me inscrevi",
        "campos": _campos([
            ("Prioridade", texto(g(3))),
            ("Nota CAPES", texto(g(4))),
            ("Linhas aderentes", texto(g(5))),
            ("Possíveis orientadores", texto(g(6))),
            ("Exigências", texto(g(7))),
            ("Bolsa", texto(g(8))),
            ("Edital 2028.1", texto(g(9))),
            ("Prazo final", data_br(prazo) if prazo else texto(g(10))),
            ("Observações", texto(g(16))),
        ]),
    }


def _linha_publicacao(g) -> dict:
    prazo = data_iso(g(5))
    encaixe = texto(g(3))
    return {
        "titulo": texto(g(0)),
        "organizacao": texto(g(1)),
        "tipo": "Publicação",
        "area": texto(g(1)),
        "aderencia": "",
        "local": texto(g(8)),
        "remuneracao": "",
        "prazo": prazo,
        "prazo_texto": data_br(prazo) if prazo else texto(g(5)),
        "link": link_seguro(g(9)),
        "por_que": f"Trabalho que se encaixa: {encaixe}" if encaixe else "",
        "status": texto(g(10)) or "Aguardando chamada",
        "feito": booleano(g(11)),
        "status_possiveis": STATUS_PUBLICACAO,
        "rotulo_feito": "Já enviei",
        "campos": _campos([
            ("Área", texto(g(1))),
            ("Trilha para graduando", texto(g(2))),
            ("Seu trabalho que encaixa", encaixe),
            ("Abertura 2027", texto(g(4))),
            ("Prazo final", data_br(prazo) if prazo else texto(g(5))),
            ("Notificação", texto(g(6))),
            ("Data do evento", texto(g(7))),
            ("Local e formato", texto(g(8))),
        ]),
    }


_LAYOUTS = {"opp": _linha_oportunidade, "mes": _linha_mestrado, "pub": _linha_publicacao}


def normalizar(planilha: dict) -> list[dict]:
    abas = planilha.get("abas", {})
    itens: list[dict] = []
    for cat in CATEGORIAS:
        for i, linha in enumerate(abas.get(cat.aba) or []):
            if not linha or all(v in (None, "") for v in linha):
                continue

            def g(n: int, linha=linha):
                return linha[n] if n < len(linha) else None

            item = _LAYOUTS[cat.tipo](g)
            if not item["titulo"]:
                continue
            item.update(
                chave=_chave(cat.chave, item["titulo"], item["organizacao"]),
                categoria=cat.chave,
                modalidade=modalidade(item["local"]),
                aba=cat.aba,
                linha=i + 2,  # linha 1 é o cabeçalho na planilha
            )
            itens.append(item)
    return deduplicar(itens)


def _sem_acento(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


_HIBRIDO_OU_PRESENCIAL = re.compile(
    r"^(hibrido ou presencial|presencial ou hibrido"
    r"|hibrido em (algumas|parte)\b.*\bpresencia(l|is)\b)"
)


def modalidade(local: str) -> str:
    """Modalidade indicada no início do texto de local, sem diferenciar acento ou maiúscula."""
    t = re.sub(r"\([^)]*\)", " ", _sem_acento(local))  # "Híbrido (3x/semana) ou presencial"
    t = " ".join(t.split())
    if _HIBRIDO_OU_PRESENCIAL.match(t):
        return "Híbrido ou presencial"
    for inicio, nome in (("presencial", "Presencial"), ("hibrido", "Híbrido"), ("remoto", "Remoto")):
        if t.startswith(inicio):
            return nome
    return "Não informado"


STATUS_INICIAIS = {"Nova", "Aguardando edital", "Aguardando chamada", "Aberta", "Edital aberto"}


def link_normalizado(link: str | None) -> str | None:
    """Mesmo endereço com ou sem www, barra final, parâmetros (?utm=...) ou âncora."""
    if not link:
        return None
    u = urlsplit(link.strip().lower())
    host = u.netloc.removeprefix("www.")
    caminho = u.path.rstrip("/")
    return f"{host}{caminho}" if host else None


def titulo_normalizado(titulo: str, org: str) -> str:
    """Título e organização sem acento, pontuação, travessões e espaços repetidos."""
    def limpa(t):
        return " ".join(re.sub(r"[^a-z0-9]+", " ", _sem_acento(t)).split())
    return f"{limpa(titulo)}|{limpa(org.split('(')[0])}"


def deduplicar(itens: list[dict]) -> list[dict]:
    """Junta linhas repetidas da mesma categoria (mesmo link ou mesmo título e organização).

    Fica a linha que o Delta já marcou (status diferente do inicial ou inscrição
    feita); se nenhuma foi marcada, fica a primeira.
    """
    vistos: dict[tuple, int] = {}
    saida: list[dict] = []
    for item in itens:
        chaves = [("t", item["categoria"], titulo_normalizado(item["titulo"], item["organizacao"]))]
        ln = link_normalizado(item.get("link"))
        if ln:
            chaves.append(("l", item["categoria"], ln))
        pos = next((vistos[c] for c in chaves if c in vistos), None)
        if pos is None:
            for c in chaves:
                vistos[c] = len(saida)
            saida.append(item)
            continue
        anterior = saida[pos]
        marcado = lambda x: x["feito"] or x["status"] not in STATUS_INICIAIS  # noqa: E731
        if marcado(item) and not marcado(anterior):
            saida[pos] = item
        for c in chaves:
            vistos[c] = pos
    return saida


@lru_cache(maxsize=1)
def carregar(caminho: Path = DATA_FILE) -> dict:
    planilha = json.loads(caminho.read_text(encoding="utf-8"))
    return {
        "atualizado_em": planilha.get("atualizado_em"),
        "categorias": [{"chave": c.chave, "nome": c.nome, "aba": c.aba} for c in CATEGORIAS],
        "status_encerrados": STATUS_ENCERRADOS,
        "itens": normalizar(planilha),
    }
