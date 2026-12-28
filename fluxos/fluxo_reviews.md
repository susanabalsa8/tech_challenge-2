# Agente de Reviews: de cada avaliação a uma resposta e a uma causa-raiz

Fonte editável do fluxo (Mermaid). A figura do relatório é gerada pelo mesmo conteúdo em `scripts/06_fluxos_agentes.py`.

```mermaid
flowchart TD
  subgraph L0["Dados, sistemas e gatilhos"]
    g(["Nova avaliação publicada (tempo real) e lote semanal por seller e categoria"])
    ok(["Nota 4–5: agradece e publica sozinho"])
  end
  subgraph L1["Agente (percebe, decide e age)"]
    e[/"Lê nota e comentário com o pedido: entrega, categoria, seller, histórico do cliente"/]
    c["Classifica sentimento, temas e urgência; marca pedido de troca/reembolso e dado pessoal"]
    d1{"Qual o tipo de caso?"}
    rs["Nota 1–3 não crítica: redige resposta com o próximo passo concreto"]
    d2{"Confiança ≥ 0,8 e tema já calibrado?"}
    pb(["Resposta publicada; sinais para Logística (atraso) e Retenção (cliente a reverter)"])
    an["Compara temas com o histórico: pico por seller ou categoria?"]
  end
  subgraph L2["Pessoas (controle humano)"]
    cr[["Caso crítico (não entregue, produto errado, reembolso, risco legal): Atendimento assume"]]
    ap[["Qualidade aprova ou ajusta o rascunho (sempre, no piloto)"]]
    al(["Alerta com resumo executivo para Qualidade e gestão de categoria"])
  end
  g --> e
  e --> c
  c --> d1
  d1 -->|positivo| ok
  d1 -->|crítico| cr
  d1 -->|negativo/neutro| rs
  rs --> d2
  d2 -->|sim (após piloto)| pb
  d2 -->|não| ap
  ap --> pb
  pb --> an
  an -->|sim| al
  classDef humano stroke:#C8102E,stroke-width:3px
  class cr,ap humano
```
