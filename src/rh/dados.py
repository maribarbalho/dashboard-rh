"""Leitura e tratamento da base de funcionários.

A base é fictícia (material de curso). Mesmo assim, o app segue práticas de People
Analytics: nome, endereço completo e foto não entram nas análises nem na tabela exportada.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ARQUIVO = ROOT / "data" / "BaseFuncionarios.xlsx"

NIVEIS = ["Estagiário", "Analista", "Coordenador", "Gerente", "Diretor"]
COMPETENCIAS = ["Trabalho em Equipe", "Liderança", "Comunicação", "Iniciativa", "Organização"]
CUSTOS = {"Salario Base": "Salário", "Impostos": "Impostos", "Beneficios": "Benefícios", "VT": "VT", "VR": "VR"}
PII = ["Nome Completo", "Endereço", "Imagem"]


def data_referencia(df: pd.DataFrame) -> pd.Timestamp:
    """Fim do ano do último evento registrado. Calcular idade e tempo de casa até 'hoje'
    numa base que termina em 2018 inflaria todos os números."""
    ultimo = max(df["Data de Contratacao"].max(), df["Data de Demissao"].max())
    return pd.Timestamp(year=ultimo.year, month=12, day=31)


def carregar(caminho: Path = ARQUIVO) -> pd.DataFrame:
    df = pd.read_excel(caminho)
    for c in ["Data de Nascimento", "Data de Contratacao", "Data de Demissao"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    ref = data_referencia(df)
    fim = df["Data de Demissao"].fillna(ref)

    df["Ativo"] = df["Data de Demissao"].isna()
    df["Status"] = df["Ativo"].map({True: "Ativo", False: "Desligado"})
    df["Sexo"] = df["Sexo"].map({"M": "Masculino", "F": "Feminino"})
    df["Estado Civil"] = df["Estado Civil"].map({"S": "Solteiro(a)", "C": "Casado(a)"})
    df["Idade"] = ((ref - df["Data de Nascimento"]).dt.days / 365.25).round(1)
    df["Tempo de Casa"] = ((fim - df["Data de Contratacao"]).dt.days / 365.25).round(2)
    df["Estado"] = df["Endereço"].str.extract(r"-\s*([A-Z]{2})\s*,?\s*\d{5}-?\d{3}\s*$")[0]
    df["Cidade"] = df["Endereço"].str.extract(r",\s*([^,]+?)\s*-\s*[A-Z]{2}\s*,?\s*\d{5}")[0]
    df["Custo Mensal"] = df[list(CUSTOS)].sum(axis=1)
    df["Nível"] = pd.Categorical(df["Nível"], categories=NIVEIS, ordered=True)
    df.attrs["data_referencia"] = ref
    return df


def anonimizada(df: pd.DataFrame) -> pd.DataFrame:
    """Versão para exibição e download: sem nome, endereço e foto; data de nascimento vira idade."""
    return df.drop(columns=PII + ["Data de Nascimento"], errors="ignore")
