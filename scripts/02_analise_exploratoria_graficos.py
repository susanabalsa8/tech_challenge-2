"""Fase 2 - analise exploratoria com graficos (rastreabilidade do diagnostico).

Gera os graficos citados no relatorio (outputs/graficos/g0*.png) e a tabela
outputs/tabelas/eda_fase2.json com todos os numeros usados nas figuras.
Uso: py scripts/02_analise_exploratoria_graficos.py
"""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
FMT_MES = FuncFormatter(lambda x, _: (lambda d: f"{MESES[d.month-1]}/{str(d.year)[2:]}")(mdates.num2date(x)))
import pandas as pd
from common import load, delivered, norm, TEMAS, GRAF, TAB, titulo_interno

# estilo unico para todos os graficos: uma cor de destaque, cinza para o resto, eixo unico
INK, MUTED, GRID = "#1F2933", "#6B7280", "#E5E7EB"
BASE, DESTAQUE, ALERTA = "#9AA5B1", "#1F6FB2", "#B2461F"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlecolor": INK, "axes.titlelocation": "left"})


def salvar(fig, nome, fonte="Fonte: elaborado pela autora com base em Olist (2016-2018)."):
    pass  # fonte vai abaixo da figura no relatorio (ABNT)
    fig.tight_layout()
    fig.savefig(os.path.join(GRAF, nome), dpi=200)
    plt.close(fig)


t = load()
dl = delivered(t)
rv = t["rv"]
res = {}

# G01 - volume mensal e taxa de atraso (duas figuras empilhadas, eixos separados)
o = t["orders"]
m = o[(o.order_purchase_timestamp >= "2017-01-01") & (o.order_purchase_timestamp < "2018-09-01")]
vol = m.set_index("order_purchase_timestamp").resample("MS").order_id.count()
dl["mes"] = dl.order_purchase_timestamp.dt.to_period("M").dt.to_timestamp()
atr = dl[(dl.mes >= "2017-01-01") & (dl.mes < "2018-09-01")].groupby("mes").atraso.mean() * 100
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True)
a1.bar(vol.index, vol.values, width=20, color=BASE)
pico = vol.idxmax(); a1.bar([pico], [vol.max()], width=20, color=DESTAQUE)
a1.annotate(f"Nov/2017: {vol.max():,}".replace(",", "."), (pico, vol.max()), xytext=(0, 4), textcoords="offset points",
            ha="center", fontsize=8, color=INK)
a1.set_title("Pedidos por mês"); a1.set_ylabel("pedidos")
a2.plot(atr.index, atr.values, color=ALERTA, lw=2, marker="o", ms=4)
a2.axhline(dl.atraso.mean() * 100, color=MUTED, lw=1, ls="--")
a2.text(atr.index[0], dl.atraso.mean() * 100 + 0.6, f"média geral {dl.atraso.mean()*100:.1f}%".replace(".", ","), fontsize=8, color=MUTED)
for d in [pd.Timestamp("2017-11-01"), pd.Timestamp("2018-03-01")]:
    a2.annotate(f"{atr[d]:.1f}%".replace(".", ","), (d, atr[d]), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=8, color=INK)
a2.set_title("Pedidos entregues com atraso (% por mês de compra)"); a2.set_ylabel("% com atraso")
a2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10])); a2.xaxis.set_major_formatter(FMT_MES)
salvar(fig, "g01_volume_e_atraso_mensal.png")
res["g01"] = {"pedidos_mes": {str(k.date()): int(v) for k, v in vol.items()},
              "atraso_mes_pct": {str(k.date()): round(v, 1) for k, v in atr.items()}}

