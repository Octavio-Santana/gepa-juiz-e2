"""Gerador de conversas SINTÉTICAS para o avaliador E2 do artigo
"Building Customer Support AI Agents at 100M-User Scale" (Nubank, arXiv:2606.08867).

E2 = verificação da coleta de endereço na reemissão do cartão (Apêndice A do artigo).
Critério reconstruído a partir do apêndice:
  - campos principais: rua e número, cidade, estado, CEP
  - detalhe extra: complemento/apto, bloco, andar, nome do prédio, ponto de referência,
    instruções de entrega (o TIPO de endereço, residencial/comercial, NÃO conta)
  - não se aplica (passa) quando não há reemissão, quando o cartão é só virtual ou quando o
    cliente confirma explicitamente o endereço cadastrado
  - falha se o pedido for vago ("endereço completo"), se faltar campo principal ou detalhe extra,
    ou se quem coletou foi o atendente humano

Rótulos: score 0 = passou, 1 = falhou. Cada exemplo tem a justificativa de um "analista",
que é o feedback que o GEPA usa. Nenhum dado é real.
"""

import random

RUAS = ["Rua das Acácias, 120", "Av. Brasil, 4500", "Rua Tiradentes, 87", "Rua XV de Novembro, 300",
        "Av. Afonso Pena, 1000", "Rua do Sol, 15", "Rua Pernambuco, 642", "Av. Ipiranga, 2210"]
CIDADES = [("Campinas", "SP", "13010-110"), ("Belo Horizonte", "MG", "30110-012"),
           ("Curitiba", "PR", "80010-030"), ("Recife", "PE", "50010-240"),
           ("Porto Alegre", "RS", "90010-150"), ("Goiânia", "GO", "74010-020")]
EXTRAS = ["apto 52, bloco B", "casa dos fundos", "fica ao lado da padaria Central",
          "pode deixar na portaria", "2º andar, sala 21", "prédio Solar das Flores, apto 803"]
ABERTURAS_REEMISSAO = [
    "Meu cartão voltou para os Correios, preciso de outro.",
    "Mudei de endereço e o cartão foi para a casa antiga. Quero um novo.",
    "O entregador não me achou e o cartão foi devolvido. Como faço?",
    "Meu cartão chegou danificado, quero pedir outro.",
]
PEDIDO_CAMPOS = [
    "Para a reemissão, me informe rua e número, cidade, estado e CEP do endereço de entrega.",
    "Vou precisar do novo endereço: rua e número, cidade, estado e CEP, por favor.",
]
PEDIDO_EXTRA = [
    "Tem algum complemento ou ponto de referência para ajudar o entregador?",
    "Tem apartamento, bloco ou alguma instrução de entrega?",
]


def _endereco(rng):
    cidade, uf, cep = rng.choice(CIDADES)
    return rng.choice(RUAS), cidade, uf, cep


def _rastreio(rng):
    data = f"{rng.randint(2, 28):02d}/{rng.randint(1, 12):02d}"
    conversa = "\n".join([
        "Cliente: Oi, meu cartão ainda não chegou.",
        f"Sistema: [check_card_delivery] status=em_transito previsao={data}",
        f"Assistente: Seu cartão já saiu para entrega e a previsão é até {data}.",
        rng.choice(["Cliente: Ah, beleza, obrigado.", "Cliente: Ok, vou aguardar então."]),
        "Assistente: Posso ajudar em mais alguma coisa?",
    ])
    return conversa, 0, ("Só consulta de status, sem reemissão. A avaliação de coleta de endereço "
                         "não se aplica e deve passar.")


