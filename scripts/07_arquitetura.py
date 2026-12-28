"""Fase 2 - figura da arquitetura operacional: anatomia comum dos agentes + orquestracao por eventos."""
import os
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from common import GRAF

NAVY, MUTED, BG, LINE, CRIMSON = "#0B1E3D", "#5B6470", "#F3F6F7", "#C9D1D9", "#C8102E"
TEAL, BLUE, RUST, PURPLE = "#0F7C82", "#1F6FB2", "#B2461F", "#6A4C93"

fig = plt.figure(figsize=(11, 6.6)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 11); ax.set_ylim(6.6, 0); ax.axis("off")
fig.patch.set_facecolor(BG)


def card(x, y, w, h, fc="white", ec=LINE, lw=1, r=0.1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw))


def seta(p1, p2, cor=MUTED, cs="arc3", lw=1.3):
    ax.add_patch(FancyArrowPatch(p1, p2, connectionstyle=cs, arrowstyle="-|>", mutation_scale=11, lw=lw, color=cor))


# painel esquerdo: anatomia
card(0.2, 0.2, 5.2, 5.25)
ax.text(0.45, 0.48, "COMO CADA AGENTE OPERA (CICLO COMUM)", fontsize=9, fontweight="bold", color=TEAL)
etapas = [("1  Percebe", "gatilho + contexto do pedido; dados entre delimitadores (nunca instrução)", NAVY),
          ("2  Raciocina", "LLM interpreta texto e contexto + modelo preditivo dá a probabilidade", BLUE),
          ("3  Decide", "matriz de decisão: responder, agir, perguntar ou escalar", RUST),
          ("4  Age", "ferramentas com alçada: autônoma, com aprovação ou só humana", PURPLE),
          ("5  Verifica e aprende", "confere o efeito em 24 h a 90 dias; grava causa, ação e desfecho", TEAL)]
for i, (t, d, c) in enumerate(etapas):
    y = 0.8 + i * 0.88
    card(0.45, y, 3.05, 0.68, fc=c, ec=c)
    ax.text(0.62, y + 0.19, t, fontsize=9.5, fontweight="bold", color="white", va="center")
    ax.text(0.62, y + 0.5, "\n".join(textwrap.wrap(d, 52)), fontsize=6.4, color="white", va="center", linespacing=1.1)
    if i < 4:
        seta((1.97, y + 0.68), (1.97, y + 0.88))
ax.add_patch(FancyArrowPatch((0.45, 4.6), (0.45, 1.15), connectionstyle="arc3,rad=-0.25", arrowstyle="-|>", mutation_scale=11, lw=1.2, color=TEAL, ls="--"))
lado = [("MEMÓRIA", "contexto do caso · histórico de ações (sessão) · resultados por estratégia (estado)"),
        ("GUARDRAILS", "filtro de injeção de prompt e de dados pessoais (entrada e saída) · JSON validado"),
        ("HUMANO NO CIRCUITO", "alçadas por tipo de ação · fila de aprovação · kill switch por agente"),
        ("LOG E AUDITORIA", "quem pediu, o que foi feito e por quê, em todo passo")]
for i, (t, d) in enumerate(lado):
    y = 0.8 + i * 1.12
    card(3.85, y, 1.4, 0.95, fc="white", ec=CRIMSON if t.startswith("HUMANO") else LINE, lw=1.6 if t.startswith("HUMANO") else 1)
    ax.text(3.95, y + 0.17, t, fontsize=6.8, fontweight="bold", color=CRIMSON if t.startswith("HUMANO") else NAVY)
    import textwrap
    ax.text(3.95, y + 0.33, "\n".join(textwrap.wrap(d, 27)), fontsize=6, color=MUTED, va="top", linespacing=1.2)

# painel direito: orquestracao
card(5.6, 0.2, 5.2, 5.25)
ax.text(5.85, 0.48, "COMO OS AGENTES CONVERSAM (EVENTOS)", fontsize=9, fontweight="bold", color=TEAL)
card(6.0, 2.45, 4.4, 0.5, fc=NAVY, ec=NAVY, r=0.25)
ax.text(8.2, 2.7, "Barramento de eventos + registro único do cliente/pedido", fontsize=8, color="white", ha="center", va="center", fontweight="bold")
ags = [("Reviews", BLUE, 6.25, 1.0, "Agora"), ("Logística", RUST, 8.85, 1.0, "Agora"), ("Retenção", PURPLE, 6.25, 3.75, "Em seguida"),
       ("Atendimento", "#9AA5B1", 8.85, 3.75, "Mais tarde")]
for n, c, x, y, onda in ags:
    card(x, y, 1.75, 0.62, fc=c, ec=c, r=0.3)
    ax.text(x + 0.875, y + 0.25, n, fontsize=9.5, fontweight="bold", color="white", ha="center", va="center")
    ax.text(x + 0.875, y + 0.48, onda, fontsize=6.8, color="white", ha="center", va="center", style="italic")
    if y < 2:
        seta((x + 0.875, y + 0.62), (x + 0.875, 2.45), cor=c)
    else:
        seta((x + 0.875, 2.95), (x + 0.875, y), cor=c)
sinais = ["Reviews → Logística: reclamação de atraso vira evidência de risco da rota/seller",
          "Reviews → Retenção: cliente com nota ≤ 3 entra na trilha de reversão",
          "Logística → Retenção: pedido atrasado muda a abordagem do cliente",
          "Reviews → Atendimento: casos críticos (hoje, fila humana)",
          "Todos → painel: decisões e resultados auditáveis"]
for i, s in enumerate(sinais):
    ax.text(5.85, 4.62 + i * 0.16, f"•  {s}", fontsize=6.6, color=NAVY)

# base de dados
card(0.2, 5.6, 10.6, 0.82)
ax.text(0.45, 5.83, "DADOS", fontsize=8, fontweight="bold", color=TEAL)
ax.text(1.15, 5.83, "Já disponíveis (dataset): orders, order_items, payments, order_reviews, products, sellers, customers, geolocation "
        "+ modelo de risco de atraso (scripts/03).", fontsize=7, color=NAVY, va="center")
ax.text(0.45, 6.13, "A INTEGRAR", fontsize=8, fontweight="bold", color=CRIMSON)
ax.text(1.55, 6.13, "rastreio das transportadoras · canal do seller · CRM e consentimento · catálogo e campanhas · políticas de troca e reembolso",
        fontsize=7, color=NAVY, va="center")
fig.savefig(os.path.join(GRAF, "f_arquitetura_operacional.png"), dpi=200)
print("ok")
