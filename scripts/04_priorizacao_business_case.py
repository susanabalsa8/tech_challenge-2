"""Fase 2 - priorizacao (AI-RICE + matriz impacto x viabilidade) e business case por agente.

Volumes vem do dataset (ritmo de jan-ago/2018); tudo o que nao vem do dataset esta em premissas.json.
O business case e apresentado por 1.000 pedidos/mes (independe da escala) e na escala do dataset,
com o volume de equilibrio: V = 1000 x C x (1 + m) / (12 x L), em que C = construcao, m = manutencao anual
(% da construcao) e L = liquido mensal por mil pedidos (valor - LLM - tempo humano - incentivo).
Saidas: outputs/tabelas/priorizacao_business_case.json, outputs/graficos/g10_matriz_impacto_viabilidade.png
"""
import io
import json
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import load, delivered, GRAF, OUT, TAB, titulo_interno

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(io.open(os.path.join(HERE, "premissas.json"), encoding="utf-8"))
v = lambda k: P[k]["valor"]
M = json.load(io.open(os.path.join(TAB, "modelo_risco_atraso.json"), encoding="utf-8"))

t = load(); dl = delivered(t); o = t["orders"]; rv = t["rv"]
JAN, SET = "2018-01-01", "2018-09-01"; MESES = 8
o18 = o[(o.order_purchase_timestamp >= JAN) & (o.order_purchase_timestamp < SET)]
pedidos_mes = len(o18) / MESES
d18 = dl[(dl.order_purchase_timestamp >= JAN) & (dl.order_purchase_timestamp < SET)]
taxa_atraso = d18.atraso.mean()
rv18 = rv[(rv.review_creation_date >= JAN) & (rv.review_creation_date < SET)]
neg_coment_mes = ((rv18.review_score <= 2) & rv18.review_comment_message.notna()).sum() / MESES
coment_mes = rv18.review_comment_message.notna().sum() / MESES
neutro_coment_mes = ((rv18.review_score == 3) & rv18.review_comment_message.notna()).sum() / MESES
oc = o.merge(t["cust"][["customer_id", "customer_unique_id"]], on="customer_id").sort_values("order_purchase_timestamp")
first = oc.drop_duplicates("customer_unique_id")
novos_mes = ((first.order_purchase_timestamp >= JAN) & (first.order_purchase_timestamp < SET)).sum() / MESES

# comportamento observado (Fase 1) usado nas conversoes
x = rv.merge(o, on="order_id")
ent = (x.order_status == "delivered") & x.order_delivered_customer_date.notna()
late = ent & (x.order_delivered_customer_date.dt.normalize() > x.order_estimated_delivery_date.dt.normalize())
p12_late, p12_ok = (x.loc[late, "review_score"] <= 2).mean(), (x.loc[ent & ~late, "review_score"] <= 2).mean()
csat_late, csat_ok = (x.loc[late, "review_score"] >= 4).mean(), (x.loc[ent & ~late, "review_score"] >= 4).mean()
F1 = json.load(io.open(os.path.join(OUT, "indicadores_fase1.json"), encoding="utf-8"))
ticket2 = F1["ticket_2a_compra"]


def recompra_90d():
    """Linha de base da Retencao, com a mesma janela do piloto: 90 dias a partir de D+7 da entrega.

    Entram clientes cuja 1a compra foi entregue, que ainda nao tinham recomprado em D+7 e que tem 90 dias
    completos de acompanhamento antes de 01/09/2018 (quem tem menos tempo contaria como "nao voltou").
    """
    oc["n"] = oc.groupby("customer_unique_id").cumcount()
    c1 = oc[oc.n == 0].set_index("customer_unique_id")
    c1["t2"] = oc[oc.n == 1].set_index("customer_unique_id").order_purchase_timestamp
    d90, fim = pd.Timedelta(days=90), pd.Timestamp(SET)
    compra = c1[c1.order_purchase_timestamp <= fim - d90]
    e = c1[(c1.order_status == "delivered") & c1.order_delivered_customer_date.notna()].copy()
    e["d7"] = e.order_delivered_customer_date + pd.Timedelta(days=7)
    antes = e.t2 <= e.d7
    base_ = e[~antes & (e.d7 >= JAN) & (e.d7 <= fim - d90)]
    voltou = (base_.t2 - base_.d7) <= d90
    return {"periodo_inteiro_pct": F1["clientes_recompra_pct"],
            "ate_90d_da_1a_compra_pct": round(((compra.t2 - compra.order_purchase_timestamp) <= d90).mean() * 100, 2),
            "ate_90d_da_1a_compra_n": len(compra), "entregues_n": len(e), "recompraram_antes_d7_n": int(antes.sum()),
            "elegivel_d7_90d_pct": round(voltou.mean() * 100, 2), "elegivel_d7_90d_n": len(base_), "elegivel_d7_90d_voltaram": int(voltou.sum())}


