# Agente de Logística: do sinal de risco à ação preventiva

Fonte editável do fluxo (Mermaid). A figura do relatório é gerada pelo mesmo conteúdo em `scripts/06_fluxos_agentes.py`.

```mermaid
flowchart TD
  subgraph L0["Dados, sistemas e gatilhos"]
    g(["Evento do pedido: prazo-limite de postagem vence, postagem registrada ou rastreio parado > 48 h"])
    b(["Risco baixo: registra e segue monitorando"])
  end
  subgraph L1["Agente (percebe, decide e age)"]
    e[/"Reúne o contexto: pedido, seller, rota, histórico e rastreio (ferramentas de consulta)"/]
    r["Estima o risco: modelo estatístico (probabilidade) + leitura do rastreio e do histórico pelo LLM"]
    d1{"Risco baixo, médio ou alto?"}
    d2{"Qual a causa provável?"}
    a1["Age sozinho: cobra o seller ou abre chamado na transportadora; avisa o cliente antes do atraso"]
    d3{"Resolveu em 24 h?"}
    s(["Pedido acompanhado até a entrega; causa registrada na memória do agente"])
    p(["Painel semanal: rotas e sellers reincidentes + ação preventiva; sinal de risco para a Retenção"])
  end
  subgraph L2["Pessoas (controle humano)"]
    h[["Operações decide: trocar transportadora, compensar o cliente ou advertir o seller"]]
  end
  g --> e
  e --> r
  r --> d1
  d1 -->|baixo| b
  d1 -->|médio/alto| d2
  d2 -->|seller, transportadora ou prazo| a1
  a1 --> d3
  d3 -->|sim| s
  d3 -->|não| h
  h --> s
  s --> p
  classDef humano stroke:#C8102E,stroke-width:3px
  class h humano
```
