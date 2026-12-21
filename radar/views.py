import json

from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from .curriculo import adaptar, idioma_padrao
from .palavras import ler_palavras
from .perfil import PERFIL
from . import sincronia
from .services import carregar


@require_GET
def index(request):
    return render(request, "radar/index.html", {"atualizado_em": carregar()["atualizado_em"]})


@require_GET
@never_cache
def oportunidades(request):
    dados = carregar()
    resposta = {**dados, "sincronia": sincronia.ativa(), "itens": sincronia.aplicar(dados["itens"], sincronia.ler())}
    return JsonResponse(resposta, json_dumps_params={"ensure_ascii": False})


@require_http_methods(["GET", "POST"])
@never_cache
def marcacoes(request):
    """GET: marcações sincronizadas. POST {chave, status, feito, em} com o cabeçalho X-Radar-Senha grava uma.
    POST {verificar: true} só confere a senha (para conectar um aparelho)."""
    if request.method == "GET":
        return JsonResponse({"ativa": sincronia.ativa(), "marcacoes": sincronia.ler()})
    if not sincronia.ativa():
        return JsonResponse({"erro": "Sincronia desligada no servidor."}, status=503)
    if not sincronia.senha_confere(request.headers.get("X-Radar-Senha")):
        return JsonResponse({"erro": "Senha incorreta."}, status=403)
    try:
        corpo = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"erro": "JSON inválido."}, status=400)
    if corpo.get("verificar"):
        return JsonResponse({"ok": True})
    item = next((i for i in carregar()["itens"] if i["chave"] == corpo.get("chave")), None)
    status, em = corpo.get("status"), str(corpo.get("em") or "")
    if item is None or not isinstance(status, str) or status not in item["status_possiveis"] + [item["status"]] or not em:
        return JsonResponse({"erro": "Marcação inválida."}, status=400)
    try:
        marcas = sincronia.salvar(item["chave"], status, bool(corpo.get("feito")), em[:40], item["aba"], item["titulo"], item["organizacao"])
    except Exception:  # GitHub fora do ar ou token sem permissão
        return JsonResponse({"erro": "Não consegui gravar no GitHub."}, status=502)
    return JsonResponse({"ok": True, "marcacoes": marcas})


@require_GET
def perfil(request):
    return JsonResponse(PERFIL, json_dumps_params={"ensure_ascii": False})


@require_GET
def curriculo(request, chave):
    item = next((i for i in carregar()["itens"] if i["chave"] == chave), None)
    if item is None or item["categoria"] == "pub":
        raise Http404("Oportunidade não encontrada")
    lang = request.GET.get("lang")
    if lang not in ("pt", "en"):
        lang = idioma_padrao(item)
    extracao = ler_palavras().get(chave)
    contexto = {"item": item, "cv": adaptar(item, extracao, lang), "extracao": extracao}
    if request.GET.get("parte") == "bloco":  # versão que aparece dentro do card da vaga
        return render(request, "radar/_bloco.html", contexto)
    return render(request, "radar/curriculo.html", {
        **contexto,
        "outro_lang": "en" if lang == "pt" else "pt",
        "imprimir": request.GET.get("imprimir") == "1",
    })
