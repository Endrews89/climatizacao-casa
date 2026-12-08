"""
Diagnóstico do Midea: conecta pela rede, do mesmo jeito que o painel, e mostra o
passo a passo por 60 segundos.
Rodar (na raiz):  .venv/Scripts/python.exe scripts/teste_midea.py
"""
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.aparelhos.midea import CONSULTAS_NAO_SUPORTADAS  # noqa: E402
from app.config import midea_config  # noqa: E402
from midealocal.const import ProtocolVersion  # noqa: E402
from midealocal.devices.ac import MideaACDevice  # noqa: E402

logging.basicConfig(stream=sys.stdout, level=logging.DEBUG,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("midealocal.message").setLevel(logging.INFO)


async def main():
    cfg = midea_config()
    if not cfg:
        sys.exit("Chaves do Midea não estão no .env")
    dev = MideaACDevice(name="teste", device_id=cfg["device_id"], ip_address=cfg["ip"], port=cfg["porta"],
                        token=cfg["token"], key=cfg["key"], device_protocol=ProtocolVersion.V3,
                        model=cfg["modelo"], subtype=cfg["subtipo"])
    dev._unsupported_protocol = list(CONSULTAS_NAO_SUPORTADAS)
    await dev.open()
    for i in range(12):
        await asyncio.sleep(5)
        a = dev.attributes
        print(f"\n=== {5 * (i + 1)}s | disponível={dev.available} | ligado={a.get('power')} "
              f"| alvo={a.get('target_temperature')} | ambiente={a.get('indoor_temperature')} ===\n")
    await dev.close()


asyncio.run(main())
