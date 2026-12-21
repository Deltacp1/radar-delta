"""Marcações ("já me inscrevi" e status) iguais em todos os aparelhos e no widget.

Ficam num arquivo marcacoes.json, num branch próprio do repositório no GitHub,
separado do main para não disparar um novo deploy a cada marcação. O site lê e
grava por aqui, com um token que só o servidor conhece, e o widget do celular lê
o mesmo arquivo. Sem as variáveis de ambiente, a sincronia fica desligada e as
marcações continuam só no navegador, como antes.

Variáveis: GITHUB_TOKEN (acesso de escrita ao conteúdo do repositório) e
RADAR_SENHA (senha que cada aparelho informa uma vez para poder gravar).
Opcionais: GITHUB_REPO (padrão Deltacp1/radar-delta) e MARCACOES_BRANCH (padrão marcacoes).
"""
from __future__ import annotations

import base64
import hmac
import json
import os
import time
import urllib.error
import urllib.request

ARQUIVO = "marcacoes.json"
_cache: dict = {"em": 0.0, "dados": None}
CACHE_SEGUNDOS = 20


def _repo() -> str:
    return os.environ.get("GITHUB_REPO", "Deltacp1/radar-delta")


def _branch() -> str:
    return os.environ.get("MARCACOES_BRANCH", "marcacoes")


def ativa() -> bool:
    return bool(os.environ.get("GITHUB_TOKEN") and os.environ.get("RADAR_SENHA"))


def senha_confere(senha: str | None) -> bool:
    certa = os.environ.get("RADAR_SENHA", "")
    return bool(certa) and hmac.compare_digest((senha or "").encode(), certa.encode())


def _pedido(metodo: str, corpo: dict | None = None) -> dict | None:
    url = f"https://api.github.com/repos/{_repo()}/contents/{ARQUIVO}"
    if metodo == "GET":
        url += f"?ref={_branch()}"
    req = urllib.request.Request(url, method=metodo, data=json.dumps(corpo).encode() if corpo else None, headers={
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "radar-delta",
    })
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404 and metodo == "GET":
            return None
        raise


def _ler_com_sha() -> tuple[dict, str | None]:
    resp = _pedido("GET")
    if resp is None:
        return {}, None
    return json.loads(base64.b64decode(resp["content"]) or b"{}"), resp["sha"]


def ler() -> dict:
    """Marcações atuais por chave; {} se a sincronia estiver desligada ou o GitHub falhar."""
    if not ativa():
        return {}
    if _cache["dados"] is not None and time.time() - _cache["em"] < CACHE_SEGUNDOS:
        return _cache["dados"]
    try:
        dados, _ = _ler_com_sha()
    except (urllib.error.URLError, OSError, ValueError, KeyError):
        return _cache["dados"] or {}
    _cache.update(em=time.time(), dados=dados)
    return dados


def salvar(chave: str, status: str, feito: bool, em: str, aba: str = "", titulo: str = "", organizacao: str = "") -> dict:
    """Grava uma marcação; a mais recente vence. Tenta de novo se outro aparelho gravou junto.
    Aba, título e organização vão junto para o widget achar a linha da planilha sem calcular a chave."""
    for _ in range(3):
        dados, sha = _ler_com_sha()
        atual = dados.get(chave)
        if atual and atual.get("em", "") > em:
            break  # outro aparelho marcou depois: mantém a dele
        dados[chave] = {"status": status, "feito": feito, "em": em, "aba": aba, "titulo": titulo, "organizacao": organizacao}
        corpo = {
            "message": f"Marcação: {chave} → {status}{' (feito)' if feito else ''}",
            "content": base64.b64encode(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True).encode()).decode(),
            "branch": _branch(),
        }
        if sha:
            corpo["sha"] = sha
        try:
            _pedido("PUT", corpo)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (409, 422):
                raise
    _cache.update(em=time.time(), dados=dados)
    return dados


def aplicar(itens: list[dict], marcas: dict) -> list[dict]:
    """Devolve os itens com status e "feito" trocados pelas marcações sincronizadas."""
    if not marcas:
        return itens
    saida = []
    for i in itens:
        m = marcas.get(i["chave"])
        if m:
            i = {**i, "status": m.get("status") or i["status"], "feito": bool(m.get("feito")), "marcado_em": m.get("em")}
        saida.append(i)
    return saida
