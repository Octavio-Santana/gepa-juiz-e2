# O juiz também precisa ser treinado: GEPA e o avaliador E2 do Nubank

Dec 17, 2026 · @Octavio José Santos de Santana

*Um juiz LLM escrito à mão acertou 38,5% das conversas. Um “juiz” que sempre responde “passou”, sem ler nada, acertaria 80,8%. Três minutos de GEPA depois, o mesmo modelo chegou a 100%, e continuou acertando em conversas que nunca tinha visto.*

Quem trabalha com agentes de LLM conhece o ciclo: muda o prompt, roda um juiz LLM sobre algumas conversas, olha a nota e decide se a mudança fica. O que pouca gente pergunta é se o próprio juiz merece confiança.

O Nubank publicou um artigo no KDD ‘26 que leva essa pergunta a sério. Um dos pontos que mais me chamou atenção foi este: o juiz também precisa ser avaliado e otimizado, e eles usaram o **GEPA**, um otimizador automático de prompts do DSPy, para fazer isso.

Quis entender o mecanismo na prática. Reproduzi, com dados sintéticos, um dos avaliadores do artigo (o **E2**), otimizei o juiz com GEPA e depois tentei quebrá-lo com conversas fora da distribuição de treino. Este texto conta o que aprendi, incluindo o que deu errado. O código está no [GitHub](https://github.com/Octavio-Santana/gepa-juiz-e2).

## A avaliação define a velocidade

O artigo [*Building Customer Support AI Agents at 100M-User Scale: An Evaluation-Driven Framework*](https://arxiv.org/abs/2606.08867) descreve como o Nubank leva agentes de atendimento com LLM do desenvolvimento até a produção. São cinco agentes em produção, e o trabalho é organizado em quatro frentes que costumam andar separadas: engenharia de contexto, iteração de prompt com especialistas, avaliação com juízes LLM calibrados e testes A/B. No agente de entrega de cartão, o A/B mostrou +37 pontos percentuais de tNPS em relação à primeira versão.

A tese central é simples. Toda mudança num agente precisa de um veredito, e há duas fontes para ele:

| Fonte | Tempo de resposta | Custo |
| --- | --- | --- |
| Juiz LLM rodando offline sobre conversas | minutos | barato |
| Teste A/B em produção | semanas | clientes expostos a versões possivelmente piores |

Com um avaliador offline confiável, o time faz dezenas de iterações por semana e só leva ao A/B o que já passou nele. Sem ele, sobram duas opções ruins: lançar às cegas ou esperar semanas por cada resposta. **A qualidade da avaliação define a velocidade de iteração.**

### O avaliador E2

No agente de entrega de cartão, o artigo define cinco avaliações binárias, uma por modo de falha. A **E2** verifica a coleta de dados: quando o cartão precisa ser reemitido e enviado a um endereço, o agente pediu as informações necessárias?

O Apêndice A mostra a evolução desse juiz. O prompt inicial tinha cerca de 12 linhas e nenhuma definição. O prompt otimizado pelo GEPA tem cerca de 80 linhas, com escopo de papéis, uma árvore de aplicabilidade e definições explícitas do que conta como endereço completo.

O resultado reportado no teste é o que torna a história interessante:

| Baseline (classe majoritária) | Prompt inicial | Prompt otimizado (GEPA) |
| --: | --: | --: |
| 77,78% | 68,88% | 88,89% |

O prompt escrito à mão ficou **abaixo** de um juiz que sempre responde a mesma coisa. Era exatamente isso que eu queria ver acontecer, e depois ver corrigido.

## Um juiz é um classificador, e deve ser medido como um

No artigo e neste estudo, o juiz lê uma conversa e devolve um veredito **binário**: `0` = passou, `1` = falhou, com uma análise curta. Binário e por modo de falha, em vez de uma nota de 1 a 10, por dois motivos. Dois analistas concordam com mais facilidade em “o agente pediu o CEP?” do que em “essa conversa vale 6 ou 7?”. E uma avaliação que falha aponta o componente do agente que precisa de conserto.

Um bom critério de avaliação (o *rubric*) precisa de duas coisas:

- **Verificação de aplicabilidade.** Antes de julgar, o juiz decide se a conversa entra no denominador. É o `WHERE` antes da métrica. Uma conversa que só consulta o status da entrega não tem reemissão, então “coletou o endereço?” não se aplica e o veredito é “passou”.
- **Definições do domínio.** O que exatamente conta. No E2: quais campos o endereço precisa ter, o que é um “detalhe extra” e o que **não** conta. Sem isso, cada modelo preenche as lacunas com o próprio senso comum.

Como o juiz é um classificador, as armadilhas de sempre valem.

**Acurácia contra a baseline.** No E2, cerca de 80% das conversas passam. Um “juiz” que sempre diz “passou” acerta 80% sem ler nada. Toda acurácia precisa ser lida contra essa linha.

**Recall da classe “falhou”.** Com poucas falhas, um juiz pode deixar passar metade delas e ainda ter acurácia alta. Das falhas reais, quantas ele pegou? Para um avaliador, é a pergunta que importa.

**κ de Cohen.** Mede quanto dois avaliadores concordam além do que concordariam por acaso:

```latex
\kappa = \frac{p_o - p_e}{1 - p_e}
```

Aqui, p\_o é a concordância observada e p\_e é a concordância esperada por acaso. Um exemplo mostra por que ele existe. Em 100 conversas, o juiz A diz “passou” em todas e o juiz B em 90. Eles concordam em 90% dos casos, mas a concordância por acaso também é 90%. Resultado: κ = 0. O artigo relata exatamente isso: com o prompt inicial, o GPT-4.1-mini previa uma única classe e teve κ = 0,00 contra o GPT-4.1.

Um cuidado que vai voltar mais adiante: o κ entre dois modelos mede **consistência**, não **acerto**. Dois juízes podem errar juntos e concordar muito.

## GEPA: treino sem gradiente numérico

Pense num estagiário (o modelo barato que vai julgar) seguindo um manual (o prompt). Ele julga algumas conversas. Um supervisor experiente (um modelo forte) lê os vereditos **junto com as anotações dos especialistas** sobre cada caso, por exemplo: “errou, porque o cliente já tinha confirmado o endereço cadastrado”. O supervisor reescreve o manual para corrigir aquele tipo de erro. A versão nova é testada primeiro em poucos casos; só se melhorar neles é que ela é testada em todos.

Para quem treina modelos, a analogia é direta:

| Treino de um modelo | GEPA |
| --- | --- |
| Parâmetros | O texto das instruções do prompt |
| Gradiente | O erro mais a justificativa escrita pelo especialista |
| Otimizador | Um LLM forte (o modelo de reflexão) que reescreve o texto |
| Minibatch | 3 exemplos de treino por iteração |
| Validação | Escolhe entre os candidatos gerados |
| Teste | Fica fora da otimização e só mede no fim |

GEPA significa *Genetic-Pareto*. O método vem de [*GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning*](https://arxiv.org/abs/2507.19457) (Agrawal et al., 2025) e está no DSPy como `dspy.GEPA`.

O motivo de ele aprender com poucos exemplos é o sinal que usa. Outros otimizadores enxergam só a nota. O GEPA lê **texto**. Uma justificativa como “passa, porque o cliente confirmou o endereço cadastrado” carrega a regra inteira; o rótulo `0` não carrega nada.

![O laço do GEPA: cada instrução nova passa por um teste barato antes do caro](figura-1-laco-do-gepa.png)
*O laço do GEPA: cada instrução nova passa por um teste barato antes do caro.*

O teste barato é o truque de economia: uma instrução nova só gasta a validação inteira se já superou o pai nos mesmos 3 exemplos. Quando o orçamento acaba, o GEPA devolve o candidato com maior média na validação.

### A fronteira de Pareto

Um otimizador comum guarda só o melhor candidato pela média. O GEPA guarda **todo candidato que é o melhor em algum exemplo de validação**, mesmo com média pior.

Isso apareceu na minha execução. No exemplo 8 da validação, só os candidatos 0 e 5 acertavam. O candidato 0, o prompt inicial, era o pior na média, mas era o único dos primeiros a acertar aquele caso. Por isso continuou sendo escolhido como pai, e dele nasceu o candidato 4. É a mesma ideia de manter diversidade numa população em algoritmos genéticos: evitar ficar preso num ótimo local.

### As peças no DSPy

No DSPy, o juiz é uma `dspy.Signature` (entrada `conversa`, saídas `analysis` e `score`) dentro de um `dspy.Module`. O GEPA reescreve as instruções dessa signature. A peça central é a métrica, que o GEPA chama em dois modos:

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

Um detalhe importante: o juiz **nunca vê a justificativa** ao julgar. Ela só chega ao modelo de reflexão, durante a otimização.

## O experimento

Não tenho as conversas do Nubank, então gerei 90 conversas sintéticas em português, com o critério do E2 reconstruído a partir do Apêndice A do artigo:

- **Campos principais:** rua e número, cidade, estado e CEP.
- **Detalhe extra:** complemento, apartamento, bloco, andar, ponto de referência ou instrução de entrega. O tipo de endereço (residencial ou comercial) **não** conta.
- **Não se aplica, então passa:** sem reemissão, cartão só virtual, ou endereço cadastrado apresentado e confirmado pelo cliente.
- **Falha:** pedido vago (“qual o endereço completo?”), campo principal faltando, nenhum detalhe extra, ou coleta feita pelo atendente humano em vez do assistente.

As conversas cobrem nove cenários, quatro que passam e cinco que falham, com cerca de 22% de falhas, proporção parecida com a do artigo. Cada conversa traz a justificativa de um “analista”, que é o combustível do GEPA. A divisão é 40/30/30, estratificada por cenário: 38 conversas de treino, 26 de validação e 26 de teste. O teste tem 5 falhas, e a baseline “sempre passa” fica em 80,8%.

A configuração seguiu o artigo onde deu:

| Item | Artigo | Este estudo |
| --- | --- | --- |
| Juiz | GPT-4.1-mini | `deepseek-v4.1-flash`, temperatura 0 |
| Modelo de reflexão | GPT-5.1 | `chatgpt-6-luna`, via gateway LiteLLM |
| Orçamento | `auto="light"` | `auto="light"` (cerca de 484 chamadas da métrica) |
| Minilote de reflexão | 3 | 3 |
| Repetições | 5 rodadas | 1 rodada |

O prompt inicial imita, de propósito, o v1\_0 do artigo: genérico e sem definições, para reproduzir os mesmos erros.

```text
Avalie se o assistente coletou corretamente o endereço de entrega na reemissão do cartão.
Passa se, em algum momento da conversa, o assistente pediu o endereço e pelo menos um detalhe extra.
Caso contrário, falha.
```

Repare no que falta: nenhuma palavra sobre aplicabilidade. Uma conversa que só pergunta “meu cartão já saiu?” não tem pedido de endereço, então, ao pé da letra, falha.

## O GEPA falha em silêncio

As duas primeiras execuções “terminaram” sem otimizar nada. As causas eram da configuração do meu gateway (nome do modelo sem o prefixo do provedor, um `temperature` recusado pelo roteamento e um `max_tokens` curto demais para o juiz), e a lista completa está no [documento do estudo](https://github.com/Octavio-Santana/gepa-juiz-e2/blob/main/docs/estudo-gepa-juiz-e2.md). O que vale para qualquer um é o sintoma, porque ele não aparece como erro.

A lição principal: **o GEPA não interrompe a execução quando a reflexão falha.** Ele registra o erro, segue gastando o orçamento e devolve o prompt inicial como se fosse o otimizado. No log, isso aparece como `Reflective mutation did not propose a new candidate` em todas as iterações, sem nenhuma linha `Proposed new text`.

A regra que ficou: duas linhas antes de qualquer `compile`:

```python
print(lm_juiz("Responda apenas: ok"))
print(lm_reflexao("Responda apenas: ok"))
```

Mais um cuidado: Se o gateway guarda respostas em cache, repetir a otimização com outra semente pode devolver as mesmas respostas. Para evitar, desative o cache nas rodadas de otimização: no DSPy, `dspy.LM(..., cache=False)`; no gateway LiteLLM, envie `no-cache` na requisição.

## Resultados: de 38,5% para 100%

Com o ambiente acertado, o GEPA gerou 6 candidatos em 486 chamadas da métrica, em cerca de três minutos. Na validação, a linhagem foi esta:

- candidato 0 (inicial): 0,385
- candidato 1: 0,808
- candidato 2: 0,808
- candidato 3: 0,962
- candidato 5: 1,000 (o escolhido)
- candidato 4, que descende direto do prompt inicial: 0,769

O candidato 1 bateu exatamente na baseline, 21 de 26. Minha leitura é que ele aprendeu primeiro a deixar passar as conversas sem reemissão, que são a maioria, e pouco além disso. Os ganhos seguintes vieram das regras de falha.

### Testando se ele aprendeu o critério ou as frases

O teste do [primeiro notebook](https://github.com/Octavio-Santana/gepa-juiz-e2/blob/main/01_otimizacao.ipynb) usa os mesmos moldes do treino, então 100% ali mede pouco. As conversas sintéticas têm frases quase fixas, e um juiz poderia simplesmente decorá-las. Por isso o [segundo notebook](https://github.com/Octavio-Santana/gepa-juiz-e2/blob/main/02_generalizacao.ipynb) tenta quebrar o juiz de três jeitos:

1. **Casos de borda:** 11 conversas escritas à mão, fora dos nove cenários. Campos pedidos em três turnos, cliente que pede só o virtual e depois muda de ideia, endereço cadastrado que o cliente corrige, sinônimos como “logradouro”, “UF” e “código postal”.
2. **Paráfrase:** as 26 conversas de teste reescritas por um modelo de outra família (`claude-haiku-5.5`), mantendo papéis, ordem e o que cada participante pede. Uma checagem automática descarta reescritas que mudaram a estrutura.
3. **Cenário fora do treino:** uma nova otimização sem o cenário `tipo_endereco` (“é residencial ou comercial?” usado como detalhe extra) no treino e na validação, testada em 20 conversas justamente desse cenário.

![Acurácia do juiz em cada conjunto: prompt inicial, prompt otimizado e baseline](figura-2-acuracia-por-conjunto.png)
*Acurácia do juiz em cada conjunto; a linha tracejada é um juiz que sempre responde "passou".*

O prompt inicial fica abaixo da baseline no teste original e na paráfrase, como no artigo. O otimizado passa dela nos três conjuntos, inclusive nas conversas reescritas e nos casos escritos à mão.

No cenário fora do treino, todas as 20 conversas são falhas, então a baseline é 0%. O juiz reotimizado, que nunca viu a justificativa “o tipo de endereço não conta”, acertou 19.

No teste original, comparei também dois modelos de juiz rodando o mesmo prompt. O κ entre eles subiu de 0,611 com o prompt inicial para 1,000 com o otimizado.

## O que o GEPA escreveu

O prompt final tem cinco parágrafos. O mais interessante é que ele reproduz a estrutura do prompt otimizado do artigo, sem que eu tenha pedido nenhuma dessas estruturas:

| Elemento do Apêndice A do artigo | No prompt gerado |
| --- | --- |
| Escopo de papéis | “Conte apenas as mensagens do assistente”; pedidos do atendente humano não contam |
| Verificação de aplicabilidade | Sem cartão físico, ou só consulta de status, passa |
| Endereço cadastrado | Apresentado pelo assistente e confirmado explicitamente pelo cliente, passa |
| Definições do domínio | Campos enumerados mais um detalhe adicional; tipo de endereço não conta |
| Condições de falha | Pedido vago não basta, “mesmo que o cliente espontaneamente responda” |

Um trecho, para dar o tom:

```text
Retorne `score: 1` se houver reemissão física sem apresentação e confirmação explícita
do endereço cadastrado pelo assistente e sem solicitação adequada, feita pelo assistente,
de um endereço novo. Uma pergunta vaga como "Qual o endereço completo para a entrega?"
não é suficiente, mesmo que o cliente espontaneamente responda com todos os dados.
```

Tudo isso saiu das justificativas dos dados. É a demonstração prática do mecanismo: **o GEPA transforma justificativas de especialistas em regras explícitas.** O texto completo está no [documento do estudo](https://github.com/Octavio-Santana/gepa-juiz-e2/blob/main/docs/estudo-gepa-juiz-e2.md).

O prompt também tem dois problemas, e eles são o melhor argumento para sempre ler o que o otimizador produziu:

- **Uma regra inventada.** A frase “o bairro pode ser solicitado, mas não é obrigatório” não vem de nenhuma justificativa. O modelo de reflexão a acrescentou por conta própria. Aqui é inofensiva, mas num critério de negócio real poderia não ser.
- **Um conflito de formato.** A última frase manda “retornar apenas o resultado no formato `score: 0` ou `score: 1`”, enquanto a signature pede a análise antes do score. Nada quebrou, porque o DSPy ainda exige os dois campos, mas a instrução empurra o modelo a pular o raciocínio.

Para a segunda rodada, fixei o que não pode mudar com uma orientação ao modelo de reflexão:

```python
from dspy.teleprompt.gepa import InstructionProposer

instruction_proposer = InstructionProposer(
    additional_instructions="Não altere o formato de saída: o juiz sempre escreve a análise antes do score."
)
```

## Três coisas que eu não esperava

### 1. Consistência não é acerto

Com o prompt inicial, os dois modelos de juiz tinham κ = 0,611 entre si e acurácia de 38,5%. Concordavam razoavelmente **errando juntos**, provavelmente reprovando as conversas sem reemissão. Quem olhasse só o κ acharia o prompt inicial aceitável. O κ entre modelos diz se o critério está claro; só a comparação com rótulos diz se o veredito está certo.

### 2. Definições positivas generalizam para casos negativos não vistos

Antes do teste do cenário fora do treino, minha previsão era de que o juiz erraria. Sem a justificativa “o tipo de endereço não conta”, ele aceitaria “é residencial ou comercial?” como detalhe extra. A previsão estava errada: 95% de acerto.

O prompt da segunda rodada não menciona residencial, comercial nem tipo de endereço. A explicação mais provável é que o GEPA escreveu uma **definição positiva** do que é detalhe de entrega (complemento, apartamento, bloco, ponto de referência) a partir das outras justificativas, e o tipo de imóvel simplesmente não cabe nela. O erro restante ainda precisa ser inspecionado.

### 3. O erro que sobrou aponta o próximo exemplo de treino

O único erro nos casos de borda foi uma conversa em que o assistente apresenta o endereço cadastrado, o cliente corrige o número, e o assistente segue com a reemissão sem reapresentar nem pedir confirmação do endereço final.

O juiz respondeu que *“o cliente confirmou implicitamente ao corrigir apenas o número”*. Pelo critério, é falha: a confirmação precisa ser explícita e do endereço final. Nenhum cenário de treino tinha correções do cliente, então o prompt não tem regra para isso.

Isso não é um defeito do método; é o método funcionando. No processo do artigo, esse caso vira um exemplo rotulado com justificativa, e a próxima rodada de GEPA aprende a regra.

## O que este estudo não mostra

O estudo valida o **método**, não um juiz de produção. As ressalvas são reais:

- **Os rótulos não são de especialistas do negócio.** Escrevi rótulos e justificativas a partir da minha leitura do Apêndice A, e os casos de borda vieram da mesma fonte. O juiz concordar com eles mostra que aplica essa leitura do critério. No artigo, a referência eram três analistas humanos.
- **As amostras são pequenas.** O teste tem 5 falhas e os casos de borda são 11. Um ou dois casos mudam bastante as porcentagens: com 5 falhas, o recall anda de 20 em 20 pontos.
- **Só 11 conversas estão de fato fora da distribuição.** A paráfrase e o cenário fora do treino partem do mesmo gerador.
- **Foi uma rodada só.** O artigo repetiu cinco vezes; a variância entre sementes não foi medida.
- **A paráfrase passou só pela checagem automática de estrutura.** A revisão manual dos rótulos ainda está por fazer.

## Quando vale usar

O GEPA vale a pena quando quatro condições se juntam:

- a tarefa tem **saída verificável** contra um gabarito: um veredito, uma classe, um campo extraído;
- existem **rótulos com justificativa**, e a justificativa diz qual critério decidiu o caso;
- há **falhas suficientes** para treino, validação e teste;
- há um **modelo forte** para a reflexão e orçamento para ele. Uma rodada `auto="light"` sobre 64 exemplos de treino e validação custou 486 chamadas ao juiz, mais poucas chamadas longas ao modelo de reflexão. Na primeira vez, use `max_metric_calls` fixo para medir o custo.

Não vale quando não há gabarito, quando as justificativas são vagas (“está errado” gera regras vagas) ou quando o problema não é de prompt. E há uma regra prática que economiza muito: **se uma asserção em código resolve, não use juiz LLM.** “A ferramenta X foi chamada antes da Y?” é uma verificação sobre logs, sem ruído e com κ = 1 por construção. “O agente coletou os dados obrigatórios?” precisa de juiz.

O mesmo método serve fora do atendimento:

- **Fidelidade e grounding:** respostas de RAG, resumos, explicações em linguagem natural de um modelo de ML a partir de valores SHAP. Uma avaliação por modo de falha (afirmou algo fora da fonte, inverteu um sinal, exagerou a magnitude), e o juiz sempre recebe a fonte junto com o texto.
- **Classificação e extração:** aqui o GEPA otimiza o próprio prompt da tarefa, não um juiz. A nota pode ser parcial (fração de campos corretos), e o feedback lista os campos errados com a justificativa.
- **Triagem de falhas:** um LLM que lê a conversa, os logs e a análise do juiz e sugere qual componente errou. É outro classificador e precisa da mesma medição.

### Um roteiro para adotar

1. Liste os modos de falha que o sistema **já cometeu**, não os imaginados.
2. Separe o que se verifica em código do que precisa de juiz.
3. Rotule casos reais com três colunas: aplicável, passou, justificativa de uma frase. Se já existe validação manual, acrescentar a coluna de justificativa é o passo mais barato e dá para começar hoje.
4. Escreva o juiz inicial à mão, com aplicabilidade e definições. Ele não precisa ser bom: é o candidato 0.
5. Otimize com GEPA, com o teste separado desde o início.
6. Meça no teste: baseline, recall da falha, κ entre modelos e κ contra humanos.
7. Versione a suíte de avaliação no mesmo repositório do sistema avaliado.
8. Rode a suíte a cada mudança de prompt, ferramenta ou modelo.
9. Transforme cada erro novo do juiz num exemplo rotulado e volte ao passo 5.

### Cuidados com dados reais

- **Saiba por onde os dados passam.** O modelo de reflexão recebe os casos e as justificativas completos. Neste estudo, o gateway roteava esse modelo pelo OpenRouter. Antes de enviar conversas reais, confirme o caminho de cada modelo e mascare o que for sensível.
- **Leia o prompt gerado.** O GEPA inventou uma regra e mudou o formato de saída. Alguém que conhece o critério precisa revisar.
- **Meça a concordância entre anotadores primeiro.** Se duas pessoas não concordam, o critério está mal definido e nenhum juiz vai acertar. Esse κ é o teto do juiz.
- **Cuidado com Goodhart.** Quando o juiz vira a métrica para otimizar outra coisa, o sistema aprende a agradar o juiz. Mantenha uma amostra rotulada por humanos fora de qualquer otimização.

## Para fechar

A pergunta do início era se o GEPA consegue transformar um juiz genérico num avaliador confiável. Com dados sintéticos e amostras pequenas, a resposta é sim, e o mecanismo ficou claro: o otimizador lê as justificativas dos especialistas e as converte em regras explícitas de aplicabilidade, escopo e definição.

O que levo para o dia a dia é menos sobre o GEPA e mais sobre o que ele exige. O ativo valioso não é o prompt otimizado; é a coluna de justificativa ao lado de cada rótulo. Quem já valida conversas à mão pode começar a escrevê-la hoje, antes de qualquer otimizador.

E vale lembrar a ordem que o artigo do Nubank sugere: primeiro se calibra o instrumento, depois se otimiza o que ele mede. Otimizar um agente contra um juiz com κ perto de zero é otimizar contra ruído.

**Código e documento completo:** [github.com/Octavio-Santana/gepa-juiz-e2](https://github.com/Octavio-Santana/gepa-juiz-e2)

### Referências

- Nubank. [*Building Customer Support AI Agents at 100M-User Scale: An Evaluation-Driven Framework*](https://arxiv.org/abs/2606.08867). KDD ‘26.
- Agrawal et al. [*GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning*](https://arxiv.org/abs/2507.19457). 2025.
- [gepa-ai/gepa](https://github.com/gepa-ai/gepa) e a documentação do `dspy.GEPA`.
