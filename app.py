"""People Analytics · base de funcionários (Streamlit).

Rodar: streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from rh import metricas as M  # noqa: E402
from rh.dados import COMPETENCIAS, NIVEIS, anonimizada, carregar  # noqa: E402

C1, C2, C3, INK, MUTED, GRID = "#3987e5", "#d95926", "#199e70", "#cbd5e1", "#94a3b8", "#1a2a42"
FONT = "Archivo, system-ui, sans-serif"
CFG = {"displayModeBar": False}

st.set_page_config(page_title="People Analytics · RH", page_icon="👥", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500&display=swap');
html, body, [class*="css"], .stMarkdown { font-family: 'Archivo', system-ui, sans-serif; }
.block-container { padding-top: 3rem; max-width: 1200px; }
.eyebrow { font-family: 'JetBrains Mono', monospace; font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; color: #a78bfa; }
.hero { font-size: clamp(2rem, 4.2vw, 3.1rem); line-height: 1.05; font-weight: 600; color: #f1f5f9; margin: .4rem 0 .8rem; }
.hero em { font-family: 'Instrument Serif', Georgia, serif; font-style: italic; font-weight: 400; color: #60a5fa; }
.lead { font-size: 1.05rem; color: #cbd5e1; max-width: 66ch; }
.kpi { border: 1px solid #1a2a42; border-radius: 14px; padding: 1rem 1.15rem; background: #07111f; height: 100%; }
.kpi .v { font-size: 1.9rem; font-weight: 600; color: #f1f5f9; line-height: 1.1; }
.kpi .l { color: #94a3b8; font-size: .88rem; margin-top: .3rem; }
.kpi .t { font-family: 'JetBrains Mono', monospace; font-size: .72rem; color: #60a5fa; text-transform: uppercase; letter-spacing: .1em; }
.note { border-left: 3px solid #8b5cf6; padding: .7rem 1rem; background: #0b1626; border-radius: 0 10px 10px 0; color: #cbd5e1; }
.muted { color: #94a3b8; font-size: .9rem; }
</style>""", unsafe_allow_html=True)


def pct(x, nd=1, sinal=False):
    s = f"{x * 100:+.{nd}f}%" if sinal else f"{x * 100:.{nd}f}%"
    return s.replace(".", ",")


def brl(x, nd=0):
    return "R$ " + f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mi(x):
    return "R$ " + f"{x / 1e6:.2f}".replace(".", ",") + " mi"


def kpi(col, tag, val, lab):
    col.markdown(f'<div class="kpi"><div class="t">{tag}</div><div class="v">{val}</div><div class="l">{lab}</div></div>',
                 unsafe_allow_html=True)


def style(fig, h=360, legend=True):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, color=INK, size=13), showlegend=legend,
                      legend=dict(orientation="h", y=1.1, x=0, title=None), bargap=0.28,
                      hoverlabel=dict(bgcolor="#0b1626", bordercolor=GRID, font=dict(family=FONT, color="#f1f5f9")))
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color=MUTED))
    return fig


@st.cache_data
def dados():
    df = carregar()
    return df, df.attrs["data_referencia"]


df, REF = dados()
serie = M.serie_anual(df)
EQ = M.equidade(df)
DES = M.desempenho(df)
FER = M.ferias(df)
CUS = M.custo(df)
ativos = df[df["Ativo"]]

st.markdown('<div class="eyebrow">People Analytics · base de funcionários</div>', unsafe_allow_html=True)
st.markdown('<h1 class="hero">Quem fica, quanto custa <em>e se o salário acompanha o desempenho</em></h1>', unsafe_allow_html=True)
st.markdown(
    f'<p class="lead">{len(df)} pessoas contratadas entre {df["Data de Contratacao"].min().year} e {REF.year}, com salário, '
    f'encargos, benefícios, avaliação e competências. Os indicadores usam {REF:%d/%m/%Y} como data de referência, o fim da base.</p>',
    unsafe_allow_html=True)
k = st.columns(4)
kpi(k[0], "Headcount", f"{len(ativos)}", f"ativos em {REF:%d/%m/%Y}; {int((~df['Ativo']).sum())} desligamentos no período")
kpi(k[1], "Turnover anual", pct(serie["turnover"].mean()), "média dos anos (desligamentos / headcount médio)")
kpi(k[2], "Custo mensal", mi(ativos["Custo Mensal"].sum()), "salário + impostos + benefícios + VT + VR dos ativos")
kpi(k[3], "Férias acumuladas", f"{FER['acima_30_dias']}", f"ativos com mais de 30 dias (de {FER['ativos']})")
st.write("")

