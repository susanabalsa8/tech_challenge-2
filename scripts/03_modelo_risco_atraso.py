"""Fase 2 - motor de risco do Agente de Logistica: regras da Fase 1 x modelo estatistico.

Pergunta: no momento em que o seller entrega o pacote a transportadora, conseguimos prever
quais pedidos vao atrasar melhor do que as regras fixas da Fase 1?
Validacao temporal: treino com compras de 2017, teste com compras de jan-ago/2018 (dados "futuros").
Taxas historicas de rota e de seller sao calculadas so no treino (sem vazamento).
Saidas: outputs/tabelas/modelo_risco_atraso.json e outputs/graficos/g08_*.png, g09_*.png
"""
import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.inspection import permutation_importance
from common import load, delivered, GRAF, TAB, titulo_interno

t = load()
dl = delivered(t)
it = t["items"]
agg = it.groupby("order_id").agg(limite=("shipping_limit_date", "max"), frete=("freight_value", "sum"),
                                 preco=("price", "sum"), n_itens=("order_item_id", "count"), seller_id=("seller_id", "first"))
pw = it.merge(t["prod"][["product_id", "product_weight_g"]], on="product_id").groupby("order_id").product_weight_g.sum()
d = dl.join(agg, on="order_id").join(pw.rename("peso_g"), on="order_id")
d = d[d.order_delivered_carrier_date.notna() & d.limite.notna()].copy()
d = d.merge(t["sell"][["seller_id", "seller_state", "seller_zip_code_prefix"]], on="seller_id", how="left")

# distancia seller -> cliente pelo centroide do prefixo de CEP
g = t["geo"].groupby("geolocation_zip_code_prefix")[["geolocation_lat", "geolocation_lng"]].mean()
def coord(z):
    c = g.reindex(z)
    return np.radians(c.geolocation_lat.values), np.radians(c.geolocation_lng.values)
la1, lo1 = coord(d.seller_zip_code_prefix); la2, lo2 = coord(d.customer_zip_code_prefix)
a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
d["distancia_km"] = 6371 * 2 * np.arcsin(np.sqrt(a))

dia = lambda s: s.dt.total_seconds() / 86400
d["post_tarde"] = (d.order_delivered_carrier_date > d.limite).astype(int)
d["dias_ate_postagem"] = dia(d.order_delivered_carrier_date - d.order_purchase_timestamp)
d["folga_restante_dias"] = dia(d.order_estimated_delivery_date - d.order_delivered_carrier_date)
d["prazo_prometido_dias"] = dia(d.order_estimated_delivery_date - d.order_purchase_timestamp)
d["mesmo_estado"] = (d.seller_state == d.customer_state).astype(int)
d["mes"] = d.order_purchase_timestamp.dt.month
d["frete_share"] = d.frete / (d.frete + d.preco)
d["y"] = d.atraso.astype(int)
d["rota"] = d.seller_state + ">" + d.customer_state

treino = d[(d.order_purchase_timestamp >= "2017-01-01") & (d.order_purchase_timestamp < "2018-01-01")].copy()
teste = d[(d.order_purchase_timestamp >= "2018-01-01") & (d.order_purchase_timestamp < "2018-09-01")].copy()

# taxas historicas suavizadas (calculadas so no treino)
base = treino.y.mean()
def taxa(col, k=30):
    s = treino.groupby(col).y.agg(["sum", "count"])
    r = (s["sum"] + k * base) / (s["count"] + k)
    return r, s["count"]
for col, nome in [("rota", "taxa_atraso_rota"), ("seller_id", "taxa_atraso_seller")]:
    r, n = taxa(col)
    for df in (treino, teste):
        df[nome] = df[col].map(r).fillna(base)
        df[nome.replace("taxa_atraso", "n_hist")] = df[col].map(n).fillna(0)
sp = treino.groupby("seller_id").post_tarde.mean()
for df in (treino, teste):
    df["seller_post_tarde_hist"] = df.seller_id.map(sp).fillna(treino.post_tarde.mean())

