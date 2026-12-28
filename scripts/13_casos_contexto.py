"""Fase 2 - casos reais em que o contexto muda a decisao que a regra ou o modelo sugeriria (um por agente).

Tambem mede com que frequencia isso acontece no dataset e grava as entradas completas dos testes de bancada em
prompts/testes/entradas/. Selecao por regra fixa, descrita em cada bloco. Os casos foram escolhidos por ilustrar o conflito
(no de Logistica, sabendo que o pedido atrasou): mostram o raciocinio, nao medem acerto. Depende dos scripts 03 e 05.
"""
import io
import json
import os
import pandas as pd
from common import load, ROOT, TAB

t = load(); o, it, rv = t["orders"], t["items"], t["rv"]
DEST = os.path.join(ROOT, "prompts", "testes", "entradas"); os.makedirs(DEST, exist_ok=True)
CASOS5 = json.load(io.open(os.path.join(ROOT, "prompts", "exemplos", "casos_reais.json"), encoding="utf-8"))
limpa = lambda s: " ".join(str(s).split())
dia = lambda x: str(pd.Timestamp(x).date())
freq = {}

# 1) Logistica: postado nos 3 primeiros dias da greve dos caminhoneiros (21 a 23/05/2018); o modelo nao ve a greve
r = pd.read_csv(os.path.join(TAB, "risco_atraso_teste_2018.csv")).merge(o, on="order_id")
post = r.order_delivered_carrier_date.dt.normalize()
g = r[(post >= "2018-05-21") & (post <= "2018-05-23")]; resto = r[~r.index.isin(g.index)]
freq["logistica"] = {f: {"greve_n": int((g.faixa == f).sum()), "greve_atraso_pct": round(g[g.faixa == f].y.mean() * 100, 1),
                         "demais_n": int((resto.faixa == f).sum()), "demais_atraso_pct": round(resto[resto.faixa == f].y.mean() * 100, 1)} for f in ("baixo", "médio", "alto")}
