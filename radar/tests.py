from django.test import SimpleTestCase
from django.urls import reverse

from .services import CATEGORIAS, carregar, modalidade, normalizar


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

    def test_repetidas_viram_uma_so(self):
        base = ["id", None, "Estágio", "Programa de Estágio X 2027", "Empresa Y", "", "", "", "", "2027-01-10", "",
                "https://www.empresa.com/estagio/", "", "Nova", False]
        mesmo_link = list(base); mesmo_link[3] = "Programa de Estagio X — 2027 (atualizado)"; mesmo_link[11] = "https://empresa.com/estagio?utm_source=x"
        mesmo_titulo = list(base); mesmo_titulo[3] = "Programa de estágio X 2027"; mesmo_titulo[11] = "https://outro.com/vaga"
        mesmo_titulo[13] = "Inscrito"
        itens = normalizar({"abas": {"Estágios": [base, mesmo_link, mesmo_titulo]}})
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["status"], "Inscrito", "fica a linha que o Delta marcou")

    def test_dados_reais_sem_perder_itens_distintos(self):
        titulos = [i["titulo"] for i in carregar()["itens"]]
        self.assertEqual(sum("Vivo" in t for t in titulos), 3)
        self.assertEqual(sum(t.startswith("CERN") for t in titulos), 2)

    def test_linhas_vazias_sao_ignoradas(self):
        self.assertEqual(normalizar({"abas": {"Estágios": [[], [None, ""]]}}), [])

    def test_dados_reais_carregam_todas_as_categorias(self):
        d = carregar()
        self.assertEqual([c["chave"] for c in d["categorias"]], [c.chave for c in CATEGORIAS])
        self.assertGreater(len(d["itens"]), 0)
        self.assertEqual(len({i["chave"] for i in d["itens"]}), len(d["itens"]), "chaves únicas")