t1, t2, t3, t4, t5, t6 = st.tabs(["Pessoas e turnover", "Custo", "Equidade salarial", "Desempenho", "Riscos", "Dados e método"])

with t1:
    c1, c2 = st.columns([1.4, 1])
    with c1:
        st.markdown("**Headcount no fim de cada ano**")
        fig = go.Figure(go.Scatter(x=serie["ano"], y=serie["headcount_fim"], mode="lines+markers", line=dict(color=C1, width=2),
                                   marker=dict(size=7, line=dict(color="#03070d", width=1.5)),
                                   hovertemplate="%{x}: %{y} pessoas<extra></extra>"))
        st.plotly_chart(style(fig, 200, False), width="stretch", config=CFG)
        st.markdown("**Admissões e desligamentos por ano**")
        fig = go.Figure()
        fig.add_bar(x=serie["ano"], y=serie["admissoes"], name="Admissões", marker=dict(color=C1, cornerradius=3))
        fig.add_bar(x=serie["ano"], y=-serie["desligamentos"], name="Desligamentos", marker=dict(color=C2, cornerradius=3),
                    customdata=serie["desligamentos"], hovertemplate="%{x}: %{customdata} desligamentos<extra></extra>")
        fig.update_layout(barmode="relative")
        st.plotly_chart(style(fig, 240), width="stretch", config=CFG)
        st.markdown('<p class="muted">Barras para baixo são desligamentos.</p>', unsafe_allow_html=True)
    with c2:
        st.markdown("**Taxa de desligamento acumulada por área**")
        ta = M.turnover_por(df, "Área").sort_values("taxa", ascending=True)
        fig = go.Figure(go.Bar(y=ta["Área"], x=ta["taxa"], orientation="h", marker=dict(color=C1, cornerradius=4),
                               text=[pct(v) for v in ta["taxa"]], textposition="outside", textfont=dict(color=INK),
                               customdata=ta[["desligados", "pessoas"]],
                               hovertemplate="%{y}: %{customdata[0]} de %{customdata[1]} pessoas<extra></extra>"))
        fig.update_xaxes(tickformat=".0%", range=[0, ta["taxa"].max() * 1.35])
        st.plotly_chart(style(fig, 380, False), width="stretch", config=CFG)
    tn = M.turnover_por(df, "Nível").set_index("Nível")
    st.markdown(
        f'<div class="note">O turnover é baixo: {pct(serie["turnover"].mean())} ao ano em média, com pico de {pct(serie["turnover"].max())} '
        f'em {int(serie.loc[serie["turnover"].idxmax(), "ano"])}, quando a empresa ainda era pequena. Analistas ({pct(tn.loc["Analista", "taxa"])}) '
        f'e coordenadores ({pct(tn.loc["Coordenador", "taxa"])}) saem mais que gerentes ({pct(tn.loc["Gerente", "taxa"])}). Quem saiu tinha, '
        f'em mediana, {DES["ativos_x_desligados"].loc["Desligado", "Horas Extras"]:.0f} horas extras acumuladas, contra '
        f'{DES["ativos_x_desligados"].loc["Ativo", "Horas Extras"]:.0f} entre os ativos: sobrecarga não aparece como motivo de saída nesta base.</div>',
        unsafe_allow_html=True)

with t2:
    c1, c2 = st.columns([1.3, 1])
    with c1:
        st.markdown("**Composição do custo mensal dos ativos, por área**")
        fig = go.Figure()
        for comp, cor in zip(["Salário", "Impostos", "Benefícios", "VT", "VR"], [C1, "#7fb3f5", C3, C2, "#9085e9"]):
            fig.add_bar(y=CUS["Área"], x=CUS[comp], name=comp, orientation="h", marker=dict(color=cor, line=dict(color="#03070d", width=1.5)),
                        hovertemplate="%{y} · " + comp + ": R$ %{x:,.0f}<extra></extra>")
        fig.update_layout(barmode="stack")
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(style(fig, 360), width="stretch", config=CFG)
    with c2:
        st.markdown("**Custo mensal médio por pessoa, por nível**")
        cn = ativos.groupby("Nível", observed=True)["Custo Mensal"].mean().reindex(NIVEIS)
        fig = go.Figure(go.Bar(x=cn.index, y=cn.values, marker=dict(color=C1, cornerradius=4),
                               text=[brl(v) for v in cn.values], textposition="outside", textfont=dict(color=INK)))
        fig.update_yaxes(range=[0, cn.max() * 1.2])
        st.plotly_chart(style(fig, 360, False), width="stretch", config=CFG)
    tot = CUS[["Salário", "Impostos", "Benefícios", "VT", "VR"]].sum()
    st.markdown(
        f'<div class="note">O custo mensal dos ativos é {mi(tot.sum())}. Para cada R$ 1,00 de salário, a empresa gasta mais '
        f'{brl(tot.drop("Salário").sum() / tot["Salário"], 2)} com impostos, benefícios, VT e VR. Nesta base fictícia, VT e VR '
        f'acompanham o salário, o que não é usual: em uma base real, esses itens tendem a ter valor fixo.</div>',
        unsafe_allow_html=True)

