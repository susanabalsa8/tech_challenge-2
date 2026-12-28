"""Fase 2 - quanto tempo cada piloto precisa: amostra, inclusao e acompanhamento.

Teste bilateral de duas proporcoes (5% de significancia, 80% de poder), grupos de mesmo tamanho, no ritmo de 2018 do
dataset e com o efeito do cenario de referencia. Saida: outputs/tabelas/piloto_amostra.json
"""
import io
import json
import math
import os
from statistics import NormalDist
from common import TAB

J = lambda f: json.load(io.open(os.path.join(TAB, f), encoding="utf-8"))
P = json.load(io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "premissas.json"), encoding="utf-8"))
B, M, Z = J("priorizacao_business_case.json"), J("modelo_risco_atraso.json"), NormalDist()
SEM_MES = 365.25 / 12 / 7


def piloto(p1, p2, elegiveis_mes, acompanhamento_sem, sem_inclusao=None):
    var, dif = p1 * (1 - p1) + p2 * (1 - p2), abs(p1 - p2)
    n = math.ceil((Z.inv_cdf(0.975) + Z.inv_cdf(0.80)) ** 2 * var / dif ** 2)
    por_sem = elegiveis_mes / SEM_MES
    inc = sem_inclusao or math.ceil(2 * n / por_sem)
    n_real = int(inc * por_sem / 2)
    return {"controle_pct": round(p1 * 100, 2), "tratado_pct": round(p2 * 100, 2), "n_por_grupo_poder_80": n, "elegiveis_por_mes": round(elegiveis_mes),
            "semanas_inclusao": inc, "n_por_grupo_no_prazo": n_real, "poder_no_prazo": round(1 - Z.cdf(Z.inv_cdf(0.975) - dif / math.sqrt(var / n_real)), 2),
            "semanas_acompanhamento": acompanhamento_sem, "semana_da_decisao": inc + acompanhamento_sem}


pr = M["modelo_top10pct"]["precisao_pct"] / 100
ev = P["logistica_atrasos_evitados_entre_capturados"]["referencia"]
base = B["base_dataset"]["recompra_90d"]["elegivel_d7_90d_pct"] / 100
abord = B["base_dataset"]["novos_clientes_mes"] * P["retencao_pct_clientes_abordados"]["valor"]
res = {"Logistica": piloto(pr, pr * (1 - ev), M["alertas_por_mes_top10pct"], 4, 8),  # 95% dos pedidos de 2018 chegam em ate 29 dias
       "Retencao": piloto(base, base + P["retencao_uplift_recompra_pp"]["referencia"] / 100, abord, 13)}
json.dump(res, io.open(os.path.join(TAB, "piloto_amostra.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
