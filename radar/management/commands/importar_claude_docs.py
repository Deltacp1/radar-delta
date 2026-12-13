"""Atualiza radar/data/planilha.json a partir das leituras da planilha no Claude Docs.

A rotina diária lê cada aba da planilha com o conector Claude Docs
(engine "workbook", payload readCells) e salva a resposta de cada aba como um
arquivo .json numa pasta. Este comando junta essas respostas no formato que o
site usa.

Uso:
    python manage.py importar_claude_docs pasta_com_as_leituras/
"""
import datetime as dt
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from radar.services import CATEGORIAS, DATA_FILE, carregar


def _celula(v):
    if isinstance(v, dict):
        if "date" in v:
            return str(v["date"])[:10]
        if "dateTime" in v:
            return str(v["dateTime"])[:10]
        if "value" in v:
            return _celula(v["value"])
        return v.get("shown") or v.get("markdown")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, str):
        return v.strip() or None
    return v


def _linhas(rows: dict) -> list:
    nums = sorted(int(n) for n in rows if int(n) >= 2)
    if not nums:
        return []
    saida = [[] for _ in range(nums[-1] - 1)]
    for n in nums:
        linha = [_celula(v) for v in rows[str(n)]]
        while linha and linha[-1] in (None, ""):
            linha.pop()
        saida[n - 2] = linha
    return saida


class Command(BaseCommand):
    help = "Importa as leituras das abas da planilha (Claude Docs) para radar/data/planilha.json"

    def add_arguments(self, parser):
        parser.add_argument("pasta", help="Pasta com um .json por aba, como o conector devolveu")

    def handle(self, pasta, **opts):
        abas = {}
        for arq in sorted(Path(pasta).glob("*.json")):
            bruto = json.loads(arq.read_text(encoding="utf-8"))
            valor = bruto.get("value", bruto)
            aba, rows = valor.get("sheet"), valor.get("rows")
            if not aba or rows is None:
                raise CommandError(f"{arq.name}: não parece uma leitura readCells (faltam sheet/rows)")
            abas[aba] = _linhas(rows)
        faltando = [c.aba for c in CATEGORIAS if c.aba not in abas]
        if faltando:
            raise CommandError(f"Faltam leituras destas abas: {', '.join(faltando)}")
        atual = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        atual["abas"].update({c.aba: abas[c.aba] for c in CATEGORIAS})
        atual["atualizado_em"] = dt.date.today().isoformat()
        DATA_FILE.write_text(json.dumps(atual, ensure_ascii=False, indent=1), encoding="utf-8")
        carregar.cache_clear()
        for c in CATEGORIAS:
            self.stdout.write(f"{c.aba}: {sum(1 for l in abas[c.aba] if l)} linhas")
        self.stdout.write(self.style.SUCCESS(f"Planilha salva em {DATA_FILE}"))
