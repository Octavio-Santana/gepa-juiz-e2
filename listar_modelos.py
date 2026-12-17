"""Lista os modelos disponíveis no gateway LiteLLM interno.

Uso:
    python listar_modelos.py            # nomes dos modelos (/v1/models)
    python listar_modelos.py --info     # detalhes por modelo (/model/info)

Lê a chave e a URL do .env (procura subindo as pastas):
    LLM_GATEWAY_API_KEY=...
    LLM_GATEWAY_BASE_URL=https://llm-gateway-dataplatform-dev.nstech.com.br
Também aceita LITELLM_API_KEY / LITELLM_BASE_URL.
"""

import argparse
import os
import sys

import requests
from dotenv import find_dotenv, load_dotenv

URL_PADRAO = "https://llm-gateway-dataplatform-dev.nstech.com.br"


def config():
    load_dotenv(find_dotenv(usecwd=True), override=True)
    chave = os.getenv("LLM_GATEWAY_API_KEY") or os.getenv("LITELLM_API_KEY")
    base = os.getenv("LLM_GATEWAY_BASE_URL") or os.getenv("LITELLM_BASE_URL") or URL_PADRAO
    if not chave:
        sys.exit("Chave não encontrada: defina LLM_GATEWAY_API_KEY no .env")
    return base.rstrip("/"), chave


def get(base, chave, caminho):
    resp = requests.get(
        f"{base}{caminho}",
        headers={"Authorization": f"Bearer {chave}"},
        timeout=30,
    )
    if resp.status_code != 200:
        sys.exit(f"Erro {resp.status_code} em {caminho}: {resp.text[:500]}")
    return resp.json()


def listar(base, chave):
    dados = get(base, chave, "/v1/models")
    nomes = sorted(m["id"] for m in dados.get("data", []))
    print(f"{len(nomes)} modelo(s) em {base}:\n")
    for nome in nomes:
        print(f"  - {nome}")


def detalhar(base, chave):
    dados = get(base, chave, "/model/info")
    for m in sorted(dados.get("data", []), key=lambda x: x.get("model_name", "")):
        info = m.get("model_info") or {}
        params = m.get("litellm_params") or {}
        print(f"\n{m.get('model_name')}")
        print(f"  provedor/modelo real : {params.get('model', '?')}")
        print(f"  modo                 : {info.get('mode', '?')}")
        print(f"  contexto (entrada)   : {info.get('max_input_tokens', '?')}")
        print(f"  saída máx.           : {info.get('max_output_tokens', '?')}")
        print(f"  function calling     : {info.get('supports_function_calling', '?')}")
        print(f"  visão                : {info.get('supports_vision', '?')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lista modelos do gateway LiteLLM")
    parser.add_argument("--info", action="store_true", help="mostra detalhes de cada modelo")
    args = parser.parse_args()

    base, chave = config()
    detalhar(base, chave) if args.info else listar(base, chave)