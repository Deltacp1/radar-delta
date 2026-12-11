from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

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