alvo = g[(g.faixa == "baixo") & (g.y == 1) & (g.order_estimated_delivery_date > "2018-05-25") & (g.order_delivered_customer_date > "2018-05-25")].sort_values(["p", "order_id"])
x = alvo.iloc[len(alvo) // 2]  # risco mediano entre os de faixa baixa que atrasaram
i = it[it.order_id == x.order_id].merge(t["sell"], on="seller_id").iloc[0]
c = t["cust"][t["cust"].customer_id == x.customer_id].iloc[0]
cl = CASOS5["logistica"]
log = {"casos": [
    {"id": "L1", "momento": "2018-03-10", "gatilho": "prazo-limite de postagem vencido sem postagem", "pedido": cl["pedido"], "data_compra": cl["data_compra"], "prazo_limite_postagem": cl["prazo_limite_postagem"],
     "data_prometida": cl["data_prometida"], "data_postagem": None, "rota": cl["rota"], "probabilidade_modelo": None, "faixa_modelo": None, "eventos_externos": [], "memoria": []},
    {"id": "L2", "momento": "2018-03-12", "gatilho": "verificação de 24 h: segue sem postagem e sem resposta do seller", "pedido": cl["pedido"], "data_compra": cl["data_compra"], "prazo_limite_postagem": cl["prazo_limite_postagem"],
     "data_prometida": cl["data_prometida"], "data_postagem": None, "rota": cl["rota"], "probabilidade_modelo": None, "faixa_modelo": None, "eventos_externos": [],
     "memoria": ["2018-03-10: cobrar_seller (1ª cobrança), sem resposta", "2018-03-11: verificação, sem resposta"]},
    {"id": "L3", "momento": cl["data_postagem"], "gatilho": "postagem registrada", "pedido": cl["pedido"], "data_compra": cl["data_compra"], "prazo_limite_postagem": cl["prazo_limite_postagem"],
     "data_prometida": cl["data_prometida"], "data_postagem": cl["data_postagem"], "rota": cl["rota"], "distancia_km": cl["distancia_km"], "folga_restante_dias": cl["folga_restante_dias"],
     "tempo_medio_da_rota_dias_da_postagem_a_entrega": 7.7, "historico_atraso_rota_pct": cl["historico_atraso_rota_pct"], "historico_atraso_seller_pct": cl["historico_atraso_seller_pct"],
     "probabilidade_modelo": cl["probabilidade_atraso_modelo"], "faixa_modelo": cl["faixa_modelo"], "eventos_externos": [],
     "memoria": ["2018-03-10: 1ª cobrança", "2018-03-12: 2ª cobrança, aviso ao cliente e caso escalado para Operações"]},
    {"id": "L4", "momento": "2018-05-25", "gatilho": "verificação de pedido em trânsito", "pedido": x.order_id[:8] + "…", "data_compra": dia(x.order_purchase_timestamp), "prazo_limite_postagem": dia(i.shipping_limit_date),
     "data_postagem": dia(x.order_delivered_carrier_date), "data_prometida": dia(x.order_estimated_delivery_date), "rota": f"{i.seller_state} → {c.customer_state}", "distancia_km": round(float(x.distancia_km)),
     "historico_atraso_rota_pct": round(x.taxa_atraso_rota * 100, 1), "historico_atraso_seller_pct": round(x.taxa_atraso_seller * 100, 1),
     "probabilidade_modelo": round(x.p, 3), "faixa_modelo": x.faixa, "rastreio": "não disponível no dataset",
     "eventos_externos": [{"desde": "2018-05-21", "evento": "paralisação nacional dos caminhoneiros, com bloqueio de estradas; Correios suspenderam serviços com hora marcada e ampliaram os prazos de Sedex e PAC", "fonte": "Agência Brasil"}], "memoria": []}]}
desf_log = {"entregue_em": dia(x.order_delivered_customer_date), "dias_de_atraso": int((x.order_delivered_customer_date.normalize() - x.order_estimated_delivery_date.normalize()).days)}

# 2) Reviews: nota 5 (a regra agradeceria e publicaria) com relato explicito de produto errado
b = rv[rv.review_comment_message.notna()].copy(); b["t"] = b.review_comment_message.map(limpa).str.lower()
alta = b[b.review_score >= 4]
cand = alta[alta.t.str.contains(r"não recebi|nao recebi|não chegou|nao chegou|só recebi|so recebi|só veio|so veio|veio errad|faltou|faltando")]
freq["reviews"] = {"nota_4_5_com_comentario": len(alta), "com_termo_de_problema": len(cand)}
y = cand[(cand.review_score == 5) & cand.t.str.contains("veio errad") & cand.t.str.contains("troca")].sort_values("review_creation_date").iloc[0]
oy = o[o.order_id == y.order_id].iloc[0]
rev = {"instrucao": "R01 a R12: lote real com recorte de 12 comentários; R13: avaliação avulsa em tempo real", "recorte_do_lote": CASOS5["reviews"]["recorte"],
       "avaliacoes": CASOS5["reviews"]["amostra"] + [{"id": "R13", "nota": int(y.review_score), "comentario": limpa(y.review_comment_message), "status_pedido": oy.order_status,
                      "data_prometida": dia(oy.order_estimated_delivery_date), "data_entrega": dia(oy.order_delivered_customer_date)}]}

# 3) Retencao: nota 1 (a regra mandaria para a reversao) com comentario so de elogio e entrega antes do prazo, compra unica
oc = o.merge(t["cust"][["customer_id", "customer_unique_id", "customer_state"]], on="customer_id")
n = oc.groupby("customer_unique_id").order_id.nunique()
baixa = b[b.review_score <= 2]
elog = baixa[baixa.t.str.contains(r"ótim|otim|excelente|adorei|perfeit|recomendo|muito bom")
             & ~baixa.t.str.contains(r"não|nao|mas |mais |porém|porem|falt|errad|atras|demor|defeit|péssim|pessim|quebrad|troc|só |so |ruim|sem |paralelo|deixou")]
freq["retencao"] = {"nota_1_2_com_comentario": len(baixa), "so_elogio": len(elog)}
z = elog[(elog.review_score == 1) & elog.t.str.contains("adorei o produto")].merge(oc, on="order_id")
z = z[z.customer_unique_id.isin(n[n == 1].index) & (z.order_delivered_customer_date < z.order_estimated_delivery_date)].sort_values("review_creation_date").iloc[0]
iz = it[it.order_id == z.order_id].merge(t["prod"], on="product_id").merge(t["tr"], on="product_category_name", how="left")
pz = t["pay"][t["pay"].order_id == z.order_id]
hist = oc.sort_values("order_purchase_timestamp").drop_duplicates("customer_unique_id").merge(
    it.drop_duplicates("order_id").merge(t["prod"], on="product_id").merge(t["tr"], on="product_category_name")[["order_id", "product_category_name_english"]], on="order_id")
hist = hist[hist.product_category_name_english == iz.product_category_name_english.iloc[0]]
ref = (z.order_delivered_customer_date + pd.Timedelta(days=7)).normalize()
extra = {"consentimento": True, "contatos_ultimos_30_dias": 0, "grupo_de_controle": False}  # simulado: nao existe no dataset
ret = {"observacao": "consentimento, contatos e grupo de controle são simulados (não existem no dataset); memória de conversão vazia",
       "recompra_historica_da_categoria_pct": CASOS5["retencao"]["recompra_hist_categoria_pct"],
       "clientes": [{"id": f"C{k + 1}", "data_referencia": "2018-09-01", **c_, **extra} for k, c_ in enumerate(CASOS5["retencao"]["clientes"])] + [
           {"id": "C7", "data_referencia": dia(ref), "cliente": z.customer_unique_id[:6] + "…", "uf": z.customer_state, "categoria_1a_compra": iz.product_category_name_english.iloc[0],
            "recompra_historica_da_categoria_pct": round(hist.customer_unique_id.isin(n[n > 1].index).mean() * 100, 1), "valor_pago": round(pz.payment_value.sum(), 2),
            "pagamento": f"{pz.payment_type.iloc[0]} em {int(pz.payment_installments.max())}x", "peso_frete_pct": round(iz.freight_value.sum() / (iz.freight_value.sum() + iz.price.sum()) * 100, 1),
            "dias_desde_compra": int((ref - z.order_purchase_timestamp).days), "nota": int(z.review_score), "comentario": limpa(z.review_comment_message), "entrega_atrasou": False,
            "dias_antes_do_prazo": int((z.order_estimated_delivery_date.normalize() - z.order_delivered_customer_date.normalize()).days), **extra}]}

for nome, dados in (("logistica", log), ("reviews", rev), ("retencao", ret)):
    json.dump(dados, io.open(os.path.join(DEST, f"{nome}.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
# o desfecho fica fora da entrada, para o agente nao ver a resposta
res = {"frequencia_do_conflito": freq, "desfecho_real_logistica_L4": desf_log}
json.dump(res, io.open(os.path.join(TAB, "casos_contexto.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print(json.dumps([res, log["casos"][3], rev["avaliacoes"][-1], ret["clientes"][-1]], ensure_ascii=False, indent=1))
