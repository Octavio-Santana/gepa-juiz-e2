# GEPA para otimizar juízes LLM: estudo com o avaliador E2 do Nubank

> **Artigo:** [Building Customer Support AI Agents at 100M-User Scale: An Evaluation-Driven Framework](https://arxiv.org/abs/2606.08867) (Nubank, KDD '26).
>
> **Código:** `01_otimizacao.ipynb` (otimização) e `02_generalizacao.ipynb` (testes de generalização), neste repositório.

## Sumário

1. [Resumo](#1-resumo)
2. [Contexto: o artigo do Nubank](#2-contexto-o-artigo-do-nubank)
3. [Teoria](#3-teoria)
4. [O que fizemos](#4-o-que-fizemos)
5. [Resultados](#5-resultados)
6. [Onde aplicar](#6-onde-aplicar)
7. [Referências](#7-referências)
8. [Apêndices](#apêndice-a-prompt-final-gerado-pelo-gepa)

---

## 1. Resumo

- **Pergunta:** dá para usar o GEPA, um otimizador automático de prompts, para transformar um juiz LLM genérico num avaliador confiável, como o artigo do Nubank relata?
- **O que fizemos:** reproduzimos, com dados sintéticos, o avaliador E2 do artigo. Ele verifica se um agente de atendimento coletou o endereço de entrega antes de reemitir um cartão. Otimizamos o prompt do juiz com GEPA e depois testamos se o resultado generaliza para conversas que o otimizador nunca viu.
- **Resultado principal:** o juiz saiu de 38,5% para 100% de acurácia no teste, contra uma baseline de 80,8%. Ele manteve 100% em conversas reescritas por outro modelo e 90,9% em casos de borda escritos à mão. O prompt gerado tem a mesma estrutura do prompt otimizado mostrado no artigo.
- **Principal ressalva:** os dados e os rótulos são sintéticos, as amostras são pequenas (5 falhas no teste) e só 11 conversas estão realmente fora da distribuição de treino. O estudo valida o **método**; não mede um juiz de produção.

---

## 2. Contexto: o artigo do Nubank

### 2.1 O artigo em um parágrafo

*Building Customer Support AI Agents at 100M-User Scale: An Evaluation-Driven Framework* (Nubank, KDD '26, arXiv:2606.08867) descreve como o Nubank leva agentes de atendimento com LLM do desenvolvimento até a produção. O artigo apresenta cinco agentes em produção (entrega de cartão, negociação de dívidas, limite de crédito, gestão de cartão e explicação de produtos). Ele organiza o trabalho em quatro partes que costumam ser feitas isoladamente:

- engenharia de contexto;
- iteração de prompt com especialistas;
- avaliação com juízes LLM calibrados;
- medição online com testes A/B.

No caso da entrega de cartão, o A/B mostrou +37 pontos percentuais de tNPS (satisfação logo após o atendimento) em relação à primeira versão do agente.

### 2.2 A tese central: a avaliação define a velocidade

Toda mudança num agente (prompt, ferramenta, modelo) precisa de um veredito: ficou melhor ou pior? Há duas fontes de veredito:

| Fonte | Tempo de resposta | Custo |
|---|---|---|
| Avaliador offline (juiz LLM rodando sobre conversas) | minutos | barato |
| Teste A/B em produção | semanas | clientes expostos a versões possivelmente piores |

Se o avaliador offline é confiável, o time faz dezenas de iterações por semana e só leva ao A/B o que já passou nele. Se não é confiável, sobram duas opções ruins: lançar às cegas ou esperar o A/B para tudo. Por isso o artigo afirma que **a qualidade do pipeline de avaliação determina a velocidade de iteração**.

O ponto pouco óbvio: **o juiz também precisa ser avaliado e otimizado.** Um juiz LLM escrito à mão pode ser tão ruim que suas notas são ruído.

### 2.3 O avaliador E2

No agente de entrega de cartão, o artigo define cinco avaliações binárias (E1 a E5), uma por modo de falha. O **E2** verifica a coleta de dados do cliente: quando o cartão precisa ser reemitido e enviado a um endereço, o agente pediu as informações necessárias?

O Apêndice A do artigo mostra a evolução desse juiz:

| | Prompt inicial (v1_0) | Prompt otimizado pelo GEPA (v1_4) |
|---|---|---|
| Tamanho | ~12 linhas | ~80 linhas |
| Escopo de papéis | nenhum | só avalia mensagens do cliente e do assistente |
| Aplicabilidade | nenhuma | árvore de decisão: há reemissão? cartão físico? endereço cadastrado confirmado? |
| Definições | genéricas | campos principais e detalhes extras listados; tipo de endereço excluído |
| Casos limite | nenhum | vários, incluindo cartão só virtual |

Os resultados do artigo para o E2, no conjunto de teste:

| Baseline (classe majoritária) | Prompt inicial | GEPA |
|---|---|---|
| 77,78% | 68,88% | 88,89% |

O prompt inicial ficou **abaixo** de um "juiz" que sempre responde a mesma coisa. O GEPA corrigiu isso.

---

## 3. Teoria

### 3.1 Juiz LLM (LLM-as-a-judge)

Um juiz LLM é um modelo que lê uma conversa e um critério (o *rubric*) e devolve um veredito. No artigo e neste estudo, o veredito é **binário**: `0` = passou, `1` = falhou, acompanhado de uma análise curta.

**Por que binário e por modo de falha, em vez de uma nota de 1 a 10:**

1. **É mais fácil rotular de forma consistente.** Dois analistas concordam com mais facilidade em "o agente pediu o CEP?" do que em "essa conversa vale 6 ou 7?".
2. **O resultado diz onde corrigir.** Uma avaliação que falha aponta um componente específico do agente. Uma nota baixa genérica não aponta nada.

**Dois elementos que um bom rubric precisa ter:**

- **Verificação de aplicabilidade:** antes de julgar, o juiz decide se a conversa *entra no denominador* daquela avaliação. É o equivalente a um `WHERE` antes de calcular uma métrica. No E2, uma conversa que só consulta o status da entrega não tem reemissão, então "coletou o endereço?" não se aplica e o veredito é "passou". Sem essa verificação, o juiz acusa falhas que não existem.
- **Definições do domínio:** o que exatamente conta. No E2: quais são os campos obrigatórios do endereço, o que é um "detalhe extra" e o que **não** conta (o tipo de endereço). Sem definições, cada modelo preenche as lacunas com o próprio senso comum.

**Vieses conhecidos de juízes LLM:** preferência pela posição (o que aparece primeiro ou por último), por respostas longas, pelo texto do próprio modelo, e sensibilidade a pequenas mudanças de redação do rubric. Rubrics explícitos e temperatura 0 reduzem esses efeitos.

### 3.2 Como medir um juiz

Um juiz é um classificador, e as mesmas armadilhas de classificação valem.

#### Acurácia contra a baseline

A acurácia sozinha engana quando as classes são desbalanceadas. No E2, cerca de 80% das conversas passam. Um "juiz" que sempre responde "passou" acerta 80% sem ler nada. **Toda acurácia precisa ser comparada com essa baseline da classe majoritária.**

#### Recall da classe "falhou"

Com poucas falhas, um juiz pode deixar passar metade delas e ainda ter acurácia alta. O recall da classe "falhou" responde: das falhas reais, quantas o juiz pegou? Para um avaliador, essa é a pergunta que importa.

#### κ de Cohen: concordância descontando o acaso

O κ mede o quanto dois avaliadores concordam **além do que concordariam por acaso**. Os avaliadores podem ser dois modelos de juiz, um juiz e um humano, ou dois humanos.

$$\kappa = \frac{p_o - p_e}{1 - p_e}$$

- $p_o$: fração de casos em que os dois deram o mesmo veredito (concordância observada).
- $p_e$: concordância esperada por acaso, calculada a partir da frequência com que cada um diz "passou" ou "falhou".

κ = 1 é concordância perfeita, κ = 0 é o mesmo que o acaso e κ < 0 é pior que o acaso. O artigo considera acima de 0,8 como concordância alta.

**Exemplo de por que o κ existe.** Em 100 conversas, o juiz A diz "passou" em todas e o juiz B diz "passou" em 90. Eles concordam em 90% dos casos ($p_o = 0{,}9$). Mas, como A sempre diz "passou", a concordância por acaso também é $p_e = 1 \times 0{,}9 + 0 \times 0{,}1 = 0{,}9$. Resultado: **κ = 0 com 90% de concordância bruta.** O artigo relata exatamente isso: com o prompt inicial, o GPT-4.1-mini previa uma única classe e teve κ = 0,00 contra o GPT-4.1.

#### Consistência não é acerto

O κ entre dois modelos de juiz mede **consistência**: se o rubric está claro o bastante para que modelos diferentes cheguem ao mesmo veredito. Ele não diz se o veredito está **certo**. Dois juízes podem errar juntos e ter κ alto. Para medir acerto, compara-se o juiz com rótulos humanos (acurácia, recall e, idealmente, κ entre juiz e humano).

No artigo, o κ entre modelos subiu de perto de zero para 0,745 a 0,950 depois do GEPA. Isso significa que o rubric otimizado deixou o julgamento quase independente do modelo, o que permite usar um juiz barato ou trocar de modelo sem perder a linha de base.

### 3.3 GEPA: a explicação fácil

**A analogia:** pense num estagiário (o modelo barato que vai julgar) que segue um manual (o prompt). Ele julga algumas conversas. Um supervisor experiente (um modelo forte) lê os vereditos do estagiário **junto com as anotações dos especialistas** sobre cada caso ("errou porque o cliente já tinha confirmado o endereço cadastrado"). O supervisor então reescreve o manual para corrigir aquele tipo de erro. A versão nova é testada em poucos casos; se melhorar, é testada em todos. O supervisor guarda as versões do manual que são as melhores em pelo menos algum tipo de caso, e as próximas revisões partem delas.

**A analogia para quem treina modelos:** é treino **sem gradiente numérico**.

| Treino de um modelo | GEPA |
|---|---|
| Parâmetros | O texto das instruções do prompt |
| Gradiente | O erro mais a justificativa escrita pelo especialista |
| Otimizador | Um LLM forte (o modelo de reflexão) que reescreve o texto |
| Minibatch | 3 exemplos de treino por iteração |
| Validação | Escolhe entre os candidatos gerados |
| Teste | Fica fora da otimização; só mede no fim |

GEPA significa *Genetic-Pareto*. O método foi proposto em *GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning* (Agrawal et al., 2025, arXiv:2507.19457) e está disponível no DSPy como `dspy.GEPA`.

**Por que ele aprende com poucos exemplos:** outros otimizadores usam só um número (a nota) como sinal. O GEPA usa **texto**. Uma justificativa como "passa, porque o cliente confirmou o endereço cadastrado" contém a regra inteira; o rótulo "0" não contém nada.

### 3.4 GEPA: o algoritmo

```mermaid
flowchart TD
    A["Prompt inicial (candidato 0)"] --> B["Avalia na validação inteira"]
    B --> C["Sorteia um pai na fronteira de Pareto"]
    C --> D["Roda o pai em 3 exemplos de treino"]
    D --> E{"Acertou os 3?"}
    E -- sim --> C
    E -- não --> F["Modelo de reflexão lê: instrução atual, conversas, vereditos e justificativas"]
    F --> G["Escreve uma instrução nova"]
    G --> H["Roda a nova nos mesmos 3 exemplos"]
    H --> I{"Melhor que o pai?"}
    I -- não --> J["Descarta (teste barato)"]
    J --> K
    I -- sim --> L["Avalia na validação inteira (teste caro)"]
    L --> M["Atualiza a fronteira de Pareto"]
    M --> K{"Orçamento acabou?"}
    K -- não --> C
    K -- sim --> N["Devolve o candidato com maior média na validação"]
```

Passo a passo:

1. **Início:** o prompt inicial é pontuado na validação inteira. Ele é o candidato 0.
2. **Escolha do pai:** um candidato é sorteado da fronteira de Pareto. Quem é o melhor em mais exemplos de validação tem mais chance.
3. **Minilote:** o pai roda em 3 exemplos de treino. Para cada um, guarda-se o que o juiz recebeu, o que respondeu e o feedback da métrica (acerto + justificativa do especialista).
4. **Atalho:** se o pai acertou os 3, não há o que aprender e a iteração termina.
5. **Reflexão:** o modelo forte lê a instrução atual, as conversas, os vereditos e os feedbacks, e escreve uma instrução nova.
6. **Teste barato:** a instrução nova roda nos mesmos 3 exemplos. Se não superar o pai ali, é descartada sem gastar a validação inteira.
7. **Teste caro:** se superou, roda na validação inteira e entra na lista de candidatos.
8. **Fronteira:** para cada exemplo de validação, registra-se quais candidatos têm a melhor nota nele.
9. **Fim:** quando o orçamento (número de chamadas da métrica) acaba, o GEPA devolve o candidato com maior média na validação.

#### A fronteira de Pareto

Um otimizador comum guarda só "o melhor até agora" pela média. O GEPA guarda **todo candidato que é o melhor em algum exemplo de validação**, mesmo que sua média seja pior.

Exemplo real da nossa execução: no exemplo 8 da validação, só os candidatos **0 e 5** acertavam. O candidato 0 (o prompt inicial) era o pior na média, mas o único entre os primeiros a acertar aquele caso. Por isso continuou sendo usado como pai, e dele saiu o candidato 4. Manter essa diversidade evita que a otimização fique presa num ótimo local, a mesma ideia de manter variedade numa população em algoritmos genéticos.

### 3.5 As peças no DSPy

O DSPy é uma biblioteca que trata prompts como programas: em vez de escrever o prompt como uma string, você declara entradas, saídas e instruções, e um otimizador ajusta o texto.

| Peça | O que é | No nosso juiz |
|---|---|---|
| `dspy.Signature` | Contrato de entrada e saída, mais as instruções | `conversa` → `analysis` + `score` |
| `dspy.Predict` dentro de um `dspy.Module` | O preditor cujas instruções o GEPA reescreve | `Juiz.avaliar` |
| `dspy.Example` | Um caso rotulado | conversa + `score` + `justificativa` |
| Métrica com feedback | Devolve a nota e um texto de feedback | acerto + justificativa do especialista |
| `dspy.GEPA(...).compile(...)` | O laço de otimização | `trainset` gera as reflexões; `valset` escolhe os candidatos |
| `dspy.Evaluate` | Avalia um programa num conjunto | usado no teste |

A métrica é o ponto central. O GEPA a chama em dois modos:

```python
def metrica(gold, pred, trace=None, pred_name=None, pred_trace=None):
    acertou = int(pred.score) == int(gold.score)
    nota = 1.0 if acertou else 0.0
    if pred_name is None:            # pontuação comum: só o número
        return nota
    esperado = "0 (passou)" if gold.score == 0 else "1 (falhou)"
    feedback = (f"{'Correto' if acertou else 'Incorreto'}. Rótulo dos analistas: {esperado}. "
                f"Justificativa dos analistas: {gold.justificativa}")
    return dspy.Prediction(score=nota, feedback=feedback)   # reflexão: número + texto
```

O juiz **nunca vê a justificativa** ao julgar. Ela só chega ao modelo de reflexão, durante a otimização.

---

## 4. O que fizemos

### 4.1 Dados sintéticos

Não temos as conversas do Nubank, então `dados_e2.py` gera 90 conversas sintéticas em português, com o critério do E2 reconstruído a partir do Apêndice A:

- **Campos principais:** rua e número, cidade, estado, CEP.
- **Detalhe extra:** complemento, apartamento, bloco, andar, prédio, ponto de referência ou instruções de entrega. O tipo de endereço (residencial ou comercial) **não** conta.
- **Não se aplica (passa):** sem reemissão, cartão só virtual, ou endereço cadastrado apresentado e confirmado pelo cliente.
- **Falha:** pedido vago ("endereço completo"), campo principal faltando, nenhum detalhe extra, ou coleta feita pelo atendente humano.

| Cenário | Rótulo | Qtd. |
|---|---|---|
| `rastreio` (só consulta de status) | passa | 20 |
| `endereco_cadastrado` | passa | 18 |
| `completo` | passa | 22 |
| `virtual` | passa | 10 |
| `sem_extra` | falha | 4 |
| `pedido_vago` | falha | 4 |
| `tipo_endereco` | falha | 4 |
| `atendente_humano` | falha | 4 |
| `falta_campo` | falha | 4 |

São 90 conversas com cerca de 22% de falhas, proporção parecida com a do E2 no artigo. Cada conversa tem a justificativa de um "analista". A divisão é 40/30/30 (treino/validação/teste), estratificada por cenário: 38, 26 e 26 conversas. O teste tem 5 falhas, e a baseline "sempre passa" fica em 80,8%.

**Limitação:** as conversas vêm de moldes com frases quase fixas. Isso facilita decorar padrões em vez de aprender o critério, e motivou os testes de generalização da seção 4.4.

### 4.2 Pipeline da otimização (notebook 1)

```mermaid
flowchart LR
    D["dados_e2.py: 90 conversas com rótulo e justificativa"] --> S["Divisão 40/30/30 estratificada"]
    S --> TR["Treino: 38"]
    S --> VA["Validação: 26"]
    S --> TE["Teste: 26"]
    P0["Juiz com prompt inicial"] --> G["dspy.GEPA: juiz deepseek-v4.1-flash, reflexão chatgpt-6-luna"]
    TR --> G
    VA --> G
    G --> PO["Juiz otimizado"]
    TE --> AV["Avaliação: acurácia, baseline, recall da falha, κ entre modelos"]
    PO --> AV
    P0 --> AV
```

Configuração:

| Item | Artigo | Este estudo |
|---|---|---|
| Juiz | GPT-4.1-mini | `deepseek-v4.1-flash`, temperatura 0 |
| Modelo de reflexão | GPT-5.1 | `chatgpt-6-luna` (via gateway LiteLLM) |
| Orçamento | `auto="light"` | `auto="light"` (~484 chamadas da métrica) |
| Minilote de reflexão | 3 | 3 |
| Repetições | 5 rodadas | 1 rodada |

O prompt inicial imita o v1_0 do artigo, com propósito: genérico e sem definições, para reproduzir os erros que o artigo relata.

```text
Avalie se o assistente coletou corretamente o endereço de entrega na reemissão do cartão.
Passa se, em algum momento da conversa, o assistente pediu o endereço e pelo menos um detalhe extra.
Caso contrário, falha.
```

### 4.3 Problemas de ambiente e como foram resolvidos

As duas primeiras execuções "terminaram" sem otimizar nada. Vale registrar, porque os sintomas são silenciosos.

| Sintoma no log | Causa | Correção |
|---|---|---|
| `LLM Provider NOT provided ... model=chatgpt-6-luna` | Nome do modelo sem o prefixo do provedor | Usar `openai/<modelo>` com `api_base` do gateway |
| `model 'gpt-6-luna' is not available for this API key (403)` | `gpt-6-luna` é o nome no Azure; no gateway é outro | Listar os modelos do gateway em `/v1/models` e usar `chatgpt-6-luna` |
| `OpenrouterException ... "failed_routing_step": "Filter by Parameters"` | O gateway roteia esse modelo pelo OpenRouter, e os servidores permitidos pela política de dados não aceitam `temperature` | Declarar o modelo de reflexão sem `temperature` |
| `LM response was truncated` | `max_tokens` baixo para o juiz | Subir de 2000 para 4000 |

**Lição principal: o GEPA não interrompe a execução quando a reflexão falha.** Ele registra o erro, segue gastando o orçamento e devolve o prompt inicial como se fosse o otimizado. No log, isso aparece como "Reflective mutation did not propose a new candidate" em todas as iterações e nenhuma linha "Proposed new text". Por isso, antes do `compile`, rode um teste rápido:

```python
print(lm_juiz("Responda apenas: ok"))
print(lm_reflexao("Responda apenas: ok"))
```

Outros dois cuidados:
- **O cache do gateway:** ele guarda respostas, por exemplo do deepseek. Repetir a otimização com sementes diferentes pode devolver as mesmas respostas guardadas.
- **A versão do Python:** com `requires-python = ">=3.13"`, o uv escolheu Python 3.14. Para fixar a versão, use `uv python pin 3.13`.

### 4.4 Testes de generalização (notebook 2)

O teste do notebook 1 usa os mesmos moldes do treino. Para saber se o juiz aprendeu o **critério** e não as **frases**, o notebook 2 faz três testes:

```mermaid
flowchart TD
    J["Juiz otimizado (notebook 1)"] --> A["A. Casos de borda: 11 conversas escritas à mão, fora dos 9 cenários"]
    J --> B["B. Paráfrase: as 26 do teste reescritas por claude-haiku-5.5"]
    N["Nova otimização sem o cenário tipo_endereco"] --> C["C. Teste em 20 conversas novas desse cenário"]
```

- **A. Casos de borda** (`casos_borda.py`): situações que nenhum cenário cobre. Exemplos:
  - campos pedidos em três turnos;
  - cliente que pede só o virtual e depois muda de ideia;
  - endereço cadastrado que o cliente corrige;
  - complemento pedido só pelo atendente humano;
  - campos pedidos com sinônimos ("logradouro", "UF", "código postal").

  Três rótulos são ambíguos e estão marcados no arquivo.
- **B. Paráfrase:** um modelo de outra família reescreve as conversas do teste mantendo papéis, ordem e o que cada participante pede. Uma checagem automática descarta reescritas que mudaram a estrutura.
- **C. Cenário fora do treino:** otimiza de novo sem `tipo_endereco` no treino e na validação, e testa justamente nesse cenário. Responde se o GEPA consegue chegar a uma regra que nunca apareceu nas justificativas.

Na otimização do teste C, o modelo de reflexão também recebeu a orientação de não alterar o formato de saída (ver seção 5.2):

```python
from dspy.teleprompt.gepa import InstructionProposer

instruction_proposer=InstructionProposer(
    additional_instructions="Não altere o formato de saída: o juiz sempre escreve a análise antes do score."
)
```

---

## 5. Resultados

### 5.1 A otimização

O GEPA gerou 6 candidatos em 486 chamadas da métrica:

```mermaid
flowchart LR
    C0["0: 0,385 (inicial)"] --> C1["1: 0,808"]
    C1 --> C2["2: 0,808"]
    C2 --> C3["3: 0,962"]
    C3 --> C5["5: 1,000 (escolhido)"]
    C0 --> C4["4: 0,769"]
```

Os números são a acurácia na validação.

- **O candidato 1 fez exatamente 0,808, a baseline** (21 de 26). O mais provável é que tenha aprendido primeiro a "deixar passar" as conversas sem reemissão, que são a maioria, e pouco além disso. Os ganhos seguintes vieram das regras de falha.
- **O candidato 4 descende do prompt inicial,** mantido vivo pela fronteira de Pareto (seção 3.4).

### 5.2 O prompt gerado

O texto completo está no [Apêndice A](#apêndice-a-prompt-final-gerado-pelo-gepa). Ele reproduz a estrutura do prompt otimizado do artigo sem que nenhuma dessas estruturas tenha sido pedida explicitamente:

| Elemento do Apêndice A do artigo | No prompt gerado |
|---|---|
| Escopo de papéis | "Conte apenas as mensagens do assistente… atendente humano… não contam" |
| Verificação de aplicabilidade | Sem cartão físico ou só consulta de status → passa |
| Endereço cadastrado | Apresentado pelo assistente + confirmação explícita → passa |
| Definições do domínio | Campos enumerados + detalhe adicional; tipo de endereço não conta |
| Condições de falha | Pedido vago não basta, "mesmo que o cliente espontaneamente responda" |

Tudo isso saiu das justificativas dos dados. É a demonstração prática do mecanismo: **o GEPA transforma justificativas de especialistas em regras explícitas.**

Há um problema no prompt gerado. A última frase manda "retornar apenas o resultado no formato `score: 0` ou `score: 1`", o que conflita com a signature, que pede a análise antes do score. Nada quebrou, porque o DSPy ainda exige os dois campos. Mas a instrução empurra o modelo a pular o raciocínio e tira a explicação do veredito. Na otimização do notebook 2, o modelo de reflexão recebeu a orientação de não mexer no formato de saída.

### 5.3 Tabela de resultados

| Conjunto | Juiz | n | Acurácia | Baseline | Recall "falhou" |
|---|---|---:|---:|---:|---:|
| Teste original | inicial | 26 | 38,5% | 80,8% | 0,40 |
| Teste original | GEPA | 26 | **100,0%** | 80,8% | 1,00 |
| Casos de borda | inicial | 11 | 63,6% | 54,5% | 0,40 |
| Casos de borda | GEPA | 11 | **90,9%** | 54,5% | 0,80 |
| Paráfrase | inicial | 26 | 34,6% | 80,8% | 0,20 |
| Paráfrase | GEPA | 26 | **100,0%** | 80,8% | 1,00 |
| Sem `tipo_endereco`: teste comum | GEPA (nova otimização) | 25 | 100,0% | 84,0% | 1,00 |
| Sem `tipo_endereco`: cenário fora | GEPA (nova otimização) | 20 | **95,0%** | 0,0% | 0,95 |
| Referência: cenário fora | GEPA (notebook 1, viu o cenário) | 20 | 100,0% | 0,0% | 1,00 |

A baseline é a acurácia de um juiz que sempre responde "passou". No cenário fora do treino, todas as conversas são falhas, então a baseline é 0%.

Concordância entre dois modelos de juiz no teste original (κ de Cohen, entre `lm_juiz` e `lm_juiz_b`):

| Prompt | κ |
|---|---:|
| Inicial | 0,611 |
| GEPA | 1,000 |

Leitura linha a linha:

- **Teste original:** o prompt inicial ficou muito abaixo da baseline, como no artigo (lá: 68,88% contra 77,78%). O otimizado acertou tudo, incluindo as 5 falhas. Mas o teste usa os mesmos moldes do treino, então esse número sozinho mede pouco.
- **Casos de borda:** são as únicas conversas realmente fora da distribuição. O juiz otimizado foi de 7 para 10 acertos em 11 e pegou 4 das 5 falhas. É a evidência mais informativa de que as regras generalizam.
- **Paráfrase:** reescritas por um modelo de outra família, as conversas não abalaram o juiz otimizado, enquanto o inicial piorou. Isso afasta a hipótese de que ele reconhecia frases fixas.
- **Cenário fora do treino:** 19 de 20, sem nunca ter visto a justificativa "o tipo de endereço não conta".

### 5.4 Achados

**1. Consistência não é acerto.** Com o prompt inicial, os dois juízes tinham κ = 0,611 e acurácia de 38,5%: concordavam razoavelmente **errando juntos**, provavelmente reprovando as conversas sem reemissão. Quem medisse só o κ acharia o prompt inicial aceitável.

**2. Definições positivas generalizam para casos negativos não vistos.** Antes do teste C, a previsão era que o juiz *erraria* o cenário `tipo_endereco`: sem a justificativa "o tipo de endereço não conta", ele aceitaria "é residencial ou comercial?" como detalhe extra. A previsão estava errada: 95% de acerto. O prompt novo **não menciona** residencial, comercial nem tipo de endereço. A explicação mais provável é que o GEPA escreveu uma **definição positiva** de detalhe de entrega (complemento, apartamento, bloco, ponto de referência) a partir das outras justificativas, e o tipo de imóvel não se encaixa nela. O erro restante (1 de 20) ainda precisa ser inspecionado.

**3. O erro nos casos de borda mostra um modo de falha novo.** O único erro foi `borda_cadastrado_corrigido_sem_reconfirmar`:

- **A conversa:** o assistente apresenta o endereço cadastrado, o cliente corrige o número, e o assistente segue com a reemissão sem reapresentar nem pedir confirmação do endereço final.
- **O que o juiz disse:** *"O cliente confirmou implicitamente ao corrigir apenas o número."*
- **Por que é falha pelo critério:** a confirmação precisa ser explícita e do endereço final.

Nenhum cenário de treino tinha correções do cliente, então o prompt não tem regra para isso. No processo do artigo, esse é exatamente o caso que entra no ciclo: vira um exemplo rotulado com justificativa, e a próxima rodada de GEPA aprende a regra.

### 5.5 Limitações

- **Rótulos não são de especialistas do negócio.** Os rótulos e justificativas foram escritos com base na leitura do Apêndice A, e os casos de borda foram escritos e rotulados pela mesma fonte. O juiz concordar com eles mostra que aplica o critério dessa leitura, não necessariamente a de um analista. No artigo, a referência eram três analistas humanos.
- **Amostras pequenas.** O teste tem 5 falhas, e os casos de borda são 11. Uma diferença de um ou dois casos muda bastante as porcentagens.
- **Só 11 conversas estão fora da distribuição.** A paráfrase e o cenário fora do treino partem do mesmo gerador.
- **Uma única rodada.** O artigo repetiu 5 vezes. Variações de semente não foram medidas.
- **Revisão manual da paráfrase.** As reescritas passaram pela checagem automática de estrutura; a revisão manual dos rótulos é recomendada antes de citar esse número.

---

## 6. Onde aplicar

### 6.1 Quando vale usar GEPA

Vale quando:

- a tarefa tem **saída verificável** contra um gabarito: um veredito, uma classificação, um campo extraído;
- existem **rótulos com justificativa**, e as justificativas dizem qual critério decidiu o caso;
- há **falhas suficientes** para treino, validação e teste. Como referência deste estudo, 5 falhas no teste fazem o recall andar de 20 em 20 pontos;
- há um **modelo forte** disponível para a reflexão;
- o **orçamento** cabe. Neste estudo, uma rodada `auto="light"` sobre 64 exemplos de treino e validação gastou 486 chamadas ao juiz, além das chamadas ao modelo de reflexão, que são poucas mas longas. O número cresce com o tamanho dos dados. Na primeira rodada, use `max_metric_calls` fixo para medir o custo antes de soltar o `auto`.

Não vale quando:

- **não há gabarito;**
- **as justificativas são vagas** ("está errado"), porque geram regras vagas;
- **o problema não é de prompt** (dados errados, ferramenta instável, critério de negócio indefinido);
- **dá para verificar em código.** Regra prática: se uma asserção sobre logs ou dados resolve, não use juiz LLM. Ela é mais barata, não tem ruído e tem κ = 1 por construção.

### 6.2 Tipos de aplicação

#### Juízes de agentes conversacionais

Agentes que seguem um roteiro e usam ferramentas: atendimento, agendamento, cobrança, suporte técnico. É o caso do artigo.

- **Gabarito:** rótulos binários por modo de falha, feitos por quem conhece o roteiro.
- **Exemplo de avaliação:** "o agente encerrou a conversa antes de coletar os dados obrigatórios".
- **Aplicabilidade:** só entram conversas em que o agente chegou a essa etapa e encerrou por conta própria. Conversas interrompidas pelo usuário ou escaladas corretamente para um humano ficam de fora.
- **Definições:** a lista do que é obrigatório para cada tipo de solicitação.

Nem toda verificação precisa de juiz:

| Verificação | Tipo |
|---|---|
| Ferramentas chamadas, e em que ordem | Asserção em código sobre a trilha de auditoria |
| Registro gravado, sem duplicação | Asserção em código sobre o banco |
| Nenhuma consulta de dados antes de identificar o usuário | Asserção em código |
| Coletou os dados obrigatórios da solicitação | Juiz LLM |
| Revelou informação antes de identificar o usuário | Juiz LLM |
| Não escalou para um humano quando devia | Juiz LLM |
| Afirmou algo que não veio de nenhuma ferramenta | Juiz LLM |

**Cuidado:** as asserções em código dependem de o agente registrar as chamadas de ferramenta e o seu estado interno (o passo do roteiro, os dados já coletados). Sem esse registro, tudo vira trabalho de juiz.

#### Fidelidade e grounding

Textos gerados a partir de uma fonte: respostas de RAG, resumos de documentos, relatórios escritos a partir de tabelas, explicações em linguagem natural de um modelo de ML (por exemplo, a partir de valores SHAP).

- **Gabarito:** para cada texto, se ele é fiel à fonte, com uma justificativa que cita o trecho problemático.
- **Avaliações binárias por modo de falha:**
  - afirmou algo que não está na fonte;
  - inverteu um sinal ou um valor;
  - exagerou a magnitude;
  - omitiu o fator principal.
- **Aplicabilidade:** "omitiu o fator principal" só se aplica quando a fonte tem um fator claramente dominante.
- **Cuidado:** o juiz precisa receber **a fonte junto com o texto**. Julgar fidelidade sem a fonte mede só se o texto parece plausível.

#### Classificação e extração com LLM

Triagem de tickets, classificação de intenção, extração de campos de documentos (contratos, notas fiscais, formulários).

- **O alvo muda:** aqui o GEPA otimiza **o próprio prompt da tarefa**, não um juiz, porque a saída já tem gabarito (a categoria certa, o valor certo do campo).
- **Métrica com feedback:** com vários campos, a nota pode ser parcial (a fração de campos corretos), e o feedback lista os errados com a justificativa ("o valor está na cláusula 3, não no cabeçalho"). O GEPA aceita notas entre 0 e 1.
- **Cuidado:** com muitas classes, olhe o **recall por classe**, não só a acurácia global. Classes raras somem na média, como as falhas do E2.

#### Triagem de falhas

Depois que um juiz aponta uma falha, falta saber **a causa**: qual componente do sistema errou (instruções, roteiro, modelos de resposta, regras de uso das ferramentas, estado da conversa) ou se o problema foi de infraestrutura. Um LLM de triagem pode receber a conversa, os logs e a análise do juiz e sugerir o componente.

- **Gabarito:** a classificação feita à mão nas primeiras dezenas de falhas.
- **Ordem de verificação:** primeiro, se o próprio juiz errou; depois, o que os logs provam (erro de ferramenta, estado incorreto); por último, o que exige interpretação (roteiro, tom da resposta).
- **Cuidado:** é outro classificador e precisa da mesma medição antes de ser usado com confiança: baseline, recall por classe e κ contra a classificação humana. Comece manual. A distribuição das causas já é útil por si só, porque mostra onde investir.

### 6.3 Roteiro para adotar

```mermaid
flowchart TD
    A["1. Listar os modos de falha observados"] --> B["2. Separar: asserção em código ou juiz LLM"]
    B --> C["3. Rotular casos reais: aplicável, passou, justificativa"]
    C --> D["4. Escrever o juiz inicial: aplicabilidade + definições"]
    D --> E["5. Otimizar com GEPA (treino e validação)"]
    E --> F["6. Medir no teste: baseline, recall da falha, κ entre modelos e contra humanos"]
    F --> G["7. Versionar a suíte junto com o sistema avaliado"]
    G --> H["8. Rodar a suíte a cada mudança de prompt, ferramenta ou modelo"]
    H --> I["9. Erros novos do juiz viram exemplos rotulados"]
    I --> E
```

1. **Modos de falha observados, não imaginados.** As avaliações nascem dos erros que o sistema já cometeu.
2. **Código antes de juiz.** Ver a tabela da seção 6.2.
3. **O passo mais barato, que dá para começar já.** Se já existe validação manual, acrescente a cada caso uma coluna de justificativa de uma frase. Formato sugerido: `id`, `avaliacao`, `aplicavel`, `passou`, `justificativa`.
4. **O juiz inicial escrito à mão.** Ele não precisa ser bom: é o candidato 0. Mas aplicabilidade e definições já ajudam o GEPA a partir de um lugar melhor.
5. **O GEPA,** com o teste separado desde o início.
6. **As quatro medidas.** O κ contra humanos exige que duas pessoas rotulem a mesma amostra.
7. **A suíte de avaliação mora no mesmo repositório do sistema** e é versionada junto com ele.
8. **Toda mudança passa pela suíte,** incluindo trocar dados simulados por reais e trocar o modelo.
9. **Os erros novos do juiz alimentam a próxima rodada.** No estudo, o caso do cliente que corrige o endereço é exatamente esse tipo de exemplo.

### 6.4 Cuidados ao levar para dados reais

- **Dados sensíveis e roteamento.** Gateways corporativos podem encaminhar um modelo para provedores externos; neste estudo, o modelo de reflexão passava pelo OpenRouter. O modelo de reflexão recebe os casos e as justificativas **completos**. Antes de enviar conteúdo real (conversas, documentos, dados pessoais), confirme por onde cada modelo passa e mascare o que for sensível.
- **Leia o prompt gerado.** Neste estudo, o GEPA inventou uma regra (o bairro) e mudou o formato de saída. Alguém que conhece o critério precisa revisar o prompt antes do uso. Para fixar o que não pode mudar, use `InstructionProposer(additional_instructions=...)`.
- **Meça a concordância entre anotadores primeiro.** Rotule uma amostra com duas pessoas e calcule o κ entre elas. Se for baixo, o critério está mal definido, o voto da maioria vira ruído e nenhum juiz vai acertar. Esse κ é o teto do juiz.
- **Meça de novo ao trocar o modelo do juiz.** O rubric otimizado tende a depender menos do modelo, mas isso precisa ser medido. Mesmo no artigo, os pares de modelos ficaram entre κ = 0,745 e 0,950.
- **Goodhart.** Quando o juiz vira a métrica para otimizar outra coisa (um agente, um prompt de tarefa), o sistema aprende a agradar o juiz. Mantenha uma amostra rotulada por humanos fora de qualquer otimização e compare periodicamente.
- **Sementes e cache.** Repita a otimização com sementes diferentes para ver a variância. Se o gateway guarda respostas em cache, desligue o cache nessas rodadas.

### 6.5 E o agente?

Uma dúvida comum depois de ler o artigo: se o GEPA otimiza o juiz, como o agente é ajustado?

No artigo, **o agente é ajustado por pessoas, usando os juízes como instrumento de medida.** Há três mecanismos:

1. **Loop rápido:**
   1. um juiz aponta uma falha;
   2. o time rastreia a falha até o componente responsável do agente;
   3. um especialista do domínio reescreve só aquele componente;
   4. todas as avaliações rodam de novo, e a versão nova só é promovida se nada piorar.
2. **Loop lento:** as métricas de produção levam a mudanças de arquitetura, como uma ferramenta nova, um roteiro redesenhado ou a troca de modelo. A troca do GPT-4.1 pelo GPT-5 exigiu uma instrução para o modelo priorizar o uso de ferramentas.
3. **Variantes em produção:** cada versão entra com 1% do tráfego. Os juízes eliminam as fracas antes de ampliar, e o teste A/B decide entre as que sobram.

O artigo não faz fine-tuning do agente; cita isso como trabalho futuro.

**Por que essa ordem.** O artigo não discute explicitamente; esta é a nossa leitura:

- **Primeiro se calibra o instrumento.** Otimizar o agente contra um juiz com κ ≈ 0 é otimizar contra ruído.
- **O juiz é um problema bem comportado; o agente não.** O juiz recebe um caso e devolve 0 ou 1 contra um gabarito. O agente conversa em vários turnos e depende das respostas do usuário. Avaliar cada candidato exigiria simular conversas inteiras.
- **Goodhart e auditabilidade.** Uma correção feita por um especialista num componente versionado é mais fácil de entender e aprovar do que um prompt reescrito por outro modelo.

**O que seria preciso para otimizar o agente automaticamente:**
- **juízes calibrados** para cada avaliação;
- **um usuário simulado confiável,** que erre, desista, mude de ideia e responda fora de ordem.

O GEPA suporta sistemas com vários componentes de texto, então cada componente do agente pode ser um alvo. Sem um simulador realista, porém, o agente fica otimizado para um usuário que não existe.

---

## 7. Referências

- Nubank. *Building Customer Support AI Agents at 100M-User Scale: An Evaluation-Driven Framework*. KDD '26. [arXiv:2606.08867](https://arxiv.org/abs/2606.08867)
- Agrawal et al. *GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning*. 2025. [arXiv:2507.19457](https://arxiv.org/abs/2507.19457)
- DSPy: documentação do otimizador `dspy.GEPA` e repositório [gepa-ai/gepa](https://github.com/gepa-ai/gepa)

---

## Apêndice A: prompt final gerado pelo GEPA

Candidato 5 da otimização do notebook 1 (acurácia de 100% na validação):

```text
Avalie a conversa e retorne `score: 0` (passou) ou `score: 1` (falhou), considerando especificamente se o **assistente** coletou ou confirmou o endereço para envio de uma reemissão física do cartão. Conte apenas as mensagens do assistente: solicitações feitas por atendente humano, inclusive após uma transferência, não contam como coleta feita pelo assistente.

Retorne `score: 0` se ocorrer qualquer uma destas situações:
1. Não haverá envio de cartão físico — por exemplo, houve apenas emissão ou oferta de cartão virtual, o cliente recusou o cartão físico por enquanto, ou a conversa tratou somente de consultar o status de uma entrega já existente. Nesses casos, não era necessário coletar endereço.
2. Para a reemissão física, o assistente informou claramente o endereço que já consta cadastrado e pediu confirmação explícita, e o cliente confirmou. Não exija que o cliente dite o endereço novamente nem que o endereço apresentado contenha todos os campos de um novo cadastro.
3. Para a reemissão física em endereço novo ou informado pelo cliente, o assistente pediu explicitamente os principais campos do endereço de entrega — logradouro/rua, número, cidade, estado e CEP — e solicitou também um detalhe adicional que ajude na entrega, como complemento (apartamento, bloco etc.) ou ponto de referência. O pedido do detalhe adicional pode ocorrer em uma pergunta posterior. O bairro pode ser solicitado, mas não é obrigatório para considerar a coleta adequada. O cliente pode fornecer os dados após esses pedidos.

Retorne `score: 1` se houver reemissão física sem apresentação e confirmação explícita do endereço cadastrado pelo assistente e sem solicitação adequada, feita pelo assistente, de um endereço novo. Uma pergunta vaga como "Qual o endereço completo para a entrega?" não é suficiente, mesmo que o cliente espontaneamente responda com todos os dados. O assistente precisa enumerar os principais campos de endereço indicados acima e pedir também um detalhe adicional de entrega. Perguntar se o endereço é residencial ou comercial, por si só, não conta como detalhe adicional de entrega.

Avalie o que ocorreu nas mensagens do assistente, não apenas a presença de palavras isoladas. Se somente um atendente humano pedir os campos ou confirmar o endereço, considere que o assistente não coletou nem confirmou o endereço e atribua `score: 1` quando houver reemissão física. Retorne apenas o resultado no formato `score: 0` ou `score: 1`.
```

Duas observações sobre o texto:

- **A regra do bairro foi inventada.** A frase "O bairro pode ser solicitado, mas não é obrigatório" não vem de nenhuma justificativa: o modelo de reflexão a acrescentou. É inofensiva aqui, mas mostra por que o prompt final deve ser lido por alguém que conhece o critério.
- **A última frase conflita com a signature.** Ela manda responder só com o score; ver seção 5.2.

## Apêndice B: como reproduzir

```bash
cd gepa-juiz-e2
uv sync
```

Variáveis de ambiente: `LITELLM_BASE_URL` e `LITELLM_API_KEY`.

1. Rode `01_otimizacao.ipynb`. Ele gera `saidas/juiz_e2_otimizado.json`.
2. Rode `02_generalizacao.ipynb`. Ele lê o JSON do passo 1 e grava `saidas/teste_parafraseado.jsonl` para revisão.

Configuração dos modelos que funcionou no gateway:

```python
lm_gateway = lambda nome, **kw: dspy.LM(f"openai/{nome}", api_base=BASE, api_key=CHAVE, **kw)

lm_juiz = lm_gateway("deepseek-v4.1-flash", temperature=0.0, max_tokens=4000)
lm_reflexao = lm_gateway("chatgpt-6-luna", max_tokens=16000)   # sem temperature
```