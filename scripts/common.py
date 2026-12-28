"""Carga e preparo comum das tabelas do dataset Olist (usado pelos scripts 02 a 05)."""
import os
import unicodedata
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "outputs")
GRAF = os.path.join(OUT, "graficos")
TAB = os.path.join(OUT, "tabelas")
for d in (OUT, GRAF, TAB):
    os.makedirs(d, exist_ok=True)

REG = {**{s: "Norte" for s in "AC AP AM PA RO RR TO".split()},
       **{s: "Nordeste" for s in "AL BA CE MA PB PE PI RN SE".split()},
       **{s: "Centro-Oeste" for s in "DF GO MT MS".split()},
       **{s: "Sudeste" for s in "ES MG RJ SP".split()},
       **{s: "Sul" for s in "PR RS SC".split()}}

# Temas de reclamacao (mesmas expressoes da Fase 1)
TEMAS = {
    "Atraso ou não entrega": r"atras|prazo|nao (?:chegou|recebi|foi entregue|entreg)|ainda nao|aguardando|nao veio|demor|entreg",
    "Produto errado/diferente": r"errad|diferente|outro produto|trocad",
    "Defeito ou dano": r"defeit|quebrad|danific|avariad|nao funciona|amassad|rasgad",
    "Pedido incompleto": r"falt|incomplet|so (?:veio|recebi|chegou)|apenas (?:um|uma|1)|veio (?:so|apenas)",
    "Atendimento/contato": r"atendiment|contato|nao respond|\bsac\b|reclam",
}


def norm(t):
    t = unicodedata.normalize("NFKD", str(t).lower())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


def load():
    r = lambda f: pd.read_csv(os.path.join(RAW, f))
    t = dict(cust=r("olist_customers_dataset.csv"), orders=r("olist_orders_dataset.csv"),
             items=r("olist_order_items_dataset.csv"), pay=r("olist_order_payments_dataset.csv"),
             rev=r("olist_order_reviews_dataset.csv"), prod=r("olist_products_dataset.csv"),
             sell=r("olist_sellers_dataset.csv"), geo=r("olist_geolocation_dataset.csv"),
             tr=pd.read_csv(os.path.join(RAW, "product_category_name_translation.csv"), encoding="utf-8-sig"))
    o = t["orders"]
    for c in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
              "order_delivered_customer_date", "order_estimated_delivery_date"]:
        o[c] = pd.to_datetime(o[c])
    t["items"]["shipping_limit_date"] = pd.to_datetime(t["items"]["shipping_limit_date"])
    rv = t["rev"]
    rv["review_answer_timestamp"] = pd.to_datetime(rv.review_answer_timestamp)
    rv["review_creation_date"] = pd.to_datetime(rv.review_creation_date)
    t["rv"] = rv.sort_values("review_answer_timestamp").drop_duplicates("order_id", keep="last")
    t["cust"]["regiao"] = t["cust"].customer_state.map(REG)
    t["sell"]["regiao"] = t["sell"].seller_state.map(REG)
    return t


def delivered(t):
    """Pedidos entregues com data, com flag de atraso (mesma definicao da Fase 1)."""
    o = t["orders"].merge(t["cust"][["customer_id", "customer_unique_id", "customer_state", "customer_zip_code_prefix",
                                     "regiao"]], on="customer_id", how="left")
    dl = o[(o.order_status == "delivered") & o.order_delivered_customer_date.notna()].copy()
    dl["atraso"] = dl.order_delivered_customer_date.dt.normalize() > dl.order_estimated_delivery_date.dt.normalize()
    dl["dias_atraso"] = (dl.order_delivered_customer_date.dt.normalize()
                         - dl.order_estimated_delivery_date.dt.normalize()).dt.days
    return dl


def titulo_interno(ax, texto):
    """Padrao ABNT (NBR 14724): o titulo e a fonte da figura ficam fora da imagem, na legenda do relatorio.

    A funcao existe para registrar no codigo o titulo pensado para cada grafico, sem desenha-lo na imagem.
    """
    return None
