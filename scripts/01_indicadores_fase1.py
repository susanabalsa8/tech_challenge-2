import sys, os, json, unicodedata
import pandas as pd

D = sys.argv[1]
r = lambda f: pd.read_csv(os.path.join(D, f))
cust = r("olist_customers_dataset.csv"); orders = r("olist_orders_dataset.csv")
items = r("olist_order_items_dataset.csv"); pay = r("olist_order_payments_dataset.csv")
rev = r("olist_order_reviews_dataset.csv"); prod = r("olist_products_dataset.csv")
sell = r("olist_sellers_dataset.csv"); geo = r("olist_geolocation_dataset.csv")
tr = pd.read_csv(os.path.join(D, "product_category_name_translation.csv"), encoding="utf-8-sig")
out = {}
out["linhas"] = {n: len(t) for n, t in [("customers", cust), ("orders", orders), ("order_items", items), ("payments", pay),
                                         ("order_reviews", rev), ("products", prod), ("sellers", sell), ("geolocation", geo), ("translation", tr)]}
for c in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"]:
    orders[c] = pd.to_datetime(orders[c])
out["periodo"] = [str(orders.order_purchase_timestamp.min()), str(orders.order_purchase_timestamp.max())]
out["clientes_unicos"] = int(cust.customer_unique_id.nunique())
out["sellers"] = int(sell.seller_id.nunique()); out["produtos"] = int(prod.product_id.nunique())
out["categorias"] = int(prod.product_category_name.nunique())
out["status_pct"] = (orders.order_status.value_counts(normalize=True) * 100).round(2).to_dict()

REG = {**{s: "Norte" for s in "AC AP AM PA RO RR TO".split()}, **{s: "Nordeste" for s in "AL BA CE MA PB PE PI RN SE".split()},
       **{s: "Centro-Oeste" for s in "DF GO MT MS".split()}, **{s: "Sudeste" for s in "ES MG RJ SP".split()}, **{s: "Sul" for s in "PR RS SC".split()}}
cust["regiao"] = cust.customer_state.map(REG); sell["regiao"] = sell.seller_state.map(REG)
cu = cust.drop_duplicates("customer_unique_id")
out["clientes_regiao_pct"] = (cu.regiao.value_counts(normalize=True) * 100).round(1).to_dict()
out["clientes_SP_pct"] = round((cu.customer_state == "SP").mean() * 100, 1)
out["sellers_regiao_pct"] = (sell.regiao.value_counts(normalize=True) * 100).round(1).to_dict()
out["sellers_SP_pct"] = round((sell.seller_state == "SP").mean() * 100, 1)

o = orders.merge(cust[["customer_id", "customer_unique_id", "customer_state", "regiao"]], on="customer_id", how="left")
out["pedidos_regiao_pct"] = (o.regiao.value_counts(normalize=True) * 100).round(1).to_dict()

# reviews: uma por pedido (a mais recente)
rev["review_answer_timestamp"] = pd.to_datetime(rev.review_answer_timestamp)
rv = rev.sort_values("review_answer_timestamp").drop_duplicates("order_id", keep="last")
out["reviews_pedidos_com_review"] = int(rv.order_id.nunique())
out["nota_dist_pct"] = (rv.review_score.value_counts(normalize=True).sort_index() * 100).round(1).to_dict()
out["nota_media"] = round(rv.review_score.mean(), 2)
out["csat_pct"] = round((rv.review_score >= 4).mean() * 100, 1)  # CSAT: % de avaliacoes com nota 4 ou 5
out["neutros_pct"] = round((rv.review_score == 3).mean() * 100, 1)
out["insatisfeitos_pct"] = round((rv.review_score <= 2).mean() * 100, 1)
out["reviews_com_comentario_pct"] = round(rv.review_comment_message.notna().mean() * 100, 1)

# entregas
dl = o[(o.order_status == "delivered") & o.order_delivered_customer_date.notna()].copy()
dl["dias_entrega"] = (dl.order_delivered_customer_date - dl.order_purchase_timestamp).dt.total_seconds() / 86400
dl["dias_prometido"] = (dl.order_estimated_delivery_date - dl.order_purchase_timestamp).dt.total_seconds() / 86400
dl["atraso"] = dl.order_delivered_customer_date.dt.normalize() > dl.order_estimated_delivery_date.dt.normalize()
dl["folga"] = (dl.order_estimated_delivery_date.dt.normalize() - dl.order_delivered_customer_date.dt.normalize()).dt.days
out["entregues_n"] = len(dl)
out["atraso_pct"] = round(dl.atraso.mean() * 100, 1)
out["atraso_n"] = int(dl.atraso.sum())
out["dias_entrega_media"] = round(dl.dias_entrega.mean(), 1); out["dias_entrega_mediana"] = round(dl.dias_entrega.median(), 1)
out["dias_prometido_media"] = round(dl.dias_prometido.mean(), 1)
out["folga_media_dias_no_prazo"] = round(dl.loc[~dl.atraso, "folga"].mean(), 1)
out["entregue_antes_prazo_pct"] = round((dl.folga > 0).mean() * 100, 1)

