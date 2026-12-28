"""Fase 2 - jornadas de funcionamento dos agentes (gatilho, entrada, decisao, acao, interacao humana, saida).

Uma unica especificacao por agente gera: (1) a figura PNG usada no relatorio e no deck
(outputs/graficos/f0*_fluxo_*.png) e (2) o diagrama Mermaid editavel (fluxos/*.md), que o GitHub renderiza.
"""
import os
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch
from common import ROOT, GRAF

NAVY, MUTED, BG, LINE, HUMANO = "#0B1E3D", "#5B6470", "#F3F6F7", "#C9D1D9", "#C8102E"
COR = {"logistica": "#B2461F", "reviews": "#1F6FB2", "retencao": "#6A4C93"}
LANES = ["Dados, sistemas e gatilhos", "Agente (percebe, decide e age)", "Pessoas (controle humano)"]
LX = [1.05, 3.15, 5.25]  # centro de cada raia (polegadas); tela estreita para o texto ficar legivel a 11 cm

# tipos: gatilho | entrada | acao | decisao | humano | saida
FLUXOS = {
 "logistica": {
  "titulo": "Agente de Logística: do sinal de risco à ação preventiva",
  "nos": [
   ("g", 0, 0, "gatilho", "Evento do pedido: prazo-limite de postagem vence, postagem registrada ou rastreio parado > 48 h"),
   ("e", 1, 0, "entrada", "Reúne o contexto: pedido, seller, rota, histórico e rastreio (ferramentas de consulta)"),
   ("r", 1, 1, "acao", "Estima o risco: modelo estatístico (probabilidade) + leitura do rastreio e do histórico pelo LLM"),
   ("d1", 1, 2, "decisao", "Risco baixo, médio ou alto?"),
   ("b", 0, 2, "saida", "Risco baixo: registra e segue monitorando"),
   ("d2", 1, 3, "decisao", "Qual a causa provável?"),
   ("a1", 1, 4, "acao", "Age sozinho: cobra o seller ou abre chamado na transportadora; avisa o cliente antes do atraso"),
   ("d3", 1, 5, "decisao", "Resolveu em 24 h?"),
   ("h", 2, 5, "humano", "Operações decide: trocar transportadora, compensar o cliente ou advertir o seller"),
   ("s", 1, 6, "saida", "Pedido acompanhado até a entrega; causa registrada na memória do agente"),
   ("p", 1, 7, "saida", "Painel semanal: rotas e sellers reincidentes + ação preventiva; sinal de risco para a Retenção"),
  ],
  "arestas": [("g", "e", ""), ("e", "r", ""), ("r", "d1", ""), ("d1", "b", "baixo"), ("d1", "d2", "médio/alto"),
              ("d2", "a1", "seller, transportadora ou prazo"), ("a1", "d3", ""), ("d3", "s", "sim"), ("d3", "h", "não"),
              ("h", "s", ""), ("s", "p", "")],
 },
 "reviews": {
  "titulo": "Agente de Reviews: de cada avaliação a uma resposta e a uma causa-raiz",
  "nos": [
   ("g", 0, 0, "gatilho", "Nova avaliação publicada (tempo real) e lote semanal por seller e categoria"),
   ("e", 1, 0, "entrada", "Lê nota e comentário com o pedido: entrega, categoria, seller, histórico do cliente"),
   ("c", 1, 1, "acao", "Classifica sentimento, temas e urgência; marca pedido de troca/reembolso e dado pessoal"),
   ("d1", 1, 2, "decisao", "Qual o tipo de caso?"),
   ("ok", 0, 2, "saida", "Nota 4–5: agradece e publica sozinho"),
   ("cr", 2, 3, "humano", "Caso crítico (não entregue, produto errado, reembolso, risco legal): Atendimento assume"),
   ("rs", 1, 3, "acao", "Nota 1–3 não crítica: redige resposta com o próximo passo concreto"),
   ("d2", 1, 4, "decisao", "Confiança ≥ 0,8 e tema já calibrado?"),
   ("ap", 2, 4, "humano", "Qualidade aprova ou ajusta o rascunho (sempre, no piloto)"),
   ("pb", 1, 5, "saida", "Resposta publicada; sinais para Logística (atraso) e Retenção (cliente a reverter)"),
   ("an", 1, 6, "acao", "Compara temas com o histórico: pico por seller ou categoria?"),
   ("al", 2, 6, "saida", "Alerta com resumo executivo para Qualidade e gestão de categoria"),
  ],
  "arestas": [("g", "e", ""), ("e", "c", ""), ("c", "d1", ""), ("d1", "ok", "positivo"), ("d1", "cr", "crítico"),
              ("d1", "rs", "negativo/neutro"), ("rs", "d2", ""), ("d2", "pb", "sim (após piloto)"), ("d2", "ap", "não"),
              ("ap", "pb", ""), ("pb", "an", ""), ("an", "al", "sim")],
 },
 "retencao": {
  "titulo": "Agente de Retenção: a próxima melhor ação para cada cliente de compra única",
  "nos": [
   ("g", 0, 0, "gatilho", "D+7 após a entrega, sinal de outro agente (atraso, caso resolvido) ou D+60 sem recompra"),
   ("d0", 1, 0, "decisao", "Tem consentimento e não foi abordado em 30 dias?"),
   ("x", 2, 0, "saida", "Não: encerra e registra o motivo"),
   ("e", 1, 1, "entrada", "Monta o perfil: categoria, ticket, parcelamento, peso do frete, nota, temas citados"),
   ("d1", 1, 2, "decisao", "A experiência foi negativa (nota ≤ 3 ou atraso)?"),
   ("rv", 0, 3, "acao", "Trilha de reversão: desculpas e acompanhamento, sem cupom como 1ª opção"),
   ("rc", 1, 3, "acao", "Trilha de recompra: produto complementar, condição de pagamento e frete do perfil"),
   ("pl", 1, 4, "acao", "Planeja oferta, mensagem, canal e momento (dentro de 90 dias); sorteia o grupo de controle"),
   ("d2", 1, 5, "decisao", "Custo dentro da alçada (sem cupom ou cupom ≤ R$ 15)?"),
   ("h", 2, 5, "humano", "CRM aprova campanhas com cupom maior ou clientes de alto valor"),
   ("ex", 1, 6, "acao", "Executa, acompanha em 30 dias e decide em 90; aprende o que converte por perfil"),
   ("s", 1, 7, "saida", "Painel de conversão por estratégia, contra o grupo de controle"),
  ],
  "arestas": [("g", "d0", ""), ("d0", "x", "não"), ("d0", "e", "sim"), ("e", "d1", ""), ("d1", "rv", "sim"),
              ("d1", "rc", "não"), ("rv", "pl", ""), ("rc", "pl", ""), ("pl", "d2", ""), ("d2", "ex", "sim"),
              ("d2", "h", "não"), ("h", "ex", "aprovado"), ("ex", "s", "")],
 },
}