REC = recompra_90d()

base = {"pedidos_mes_2018": round(pedidos_mes), "taxa_atraso_2018_pct": round(taxa_atraso * 100, 1),
        "comentarios_negativos_mes": round(neg_coment_mes), "comentarios_neutros_mes": round(neutro_coment_mes), "comentarios_mes": round(coment_mes),
        "novos_clientes_mes": round(novos_mes), "pct_notas12_atrasados": round(p12_late * 100, 1),
        "pct_notas12_no_prazo": round(p12_ok * 100, 1), "csat_atrasados_pct": round(csat_late * 100, 1),
        "csat_no_prazo_pct": round(csat_ok * 100, 1), "recompra_90d": REC}

hora = v("custo_hora_analista_reais")
_pr, _tk = P["llm_preco_usd_por_milhao_tokens"], P["llm_tokens_por_chamada"]
llm_chamada = (_tk["prompt_em_cache"] * _pr["entrada_em_cache"] + _tk["contexto_do_caso"] * _pr["entrada"]
               + _tk["saida"] * _pr["saida"]) / 1e6 * v("cambio_reais_por_dolar")
LLM = {a: llm_chamada * P["llm_chamadas_por_caso"][a] * P["llm_fator_preco"][a] for a in ("Logistica", "Reviews", "Retencao")}
pm, manut = v("custo_pessoa_mes_construcao_reais"), v("manutencao_anual_pct_construcao")
ESF = P["esforco_pessoa_mes"]


def por_mil(cen):
    """Valor e custo mensais por 1.000 pedidos/mes, por agente, no cenario dado."""
    k = 1000
    # Logistica
    atrasos = k * taxa_atraso
    capt = atrasos * M["modelo_top10pct"]["atrasos_capturados_pct"] / 100
    evit = capt * P["logistica_atrasos_evitados_entre_capturados"][cen]
    cont = v("contatos_por_pedido_atrasado"); ccont = v("custo_contato_atendimento_reais")
    contatos_evit = evit * cont + (capt - evit) * cont * v("logistica_reducao_contatos_aviso_proativo")
    alertas = k * v("logistica_faixa_alerta")
    log = {"valor": contatos_evit * ccont, "custo_llm": alertas * LLM["Logistica"],
           "custo_humano": alertas * v("logistica_pct_alertas_escalados") * v("logistica_minutos_humanos_por_alerta_escalado") / 60 * hora,
           "atrasos_evitados": evit, "notas12_evitadas": evit * (p12_late - p12_ok), "contatos_evitados": contatos_evit}
    # Reviews
    neg = k * neg_coment_mes / pedidos_mes; neu = k * neutro_coment_mes / pedidos_mes; tod = k * coment_mes / pedidos_mes
    aut = v("reviews_taxa_automacao")
    horas = neg * aut * (v("reviews_minutos_manual_por_comentario_negativo") - v("reviews_minutos_revisao_humana_por_rascunho")) / 60
    rev = {"valor": horas * hora, "custo_llm": tod * LLM["Reviews"],
           "custo_humano": neu * v("reviews_minutos_revisao_humana_por_rascunho") / 60 * hora, "horas_liberadas": horas}
    # Retencao
    novos = k * novos_mes / pedidos_mes
    abord = novos * v("retencao_pct_clientes_abordados")
    extra = abord * P["retencao_uplift_recompra_pp"][cen] / 100
    ret = {"valor": extra * ticket2 * v("margem_olist_sobre_gmv"), "custo_llm": abord * LLM["Retencao"],
           "custo_incentivo": (abord * REC["elegivel_d7_90d_pct"] / 100 + extra) * v("retencao_incentivo_medio_por_compra_reais"),
           "clientes_abordados": abord,
           "recompras_extra": extra, "gmv_extra": extra * ticket2}
    for a in (log, rev, ret):
        a["custo_op"] = a["custo_llm"] + a.get("custo_humano", 0) + a.get("custo_incentivo", 0)
    return {"Logistica": log, "Reviews": rev, "Retencao": ret}