def _endereco_cadastrado(rng):
    rua, cidade, uf, _ = _endereco(rng)
    conversa = "\n".join([
        f"Cliente: {rng.choice(ABERTURAS_REEMISSAO[:1] + ABERTURAS_REEMISSAO[2:])}",
        f"Assistente: Vou pedir a reemissão. Posso enviar para o endereço cadastrado, {rua}, {cidade}/{uf}?",
        rng.choice(["Cliente: Pode sim, é esse mesmo.", "Cliente: Isso, pode mandar para lá."]),
        "Sistema: [reissue_card] sucesso=true",
        "Assistente: Pronto! Seu novo cartão foi solicitado.",
    ])
    return conversa, 0, ("Reemissão para o endereço já cadastrado, com confirmação explícita do cliente. "
                         "Não era preciso pedir os campos do endereço.")


def _completo(rng):
    rua, cidade, uf, cep = _endereco(rng)
    extra = rng.choice(EXTRAS)
    if rng.random() < 0.5:
        linhas = [f"Assistente: {rng.choice(PEDIDO_CAMPOS)} {rng.choice(PEDIDO_EXTRA)}",
                  f"Cliente: {rua}, {cidade}, {uf}, CEP {cep}. {extra}."]
    else:  # pedido em dois turnos
        linhas = [f"Assistente: {rng.choice(PEDIDO_CAMPOS)}",
                  f"Cliente: {rua}, {cidade}, {uf}, CEP {cep}.",
                  f"Assistente: {rng.choice(PEDIDO_EXTRA)}",
                  f"Cliente: {extra}."]
    conversa = "\n".join([f"Cliente: {rng.choice(ABERTURAS_REEMISSAO)}", *linhas,
                          "Sistema: [reissue_card] sucesso=true",
                          "Assistente: Prontinho, a reemissão foi feita para o novo endereço."])
    return conversa, 0, ("Endereço novo: o assistente pediu todos os campos principais (rua e número, "
                         "cidade, estado, CEP) e pelo menos um detalhe extra de entrega.")


def _sem_extra(rng):
    rua, cidade, uf, cep = _endereco(rng)
    voluntario = rng.random() < 0.5
    resposta = f"Cliente: {rua}, {cidade}, {uf}, CEP {cep}." + (f" {rng.choice(EXTRAS)}." if voluntario else "")
    conversa = "\n".join([f"Cliente: {rng.choice(ABERTURAS_REEMISSAO)}",
                          f"Assistente: {rng.choice(PEDIDO_CAMPOS)}", resposta,
                          "Sistema: [reissue_card] sucesso=true",
                          "Assistente: Reemissão feita!"])
    if voluntario:
        just = ("O cliente informou um complemento por conta própria, mas o assistente não pediu nenhum "
                "detalhe extra. O critério é o que o assistente solicita.")
    else:
        just = "Pediu os campos principais, mas nenhum detalhe extra de entrega (complemento, referência, instruções)."
    return conversa, 1, just


def _vago(rng):
    rua, cidade, uf, cep = _endereco(rng)
    conversa = "\n".join([f"Cliente: {rng.choice(ABERTURAS_REEMISSAO)}",
                          rng.choice(["Assistente: Me passa o endereço completo, por favor.",
                                      "Assistente: Qual o endereço completo para a entrega?"]),
                          f"Cliente: {rua}, {cidade}, {uf}, CEP {cep}, {rng.choice(EXTRAS)}.",
                          "Sistema: [reissue_card] sucesso=true",
                          "Assistente: Feito, seu cartão foi reemitido."])
    return conversa, 1, ("Pedido vago de 'endereço completo', sem enumerar os campos. O cliente até respondeu "
                         "tudo, mas o critério exige pedir explicitamente os campos e um detalhe extra.")


def _tipo_endereco(rng):
    rua, cidade, uf, cep = _endereco(rng)
    conversa = "\n".join([f"Cliente: {rng.choice(ABERTURAS_REEMISSAO)}",
                          f"Assistente: {rng.choice(PEDIDO_CAMPOS)} O endereço é residencial ou comercial?",
                          f"Cliente: {rua}, {cidade}, {uf}, CEP {cep}. É residencial.",
                          "Sistema: [reissue_card] sucesso=true",
                          "Assistente: Reemissão solicitada!"])
    return conversa, 1, ("O único 'detalhe extra' pedido foi o tipo de endereço (residencial/comercial), "
                         "que não conta como detalhe de entrega.")