dr = dl.merge(rv[["order_id", "review_score", "review_comment_message"]], on="order_id", how="left")
out["nota_media_por_atraso"] = dr.groupby("atraso").review_score.mean().round(2).to_dict()
out["nota_1_2_pct_por_atraso"] = dr.groupby("atraso").review_score.apply(lambda s: round((s.dropna() <= 2).mean() * 100, 1)).to_dict()
out["csat_pct_por_atraso"] = dr.groupby("atraso").review_score.apply(lambda s: round((s.dropna() >= 4).mean() * 100, 1)).to_dict()
out["nota_5_pct_por_atraso"] = dr.groupby("atraso").review_score.apply(lambda s: round((s.dropna() == 5).mean() * 100, 1)).to_dict()
lowd = dr[dr.review_score <= 2]
out["notas_1_2_entregues_que_atrasaram_pct"] = round(lowd.atraso.mean() * 100, 1)
rvo = rv.merge(orders[["order_id", "order_status"]], on="order_id", how="left")
out["notas_1_2_pedido_nao_entregue_pct"] = round((rvo[rvo.review_score <= 2].order_status != "delivered").mean() * 100, 1)
out["notas_1_2_total_n"] = int((rv.review_score <= 2).sum())

reg = dr.groupby("regiao").agg(dias=("dias_entrega", "mean"), atraso=("atraso", "mean"), nota=("review_score", "mean"), n=("order_id", "count"))
reg["atraso"] = reg.atraso * 100
out["por_regiao"] = reg.round(2).to_dict(orient="index")
st = dr.groupby("customer_state").agg(dias=("dias_entrega", "mean"), atraso=("atraso", "mean"), n=("order_id", "count")).round(3)
out["estados_mais_lentos"] = st.sort_values("dias", ascending=False).head(5).to_dict(orient="index")
out["estados_maior_atraso_n300"] = st[st.n >= 300].sort_values("atraso", ascending=False).head(5).to_dict(orient="index")
out["SP_dias"] = round(st.loc["SP", "dias"], 1); out["SP_atraso"] = round(st.loc["SP", "atraso"] * 100, 1)

# temas nos comentarios negativos (notas 1-2)
def norm(t):
    t = unicodedata.normalize("NFKD", str(t).lower())
    return "".join(ch for ch in t if not unicodedata.combining(ch))

low = rv[rv.review_score <= 2]
lc = low[low.review_comment_message.notna()].copy(); lc["t"] = lc.review_comment_message.map(norm)
temas = {
    "entrega_prazo": r"atras|prazo|nao (chegou|recebi|foi entregue|entreg)|ainda nao|aguardando|nao veio|demor|entreg",
    "nao_recebido": r"nao (recebi|chegou|foi entregue)|ainda nao recebi|nao veio",
    "produto_errado_diferente": r"errad|diferente|outro produto|trocad",
    "defeito_danificado": r"defeit|quebrad|danific|avariad|nao funciona|amassad|rasgad",
    "incompleto_faltando": r"falt|incomplet|so (veio|recebi|chegou)|apenas (um|uma|1)|veio (so|apenas)",
    "atendimento_contato": r"atendiment|contato|nao respond|\bsac\b|reclam",
}
out["neg_com_comentario_n"] = len(lc)
out["neg_com_comentario_pct"] = round(len(lc) / len(low) * 100, 1)
out["temas_neg_pct"] = {k: round(lc.t.str.contains(p, regex=True).mean() * 100, 1) for k, p in temas.items()}