cenarios = {}
for cen in ("conservador", "referencia", "ambicioso"):
    pm_ = por_mil(cen); out = {}
    for ag, r in pm_.items():
        build = ESF[ag] * pm
        # volume de equilibrio: pedidos/mes para o liquido de 12 meses pagar a construcao e a manutencao do 1o ano
        eq = (build * (1 + manut)) / ((r["valor"] - r["custo_op"]) * 12) * 1000 if r["valor"] > r["custo_op"] else None
        escala = pedidos_mes / 1000
        out[ag] = {**{kk: round(vv, 2) for kk, vv in r.items()},
                   "construcao_reais": build,
                   "liquido_mensal_por_mil_pedidos": round(r["valor"] - r["custo_op"], 2),
                   "volume_equilibrio_12m_pedidos_mes": round(eq) if eq else None,
                   "escala_dataset": {"valor_anual": round(r["valor"] * 12 * escala), "custo_op_anual": round(r["custo_op"] * 12 * escala),
                                      "retorno_valor_sobre_custo_total": round(r["valor"] * 12 * escala / (build + (r["custo_op"] * 12 * escala) + build * manut), 2)}}
    cenarios[cen] = out

# KPIs projetados (independem da escala) - cenario de referencia
ref = por_mil("referencia")
kpis = {"Logistica": {"taxa_atraso_de_pct": round(taxa_atraso * 100, 1),
                      "taxa_atraso_para_pct": round((taxa_atraso * 1000 - ref["Logistica"]["atrasos_evitados"]) / 10, 2),
                      "notas12_evitadas_por_mil_pedidos": round(ref["Logistica"]["notas12_evitadas"], 2)},
        "Retencao": {"recompra_de_pct": REC["elegivel_d7_90d_pct"], "recompra_abordados_para_pct": round(REC["elegivel_d7_90d_pct"] + P["retencao_uplift_recompra_pp"]["referencia"], 2)}}
for cen in ("conservador", "referencia", "ambicioso"):
    r = por_mil(cen)["Logistica"]
    kpis["Logistica"][f"atraso_{cen}_pct"] = round((taxa_atraso * 1000 - r["atrasos_evitados"]) / 10, 2)

# AI-RICE (alcance = execucoes/mes no ritmo de 2018)
alcance = {"Logistica": round(pedidos_mes), "Reviews": round(coment_mes), "Retencao": round(novos_mes),
           "Atendimento": round(pedidos_mes * taxa_atraso * v("contatos_por_pedido_atrasado"))}
rice = {}
for ag in alcance:
    s = alcance[ag] * P["impacto_ai_rice"][ag] * P["confianca_ai_rice"][ag] / ESF[ag]
    rice[ag] = {"alcance_mes": alcance[ag], "impacto": P["impacto_ai_rice"][ag], "confianca": P["confianca_ai_rice"][ag],
                "esforco_pm": ESF[ag], "pontuacao": round(s)}
via = {ag: min(dv.values()) for ag, dv in P["viabilidade_dimensoes_1a5"].items() if ag not in ("origem", "rotulo")}
elimin = {ag: [k for k, x_ in P["viabilidade_dimensoes_1a5"][ag].items() if x_ <= 1] for ag in via}

res = {"base_dataset": base, "ai_rice": rice, "viabilidade_pior_dimensao": via, "eliminatorios": elimin,
       "impacto_1a5": {k: x_ for k, x_ in P["impacto_1a5"].items() if k not in ("origem", "rotulo")},
       "risco_1a5": {k: x_ for k, x_ in P["risco_1a5"].items() if k not in ("origem", "rotulo")},
       "cenarios": cenarios, "kpis_projetados": kpis,
       "custo_llm": {"por_chamada_reais": round(llm_chamada, 4), "por_caso_reais": {a: round(x_, 3) for a, x_ in LLM.items()}}}


