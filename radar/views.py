from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .curriculo import adaptar, idioma_padrao
from .palavras import ler_palavras
from .perfil import PERFIL
from .services import carregar


@require_GET
def index(request):
    return render(request, "radar/index.html", {"atualizado_em": carregar()["atualizado_em"]})


@require_GET
def oportunidades(request):
    return JsonResponse(carregar(), json_dumps_params={"ensure_ascii": False})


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