class ModalidadeTests(SimpleTestCase):
    def test_detecta_pelo_inicio_do_texto(self):
        casos = {
            "Presencial, São Paulo (SP)": "Presencial",
            "Presencial (regra geral do programa) — São Paulo (SP)": "Presencial",
            "Híbrido, São Paulo (SP), 3 dias presenciais": "Híbrido",
            "HIBRIDO 4x1, Taboão da Serra (SP)": "Híbrido",
            "Híbrido, 3 a 4 dias presenciais — Rio de Janeiro (RJ); sem vaga remota": "Híbrido",
            "Remoto (teletrabalho integral), parcial ou presencial em Brasília": "Remoto",
            "Híbrido ou presencial: São Paulo (SP)": "Híbrido ou presencial",
            "Presencial ou híbrido, 30h/sem": "Híbrido ou presencial",
            "Híbrido (3x/semana) ou presencial, conforme a área": "Híbrido ou presencial",
            "Híbrido em algumas vagas, demais presenciais — SP": "Híbrido ou presencial",
            "Híbrido em parte das vagas, outras presenciais (conferir na vaga)": "Híbrido ou presencial",
            "Não informado (provável presencial; 30h/sem) — Campinas": "Não informado",
            "Belo Horizonte (MG)": "Não informado",
            "": "Não informado",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(modalidade(texto), esperado)

    def test_todo_item_tem_modalidade(self):
        validas = {"Presencial", "Híbrido", "Remoto", "Híbrido ou presencial", "Não informado"}
        self.assertLessEqual({i["modalidade"] for i in carregar()["itens"]}, validas)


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


class CurriculoTests(SimpleTestCase):
    def _item(self, cat="est"):
        return next(i for i in carregar()["itens"] if i["categoria"] == cat)

    def test_lacunas_nao_entram_no_curriculo(self):
        from .curriculo import adaptar
        item = self._item()
        cv = adaptar(item, {"termos": ["python", "estatistica", "cloud"]}, "pt")
        self.assertIn("Python", cv["chave"])
        self.assertIn("Estatística", cv["lacunas"])
        texto = str(cv["experiencias"]) + str(cv["competencias"]) + cv["resumo"]
        self.assertNotIn("Estatística", texto)
        self.assertNotIn("Cloud", texto)

    def test_sem_palavras_chave_fica_o_original(self):
        from .curriculo import BASE, adaptar
        cv = adaptar(self._item(), None, "pt")
        self.assertEqual(cv["experiencias"][0]["itens"], [i.texto["pt"] for i in BASE["experiencias"][0].itens])
        self.assertEqual(cv["resumo"], BASE["resumo"].texto["pt"])

    def test_so_muda_a_frase_que_a_vaga_pede(self):
        from .curriculo import adaptar
        base = adaptar(self._item(), None, "pt")
        cv = adaptar(self._item(), {"termos": ["eng_dados"]}, "pt")
        antes = [i for e in base["experiencias"] for i in e["itens"]] + base["projetos"]
        depois = [i for e in cv["experiencias"] for i in e["itens"]] + cv["projetos"]
        mudou = [(a, d) for a, d in zip(antes, depois) if a != d]
        self.assertEqual(len(mudou), 1)
        self.assertIn("pipelines de dados (ETL)", mudou[0][1])
        self.assertTrue(cv["resumo"].startswith(base["resumo"]))

    def test_versao_segue_o_termo_que_a_vaga_mais_repete(self):
        from .curriculo import adaptar
        cv = adaptar(self._item(), {"termos": ["ia", "ciencia_dados"]}, "pt")
        self.assertIn("modelos de IA (machine learning)", cv["experiencias"][0]["itens"][2])
        cv = adaptar(self._item(), {"termos": ["ciencia_dados", "ia"]}, "pt")
        self.assertIn("ciência de dados e modelos", cv["experiencias"][0]["itens"][2])

    def test_sem_cargo_tcc_nem_lista_de_palavras(self):
        for cat in ("est", "ext"):
            item = self._item(cat)
            r = self.client.get(reverse("radar:curriculo", args=[item["chave"]]), {"parte": "bloco"})
            folha = r.content.decode()[r.content.decode().index('<article class="paper"'):]
            for proibido in ("TCC", "thesis", "Candidatura", "Applying for", "cv-role", "Estudante de Engenharia da Computação</p>",
                             "Principais Competências", "Core Competencies", "<strong>Python", item["titulo"]):
                self.assertNotIn(proibido, folha)

    def test_pagina_do_curriculo(self):
        item = self._item()
        r = self.client.get(reverse("radar:curriculo", args=[item["chave"]]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Rafael Hernanni")
        self.assertContains(r, "Experiência")

    def test_vaga_no_exterior_sai_em_ingles(self):
        r = self.client.get(reverse("radar:curriculo", args=[self._item("ext")["chave"]]))
        self.assertContains(r, "Experience")

    def test_publicacao_nao_tem_curriculo(self):
        r = self.client.get(reverse("radar:curriculo", args=[self._item("pub")["chave"]]))
        self.assertEqual(r.status_code, 404)


class SincroniaTests(SimpleTestCase):
    """Marcações compartilhadas entre aparelhos, com o GitHub simulado."""

    def setUp(self):
        from unittest import mock
        from . import sincronia
        self.sinc = sincronia
        sincronia._cache.update(em=0.0, dados=None)
        self.repo = {"dados": {}, "sha": None}

        def falso(metodo, corpo=None):
            import base64, json
            if metodo == "GET":
                if self.repo["sha"] is None:
                    return None
                return {"content": base64.b64encode(json.dumps(self.repo["dados"]).encode()).decode(), "sha": self.repo["sha"]}
            self.repo["dados"] = json.loads(base64.b64decode(corpo["content"]))
            self.repo["sha"] = "s" + str(len(self.repo["dados"]))
            self.assertEqual(corpo["branch"], "marcacoes")
            return {}

        env = mock.patch.dict("os.environ", {"GITHUB_TOKEN": "t", "RADAR_SENHA": "segredo"})
        env.start()
        self.addCleanup(env.stop)
        p = mock.patch.object(sincronia, "_pedido", side_effect=falso)
        p.start()
        self.addCleanup(p.stop)
        self.item = carregar()["itens"][0]

    def post(self, corpo, senha="segredo"):
        import json
        return self.client.post(reverse("radar:marcacoes"), data=json.dumps(corpo), content_type="application/json",
                                headers={"X-Radar-Senha": senha})

    def test_senha_errada_nao_grava(self):
        r = self.post({"chave": self.item["chave"], "status": "Inscrito", "feito": True, "em": "2026-12-21T10:00:00Z"}, senha="x")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.repo["dados"], {})

    def test_marcacao_aparece_na_api(self):
        r = self.post({"chave": self.item["chave"], "status": "Inscrito", "feito": True, "em": "2026-12-21T10:00:00Z"})
        self.assertEqual(r.status_code, 200)
        api = self.client.get(reverse("radar:oportunidades")).json()
        self.assertTrue(api["sincronia"])
        it = next(i for i in api["itens"] if i["chave"] == self.item["chave"])
        self.assertEqual((it["status"], it["feito"], it["marcado_em"]), ("Inscrito", True, "2026-12-21T10:00:00Z"))

    def test_marcacao_mais_antiga_nao_sobrescreve(self):
        self.post({"chave": self.item["chave"], "status": "Inscrito", "feito": True, "em": "2026-12-21T10:00:00Z"})
        self.post({"chave": self.item["chave"], "status": "Nova", "feito": False, "em": "2026-12-20T10:00:00Z"})
        m = self.repo["dados"][self.item["chave"]]
        self.assertTrue(m["feito"])
        self.assertEqual((m["aba"], m["titulo"]), (self.item["aba"], self.item["titulo"]))

    def test_status_invalido_recusado(self):
        r = self.post({"chave": self.item["chave"], "status": "Qualquer", "feito": True, "em": "2026-12-21T10:00:00Z"})
        self.assertEqual(r.status_code, 400)

    def test_sem_variaveis_fica_desligada(self):
        from unittest import mock
        with mock.patch.dict("os.environ", {"GITHUB_TOKEN": "", "RADAR_SENHA": ""}):
            self.assertFalse(self.client.get(reverse("radar:oportunidades")).json()["sincronia"])
            self.assertEqual(self.post({"verificar": True}).status_code, 503)