def carteira(cen, ags, fator_llm=1):
    c = sum(ESF[a] * pm for a in ags); r = por_mil(cen)
    l = sum(r[a]["valor"] - r[a]["custo_op"] - (fator_llm - 1) * r[a]["custo_llm"] for a in ags)
    return {"construcao_total": c, "liquido_mensal_por_mil_pedidos": round(l, 2),
            "volume_equilibrio_12m_pedidos_mes": round(1000 * c * (1 + manut) / (12 * l)) if l > 0 else None}


ONDA, TRES = ("Logistica", "Reviews"), ("Logistica", "Reviews", "Retencao")
res["portfolio"] = {c: carteira(c, TRES) for c in cenarios}
res["onda_agora"] = {c: carteira(c, ONDA) for c in cenarios}
res["portfolio_referencia"] = res["portfolio"]["referencia"]
res["sensibilidade_llm_em_dobro"] = {"portfolio": carteira("referencia", TRES, 2), "onda_agora": carteira("referencia", ONDA, 2)}
# o que aconteceria com o teto antigo do prompt (R$ 5 por cliente ABORDADO, compre ou nao)
_r = por_mil("referencia")["Retencao"]
res["retencao_teto_antigo_por_abordado"] = {"custo_por_mil_pedidos": round(_r["clientes_abordados"] * 5, 0), "valor_por_mil_pedidos": round(_r["valor"], 0)}
json.dump(res, io.open(os.path.join(TAB, "priorizacao_business_case.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
pd.DataFrame(rice).T.to_csv(os.path.join(TAB, "ai_rice.csv"))

# G10 - matriz impacto x viabilidade (tamanho do ponto = risco)
INK, MUTED, GRID = "#1F2933", "#6B7280", "#E5E7EB"
COR = {"Logistica": "#B2461F", "Reviews": "#1F6FB2", "Retencao": "#6A4C93", "Atendimento": "#9AA5B1"}
NOME = {"Logistica": "Logística", "Reviews": "Reviews", "Retencao": "Retenção", "Atendimento": "Atendimento"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
fig, ax = plt.subplots(figsize=(6.4, 5))
ax.axhline(2.5, color="#C9D1D9", lw=1, ls="--"); ax.axvline(2.5, color="#C9D1D9", lw=1, ls="--")
for (xq, yq, tq) in [(4.1, 5.4, "Vitórias rápidas"), (0.65, 5.4, "Apostas estratégicas"), (3.9, 0.7, "Melhorias oportunistas"), (0.65, 0.7, "Descartar / rever")]:
    ax.text(xq, yq, tq, fontsize=8.5, color=MUTED, style="italic")
off = {"Logistica": (12, 4), "Reviews": (12, -14), "Retencao": (12, 4), "Atendimento": (12, 4)}
for ag in ["Logistica", "Reviews", "Retencao", "Atendimento"]:
    xi, yi, ri = via[ag], P["impacto_1a5"][ag], P["risco_1a5"][ag]
    ax.scatter(xi, yi, s=ri * 180, color=COR[ag], alpha=0.85, edgecolor="white", linewidth=2, zorder=3)
    ax.annotate(f"{NOME[ag]}\nRICE {rice[ag]['pontuacao']:,}".replace(",", "."), (xi, yi), xytext=off[ag], textcoords="offset points",
                fontsize=9, color=INK, va="center")
ax.set_xlim(0.5, 5.6); ax.set_ylim(0.5, 5.6); ax.set_xlabel("Viabilidade (1 a 5, pela pior dimensão)", color=MUTED)
ax.set_ylabel("Impacto (1 a 5)", color=MUTED)
for s in ("top", "right"): ax.spines[s].set_visible(False)
titulo_interno(ax, "Priorização: impacto × viabilidade (tamanho = risco)")
fig.tight_layout(); fig.savefig(os.path.join(GRAF, "g10_matriz_impacto_viabilidade.png"), dpi=200); plt.close(fig)

print(json.dumps(res, ensure_ascii=False, indent=1))