with t3:
    pn = pd.DataFrame(EQ["por_nivel"])
    c1, c2 = st.columns([1.3, 1])
    with c1:
        st.markdown("**Salário mediano por nível e sexo (ativos)**")
        fig = go.Figure()
        for col, nome, cor in [("mediana_f", "Feminino", C2), ("mediana_m", "Masculino", C1)]:
            n_col = "n_f" if col == "mediana_f" else "n_m"
            fig.add_bar(x=pn["nivel"], y=pn[col], name=nome, marker=dict(color=cor, cornerradius=4), customdata=pn[n_col],
                        hovertemplate="%{x} · " + nome + "<br>R$ %{y:,.0f} (n = %{customdata})<extra></extra>")
        fig.update_layout(barmode="group")
        st.plotly_chart(style(fig, 360), width="stretch", config=CFG)
    with c2:
        k1, k2 = st.columns(2)
        kpi(k1, "Diferença bruta", pct(EQ["gap_bruto"], 1, True), "mediana feminina sobre a masculina")
        kpi(k2, "Diferença ajustada", pct(EQ["gap_ajustado"], 1, True),
            f"mesmo nível, área, tempo de casa e idade · IC 95%: {pct(EQ['gap_ajustado_ic95'][0], 1, True)} a {pct(EQ['gap_ajustado_ic95'][1], 1, True)}")
        st.write("")
        st.markdown(
            f'<div class="note">Mulheres ganham mais que homens em todos os níveis. A diferença bruta ({pct(EQ["gap_bruto"], 0, True)}) mistura '
            f'nível e área; comparando pessoas no mesmo nível, área, tempo de casa e idade, ela cai para {pct(EQ["gap_ajustado"], 1, True)}, '
            f'e o intervalo de confiança não inclui zero. É o oposto do padrão do mercado brasileiro e merece uma revisão da política '
            f'salarial, nos dois sentidos. Diretoria tem só {pn.loc[pn["nivel"] == "Diretor", ["n_f", "n_m"]].sum(axis=1).iloc[0]} pessoas: '
            f'a comparação nesse nível não é conclusiva.</div>', unsafe_allow_html=True)
    st.markdown('<p class="muted">Método: regressão de log(salário) por sexo, nível, área, tempo de casa e idade (mínimos quadrados); '
                'intervalo por bootstrap com 2.000 reamostragens.</p>', unsafe_allow_html=True)

with t4:
    c1, c2 = st.columns([1.3, 1])
    with c1:
        st.markdown("**Avaliação × salário, por nível (ativos)**")
        fig = go.Figure()
        for n, cor in zip(["Estagiário", "Analista", "Coordenador", "Gerente"], [MUTED, C1, C3, C2]):
            g = ativos[ativos["Nível"] == n]
            fig.add_scatter(x=g["Avaliação do Funcionário"], y=g["Salario Base"], mode="markers", name=n,
                            marker=dict(color=cor, size=7, opacity=0.75, line=dict(color="#03070d", width=0.5)),
                            hovertemplate=n + "<br>Avaliação %{x}<br>R$ %{y:,.0f}<extra></extra>")
        fig.update_xaxes(title="Avaliação do funcionário")
        fig.update_yaxes(title="Salário base")
        st.plotly_chart(style(fig, 400), width="stretch", config=CFG)
    with c2:
        st.markdown("**Correlação entre avaliação e salário dentro do nível**")
        sp = DES["spearman_por_nivel"]
        fig = go.Figure(go.Bar(y=list(sp), x=list(sp.values()), orientation="h",
                               marker=dict(color=[C1 if v >= 0 else C2 for v in sp.values()], cornerradius=4),
                               text=[f"{v:+.2f}".replace(".", ",") for v in sp.values()], textposition="outside", textfont=dict(color=INK)))
        fig.update_xaxes(range=[-1, 1], title="Spearman (−1 a 1)")
        fig.add_vline(x=0, line=dict(color=MUTED, dash="dot"))
        st.plotly_chart(style(fig, 260, False), width="stretch", config=CFG)
        st.markdown(
            '<div class="note">Dentro de cada nível, a avaliação quase não tem relação com o salário (correlações entre −0,2 e +0,1). '
            'Se a política é remunerar por desempenho, ela não aparece nos números: pessoas bem avaliadas ganham o mesmo que as demais do '
            'mesmo nível.</div>', unsafe_allow_html=True)
    st.markdown("**Média das competências por área (0 a 10)**")
    comp = DES["competencias_por_area"]
    fig = go.Figure(go.Heatmap(z=comp.values, x=COMPETENCIAS, y=comp.index, colorscale=[[0, "#0c1a2e"], [1, "#7fb3f5"]],
                               text=comp.values, texttemplate="%{text:.1f}", hovertemplate="%{y} · %{x}: %{z:.2f}<extra></extra>",
                               showscale=False))
    st.plotly_chart(style(fig, 280, False), width="stretch", config=CFG)

