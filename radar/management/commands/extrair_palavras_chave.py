"""Lê a página oficial de cada vaga e guarda as palavras-chave encontradas.

Uso:
    python manage.py extrair_palavras_chave            # todas as vagas
    python manage.py extrair_palavras_chave --so est-abc123

O resultado vai para radar/data/palavras_chave.json, que o site usa para montar
o currículo adaptado. Páginas que não abrem (ou que só carregam com JavaScript)
caem no texto da própria planilha. Termos que você quiser forçar para uma vaga
podem ir na lista "manuais" desse arquivo, e são mantidos entre execuções.
"""
import datetime as dt
import html
import json
import re
import urllib.request

from django.core.management.base import BaseCommand

from radar.curriculo import encontrar_termos
from radar.services import carregar
from radar.palavras import PALAVRAS_FILE, ler_palavras

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
CATEGORIAS_COM_CURRICULO = {"est", "bol", "ext", "des", "mes"}
# lista de resultados do Indeed (/q-...): o texto mistura os requisitos de várias vagas
LISTA_DE_BUSCA = re.compile(r"^https://([a-z]+\.)?indeed\.com/(q-|jobs\b)")


def texto_da_pagina(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        bruto = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    bruto = re.sub(r"(?s)<!--.*?-->", " ", bruto)
    bruto = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|header)\b.*?</\1>", " ", bruto)
    bruto = re.sub(r"(?s)<[^>]+>", " ", bruto)
    texto = re.sub(r"\s+", " ", html.unescape(bruto)).strip()
    # avisos de navegador ("habilite o JavaScript") não são requisitos da vaga
    return re.sub(r"(?i)[^.]{0,60}\bjavascript\b[^.]{0,60}(habilit|ativ|enable|disabled|desativad|required|necess)[^.]*", " ", texto)


def texto_da_planilha(item: dict) -> str:
    campos = " ".join(v for _, v in item.get("campos", []))
    return " ".join([item["titulo"], item["area"], item["por_que"], campos])


class Command(BaseCommand):
    help = "Extrai as palavras-chave da página de cada vaga para o currículo adaptado"

    def add_arguments(self, parser):
        parser.add_argument("--so", help="Chave de uma oportunidade específica")
        parser.add_argument("--offline", action="store_true", help="Usa só o texto da planilha, sem abrir as páginas")

    def handle(self, so=None, offline=False, **opts):
        atual = ler_palavras()
        hoje = dt.date.today().isoformat()
        for item in carregar()["itens"]:
            if item["categoria"] not in CATEGORIAS_COM_CURRICULO or (so and item["chave"] != so):
                continue
            antigo = atual.get(item["chave"], {})
            fonte, texto = "planilha", ""
            if item["link"] and not offline and not LISTA_DE_BUSCA.match(item["link"]):
                try:
                    texto = texto_da_pagina(item["link"])
                    fonte = "pagina"
                except Exception as e:  # noqa: BLE001 - qualquer falha cai na planilha
                    self.stdout.write(self.style.WARNING(f"  não abriu ({e.__class__.__name__}): {item['link']}"))
            termos = encontrar_termos(texto) if len(texto) > 400 else []
            if len(termos) < 3:  # página vazia ou só JavaScript: usa a planilha
                fonte, termos = "planilha", encontrar_termos(texto_da_planilha(item))
            atual[item["chave"]] = {
                "titulo": item["titulo"],
                "link": item["link"],
                "fonte": fonte,
                "extraido_em": hoje,
                "termos": termos,
                "manuais": antigo.get("manuais", []),
            }
            self.stdout.write(f"{item['titulo'][:60]:60} {fonte:8} {len(termos)} termos")
        PALAVRAS_FILE.write_text(json.dumps(atual, ensure_ascii=False, indent=1), encoding="utf-8")
        ler_palavras.cache_clear()
        self.stdout.write(self.style.SUCCESS(f"Salvo em {PALAVRAS_FILE}"))
