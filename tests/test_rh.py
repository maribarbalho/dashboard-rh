import numpy as np
import pandas as pd
import pytest

from rh import metricas as M
from rh.dados import PII, anonimizada, carregar, data_referencia


@pytest.fixture(scope="module")
def df():
    return carregar()


def test_data_de_referencia_e_o_fim_da_base(df):
    assert df.attrs["data_referencia"] == pd.Timestamp("2018-12-31")
    # Ninguém tem tempo de casa maior que o intervalo entre contratação e a referência.
    assert (df["Tempo de Casa"] <= (df.attrs["data_referencia"] - df["Data de Contratacao"]).dt.days / 365.25 + 0.01).all()


def test_data_referencia_usa_ultimo_evento():
    d = pd.DataFrame({"Data de Contratacao": pd.to_datetime(["2010-05-01"]),
                      "Data de Demissao": pd.to_datetime(["2015-03-02"])})
    assert data_referencia(d) == pd.Timestamp("2015-12-31")


def test_anonimizada_remove_dados_pessoais(df):
    t = anonimizada(df)
    assert not set(PII + ["Data de Nascimento"]) & set(t.columns)
    assert len(t) == len(df)


def test_custo_mensal_soma_componentes(df):
    esperado = df[["Salario Base", "Impostos", "Beneficios", "VT", "VR"]].sum(axis=1)
    np.testing.assert_allclose(df["Custo Mensal"], esperado)
    assert M.custo(df)["Total"].sum() == pytest.approx(df.loc[df["Ativo"], "Custo Mensal"].sum())


def test_serie_anual_fecha_o_headcount(df):
    s = M.serie_anual(df)
    # headcount final = inicial + admissões - desligamentos, em todos os anos
    assert (s["headcount_fim"] == s["headcount_inicio"] + s["admissoes"] - s["desligamentos"]).all()
    assert s["headcount_fim"].iloc[-1] == df["Ativo"].sum()
    assert s["desligamentos"].sum() == (~df["Ativo"]).sum()


def test_equidade_recupera_diferenca_conhecida():
    rng = np.random.default_rng(1)
    n = 400
    d = pd.DataFrame({
        "Ativo": True,
        "Sexo": rng.choice(["Feminino", "Masculino"], n),
        "Nível": pd.Categorical(rng.choice(["Analista", "Coordenador"], n), categories=["Estagiário", "Analista", "Coordenador", "Gerente", "Diretor"]),
        "Área": rng.choice(["A", "B"], n),
        "Tempo de Casa": rng.uniform(0, 10, n),
        "Idade": rng.uniform(20, 60, n),
    })
    base = np.where(d["Nível"] == "Coordenador", 10000, 5000)
    d["Salario Base"] = base * np.where(d["Sexo"] == "Feminino", 0.9, 1.0) * np.exp(rng.normal(0, 0.02, n))
    e = M.equidade(d, n_boot=300)
    assert e["gap_ajustado"] == pytest.approx(-0.10, abs=0.01)
    assert e["gap_ajustado_ic95"][0] < -0.10 < e["gap_ajustado_ic95"][1]


def test_ferias_passivo_formula():
    d = pd.DataFrame({"Ativo": [True, True, False], "Ferias Acumuladas": [30, 45, 60], "Salario Base": [3000, 6000, 9000]})
    f = M.ferias(d)
    assert f["passivo_estimado"] == pytest.approx(30 * 100 * 4 / 3 + 45 * 200 * 4 / 3)
    assert f["acima_30_dias"] == 1


def test_spearman_sem_scipy_bate_com_definicao():
    d = pd.DataFrame({"Ativo": True, "Nível": pd.Categorical(["Analista"] * 12, categories=["Estagiário", "Analista", "Coordenador", "Gerente", "Diretor"]),
                      "Avaliação do Funcionário": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
                      "Salario Base": [10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 5],
                      "Área": "A", "Horas Extras": 0, "Tempo de Casa": 1.0, "Status": "Ativo",
                      **{c: 5 for c in ["Trabalho em Equipe", "Liderança", "Comunicação", "Iniciativa", "Organização"]}})
    r = M.desempenho(d)["spearman_por_nivel"]["Analista"]
    n = 12
    rx = d["Avaliação do Funcionário"].rank().to_numpy()
    ry = d["Salario Base"].rank().to_numpy()
    esperado = 1 - 6 * ((rx - ry) ** 2).sum() / (n * (n**2 - 1))
    assert r == pytest.approx(esperado)
