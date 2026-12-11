"""Atualiza radar/data/planilha.json a partir da planilha exportada em .xlsx.

Uso:
    pip install openpyxl
    python manage.py importar_planilha caminho/para/oportunidades.xlsx
"""
import datetime as dt
import json

from django.core.management.base import BaseCommand, CommandError

from radar.services import CATEGORIAS, DATA_FILE, carregar


def _celula(v):
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


class Command(BaseCommand):
    help = "Importa as abas da planilha de oportunidades (.xlsx) para radar/data/planilha.json"

    def add_arguments(self, parser):
        parser.add_argument("arquivo", help="Planilha exportada em .xlsx")

    def handle(self, arquivo, **opts):
        try:
            from openpyxl import load_workbook
        except ImportError as e:
            raise CommandError("Instale o openpyxl: pip install openpyxl") from e

        wb = load_workbook(arquivo, data_only=True, read_only=True)
        abas = {}
        for cat in CATEGORIAS:
            if cat.aba not in wb.sheetnames:
                self.stdout.write(self.style.WARNING(f"Aba ausente: {cat.aba} (fica vazia)"))
                abas[cat.aba] = []
                continue
            linhas = []
            for row in wb[cat.aba].iter_rows(min_row=2, max_col=17, values_only=True):
                linha = [_celula(v) for v in row]
                while linha and linha[-1] is None:
                    linha.pop()
                linhas.append(linha)
            while linhas and not linhas[-1]:
                linhas.pop()
            abas[cat.aba] = linhas
            self.stdout.write(f"{cat.aba}: {sum(1 for l in linhas if l)} linhas")

        dados = {"atualizado_em": dt.date.today().isoformat(), "abas": abas}
        DATA_FILE.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
        carregar.cache_clear()
        self.stdout.write(self.style.SUCCESS(f"Planilha salva em {DATA_FILE}"))
