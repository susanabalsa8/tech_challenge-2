"""Fase 2 - seleciona casos REAIS do dataset para os exemplos de interacao dos agentes.

Os casos alimentam os prompts em prompts/*.md; a saida de cada agente no relatorio foi gerada
executando o prompt com esses dados (ver prompts/exemplos/). Saida: prompts/exemplos/casos_reais.json
"""
import io
import json
import os
import pandas as pd
from common import load, ROOT, TAB

t = load(); rv = t["rv"]; o = t["orders"]; it = t["items"]
prod = t["prod"].merge(t["tr"], on="product_category_name", how="left")
os.makedirs(os.path.join(ROOT, "prompts", "exemplos"), exist_ok=True)
casos = {}

# 1) Logistica: pedido de 2018 na faixa de risco alto (modelo do script 03), seller postou apos o limite
r = pd.read_csv(os.path.join(TAB, "risco_atraso_teste_2018.csv"))
alvo = r[(r.faixa == "alto") & (r.post_tarde == 1) & (r.y == 1)].sort_values("p", ascending=False)
row = alvo.iloc[len(alvo) // 2]  # caso tipico da faixa, nao o extremo
oo = o[o.order_id == row.order_id].iloc[0]
ii = it[it.order_id == row.order_id].merge(prod, on="product_id").merge(t["sell"], on="seller_id")
cc = t["cust"][t["cust"].customer_id == oo.customer_id].iloc[0]
casos["logistica"] = {
    "pedido": row.order_id[:8] + "…", "data_compra": str(oo.order_purchase_timestamp.date()),
    "data_prometida": str(oo.order_estimated_delivery_date.date()), "prazo_limite_postagem": str(ii.shipping_limit_date.max().date()),
    "data_postagem": str(oo.order_delivered_carrier_date.date()), "rota": f"{ii.seller_state.iloc[0]} → {cc.customer_state}",
    "categoria": str(ii.product_category_name_english.iloc[0]), "frete": round(float(ii.freight_value.sum()), 2),
    "distancia_km": round(float(row.distancia_km)), "historico_atraso_rota_pct": round(row.taxa_atraso_rota * 100, 1),
    "historico_atraso_seller_pct": round(row.taxa_atraso_seller * 100, 1), "folga_restante_dias": round(row.folga_restante_dias, 1),
    "probabilidade_atraso_modelo": round(row.p, 3), "faixa_modelo": row.faixa,
    "desfecho_real": f"entregue em {oo.order_delivered_customer_date.date()} ({(oo.order_delivered_customer_date.normalize() - oo.order_estimated_delivery_date.normalize()).days} dias de atraso)"}
rr = rv[rv.order_id == row.order_id]
if len(rr):
    casos["logistica"]["avaliacao_real"] = {"nota": int(rr.review_score.iloc[0]), "comentario": str(rr.review_comment_message.iloc[0])}

# 2) Reviews: lote real de avaliacoes negativas de uma categoria em um mes
ir = it.drop_duplicates("order_id").merge(prod[["product_id", "product_category_name_english"]], on="product_id")
lote = rv.merge(ir[["order_id", "product_category_name_english", "seller_id"]], on="order_id")
lote = lote[(lote.product_category_name_english == "bed_bath_table") & (lote.review_score <= 2)
            & (lote.review_creation_date >= "2018-05-01") & (lote.review_creation_date < "2018-06-01")]
lc = lote[lote.review_comment_message.notna()]
casos["reviews"] = {"recorte": "cama, mesa e banho · maio/2018 · notas 1 e 2", "avaliacoes_no_lote": len(lote),
                    "com_comentario": len(lc),
                    "amostra": [{"id": f"R{i+1:02d}", "nota": int(x.review_score), "comentario": str(x.review_comment_message).replace("\r", " ").replace("\n", " ")}
                                for i, x in enumerate(lc.sort_values("review_creation_date").head(12).itertuples())]}

# 3) Retencao: clientes de compra unica com 1a compra em jul-ago/2018 (dentro da janela de 90 dias)
oc = o.merge(t["cust"][["customer_id", "customer_unique_id", "customer_state"]], on="customer_id")
n = oc.groupby("customer_unique_id").order_id.nunique()
f = oc[oc.customer_unique_id.isin(n[n == 1].index) & (oc.order_purchase_timestamp >= "2018-07-15")
       & (oc.order_purchase_timestamp < "2018-08-15")]
f = f.merge(ir[["order_id", "product_category_name_english"]], on="order_id").merge(rv[["order_id", "review_score"]], on="order_id", how="left")
pay = t["pay"].groupby("order_id").agg(valor=("payment_value", "sum"), tipo=("payment_type", "first"), parcelas=("payment_installments", "max"))
f = f.join(pay, on="order_id")
fr = it.groupby("order_id").agg(frete=("freight_value", "sum"), preco=("price", "sum"))
f = f.join(fr, on="order_id")
dl = o.set_index("order_id")
f["atrasou"] = f.order_id.map(lambda k: bool(pd.notna(dl.loc[k, "order_delivered_customer_date"]) and
                                            dl.loc[k, "order_delivered_customer_date"].normalize() > dl.loc[k, "order_estimated_delivery_date"].normalize()))
amostra = pd.concat([f[f.review_score >= 4].sample(3, random_state=7), f[f.review_score <= 2].sample(2, random_state=7),
                     f[(f.review_score == 3)].sample(1, random_state=7)])
casos["retencao"] = {"data_referencia": "2018-09-01", "clientes": [
    {"cliente": x.customer_unique_id[:6] + "…", "uf": x.customer_state, "categoria_1a_compra": x.product_category_name_english,
     "valor_pago": round(x.valor, 2), "pagamento": f"{x.tipo} em {int(x.parcelas)}x", "peso_frete_pct": round(x.frete / (x.frete + x.preco) * 100, 1),
     "dias_desde_compra": int((pd.Timestamp("2018-09-01") - x.order_purchase_timestamp).days), "nota": None if pd.isna(x.review_score) else int(x.review_score),
     "entrega_atrasou": bool(x.atrasou)} for x in amostra.itertuples()]}

# taxa historica de recompra por categoria (Fase 1) para o contexto do agente de retencao
c1 = oc.sort_values("order_purchase_timestamp").drop_duplicates("customer_unique_id").merge(ir[["order_id", "product_category_name_english"]], on="order_id")
c1["voltou"] = c1.customer_unique_id.isin(n[n > 1].index)
rc = c1.groupby("product_category_name_english").voltou.agg(["mean", "count"])
casos["retencao"]["recompra_hist_categoria_pct"] = {k: round(v * 100, 1) for k, v in rc[rc["count"] >= 300]["mean"].items()
                                                     if k in {c["categoria_1a_compra"] for c in casos["retencao"]["clientes"]}}

json.dump(casos, io.open(os.path.join(ROOT, "prompts", "exemplos", "casos_reais.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(casos, ensure_ascii=False, indent=1))