W_NODE, H_NODE, ROW = 1.86, 0.80, 1.08
FIG_W = 6.3


def desenha(nome, spec):
    cor = COR[nome]
    nrows = max(n[2] for n in spec["nos"]) + 1
    H = 0.95 + nrows * ROW + 0.5
    fig = plt.figure(figsize=(FIG_W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, FIG_W); ax.set_ylim(H, 0); ax.axis("off")
    fig.patch.set_facecolor("white")
    # titulo da figura fica na legenda do relatorio (ABNT); spec["titulo"] segue no Mermaid
    for i, lane in enumerate(LANES):
        x0 = LX[i] - 1.0
        ax.add_patch(FancyBboxPatch((x0, 0.15), 2.0, H - 0.55, boxstyle="round,pad=0,rounding_size=0.08",
                                    fc=BG if i != 1 else "#FBF7F5" if nome == "logistica" else "#F4F8FC" if nome == "reviews" else "#F7F4FA",
                                    ec=LINE, lw=0.8))
        ax.text(LX[i], 0.45, "\n".join(textwrap.wrap(lane.upper(), 20)), ha="center", va="center", fontsize=7.6, fontweight="bold", linespacing=1.1,
                color=cor if i == 1 else HUMANO if i == 2 else MUTED)
    pos = {}
    for nid, lane, row, tipo, txt in spec["nos"]:
        cx, cy = LX[lane], 1.25 + row * ROW
        pos[nid] = (cx, cy, tipo)
        w, h = W_NODE, H_NODE
        if tipo == "decisao":
            ax.add_patch(Polygon([(cx - w / 2, cy), (cx, cy - h / 2 - 0.04), (cx + w / 2, cy), (cx, cy + h / 2 + 0.04)],
                                 closed=True, fc="white", ec=cor, lw=1.8))
            fc_txt, wrap, fs, wt = cor, 19, 8.4, "bold"
        else:
            fc, ec, fc_txt, lw, wt = {"gatilho": (NAVY, NAVY, "white", 1, "bold"), "entrada": ("white", MUTED, NAVY, 1, "normal"),
                                      "acao": (cor, cor, "white", 1, "normal"), "humano": ("white", HUMANO, NAVY, 1.8, "normal"),
                                      "saida": ("#E8EEF2", NAVY, NAVY, 1, "normal")}[tipo]
            rs = 0.25 if tipo in ("gatilho", "saida") else 0.06
            ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={rs}", fc=fc, ec=ec, lw=lw))
            wrap, fs = (26, 8.0) if tipo == "gatilho" else (28, 8.2)
        ax.text(cx, cy, "\n".join(textwrap.wrap(txt, wrap)), ha="center", va="center", fontsize=fs, color=fc_txt,
                fontweight=wt if tipo != "humano" else "normal", linespacing=1.15)
    ocupado = lambda x, y: any(abs(px - x) < 0.01 and abs(py - y) < 0.01 for px, py, _ in pos.values())
    for a, b, lbl in spec["arestas"]:
        (x1, y1, t1), (x2, y2, _) = pos[a], pos[b]
        hw = W_NODE / 2
        if abs(x1 - x2) < 0.01:  # mesma raia: vertical
            p1, p2, cs = (x1, y1 + H_NODE / 2 + (0.04 if t1 == "decisao" else 0)), (x2, y2 - H_NODE / 2), "arc3"
            lx, ly = x1 + 0.08, (p1[1] + p2[1]) / 2
            ha = "left"
        elif abs(y1 - y2) < 0.01:  # mesma linha: horizontal
            s = 1 if x2 > x1 else -1
            p1, p2, cs = (x1 + s * hw, y1), (x2 - s * hw, y2), "arc3"
            lx, ly, ha = (p1[0] + p2[0]) / 2, y1 - 0.1, "center"
        elif (x2 < x1 and t1 == "humano") or ocupado(x2, y1):  # desce e entra pela lateral: desce e entra pela lateral
            s = 1 if x2 > x1 else -1
            p1, p2, cs = (x1, y1 + H_NODE / 2), (x2 - s * hw, y2), "angle,angleA=-90,angleB=0,rad=0"
            lx, ly, ha = x1 + 0.08, y1 + H_NODE / 2 + 0.12, "left"
        else:  # sai pela lateral e desce
            s = 1 if x2 > x1 else -1
            p1, p2, cs = (x1 + s * hw, y1), (x2, y2 - H_NODE / 2), "angle,angleA=0,angleB=90,rad=0"
            lx, ly, ha = x1 + s * (hw + 0.1), y1 - 0.1, "left" if s > 0 else "right"
        ax.add_patch(FancyArrowPatch(p1, p2, connectionstyle=cs, arrowstyle="-|>", mutation_scale=10, lw=1.1, color=MUTED))
        if lbl:
            ax.text(lx, ly, lbl, fontsize=7.8, color=NAVY, ha=ha, va="center", style="italic",
                    bbox=dict(fc="white", ec="none", pad=0.6))
    # legenda
    ly = H - 0.18
    for i, (t, fc, ec) in enumerate([("gatilho", NAVY, NAVY), ("ação do agente", cor, cor), ("decisão", "white", cor),
                                      ("controle humano", "white", HUMANO), ("saída", "#E8EEF2", NAVY)]):
        x = 0.12 + i * 1.25
        ax.add_patch(FancyBboxPatch((x, ly - 0.07), 0.22, 0.14, boxstyle="round,pad=0,rounding_size=0.03", fc=fc, ec=ec, lw=1.2))
        ax.text(x + 0.28, ly, t, fontsize=7.4, color=MUTED, va="center")
    fig.savefig(os.path.join(GRAF, f"f_fluxo_{nome}.png"), dpi=220)
    plt.close(fig)


def mermaid(nome, spec):
    shape = {"gatilho": ("([", "])"), "entrada": ("[/", "/]"), "acao": ("[", "]"), "decisao": ("{", "}"),
             "humano": ("[[", "]]"), "saida": ("([", "])")}
    L = ["```mermaid", "flowchart TD"]
    for i, lane in enumerate(LANES):
        L.append(f'  subgraph L{i}["{lane}"]')
        for nid, ln, _, tipo, txt in spec["nos"]:
            if ln == i:
                a, b = shape[tipo]; L.append(f'    {nid}{a}"{txt}"{b}')
        L.append("  end")
    for a, b, lbl in spec["arestas"]:
        L.append(f"  {a} -->|{lbl}| {b}" if lbl else f"  {a} --> {b}")
    L.append(f"  classDef humano stroke:{HUMANO},stroke-width:3px")
    L.append("  class " + ",".join(n[0] for n in spec["nos"] if n[3] == "humano") + " humano")
    L.append("```")
    os.makedirs(os.path.join(ROOT, "fluxos"), exist_ok=True)
    with open(os.path.join(ROOT, "fluxos", f"fluxo_{nome}.md"), "w", encoding="utf-8") as f:
        f.write(f"# {spec['titulo']}\n\nFonte editável do fluxo (Mermaid). A figura do relatório é gerada pelo mesmo "
                f"conteúdo em `scripts/06_fluxos_agentes.py`.\n\n" + "\n".join(L) + "\n")


for nome, spec in FLUXOS.items():
    desenha(nome, spec); mermaid(nome, spec)
print("ok")
