# Agente de Retenção: a próxima melhor ação para cada cliente de compra única

Fonte editável do fluxo (Mermaid). A figura do relatório é gerada pelo mesmo conteúdo em `scripts/06_fluxos_agentes.py`.

```mermaid
flowchart TD
  subgraph L0["Dados, sistemas e gatilhos"]
    g(["D+7 após a entrega, sinal de outro agente (atraso, caso resolvido) ou D+60 sem recompra"])
    rv["Trilha de reversão: desculpas e acompanhamento, sem cupom como 1ª opção"]
  end
  subgraph L1["Agente (percebe, decide e age)"]
    d0{"Tem consentimento e não foi abordado em 30 dias?"}
    e[/"Monta o perfil: categoria, ticket, parcelamento, peso do frete, nota, temas citados"/]
    d1{"A experiência foi negativa (nota ≤ 3 ou atraso)?"}
    rc["Trilha de recompra: produto complementar, condição de pagamento e frete do perfil"]
    pl["Planeja oferta, mensagem, canal e momento (dentro de 90 dias); sorteia o grupo de controle"]
    d2{"Custo dentro da alçada (sem cupom ou cupom ≤ R$ 15)?"}
    ex["Executa, acompanha em 30 dias e decide em 90; aprende o que converte por perfil"]
    s(["Painel de conversão por estratégia, contra o grupo de controle"])
  end
  subgraph L2["Pessoas (controle humano)"]
    x(["Não: encerra e registra o motivo"])
    h[["CRM aprova campanhas com cupom maior ou clientes de alto valor"]]
  end
  g --> d0
  d0 -->|não| x
  d0 -->|sim| e
  e --> d1
  d1 -->|sim| rv
  d1 -->|não| rc
  rv --> pl
  rc --> pl
  pl --> d2
  d2 -->|sim| ex
  d2 -->|não| h
  h -->|aprovado| ex
  ex --> s
  classDef humano stroke:#C8102E,stroke-width:3px
  class h humano
```