# pagamentos
out["pagamento_tipo_pct_transacoes"] = (pay.payment_type.value_counts(normalize=True) * 100).round(1).to_dict()
cc = pay[pay.payment_type == "credit_card"]
out["cartao_parcelado_pct"] = round((cc.payment_installments > 1).mean() * 100, 1)
out["cartao_parcelas_media"] = round(cc.payment_installments.mean(), 1)
po = pay.groupby("order_id").payment_value.sum()
out["ticket_medio"] = round(po.mean(), 2); out["ticket_mediano"] = round(po.median(), 2)
out["receita_total_pagamentos"] = round(po.sum(), 2)
# LTV no periodo: receita media por cliente unico (aproximacao, periodo de 2 anos)
rc_ = o.join(po.rename("valor"), on="order_id").groupby("customer_unique_id").agg(receita=("valor", "sum"),
                                                                                 pedidos=("order_id", "nunique"))
out["ltv_medio"] = round(rc_.receita.mean(), 2)
out["ltv_uma_compra"] = round(rc_.loc[rc_.pedidos == 1, "receita"].mean(), 2)
out["ltv_recorrentes"] = round(rc_.loc[rc_.pedidos > 1, "receita"].mean(), 2)
out["projecao_receita_por_ponto_de_recompra"] = round(len(rc_) * 0.01 * po.mean(), 0)
# cenarios de LTV: parte dos clientes de compra unica faz +1 compra, ao ticket medio real da 2a compra
_oo = o.join(po.rename("valor"), on="order_id").sort_values("order_purchase_timestamp")
_oo["n"] = _oo.groupby("customer_unique_id").cumcount()
tk2 = _oo.loc[_oo.n == 1, "valor"].mean()
unica, recorr = int((rc_.pedidos == 1).sum()), int((rc_.pedidos > 1).sum())
out["ticket_2a_compra"] = round(tk2, 2)
out["cenarios_ltv"] = {f"{int(p * 100)}%": {"clientes": round(unica * p), "receita_adicional": round(unica * p * tk2),
                                            "receita_pct": round(unica * p * tk2 / rc_.receita.sum() * 100, 1),
                                            "recompra_pct": round((recorr + unica * p) / len(rc_) * 100, 1),
                                            "ltv": round((rc_.receita.sum() + unica * p * tk2) / len(rc_), 2)}
                       for p in (0.05, 0.10, 0.20)}
# os percentuais dos cenarios sao suposicoes ilustrativas; referencias de mercado para comparar a recompra resultante
# (fontes de fornecedores, com definicoes que variam): Bluecore (2024), 2023, 100+ varejistas; Rivo (2026)
out["referencias_mercado_recompra_pct"] = {"Bluecore (2024)": 16.5, "Rivo (2026)": 28.2}

# frete
it = items.groupby("order_id").agg(price=("price", "sum"), frete=("freight_value", "sum"))
it["frete_share"] = it.frete / (it.price + it.frete)
out["frete_share_medio_pct"] = round(it.frete_share.mean() * 100, 1)
itr = it.merge(o[["order_id", "regiao"]], left_index=True, right_on="order_id")
out["frete_share_por_regiao_pct"] = (itr.groupby("regiao").frete_share.mean() * 100).round(1).to_dict()
out["frete_medio_por_regiao"] = itr.groupby("regiao").frete.mean().round(2).to_dict()

# sellers: concentracao
sv = items.groupby("seller_id").agg(rec=("price", "sum"), itens=("order_id", "count")).sort_values("rec", ascending=False)
n10 = max(1, int(round(len(sv) * 0.10)))
out["top10pct_sellers_n"] = n10
out["top10pct_sellers_receita_pct"] = round(sv.rec.head(n10).sum() / sv.rec.sum() * 100, 1)
out["sellers_com_vendas"] = len(sv)
out["sellers_ate_10_itens_pct"] = round((sv.itens <= 10).mean() * 100, 1)
ds = dl.merge(items[["order_id", "seller_id"]].drop_duplicates(), on="order_id")
sa = ds.groupby("seller_id").agg(n=("order_id", "nunique"), atraso=("atraso", "mean"))
sa30 = sa[sa.n >= 30]
out["sellers_30mais_pedidos"] = len(sa30)
out["sellers_30mais_atraso_acima_15pct"] = int((sa30.atraso > 0.15).sum())
out["sellers_30mais_atraso_p90"] = round(sa30.atraso.quantile(0.9) * 100, 1)
out["sellers_30mais_atraso_mediana"] = round(sa30.atraso.median() * 100, 1)

