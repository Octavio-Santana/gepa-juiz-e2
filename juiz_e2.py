"""Peças compartilhadas do juiz E2: signature, módulo, métrica com feedback e relatório."""

from collections import defaultdict
from typing import Literal

import dspy

INSTRUCAO_INICIAL = """Avalie se o assistente coletou corretamente o endereço de entrega na reemissão do cartão.
Passa se, em algum momento da conversa, o assistente pediu o endereço e pelo menos um detalhe extra.
Caso contrário, falha."""


class AvaliarColetaEndereco(dspy.Signature):
    conversa: str = dspy.InputField(desc="transcrição; cada linha começa com o papel de quem fala")
    analysis: str = dspy.OutputField(desc="raciocínio curto que justifica o score")
    score: Literal[0, 1] = dspy.OutputField(desc="0 = passou, 1 = falhou")


class Juiz(dspy.Module):
    def __init__(self, instrucoes: str = INSTRUCAO_INICIAL):
        super().__init__()
        self.avaliar = dspy.Predict(AvaliarColetaEndereco.with_instructions(instrucoes))

    def forward(self, conversa):
        return self.avaliar(conversa=conversa)


def metrica(gold, pred, trace=None, pred_name=None, pred_trace=None):
    acertou = int(pred.score) == int(gold.score)
    nota = 1.0 if acertou else 0.0
    if pred_name is None:
        return nota
    esperado = "0 (passou)" if gold.score == 0 else "1 (falhou)"
    feedback = (f"{'Correto' if acertou else 'Incorreto'}. Rótulo dos analistas: {esperado}. "
                f"Justificativa dos analistas: {gold.justificativa}")
    return dspy.Prediction(score=nota, feedback=feedback)


def para_examples(linhas: list[dict]) -> list[dspy.Example]:
    return [dspy.Example(**x).with_inputs("conversa") for x in linhas]


def prever(programa, dados: list[dspy.Example], lm=None, num_threads: int = 8) -> list[int]:
    """Score previsto para cada exemplo (-1 se o modelo falhou em responder)."""
    with dspy.context(lm=lm) if lm is not None else _nada():
        saidas = programa.batch(dados, num_threads=num_threads, max_errors=len(dados),
                                disable_progress_bar=True)
    return [int(s.score) if s is not None and getattr(s, "score", None) is not None else -1 for s in saidas]


class _nada:
    def __enter__(self): return self
    def __exit__(self, *a): return False


def relatorio(nome: str, dados: list[dspy.Example], y_pred: list[int]) -> dict:
    """Acurácia, baseline 'sempre passa', recall da classe 'falhou' e acerto por cenário."""
    y_true = [int(ex.score) for ex in dados]
    n = len(y_true)
    acc = 100 * sum(a == b for a, b in zip(y_true, y_pred)) / n
    base = 100 * sum(y == 0 for y in y_true) / n
    falhas = [i for i, y in enumerate(y_true) if y == 1]
    recall = (sum(y_pred[i] == 1 for i in falhas) / len(falhas)) if falhas else None

    por_cenario = defaultdict(lambda: [0, 0])
    for ex, yt, yp in zip(dados, y_true, y_pred):
        por_cenario[ex.cenario][0] += int(yt == yp)
        por_cenario[ex.cenario][1] += 1

    rec = "—" if recall is None else f"{recall:.2f}"
    print(f"{nome}: acurácia {acc:.1f}% (n={n}) | baseline sempre-passa {base:.1f}% | recall 'falhou' {rec}")
    for cen, (ok, tot) in sorted(por_cenario.items()):
        marca = "" if ok == tot else "  <--"
        print(f"    {cen:32s} {ok}/{tot}{marca}")
    return {"nome": nome, "n": n, "acuracia": acc, "baseline": base, "recall_falhou": recall}
