"""Fase 2 - funil de tratamento dos dados: do CSV bruto a base de cada analise.

Conta, em cada tabela, registros iniciais, duplicidades, dados ausentes, exclusoes e registros finais, com as mesmas
regras usadas em common.py (load, delivered) e no script 03. Saida: outputs/tabelas/rastreabilidade_dados.json
Uso: py scripts/11_rastreabilidade_dados.py
"""
import io
import json
import os
import pandas as pd
from common import load, delivered, RAW, TAB

t = load(); o, it, rv = t["orders"], t["items"], t["rv"]
bruto = pd.read_csv(os.path.join(RAW, "olist_order_reviews_dataset.csv"), usecols=["review_id", "order_id"])
n = lambda x: int(x)
CHAVES = {"cust": ["customer_id"], "orders": ["order_id"], "items": ["order_id", "order_item_id"], "pay": ["order_id", "payment_sequential"],
          "prod": ["product_id"], "sell": ["seller_id"], "geo": None, "tr": ["product_category_name"]}
tabelas = {k: {"linhas": len(t[k]), "linhas_repetidas": n(t[k].duplicated().sum()),
               "chave_repetida": n(t[k].duplicated(c).sum()) if c else None} for k, c in CHAVES.items()}
tabelas["rev"] = {"linhas": len(bruto), "linhas_repetidas": None, "chave_repetida": n(bruto.duplicated("order_id").sum())}

dl = delivered(t)
entregue = o.order_status == "delivered"
funil_pedidos = {"inicial": len(o), "nao_entregues": n((~entregue).sum()), "entregues_sem_data": n((entregue & o.order_delivered_customer_date.isna()).sum()),
                 "final": len(dl), "atrasados": n(dl.atraso.sum())}
funil_reviews = {"inicial": len(bruto), "avaliacoes_antigas_do_mesmo_pedido": len(bruto) - len(rv), "final": len(rv),
                 "sem_comentario": n(rv.review_comment_message.isna().sum()), "com_comentario": n(rv.review_comment_message.notna().sum()),
                 "negativos_com_comentario": n(((rv.review_score <= 2) & rv.review_comment_message.notna()).sum())}

lim = it.groupby("order_id").shipping_limit_date.max()
m = dl.join(lim.rename("limite"), on="order_id")
sem_post = m.order_delivered_carrier_date.isna(); m = m[~sem_post & m.limite.notna()]
dt = m.order_purchase_timestamp
treino = (dt >= "2017-01-01") & (dt < "2018-01-01"); teste = (dt >= "2018-01-01") & (dt < "2018-09-01")
b = m[treino | teste][["order_id", "customer_zip_code_prefix"]].merge(
    it.drop_duplicates("order_id")[["order_id", "seller_id"]], on="order_id").merge(t["sell"][["seller_id", "seller_zip_code_prefix"]], on="seller_id")
ceps = set(t["geo"].geolocation_zip_code_prefix)
sem_coord = ~b.customer_zip_code_prefix.isin(ceps) | ~b.seller_zip_code_prefix.isin(ceps)
peso = it.merge(t["prod"][["product_id", "product_weight_g"]], on="product_id")
sem_peso = set(peso[peso.product_weight_g.isna()].order_id)
funil_modelo = {"inicial": len(dl), "sem_data_postagem_ou_limite": len(dl) - len(m), "fora_da_janela_2016": n((~treino & ~teste).sum()),
                "treino_2017": n(treino.sum()), "teste_2018": n(teste.sum()), "final": n((treino | teste).sum()),
                "sem_coordenada_cep": n(sem_coord.sum()), "com_item_sem_peso": n(b.order_id.isin(sem_peso).sum())}

oc = o.merge(t["cust"][["customer_id", "customer_unique_id"]], on="customer_id")
R = json.load(io.open(os.path.join(TAB, "priorizacao_business_case.json"), encoding="utf-8"))["base_dataset"]["recompra_90d"]
funil_clientes = {"pedidos": len(oc), "clientes_unicos": n(oc.customer_unique_id.nunique()), **R}
ausentes = {"produtos_sem_categoria": n(t["prod"].product_category_name.isna().sum()), "produtos_sem_peso": n(t["prod"].product_weight_g.isna().sum()),
            "pedidos_sem_item": n((~o.order_id.isin(it.order_id)).sum()), "pedidos_sem_pagamento": n((~o.order_id.isin(t["pay"].order_id)).sum()),
            "pedidos_sem_avaliacao": n((~o.order_id.isin(rv.order_id)).sum())}
res = {"tabelas": tabelas, "pedidos": funil_pedidos, "avaliacoes": funil_reviews, "modelo_risco": funil_modelo, "clientes": funil_clientes, "ausentes": ausentes}

# conferencias: cada funil fecha e bate com os outros scripts
M = json.load(io.open(os.path.join(TAB, "modelo_risco_atraso.json"), encoding="utf-8"))
p, a, f = funil_pedidos, funil_reviews, funil_modelo
assert p["inicial"] - p["nao_entregues"] - p["entregues_sem_data"] == p["final"]
assert a["inicial"] - a["avaliacoes_antigas_do_mesmo_pedido"] == a["final"] == a["sem_comentario"] + a["com_comentario"]
assert f["inicial"] - f["sem_data_postagem_ou_limite"] - f["fora_da_janela_2016"] == f["final"]
assert (f["treino_2017"], f["teste_2018"]) == (M["treino_n"], M["teste_n"])
json.dump(res, io.open(os.path.join(TAB, "rastreabilidade_dados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
