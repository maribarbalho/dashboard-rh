# People Analytics · RH

**Quem fica, quanto custa e se o salário acompanha o desempenho.**

App em Streamlit com uma base de 494 funcionários (2000 a 2018): turnover, custo total da folha, equidade salarial entre mulheres e homens, relação entre avaliação de desempenho e salário, e o risco de férias acumuladas.

> A base é fictícia, de material de curso. Os números servem para demonstrar o método, não descrevem uma empresa real.

## Principais resultados

| Tema | Resultado |
|---|---|
| Headcount | 432 ativos em 31/12/2018; 62 desligamentos no período |
| Turnover anual | **1,8%** em média (desligamentos / headcount médio), com pico de 7,3% em 2001 |
| Custo mensal dos ativos | **R$ 3,98 milhões**; para cada R$ 1,00 de salário, mais R$ 0,32 em impostos, benefícios, VT e VR |
| Equidade salarial | Mulheres ganham **mais** em todos os níveis. Diferença bruta de +19,1%; **ajustada por nível, área, tempo de casa e idade: +6,9%** (IC 95%: +2,7% a +11,3%) |
| Desempenho × salário | Correlação de Spearman entre −0,19 e +0,07 dentro de cada nível: a avaliação **não se reflete** no salário |
| Férias | **226 dos 432 ativos (52%)** com mais de 30 dias acumulados; passivo de referência de **R$ 4,24 milhões**, mais que um mês de folha |

**Leitura:** com turnover baixo, os riscos estão em outro lugar. A política salarial paga mais às mulheres no mesmo cargo, o que merece revisão, e não remunera desempenho. Além disso, metade da equipe acumula férias que podem virar pagamento em dobro.

## O que mudou em relação à primeira versão

| Antes | Agora |
|---|---|
| Idade e tempo de casa calculados até a data de hoje, numa base que termina em 2018: todo mundo ganhava anos a mais | Data de referência = fim da base (31/12/2018) |
| Indicadores descritivos (médias, contagens) | Turnover anual, custo total por componente, diferença salarial ajustada com intervalo de confiança, correlação desempenho × salário por nível e passivo de férias |
| "Top 5 salários" com o nome de cada pessoa | Nenhum gráfico ou tabela expõe pessoas; nome, endereço e foto ficam fora até do CSV exportado |
| Média salarial por área em gráfico de linha | Gráficos adequados a categorias, e um painel por pergunta de negócio |
| Lógica toda no arquivo do app | Funções em `src/rh/` com testes (`pytest`) |
| Tema claro padrão | Identidade visual do [portfólio](https://maribarbalho.github.io/) |

## Estrutura

```
├── app.py                 # app Streamlit (6 abas)
├── data/BaseFuncionarios.xlsx
├── src/rh/
│   ├── dados.py           # leitura, data de referência, custo, anonimização
│   └── metricas.py        # turnover, custo, equidade, desempenho, férias
└── tests/test_rh.py
```

## Como rodar

```powershell
git clone https://github.com/maribarbalho/dashboard-rh.git
cd dashboard-rh
python -m venv .venv
.venv\Scripts\activate            # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
pytest
```

## Método

- **Turnover anual:** desligamentos no ano sobre o headcount médio (início e fim do ano). Por área e nível, desligados sobre todas as pessoas que passaram pelo grupo.
- **Equidade:** diferença bruta (razão das medianas) e ajustada (coeficiente de sexo numa regressão de log(salário) com nível, área, tempo de casa e idade), com intervalo por bootstrap de 2.000 reamostragens.
- **Desempenho:** Spearman entre avaliação e salário dentro de cada nível, para não confundir desempenho com cargo.
- **Férias:** dias acumulados × salário/30 × 4/3, sem encargos e sem a dobra de férias vencidas. É uma estimativa de referência.

## Limitações

- A base é fictícia. Alguns padrões não são realistas, como VT e VR proporcionais ao salário.
- Diretoria tem só 5 pessoas ativas; comparações nesse nível não são conclusivas.
- A base não tem motivo de desligamento nem histórico salarial, então turnover e equidade são retratos, não trajetórias.

**Ferramentas:** Python, Pandas, NumPy, Plotly, Streamlit, pytest.

---

**Mariana Barbalho** · [Portfólio](https://maribarbalho.github.io/) · [LinkedIn](https://www.linkedin.com/in/mariana-barbalho-619254202)
