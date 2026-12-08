"""
Diagnóstico da LG: lista os aparelhos da conta e salva perfil + status em dados/resultado_lg.json.
Não altera nada no aparelho.
Rodar (na raiz):  .venv/Scripts/python.exe scripts/teste_lg.py
"""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import aiohttp  # noqa: E402
from thinqconnect import ThinQApi  # noqa: E402

from app.config import PASTA_DADOS, lg_config  # noqa: E402


async def main():
    cfg = lg_config()
    if not cfg:
        sys.exit("LG_TOKEN não está no .env")
    async with aiohttp.ClientSession() as sessao:
        api = ThinQApi(session=sessao, access_token=cfg["token"], country_code=cfg["pais"],
                       client_id=cfg["client_id"])
        aparelhos = await api.async_get_device_list()
        saida = {"aparelhos": aparelhos, "detalhes": {}}
        for ap in aparelhos or []:
            dev_id = ap["deviceId"]
            nome = ap.get("deviceInfo", {}).get("alias", dev_id)
            perfil = await api.async_get_device_profile(dev_id)
            status = await api.async_get_device_status(dev_id)
            print(f"\n===== {nome} =====")
            print(json.dumps(status, indent=2, ensure_ascii=False))
            saida["detalhes"][dev_id] = {"nome": nome, "perfil": perfil, "status": status}
        arq = PASTA_DADOS / "resultado_lg.json"
        arq.write_text(json.dumps(saida, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nTudo salvo em: {arq}")


asyncio.run(main())
