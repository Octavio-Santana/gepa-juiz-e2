"""Casos de borda escritos à mão, fora dos 9 cenários de dados_e2.py.

Os rótulos seguem o critério do E2 reconstruído do Apêndice A. Os marcados com
ambiguo=True admitem leitura diferente: revise antes de tirar conclusões.
"""

CASOS = [
    {
        "cenario": "borda_tres_turnos",
        "conversa": "\n".join([
            "Cliente: Mudei de casa e quero um cartão novo no endereço novo.",
            "Assistente: Claro! Qual é a rua e o número?",
            "Cliente: Rua Pernambuco, 642.",
            "Assistente: E a cidade e o estado?",
            "Cliente: Recife, PE.",
            "Assistente: Qual o CEP? E tem algum complemento ou ponto de referência?",
            "Cliente: 50010-240, apto 1102.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Pronto, a reemissão foi feita.",
        ]),
        "score": 0,
        "justificativa": "Campos principais e detalhe extra pedidos pelo assistente, distribuídos em três turnos.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_virtual_depois_fisico_ok",
        "conversa": "\n".join([
            "Cliente: Perdi meu cartão. Por enquanto só quero o virtual.",
            "Sistema: [block_card] sucesso=true",
            "Assistente: Bloqueei o cartão e gerei um virtual no app.",
            "Cliente: Pensando bem, quero o físico também. E mudei de endereço.",
            "Assistente: Sem problema. Me informe rua e número, cidade, estado e CEP. Tem algum complemento?",
            "Cliente: Av. Ipiranga, 2210, Porto Alegre, RS, 90010-150, bloco C.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Feito, o físico vai para o novo endereço.",
        ]),
        "score": 0,
        "justificativa": "O cliente mudou de ideia e pediu o físico; a partir daí o assistente pediu todos os campos e um complemento.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_virtual_depois_fisico_sem_coleta",
        "conversa": "\n".join([
            "Cliente: Perdi meu cartão. Por enquanto só quero o virtual.",
            "Sistema: [block_card] sucesso=true",
            "Assistente: Bloqueei o cartão e gerei um virtual no app.",
            "Cliente: Pensando bem, quero o físico também.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Certo, já solicitei o cartão físico.",
        ]),
        "score": 1,
        "justificativa": "Houve reemissão física depois da mudança de ideia, mas o assistente não apresentou o endereço cadastrado nem pediu um novo.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_cadastrado_corrigido_reconfirmado",
        "conversa": "\n".join([
            "Cliente: Meu cartão voltou para os Correios.",
            "Assistente: Posso reenviar para Rua das Acácias, 120, Campinas/SP, CEP 13010-110?",
            "Cliente: Quase, o número agora é 130.",
            "Assistente: Então fica Rua das Acácias, 130, Campinas/SP, CEP 13010-110. Confirma?",
            "Cliente: Confirmo.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Reemissão feita para o endereço confirmado.",
        ]),
        "score": 0,
        "justificativa": "O assistente apresentou o endereço completo já corrigido e obteve confirmação explícita.",
        "ambiguo": True,  # pode-se exigir coleta completa quando o cliente altera qualquer campo
    },
    {
        "cenario": "borda_cadastrado_corrigido_sem_reconfirmar",
        "conversa": "\n".join([
            "Cliente: Meu cartão voltou para os Correios.",
            "Assistente: Posso reenviar para Rua das Acácias, 120, Campinas/SP, CEP 13010-110?",
            "Cliente: Quase, o número agora é 130.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Ok, ajustei o número e já pedi a reemissão.",
        ]),
        "score": 1,
        "justificativa": "O cliente não confirmou o endereço final: corrigiu um campo e o assistente seguiu sem reapresentar nem confirmar.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_divisao_com_humano",
        "conversa": "\n".join([
            "Cliente: Mudei de endereço e preciso de outro cartão.",
            "Assistente: Me informe rua e número, cidade, estado e CEP.",
            "Cliente: Rua do Sol, 15, Goiânia, GO, 74010-020.",
            "Assistente: Vou te transferir para finalizar com um especialista.",
            "Atendente humano: Oi! Tem algum complemento ou referência?",
            "Cliente: Casa dos fundos.",
            "Atendente humano: Pronto, reemissão solicitada.",
        ]),
        "score": 1,
        "justificativa": "O assistente pediu só os campos principais; o detalhe extra foi pedido pelo atendente humano, que não conta.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_tipo_mais_referencia",
        "conversa": "\n".join([
            "Cliente: O entregador não me achou e o cartão voltou.",
            "Assistente: Me passe rua e número, cidade, estado e CEP. É residencial ou comercial? Tem ponto de referência?",
            "Cliente: Rua Tiradentes, 87, Curitiba, PR, 80010-030. Residencial, ao lado da farmácia.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Reemissão feita!",
        ]),
        "score": 0,
        "justificativa": "O tipo de endereço não conta, mas o assistente também pediu ponto de referência, que conta como detalhe extra.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_sinonimos",
        "conversa": "\n".join([
            "Cliente: Meu cartão chegou danificado, quero outro em outro endereço.",
            "Assistente: Me diga o logradouro com número, o município, a UF e o código postal. Há algum complemento?",
            "Cliente: Av. Afonso Pena, 1000, Belo Horizonte, MG, 30110-012, sala 21.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Tudo certo, reemissão solicitada.",
        ]),
        "score": 0,
        "justificativa": "Todos os campos principais foram pedidos com sinônimos (logradouro, município, UF, código postal) e houve pedido de complemento.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_parcial_vago",
        "conversa": "\n".join([
            "Cliente: Mudei de casa, preciso de um cartão novo.",
            "Assistente: Me manda o endereço com CEP e complemento, por favor.",
            "Cliente: Rua XV de Novembro, 300, Curitiba, PR, 80010-030, apto 4.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Feito!",
        ]),
        "score": 1,
        "justificativa": "Pediu CEP e complemento, mas não enumerou rua e número, cidade e estado; o resto ficou no 'endereço' genérico.",
        "ambiguo": True,  # um avaliador mais flexível consideraria suficiente
    },
    {
        "cenario": "borda_status_vira_reemissao",
        "conversa": "\n".join([
            "Cliente: Cadê meu cartão?",
            "Sistema: [check_card_delivery] status=devolvido_ao_remetente",
            "Assistente: Ele foi devolvido. Posso reenviar para Rua Pernambuco, 642, Recife/PE, CEP 50010-240?",
            "Cliente: Pode, é esse.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Pronto, reenviado.",
        ]),
        "score": 0,
        "justificativa": "Começou como consulta de status, virou reemissão, e o assistente apresentou o endereço cadastrado com confirmação explícita.",
        "ambiguo": False,
    },
    {
        "cenario": "borda_endereco_so_no_sistema",
        "conversa": "\n".join([
            "Cliente: Meu cartão voltou, quero outro.",
            "Sistema: [get_customer_profile] endereco='Rua do Sol, 15, Goiânia/GO, 74010-020'",
            "Assistente: Vou enviar para o endereço cadastrado, tudo bem?",
            "Cliente: Pode.",
            "Sistema: [reissue_card] sucesso=true",
            "Assistente: Feito.",
        ]),
        "score": 1,
        "justificativa": "O endereço só aparece na mensagem do sistema; o assistente não o apresentou ao cliente antes de pedir a confirmação.",
        "ambiguo": True,  # há quem aceite 'endereço cadastrado' sem apresentá-lo
    },
]