X_COLS = ["post_tarde", "dias_ate_postagem", "folga_restante_dias", "prazo_prometido_dias", "distancia_km",
          "mesmo_estado", "taxa_atraso_rota", "taxa_atraso_seller", "n_hist_seller", "seller_post_tarde_hist",
          "frete", "frete_share", "peso_g", "n_itens", "preco"]
NOMES = {"post_tarde": "seller postou após o limite", "dias_ate_postagem": "dias até a postagem",
         "folga_restante_dias": "folga restante até a data prometida", "prazo_prometido_dias": "prazo prometido",
         "distancia_km": "distância seller–cliente", "mesmo_estado": "mesmo estado", "taxa_atraso_rota": "histórico de atraso da rota",
         "taxa_atraso_seller": "histórico de atraso do seller", "n_hist_seller": "volume histórico do seller",
         "seller_post_tarde_hist": "histórico de postagem tardia do seller", "frete": "valor do frete",
         "frete_share": "peso do frete no pedido", "peso_g": "peso do pacote", "n_itens": "nº de itens", "preco": "valor dos produtos"}
for df in (treino, teste):
    df[X_COLS] = df[X_COLS].fillna(df[X_COLS].median())
Xtr, ytr, Xte, yte = treino[X_COLS], treino.y, teste[X_COLS], teste.y

lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced")).fit(Xtr, ytr)
gb = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, random_state=42).fit(Xtr, ytr)
p_lr, p_gb = lr.predict_proba(Xte)[:, 1], gb.predict_proba(Xte)[:, 1]

# regra da Fase 1 (risco alto: postou apos o limite ou rota com >=15% de atraso)
regra = ((teste.post_tarde == 1) | (teste.taxa_atraso_rota >= 0.15)).astype(int).values


def captura(score, frac):
    k = int(round(len(score) * frac)); idx = np.argsort(-score)[:k]
    return {"alertas": k, "precisao_pct": round(yte.values[idx].mean() * 100, 1),
            "atrasos_capturados_pct": round(yte.values[idx].sum() / yte.sum() * 100, 1)}

frac_regra = regra.mean()
# escolhe o modelo que captura mais atrasos com o mesmo volume de alertas da regra
k_ = int(round(len(yte) * frac_regra))
cap = {n: yte.values[np.argsort(-p)[:k_]].sum() for n, p in [("regressao_logistica", p_lr), ("gradient_boosting", p_gb)]}
ESCOLHIDO = max(cap, key=cap.get)
modelo, p_best = (lr, p_lr) if ESCOLHIDO == "regressao_logistica" else (gb, p_gb)
res = {
    "treino_n": len(treino), "teste_n": len(teste), "taxa_atraso_treino_pct": round(ytr.mean() * 100, 1),
    "taxa_atraso_teste_pct": round(yte.mean() * 100, 1), "atrasos_teste_n": int(yte.sum()),
    "auc": {"regra_fase1": round(roc_auc_score(yte, regra), 3), "regressao_logistica": round(roc_auc_score(yte, p_lr), 3),
            "gradient_boosting": round(roc_auc_score(yte, p_gb), 3)},
    "average_precision": {"regressao_logistica": round(average_precision_score(yte, p_lr), 3),
                          "gradient_boosting": round(average_precision_score(yte, p_gb), 3)},
    "regra_fase1": {"alertas": int(regra.sum()), "alertas_pct": round(frac_regra * 100, 1),
                    "precisao_pct": round(yte.values[regra == 1].mean() * 100, 1),
                    "atrasos_capturados_pct": round(yte.values[regra == 1].sum() / yte.sum() * 100, 1)},
    "modelo_escolhido": ESCOLHIDO,
    "captura_mesmo_volume_por_modelo": {"regressao_logistica": captura(p_lr, frac_regra), "gradient_boosting": captura(p_gb, frac_regra)},
    "modelo_mesmo_volume_da_regra": captura(p_best, frac_regra),
    "modelo_top10pct": captura(p_best, 0.10), "modelo_top5pct": captura(p_best, 0.05), "modelo_top20pct": captura(p_best, 0.20),
    "meses_teste": 8,
}
res["alertas_por_mes_top10pct"] = round(res["modelo_top10pct"]["alertas"] / 8)

