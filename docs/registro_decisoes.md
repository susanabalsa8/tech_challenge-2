# Registro de decisões do projeto

O que foi decidido no desenho dos agentes e no business case, e por quê. Os números vêm das saídas em `outputs/`
e as premissas, de `scripts/premissas.json`.

## Desenho dos agentes e do método

| Tema | Decisão | Justificativa |
|---|---|---|
| Reprodutibilidade | Análises em scripts numerados, com gráficos e números lidos das saídas | É condição para confiar no diagnóstico e refazer as contas |
| Escopo | Diagnóstico de tarefas, AI-RICE, matriz impacto × viabilidade e ondas | Atendimento sai do piloto por critério eliminatório: não há dados de atendimento |
| Autonomia | Gatilhos de negócio, ferramentas com alçada, verificação e aprendizado | O agente age sem esperar pedido e escala o que é sensível |
| Decisão do agente | Modelo de risco + LLM; regras ficam como limites de alçada | Regras são úteis onde o erro é caro; o julgamento fica com o modelo e o LLM |
| Prompts | Prompt de sistema em 10 blocos, com saída em JSON | Saída validável é pré-requisito para automação |
| Contexto | Casos em que o contexto muda a decisão da regra ou do modelo (seção 7.4, script 13) | Mostra julgamento, não só automação |
| Tratamento dos dados | Quadros 3 e 4 e Tabela 2; o script 11 confere se os totais fecham | Permite seguir o caminho do dado bruto ao indicador |

## Business case e pilotos (27/12/2026)

| Tema | Decisão | Justificativa |
|---|---|---|
| Unidade de valor | Resultado por mil pedidos, com cenários e volume de equilíbrio | Mostra o valor sem depender da escala real, que a amostra não revela |
| Custo do LLM | Custo por chamada (tokens × preço × câmbio) × chamadas por caso, no lugar de R$ 0,05 fixo por execução | R$ 0,05 cobria uma chamada; um pedido em alerta usa cerca de 9 |
| Incentivos de Retenção | Limite de R$ 5 por compra realizada, incluído na conta | Um limite por cliente abordado custaria R$ 1.928 por mil pedidos |
| Linha de base da recompra | 0,93%, medida de D+7 a 90 dias, no lugar de 3,1% (período inteiro); ganho esperado de 0,6 p.p. | É a janela em que o agente atua; o ganho mantém a proporção anterior da base (cerca de 2/3) |
| Volume de equilíbrio | Fórmula por extenso, com exemplo numérico | Deixa claro que a manutenção do 1º ano está incluída |
| Prazo dos pilotos | Decisão na semana 12 (Logística) e 31 (Retenção); controle de 50% no piloto (script 12) | Com 10% de controle e 8 semanas, o efeito esperado não seria detectável |
| Revisão de nota 3 | 1 minuto de revisão por comentário com nota 3 no custo de Reviews | O piloto manda notas 1 a 3 para aprovação |

**Efeito nas projeções (referência, por mil pedidos por mês):** com as premissas revisadas, os três agentes passaram de R$ 374
para R$ 174 líquidos, e o volume de equilíbrio, de 37 mil para 81 mil pedidos por mês. A onda Agora (Reviews e Logística)
rende R$ 160 e se paga com 56 mil.
