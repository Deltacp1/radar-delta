"""Acesso ao arquivo de palavras-chave extraídas das páginas das vagas."""
import json
from functools import lru_cache
from pathlib import Path

PALAVRAS_FILE = Path(__file__).resolve().parent / "data" / "palavras_chave.json"


@lru_cache(maxsize=1)
def ler_palavras() -> dict:
    if not PALAVRAS_FILE.exists():
        return {}
    return json.loads(PALAVRAS_FILE.read_text(encoding="utf-8"))