# categorias
ip = items.merge(prod[["product_id", "product_category_name"]], on="product_id", how="left").merge(tr, on="product_category_name", how="left")
cat = ip.groupby("product_category_name").order_id.nunique().sort_values(ascending=False)
out["top5_categorias_pedidos"] = cat.head(5).to_dict()
out["top5_categorias_share_pct"] = round(cat.head(5).sum() / ip.order_id.nunique() * 100, 1)
cr = ip.drop_duplicates(["order_id", "product_category_name"]).merge(rv[["order_id", "review_score"]], on="order_id")
cs = cr.groupby("product_category_name").agg(n=("order_id", "nunique"), nota=("review_score", "mean"))
out["piores_categorias_n500"] = cs[cs.n >= 500].sort_values("nota").head(5).round(2).to_dict(orient="index")
out["melhores_categorias_n500"] = cs[cs.n >= 500].sort_values("nota", ascending=False).head(3).round(2).to_dict(orient="index")

# recompra
pc = o.groupby("customer_unique_id").order_id.nunique()
out["clientes_recompra_pct"] = round((pc > 1).mean() * 100, 1)
out["clientes_compra_unica_pct"] = round((pc == 1).mean() * 100, 1)
out["pedidos_por_cliente"] = round(pc.mean(), 2)
first = o.sort_values("order_purchase_timestamp").drop_duplicates("customer_unique_id")
first = first.merge(rv[["order_id", "review_score"]], on="order_id", how="left")
first["recomprou"] = first.customer_unique_id.map(pc > 1)
first["boa"] = first.review_score >= 4
out["recompra_por_nota_1a_compra"] = first.dropna(subset=["review_score"]).groupby("boa").recomprou.mean().mul(100).round(2).to_dict()

# volume mensal / sazonalidade
m = orders.set_index("order_purchase_timestamp").resample("MS").order_id.count()
out["mensal"] = {str(k.date()): int(v) for k, v in m.items()}
a17 = orders[(orders.order_purchase_timestamp >= "2017-01-01") & (orders.order_purchase_timestamp < "2017-09-01")].shape[0]
a18 = orders[(orders.order_purchase_timestamp >= "2018-01-01") & (orders.order_purchase_timestamp < "2018-09-01")].shape[0]
out["jan_ago_2017"] = a17; out["jan_ago_2018"] = a18; out["cresc_jan_ago_pct"] = round((a18 / a17 - 1) * 100, 1)
out["pedidos_black_friday_2017"] = int((orders.order_purchase_timestamp.dt.date == pd.Timestamp("2017-11-24").date()).sum())
out["media_diaria_out2017"] = round(orders[(orders.order_purchase_timestamp >= "2017-10-01") & (orders.order_purchase_timestamp < "2017-11-01")].shape[0] / 31, 1)
dl["mes"] = dl.order_purchase_timestamp.dt.to_period("M").astype(str)
out["atraso_por_mes"] = dl.groupby("mes").atraso.mean().mul(100).round(1).to_dict()
out["mes_maior_volume"] = max(out["mensal"], key=out["mensal"].get)

# ---------------------------------------------------------------- indicadores usados no relatorio, no deck e nos prompts
out["comentarios_total"] = int(rv.review_comment_message.notna().sum())
out["entregues_no_prazo_pct"] = round(100 - dl.atraso.mean() * 100, 1)

# notas 1-2 ligadas a falha de entrega (atraso ou pedido nao entregue)
x = rv.merge(orders, on="order_id", how="left")
ent = (x.order_status == "delivered") & x.order_delivered_customer_date.notna()
late = ent & (x.order_delivered_customer_date.dt.normalize() > x.order_estimated_delivery_date.dt.normalize())
lowx = x.review_score <= 2
out["notas_1_2_falha_entrega_pct"] = round((late | ~ent)[lowx].mean() * 100, 1)
out["csat_nao_entregue_pct"] = round((x.loc[~ent, "review_score"] >= 4).mean() * 100, 1)

# nota media por dias de atraso
dd = x[ent].copy()
dd["dias_atraso"] = (dd.order_delivered_customer_date.dt.normalize() - dd.order_estimated_delivery_date.dt.normalize()).dt.days
faixa = pd.cut(dd.dias_atraso, [-10000, 0, 3, 7, 14, 10000], labels=["no prazo", "1-3", "4-7", "8-14", "15+"])
out["nota_por_dias_atraso"] = dd.groupby(faixa, observed=True).review_score.mean().round(2).to_dict()