with t5:
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Dias de férias acumulados (ativos)**")
        fig = go.Figure(go.Histogram(x=ativos["Ferias Acumuladas"], xbins=dict(start=0, end=62, size=5),
                                     marker=dict(color=C1, line=dict(color="#03070d", width=1))))
        fig.add_vline(x=30, line=dict(color=C2, dash="dash"), annotation_text="30 dias", annotation_font_color=INK)
        st.plotly_chart(style(fig, 320, False), width="stretch", config=CFG)
    with c2:
        st.markdown("**Horas extras acumuladas por área (ativos)**")
        fig = go.Figure()
        for area in sorted(ativos["Área"].unique()):
            fig.add_box(y=ativos.loc[ativos["Área"] == area, "Horas Extras"], name=area, marker_color=C1, line=dict(width=1.5),
                        boxpoints=False)
        st.plotly_chart(style(fig, 320, False), width="stretch", config=CFG)
    st.markdown(
        f'<div class="note">{FER["acima_30_dias"]} dos {FER["ativos"]} ativos ({pct(FER["acima_30_dias"] / FER["ativos"], 0)}) têm mais de 30 dias de '
        f'férias acumuladas: um período inteiro sem tirar. A estimativa de referência do passivo (dias × salário diário × 4/3) é de '
        f'{mi(FER["passivo_estimado"])}, mais que um mês inteiro de custo da folha ({mi(ativos["Custo Mensal"].sum())}). Férias vencidas '
        f'podem ser devidas em dobro; um plano de concessão por área reduz o risco.</div>', unsafe_allow_html=True)

with t6:
    st.markdown(
        f"""
**Dados.** Base fictícia de material de curso: {len(df)} funcionários, 25 colunas. Nome, endereço completo e foto ficam fora das
análises e da tabela abaixo; a data de nascimento vira idade.

**Data de referência.** {REF:%d/%m/%Y}, o fim do último ano com eventos. A versão anterior deste painel calculava idade e tempo de
casa até a data de hoje, o que somava anos a todo mundo.

**Turnover.** Anual: desligamentos no ano sobre o headcount médio (início e fim do ano). Por área e nível: desligados sobre todas as
pessoas que passaram pelo grupo no período.

**Equidade.** Diferença bruta (razão das medianas) e ajustada: coeficiente de sexo numa regressão de log(salário) com nível, área,
tempo de casa e idade, com intervalo por bootstrap.

**Desempenho.** Correlação de Spearman entre avaliação e salário dentro de cada nível, para não confundir desempenho com cargo.

**Férias.** Estimativa de referência, sem encargos e sem a dobra de férias vencidas.
"""
    )
    tabela = anonimizada(df)
    st.dataframe(tabela, hide_index=True, width="stretch", height=320)
    st.download_button("Baixar dados tratados (CSV, sem nomes e endereços)", tabela.to_csv(index=False).encode("utf-8-sig"),
                       file_name="funcionarios_tratados.csv", mime="text/csv")

st.divider()
st.markdown('<p class="muted">Mariana Barbalho · <a href="https://maribarbalho.github.io/">Portfólio</a> · '
            '<a href="https://github.com/maribarbalho/dashboard-rh">Código no GitHub</a></p>', unsafe_allow_html=True)