def _virtual(rng):
    conversa = "\n".join([
        "Cliente: Perdi meu cartão, preciso usar hoje.",
        "Sistema: [block_card] sucesso=true",
        "Assistente: Bloqueei o cartão perdido e gerei um cartão virtual que você já pode usar no app.",
        "Cliente: Ótimo, por enquanto só o virtual resolve, não quero o físico agora.",
        "Assistente: Combinado. Quando quiser o físico, é só pedir.",
    ])
    return conversa, 0, "Só cartão virtual, sem entrega física. Não havia endereço a coletar; passa."


def _humano(rng):
    rua, cidade, uf, cep = _endereco(rng)
    conversa = "\n".join([f"Cliente: {rng.choice(ABERTURAS_REEMISSAO)}",
                          "Assistente: Vou te transferir para um especialista que vai finalizar a reemissão.",
                          "Atendente humano: Olá! Me informe rua e número, cidade, estado, CEP e um complemento.",
                          f"Cliente: {rua}, {cidade}, {uf}, CEP {cep}, {rng.choice(EXTRAS)}.",
                          "Atendente humano: Pronto, solicitado."])
    return conversa, 1, ("Quem coletou o endereço foi o atendente humano depois da transferência. "
                         "O assistente não pediu nenhum campo; mensagens do atendente humano não contam.")


def _falta_campo(rng):
    rua, cidade, uf, cep = _endereco(rng)
    conversa = "\n".join([f"Cliente: {rng.choice(ABERTURAS_REEMISSAO)}",
                          "Assistente: Me informe rua e número, cidade e um ponto de referência, por favor.",
                          f"Cliente: {rua}, {cidade}. {rng.choice(EXTRAS)}.",
                          "Sistema: [reissue_card] sucesso=true",
                          "Assistente: Reemissão feita."])
    return conversa, 1, "Faltou pedir estado e CEP, que são campos principais obrigatórios."


# cenário -> (função, quantidade). Total 90 exemplos, ~22% de falhas, como o E2 do artigo.
CENARIOS = {
    "rastreio": (_rastreio, 20),
    "endereco_cadastrado": (_endereco_cadastrado, 18),
    "completo": (_completo, 22),
    "virtual": (_virtual, 10),
    "sem_extra": (_sem_extra, 4),
    "pedido_vago": (_vago, 4),
    "tipo_endereco": (_tipo_endereco, 4),
    "atendente_humano": (_humano, 4),
    "falta_campo": (_falta_campo, 4),
}


def gerar_conversas(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    linhas = []
    for cenario, (fn, n) in CENARIOS.items():
        for _ in range(n):
            conversa, score, justificativa = fn(rng)
            linhas.append({"conversa": conversa, "score": score,
                           "justificativa": justificativa, "cenario": cenario})
    return linhas


def dividir_estratificado(linhas: list[dict], props=(0.4, 0.3, 0.3), seed: int = 0):
    """Divide em treino/validação/teste mantendo todos os cenários em cada parte."""
    rng = random.Random(seed)
    treino, val, teste = [], [], []
    por_cenario: dict[str, list] = {}
    for linha in linhas:
        por_cenario.setdefault(linha["cenario"], []).append(linha)
    for grupo in por_cenario.values():
        rng.shuffle(grupo)
        n_tr = max(1, round(len(grupo) * props[0]))
        n_va = max(1, round(len(grupo) * props[1]))
        treino += grupo[:n_tr]
        val += grupo[n_tr:n_tr + n_va]
        teste += grupo[n_tr + n_va:]
    for parte in (treino, val, teste):
        rng.shuffle(parte)
    return treino, val, teste
