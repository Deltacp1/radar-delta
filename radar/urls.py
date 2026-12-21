from django.urls import path

from . import views

app_name = "radar"
urlpatterns = [
    path("", views.index, name="index"),
    path("api/oportunidades/", views.oportunidades, name="oportunidades"),
    path("api/marcacoes/", views.marcacoes, name="marcacoes"),
    path("api/perfil/", views.perfil, name="perfil"),
    path("curriculo/<str:chave>/", views.curriculo, name="curriculo"),
]