# G02 - nota media por faixa de atraso
dr = dl.merge(rv[["order_id", "review_score", "review_comment_message"]], on="order_id", how="left")
fx = pd.cut(dr.dias_atraso, [-10000, 0, 3, 7, 14, 10000], labels=["No prazo", "1 a 3", "4 a 7", "8 a 14", "15 ou mais"])
g2 = dr.groupby(fx, observed=True).agg(nota=("review_score", "mean"), n=("order_id", "count"))
fig, ax = plt.subplots(figsize=(7, 3.6))
cores = [DESTAQUE] + [ALERTA] * 4
ax.bar(g2.index.astype(str), g2.nota, color=cores, width=0.6)
for i, (v, n) in enumerate(zip(g2.nota, g2.n)):
    ax.text(i, v + 0.06, f"{v:.2f}".replace(".", ","), ha="center", fontsize=9, color=INK)
    ax.text(i, 0.12, f"n={n:,}".replace(",", "."), ha="center", fontsize=7.5, color="white")
ax.set_ylim(0, 5); ax.set_ylabel("nota média (1 a 5)"); ax.set_xlabel("dias de atraso em relação à data prometida")
titulo_interno(ax, "A nota cai assim que o pedido atrasa")
salvar(fig, "g02_nota_por_dias_de_atraso.png")
res["g02"] = g2.round(2).reset_index().astype(str).to_dict(orient="records")

# G03 - postagem do seller apos o prazo-limite x atraso na entrega
lim = t["items"].groupby("order_id").shipping_limit_date.max()
op = dl.set_index("order_id").join(lim.rename("limite"))
op = op[op.order_delivered_carrier_date.notna()]
op["post_tarde"] = op.order_delivered_carrier_date > op.limite
g3 = op.groupby("post_tarde").atraso.agg(["mean", "count"])
fig, ax = plt.subplots(figsize=(6.4, 3.2))
lbl = ["Seller postou no prazo", "Seller postou após o limite"]
ax.barh(lbl, g3["mean"] * 100, color=[BASE, ALERTA], height=0.55)
for i, (v, n) in enumerate(zip(g3["mean"] * 100, g3["count"])):
    ax.text(v + 0.4, i, f"{v:.1f}% atrasam  (n={n:,})".replace(",", "X").replace(".", ",").replace("X", "."), va="center", fontsize=9, color=INK)
ax.set_xlim(0, 34); ax.set_xlabel("% de pedidos entregues com atraso"); ax.grid(axis="y", visible=False)
titulo_interno(ax, "Postar fora do prazo quadruplica o risco de atraso")
salvar(fig, "g03_postagem_seller_x_atraso.png")
res["g03"] = {"atraso_pct_postagem_no_prazo": round(g3.loc[False, "mean"] * 100, 1),
              "atraso_pct_postagem_tarde": round(g3.loc[True, "mean"] * 100, 1),
              "pedidos_postagem_tarde_pct": round(op.post_tarde.mean() * 100, 1)}

# G04 - atraso e prazo por regiao
reg = dl.groupby("regiao").agg(atraso=("atraso", "mean"), dias=("order_delivered_customer_date", "count"))
reg["prazo_dias"] = dl.assign(d=(dl.order_delivered_customer_date - dl.order_purchase_timestamp).dt.total_seconds() / 86400).groupby("regiao").d.mean()
reg = reg.sort_values("atraso")
fig, ax = plt.subplots(figsize=(6.4, 3.2))
ax.barh(reg.index, reg.atraso * 100, color=[ALERTA if r in ("Nordeste", "Norte") else BASE for r in reg.index], height=0.55)
for i, (a, d) in enumerate(zip(reg.atraso * 100, reg.prazo_dias)):
    ax.text(a + 0.2, i, f"{a:.1f}% · entrega em {d:.1f} dias".replace(".", ","), va="center", fontsize=9, color=INK)
ax.set_xlim(0, 18); ax.set_xlabel("% de pedidos entregues com atraso"); ax.grid(axis="y", visible=False)
titulo_interno(ax, "Quanto mais longe do Sudeste, maior o atraso")
salvar(fig, "g04_atraso_por_regiao.png")
res["g04"] = reg.round(3).to_dict(orient="index")

