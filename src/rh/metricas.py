"""Indicadores de People Analytics: headcount, turnover, custo, equidade, desempenho e férias."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .dados import COMPETENCIAS, CUSTOS, NIVEIS


def serie_anual(df: pd.DataFrame) -> pd.DataFrame:
    """Headcount no início e no fim de cada ano, admissões, desligamentos e turnover
    (desligamentos / headcount médio do ano)."""
    adm, dem = df["Data de Contratacao"], df["Data de Demissao"]
    linhas = []
    for ano in range(adm.min().year, df.attrs["data_referencia"].year + 1):
        ini, fim = pd.Timestamp(year=ano, month=1, day=1), pd.Timestamp(year=ano, month=12, day=31)
        hc_ini = int(((adm < ini) & (dem.isna() | (dem >= ini))).sum())
        hc_fim = int(((adm <= fim) & (dem.isna() | (dem > fim))).sum())
        n_adm, n_dem = int(adm.between(ini, fim).sum()), int(dem.between(ini, fim).sum())
        medio = (hc_ini + hc_fim) / 2
        linhas.append({"ano": ano, "headcount_inicio": hc_ini, "admissoes": n_adm, "desligamentos": n_dem,
                       "headcount_fim": hc_fim, "turnover": n_dem / medio if medio else np.nan})
    return pd.DataFrame(linhas)


def turnover_por(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Desligados sobre todos que passaram pela empresa, por grupo (taxa acumulada no período)."""
    g = df.groupby(col, observed=True).agg(pessoas=("Ativo", "size"), desligados=("Ativo", lambda s: int((~s).sum())))
    g["taxa"] = g["desligados"] / g["pessoas"]
    return g.reset_index()


def custo(df: pd.DataFrame) -> pd.DataFrame:
    """Composição do custo mensal dos ativos por área."""
    a = df[df["Ativo"]]
    out = a.groupby("Área")[list(CUSTOS)].sum().rename(columns=CUSTOS)
    out["Total"] = out.sum(axis=1)
    return out.sort_values("Total", ascending=False).reset_index()


def equidade(df: pd.DataFrame, n_boot: int = 2000, seed: int = 42) -> dict:
    """Diferença salarial entre mulheres e homens ativos.

    - bruta: razão das medianas;
    - por nível: razão das medianas dentro de cada nível;
    - ajustada: coeficiente de "feminino" numa regressão de log(salário) por nível, área,
      tempo de casa e idade (mínimos quadrados), com intervalo de 95% por bootstrap.
    """
    a = df[df["Ativo"]].copy()
    med = a.groupby("Sexo")["Salario Base"].median()
    por_nivel = (a.groupby(["Nível", "Sexo"], observed=True)["Salario Base"].agg(["median", "size"]).unstack("Sexo"))
    nivel = []
    for n in NIVEIS:
        if n in por_nivel.index:
            r = por_nivel.loc[n]
            nivel.append({"nivel": n, "mediana_f": float(r[("median", "Feminino")]), "mediana_m": float(r[("median", "Masculino")]),
                          "n_f": int(r[("size", "Feminino")]), "n_m": int(r[("size", "Masculino")])})

    def matriz(d: pd.DataFrame):
        X = pd.get_dummies(d[["Nível", "Área"]].astype(str), drop_first=True).astype(float)
        X.insert(0, "feminino", (d["Sexo"] == "Feminino").astype(float).to_numpy())
        X["tempo"], X["idade"] = d["Tempo de Casa"].to_numpy(), d["Idade"].to_numpy()
        X.insert(0, "const", 1.0)
        return X.to_numpy(), np.log(d["Salario Base"].to_numpy())

    X, y = matriz(a)
    beta = np.linalg.lstsq(X, y, rcond=None)[0][1]
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(a), len(a))
        Xb, yb = X[idx], y[idx]
        boots.append(np.linalg.lstsq(Xb, yb, rcond=None)[0][1])
    lo, hi = np.quantile(boots, [0.025, 0.975])
    return {
        "mediana_feminino": float(med["Feminino"]), "mediana_masculino": float(med["Masculino"]),
        "gap_bruto": float(med["Feminino"] / med["Masculino"] - 1),
        "gap_ajustado": float(np.expm1(beta)), "gap_ajustado_ic95": [float(np.expm1(lo)), float(np.expm1(hi))],
        "por_nivel": nivel, "n_ativos": int(len(a)),
    }


def desempenho(df: pd.DataFrame) -> dict:
    """A avaliação de desempenho se reflete no salário? Correlação de Spearman dentro de cada nível
    (comparar entre níveis misturaria o efeito do cargo)."""
    a = df[df["Ativo"]]
    por_nivel = {}
    for n in NIVEIS:
        g = a[a["Nível"] == n]
        if len(g) >= 10:
            # Spearman = Pearson entre os postos (evita depender do scipy).
            por_nivel[n] = float(g["Avaliação do Funcionário"].rank().corr(g["Salario Base"].rank()))
    comp = a.groupby("Área")[COMPETENCIAS].mean().round(2)
    desl = df.groupby("Status")[["Avaliação do Funcionário", "Horas Extras", "Tempo de Casa"]].median()
    return {"spearman_por_nivel": por_nivel, "competencias_por_area": comp, "ativos_x_desligados": desl}


def ferias(df: pd.DataFrame) -> dict:
    """Férias acumuladas dos ativos e uma estimativa de referência do passivo:
    dias acumulados × salário diário (salário/30) × 4/3 (terço constitucional).
    Não considera encargos nem a dobra de férias vencidas."""
    a = df[df["Ativo"]]
    passivo = (a["Ferias Acumuladas"] * a["Salario Base"] / 30 * 4 / 3).sum()
    return {
        "ativos": int(len(a)),
        "acima_30_dias": int((a["Ferias Acumuladas"] > 30).sum()),
        "passivo_estimado": float(passivo),
        "mediana_dias": float(a["Ferias Acumuladas"].median()),
    }
