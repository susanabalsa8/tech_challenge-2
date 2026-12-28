# Testes de interação dos agentes (prompts v2.1)

| Agente | Prompt de sistema | Entrada completa | Saída completa |
|---|---|---|---|
| Logística | [01_agente_logistica.md](../01_agente_logistica.md) | [entradas/logistica.json](entradas/logistica.json) | [saidas/logistica.json](saidas/logistica.json) |
| Reviews | [02_agente_reviews.md](../02_agente_reviews.md) | [entradas/reviews.json](entradas/reviews.json) | [saidas/reviews.json](saidas/reviews.json) |
| Retenção | [03_agente_retencao.md](../03_agente_retencao.md) | [entradas/retencao.json](entradas/retencao.json) | [saidas/retencao.json](saidas/retencao.json) |

## Como foram feitos
- As entradas saem de `scripts/05_casos_para_exemplos.py` e `scripts/13_casos_contexto.py`, com casos reais do dataset.
- Em 27/12/2026, cada prompt foi executado uma vez no Claude Opus 5.6 (Anthropic), em uma sessão separada, que recebeu
  só o prompt e a entrada do seu agente. Os desfechos reais ficaram fora da entrada (`outputs/tabelas/casos_contexto.json`).
- Consentimento, contatos recentes e grupo de controle da Retenção são simulados: não existem no dataset.
- As ferramentas não existem no teste: as ações listadas são as que o agente pediria ao sistema.

## Decisões que o contexto mudou
| Caso | Regra ou modelo | Agente, com o contexto |
|---|---|---|
| L4 | risco baixo (0,019): só monitorar | risco alto pela greve dos caminhoneiros: avisa o cliente (o pedido atrasou 4 dias) |
| R13 | nota 5: agradecer e publicar | produto errado: caso crítico no Atendimento |
| C7 | nota 1: reversão, com desculpas | comentário só de elogio e entrega antecipada: trilha de recompra |

## Limites
- É um teste de bancada com uma execução por prompt: mostra o raciocínio, não mede acerto nem estabilidade.
- L4, R13 e C7 foram escolhidos por ilustrar o conflito; L4, sabendo que o pedido atrasou.
- L1 a L3 foram avaliados na mesma execução, e a memória de L3 revela a ação tomada em L2: a sequência ilustra a jornada, não é teste cego.

## O que os testes mostraram que falta ajustar (v2.2, Fase 3)
- Logística: incluir "evento externo" entre as causas; dizer quanto um evento externo sobe a faixa; tratar caso já escalado.
- Reviews: definir se "demora na entrega" sem dizer se o pedido chegou é crítico; criar campo para aviso de amostra pequena;
  permitir sinal à Retenção quando a nota é alta e o caso é crítico (R13 não gerou sinal).
- Retenção: definir o que fazer quando falta a taxa da categoria; critério de canal e de data; receber a data de entrega e o status do Atendimento.