# G05 - temas dos comentarios negativos (notas 1-2)
low = rv[(rv.review_score <= 2) & rv.review_comment_message.notna()].copy()
low["t"] = low.review_comment_message.map(norm)
g5 = pd.Series({k: low.t.str.contains(p, regex=True).mean() * 100 for k, p in TEMAS.items()}).sort_values()
fig, ax = plt.subplots(figsize=(6.6, 3.2))
ax.barh(g5.index, g5.values, color=[DESTAQUE if v == g5.max() else BASE for v in g5.values], height=0.55)
for i, v in enumerate(g5.values):
    ax.text(v + 0.8, i, f"{v:.1f}%".replace(".", ","), va="center", fontsize=9, color=INK)
ax.set_xlim(0, 65); ax.set_xlabel(f"% dos {len(low):,} comentários com nota 1 ou 2 (pode haver mais de um tema)".replace(",", "."), fontsize=8)
ax.grid(axis="y", visible=False); titulo_interno(ax, "Do que reclamam os clientes insatisfeitos")
salvar(fig, "g05_temas_comentarios_negativos.png", "Fonte: elaborado pela autora com base em Olist (2016-2018); classificação por palavras-chave (baseline da Fase 1).")
res["g05"] = {"n_comentarios": len(low), "temas_pct": g5.round(1).to_dict()}

# G06 - recompra: dias ate a 2a compra (curva acumulada)
oc = t["orders"].merge(t["cust"][["customer_id", "customer_unique_id"]], on="customer_id").sort_values("order_purchase_timestamp")
oc["n"] = oc.groupby("customer_unique_id").cumcount()
c1 = oc[oc.n == 0].set_index("customer_unique_id"); c2 = oc[oc.n == 1].set_index("customer_unique_id")
gap = (c2.order_purchase_timestamp - c1.loc[c2.index, "order_purchase_timestamp"]).dt.days
gap = gap[gap >= 0]
xs = list(range(0, 361, 5)); ys = [(gap <= x).mean() * 100 for x in xs]
fig, ax = plt.subplots(figsize=(6.8, 3.4))
ax.plot(xs, ys, color=DESTAQUE, lw=2)
for x in (30, 90):
    y = (gap <= x).mean() * 100
    ax.plot([x], [y], "o", color=DESTAQUE, ms=6)
    ax.annotate(f"{y:.0f}% em até {x} dias", (x, y), xytext=(8, -12), textcoords="offset points", fontsize=8.5, color=INK)
ax.set_ylim(0, 100); ax.set_xlim(0, 360); ax.set_xlabel("dias entre a 1ª e a 2ª compra")
ax.set_ylabel("% acumulado das recompras"); titulo_interno(ax, "A janela de recompra é curta: quase tudo acontece em 90 dias")
salvar(fig, "g06_janela_de_recompra.png")
res["g06"] = {"recompras_n": int(len(gap)), "mediana_dias": int(gap.median()),
              "ate_30_pct": round((gap <= 30).mean() * 100, 1), "ate_90_pct": round((gap <= 90).mean() * 100, 1)}

# G07 - volume mensal de comentarios negativos (carga de trabalho do Agente de Reviews)
rr = rv[(rv.review_creation_date >= "2017-01-01") & (rv.review_creation_date < "2018-09-01")]
neg = rr[(rr.review_score <= 2) & rr.review_comment_message.notna()].set_index("review_creation_date").resample("MS").review_id.count()
tot = rr[rr.review_comment_message.notna()].set_index("review_creation_date").resample("MS").review_id.count()
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.bar(tot.index, tot.values, width=20, color=GRID, label="todos os comentários")
ax.bar(neg.index, neg.values, width=20, color=ALERTA, label="comentários com nota 1 ou 2")
ax.legend(frameon=False, fontsize=8, loc="upper left"); ax.set_ylabel("comentários por mês")
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10])); ax.xaxis.set_major_formatter(FMT_MES)
titulo_interno(ax, "Comentários por mês: volume que nenhuma equipe lê sem apoio")
salvar(fig, "g07_comentarios_por_mes.png")
res["g07"] = {"neg_media_2018": round(neg[neg.index >= "2018-01-01"].mean()),
              "todos_media_2018": round(tot[tot.index >= "2018-01-01"].mean())}

with open(os.path.join(TAB, "eda_fase2.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k not in ("g01",)}, ensure_ascii=False, indent=1, default=str))
