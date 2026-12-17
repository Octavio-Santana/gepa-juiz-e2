# gepa-juiz-e2

Estudo do **GEPA** (otimizador de prompts do DSPy) aplicado a um **juiz LLM**: reproduz, com dados sintéticos, o avaliador E2 do artigo do Nubank *Building Customer Support AI Agents at 100M-User Scale* ([arXiv:2606.08867](https://arxiv.org/abs/2606.08867)) e testa se o juiz otimizado generaliza.

**Documento completo (teoria, o que foi feito, resultados e onde aplicar):** [docs/estudo-gepa-juiz-e2.md](docs/estudo-gepa-juiz-e2.md)

## Resultado em uma tabela

| Conjunto | Prompt inicial | Prompt otimizado (GEPA) | Baseline "sempre passa" |
|---|---:|---:|---:|
| Teste original (26) | 38,5% | 100,0% | 80,8% |
| Casos de borda escritos à mão (11) | 63,6% | 90,9% | 54,5% |
| Teste reescrito por outro modelo (26) | 34,6% | 100,0% | 80,8% |

Dados sintéticos e amostras pequenas: veja as limitações no documento.

## Como rodar

```bash
uv sync
```

Abra os notebooks no VS Code e selecione o kernel do `.venv`.

Variáveis de ambiente: `LITELLM_BASE_URL` e `LITELLM_API_KEY` (gateway LiteLLM).

Antes de otimizar, teste os dois modelos. O GEPA não interrompe a execução quando o modelo de reflexão falha:

```python
print(lm_juiz("Responda apenas: ok"))
print(lm_reflexao("Responda apenas: ok"))
```

## Arquivos

| Arquivo | O que é |
|---|---|
| `01_otimizacao.ipynb` | Notebook 1: otimiza o juiz com GEPA e salva `saidas/juiz_e2_otimizado.json` |
| `02_generalizacao.ipynb` | Notebook 2: casos de borda, paráfrase e cenário fora do treino |
| `dados_e2.py` | Gera as 90 conversas sintéticas rotuladas, com justificativa |
| `juiz_e2.py` | Signature, juiz, métrica com feedback e relatório (usados no notebook 2) |
| `casos_borda.py` | 11 conversas escritas à mão, fora dos cenários do gerador |
| `listar_modelos.py` | Lista os modelos disponíveis no gateway LiteLLM |
| `saidas/` | Arquivos gerados: juiz otimizado e paráfrases para revisão |
| `docs/estudo-gepa-juiz-e2.md` | Documento do estudo |