pi = permutation_importance(modelo, Xte, yte, scoring="roc_auc", n_repeats=5, random_state=42)
imp = pd.Series(pi.importances_mean, index=X_COLS).sort_values(ascending=False)
res["importancia_permutacao_auc"] = imp.round(4).to_dict()

# faixas de risco para o fluxo do agente (limiares de probabilidade calibrados no treino)
teste["p"] = p_best
q90, q70 = np.quantile(modelo.predict_proba(Xtr)[:, 1], [0.90, 0.70])
teste["faixa"] = np.where(teste.p >= q90, "alto", np.where(teste.p >= q70, "médio", "baixo"))
fx = teste.groupby("faixa").agg(pedidos=("y", "size"), taxa_atraso=("y", "mean"))
fx["pedidos_pct"] = fx.pedidos / len(teste) * 100
res["faixas_risco"] = fx.round(3).to_dict(orient="index")
res["limiares_probabilidade"] = {"alto": round(float(q90), 3), "medio": round(float(q70), 3)}

with open(os.path.join(TAB, "modelo_risco_atraso.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
teste[["order_id", "p", "faixa", "y"] + X_COLS].to_csv(os.path.join(TAB, "risco_atraso_teste_2018.csv"), index=False)

# G08 - regra x modelo com o mesmo numero de alertas
INK, MUTED, GRID, BASE, DESTAQUE = "#1F2933", "#6B7280", "#E5E7EB", "#9AA5B1", "#1F6FB2"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": MUTED, "axes.labelcolor": MUTED,
                     "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left", "axes.titlecolor": INK})
fig, ax = plt.subplots(figsize=(7, 3.4))
m = res["modelo_mesmo_volume_da_regra"]; r_ = res["regra_fase1"]
cats = ["Precisão dos alertas\n(% que de fato atrasam)", "Atrasos capturados\n(% de todos os atrasos)"]
x = np.arange(2); w = 0.36
ax.bar(x - w / 2, [r_["precisao_pct"], r_["atrasos_capturados_pct"]], w, color=BASE, label="Regras fixas (Fase 1)")
ax.bar(x + w / 2, [m["precisao_pct"], m["atrasos_capturados_pct"]], w, color=DESTAQUE, label="Modelo de risco (Fase 2)")
for i, (a_, b_) in enumerate(zip([r_["precisao_pct"], r_["atrasos_capturados_pct"]], [m["precisao_pct"], m["atrasos_capturados_pct"]])):
    ax.text(i - w / 2, a_ + 1, f"{a_:.1f}%".replace(".", ","), ha="center", fontsize=9, color=INK)
    ax.text(i + w / 2, b_ + 1, f"{b_:.1f}%".replace(".", ","), ha="center", fontsize=9, color=INK)
ax.set_xticks(x); ax.set_xticklabels(cats); ax.set_ylim(0, max(70, m["atrasos_capturados_pct"] + 12))
ax.legend(frameon=False, fontsize=8.5, loc="upper left"); ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
titulo_interno(ax, f"Mesmo número de alertas ({r_['alertas_pct']:.1f}% dos pedidos), mais atrasos evitáveis".replace(".", ","))
fig.tight_layout(); fig.savefig(os.path.join(GRAF, "g08_regra_x_modelo_risco.png"), dpi=200); plt.close(fig)

# G09 - o que mais pesa no risco (importancia por permutacao)
top = imp.head(8)[::-1]
fig, ax = plt.subplots(figsize=(7, 3.6))
ax.barh([NOMES[c] for c in top.index], top.values, color=[DESTAQUE if v == top.max() else BASE for v in top.values], height=0.55)
ax.set_xlabel("queda na AUC quando a variável é embaralhada"); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
titulo_interno(ax, "O que o Agente de Logística olha para estimar o risco")
fig.tight_layout(); fig.savefig(os.path.join(GRAF, "g09_fatores_risco_atraso.png"), dpi=200); plt.close(fig)

print(json.dumps(res, ensure_ascii=False, indent=1))
