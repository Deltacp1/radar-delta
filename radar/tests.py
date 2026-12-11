from django.test import SimpleTestCase
from django.urls import reverse

from .services import CATEGORIAS, carregar, normalizar


class NormalizacaoTests(SimpleTestCase):
    def test_linha_de_estagio_vira_item(self):
        linha = ["id", "2026-12-11", "Estágio", "Vaga X", "Empresa Y", "Dados", "Alta", "Remoto",
                 "R$ 1.000", "2027-01-10", "2027", "https://exemplo.com", "Combina", "Nova", False, None, "obs"]
        itens = normalizar({"abas": {"Estágios": [linha]}})
        self.assertEqual(len(itens), 1)
        it = itens[0]
        self.assertEqual(it["categoria"], "est")
        self.assertEqual(it["prazo"], "2027-01-10")
        self.assertEqual(it["linha"], 2)
        self.assertEqual(it["link"], "https://exemplo.com")

    def test_prazo_em_texto_livre_nao_vira_data(self):
        linha = ["id", None, "Bolsa", "Vaga", "Org", "", "", "", "", "Fluxo contínuo", "", "http://inseguro"]
        it = normalizar({"abas": {"Bolsas e Pesquisa": [linha]}})[0]
        self.assertIsNone(it["prazo"])
        self.assertEqual(it["prazo_texto"], "Fluxo contínuo")
        self.assertIsNone(it["link"], "só links https são aceitos")

    def test_linhas_vazias_sao_ignoradas(self):
        self.assertEqual(normalizar({"abas": {"Estágios": [[], [None, ""]]}}), [])

    def test_dados_reais_carregam_todas_as_categorias(self):
        d = carregar()
        self.assertEqual([c["chave"] for c in d["categorias"]], [c.chave for c in CATEGORIAS])
        self.assertGreater(len(d["itens"]), 0)
        self.assertEqual(len({i["chave"] for i in d["itens"]}), len(d["itens"]), "chaves únicas")


class ViewsTests(SimpleTestCase):
    def test_pagina_inicial(self):
        r = self.client.get(reverse("radar:index"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Radar Delta")

    def test_api_oportunidades(self):
        r = self.client.get(reverse("radar:oportunidades"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("itens", r.json())

    def test_api_perfil(self):
        r = self.client.get(reverse("radar:perfil"))
        self.assertEqual(r.json()["titulo"], "Delta, tripulante de dados")
