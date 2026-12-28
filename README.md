# Tech Challenge – Fase 2 | Olist Intelligent Marketplace

**Estruturação de casos de uso e desenho dos agentes**: como os agentes de IA vão interagir com usuários,
dados e processos da Olist para gerar valor real ao negócio.

Autora: Susana Nogueira Balsa Coelho | FIAP | Pós-Graduação em Agentes de IA (POSTECH) | 2026

## Entregáveis

| Entregável do enunciado | Onde está |
|---|---|
| 1. Evolução do relatório executivo | `entrega/Tech_Challenge_Fase2_Olist_Relatorio_Executivo.docx` (e `.pdf`) |
| 2. Detalhamento dos casos de uso (3 agentes) | Relatório, seção 6 |
| 3. Jornada de funcionamento dos agentes | Relatório, seção 6 (Figuras 12 a 14); fontes editáveis em `fluxos/` |
| 4. Estruturação de prompts | Relatório, seção 7; prompts completos em `prompts/` e testes em `prompts/testes/` |
| 5. Vídeo executivo (até 5 min) | Link na seção 1.1 (Síntese executiva) do relatório; apresentação em `entrega/Tech_Challenge_Fase2_Olist_Apresentacao.pptx` (e `.pdf`) |

## Estrutura

```
entrega/      arquivos para entregar: relatório (.docx e .pdf) e apresentação (.pptx e .pdf)
scripts/      análises, figuras e fluxos, em scripts numerados + premissas.json
outputs/      saídas dos scripts: indicadores (JSON), tabelas e gráficos
prompts/      prompts de sistema v2.1 dos três agentes; exemplos/ tem os casos selecionados e testes/, as entradas e saídas completas
docs/         registro das decisões do projeto e suas justificativas
fluxos/       jornadas dos agentes em Mermaid (o GitHub renderiza)
data/raw/     dataset (não versionado; ver abaixo)
```

## Como reproduzir

1. Baixe o [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
   e extraia os 9 CSV em `data/raw/`.
2. Instale as dependências Python: `pip install -r requirements.txt`.
3. Rode, nesta ordem (a partir da raiz):

```
py scripts/01_indicadores_fase1.py data/raw > outputs/indicadores_fase1.json
cd scripts
py 02_analise_exploratoria_graficos.py
py 03_modelo_risco_atraso.py
py 04_priorizacao_business_case.py
py 05_casos_para_exemplos.py
py 11_rastreabilidade_dados.py
py 12_piloto_amostra.py
py 13_casos_contexto.py
py 06_fluxos_agentes.py
py 07_arquitetura.py
```

As saídas em `prompts/testes/saidas/` vêm da execução dos prompts em um LLM e podem variar a cada execução.

Os números do relatório e da apresentação vêm das saídas em `outputs/`. O que não vem do
dataset (custos, taxas de automação, cenários) está em `scripts/premissas.json`, com a origem de cada premissa.

## Principais resultados

- **Diagnóstico:** 42,8% das notas 1–2 vêm de falha de entrega; CSAT de 82,7% no prazo e 26,7% com atraso;
  recompra de 3,1% no período e de 0,9% em 90 dias para quem o agente abordaria; cerca de 800 comentários negativos por mês (2018).
- **Priorização (AI-RICE + matriz impacto × viabilidade):** Agora, Reviews e Logística; Em seguida, Retenção;
  Mais tarde, Atendimento (sem dados de atendimento no dataset).
- **Motor de risco do Agente de Logística:** treinado em 2017 e testado em 2018; com o mesmo número de alertas,
  captura 32,1% dos atrasos, contra 26,5% das regras da Fase 1.
- **Contexto que o modelo não vê:** na greve dos caminhoneiros de maio/2018, 9,6% dos pedidos de risco baixo atrasaram, contra 4,3% no
  restante do ano; o agente eleva o risco e avisa o cliente.
- **Business case:** R$ 160 líquidos por mil pedidos/mês para Reviews e Logística no cenário de referência; a construção (R$ 90 mil)
  se paga em 12 meses a partir de cerca de 56 mil pedidos/mês. Com a Retenção, R$ 174 e 81 mil.
- **Pilotos:** decisão na semana 8 (Reviews), 12 (Logística) e 31 (Retenção), com metade dos casos em controle.

## Limitações

Dados públicos de 2016–2018, anonimizados e amostrais; sem registros de atendimento, rastreio ou CRM.
Associações observadas não são causalidade: o efeito dos agentes deve ser medido no piloto, com grupo de controle.
Os exemplos de interação são testes de bancada (prompts executados no Claude com casos reais), sem integrações.

## Dados e licença

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), publicado pela Olist no
Kaggle sob licença CC BY-NC-SA 4.0. Os CSV originais não estão neste repositório; as tabelas derivadas e os trechos de comentários
seguem a mesma licença, para uso acadêmico.