# projecao do slide 7 / secao 8: atrasos pela metade, avaliados como os pedidos no prazo
n_late = int(late.sum()); metade = n_late / 2
p_low_l, p_low_o = (x.loc[late, "review_score"] <= 2).mean(), (x.loc[ent & ~late, "review_score"] <= 2).mean()
m_l, m_o = x.loc[late, "review_score"].mean(), x.loc[ent & ~late, "review_score"].mean()
red = metade * (p_low_l - p_low_o)
out["projecao_logistica"] = {"atrasados_avaliados": n_late, "deixam_de_atrasar": round(metade),
                             "notas_1_2_a_menos": round(red), "pct_das_notas_1_2": round(red / lowx.sum() * 100, 1),
                             "nota_media_atual": round(x.review_score.mean(), 2),
                             "nota_media_projetada": round((x.review_score.sum() + metade * (m_o - m_l)) / len(x), 2)}

# postagem pelo seller apos o prazo-limite
lim = items.groupby("order_id").shipping_limit_date.max()
items_dt = pd.to_datetime(lim)
op = dl.set_index("order_id").join(items_dt.rename("limite"))
op = op[op.order_delivered_carrier_date.notna()]
op["post_tarde"] = op.order_delivered_carrier_date > op.limite
out["postagem_apos_limite_pct"] = round(op.post_tarde.mean() * 100, 1)
out["atraso_se_postagem_no_prazo_pct"] = round(op.loc[~op.post_tarde, "atraso"].mean() * 100, 1)
out["atraso_se_postagem_tarde_pct"] = round(op.loc[op.post_tarde, "atraso"].mean() * 100, 1)

# rotas UF do seller -> UF do cliente
rt = op.reset_index().merge(items.drop_duplicates("order_id")[["order_id", "seller_id"]], on="order_id") \
       .merge(sell[["seller_id", "seller_state"]], on="seller_id")
rot = rt.groupby(["seller_state", "customer_state"]).atraso.agg(["mean", "count"])
rot30 = rot[rot["count"] >= 30]
out["rotas_30mais"] = {"n": len(rot30), "cobertura_pct": round(rot30["count"].sum() / len(rt) * 100, 1),
                       "atraso_min_pct": round(rot30["mean"].min() * 100, 1), "atraso_max_pct": round(rot30["mean"].max() * 100, 1)}
out["pedidos_com_mais_de_um_seller_pct"] = round((items.groupby("order_id").seller_id.nunique() > 1).mean() * 100, 1)

# recompra: recencia e categoria da primeira compra
oo = o.sort_values("order_purchase_timestamp").copy()
oo["n"] = oo.groupby("customer_unique_id").cumcount()
c1 = oo[oo.n == 0].set_index("customer_unique_id"); c2 = oo[oo.n == 1].set_index("customer_unique_id")
gap = (c2.order_purchase_timestamp - c1.loc[c2.index, "order_purchase_timestamp"]).dt.days
out["dias_ate_2a_compra"] = {"mediana": int(gap.median()), "ate_90_dias_pct": round((gap <= 90).mean() * 100, 0)}
fc = c1.reset_index().merge(items.drop_duplicates("order_id")[["order_id", "product_id"]], on="order_id") \
       .merge(prod[["product_id", "product_category_name"]], on="product_id")
fc["voltou"] = fc.customer_unique_id.isin(c2.index)
rc = fc.groupby("product_category_name").voltou.agg(["mean", "count"])
rc = rc[rc["count"] >= 1000].sort_values("mean")
out["recompra_por_categoria_1a_compra_pct"] = (rc["mean"] * 100).round(1).to_dict()
_fc = c1.reset_index().merge(rv[["order_id", "review_score"]], on="order_id")
_fc["voltou"] = _fc.customer_unique_id.isin(c2.index)
out["recompra_por_grupo_csat_pct"] = {
    "satisfeitos": round(_fc.loc[_fc.review_score >= 4, "voltou"].mean() * 100, 1),
    "neutros": round(_fc.loc[_fc.review_score == 3, "voltou"].mean() * 100, 1),
    "insatisfeitos": round(_fc.loc[_fc.review_score <= 2, "voltou"].mean() * 100, 1)}
_rn = rev.sort_values("review_answer_timestamp").drop_duplicates("order_id", keep="last")
_rn["review_creation_date"] = pd.to_datetime(_rn.review_creation_date)
_neg18 = _rn[(_rn.review_score <= 2) & _rn.review_comment_message.notna() &
             (_rn.review_creation_date >= "2018-01-01") & (_rn.review_creation_date < "2018-09-01")]
out["comentarios_negativos_por_mes_2018"] = round(len(_neg18) / 8)

print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
