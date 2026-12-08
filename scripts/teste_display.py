"""
Teste do visor (display) do Midea: tenta, um por vez, os jeitos conhecidos de acender/apagar o visor
e pergunta se o visor do ar mudou. No fim mostra qual funcionou.

ANTES: feche o painel (✕) — o Midea aceita só uma conexão por vez.
Rodar (na raiz):  .venv/Scripts/python.exe scripts/teste_display.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.aparelhos.midea import CONSULTAS_NAO_SUPORTADAS  # noqa: E402
from app.config import midea_config  # noqa: E402
from midealocal.const import ProtocolVersion  # noqa: E402
from midealocal.devices.ac import MideaACDevice  # noqa: E402
from midealocal.devices.ac.message import MessageToggleDisplay  # noqa: E402


def alternar(dev, bip):
    msg = MessageToggleDisplay(dev._message_protocol_version)
    msg.prompt_tone = bip
    dev.build_send(msg)


async def main():
    cfg = midea_config()
    if not cfg:
        sys.exit("Chaves do Midea não estão no .env")
    dev = MideaACDevice(name="teste", device_id=cfg["device_id"], ip_address=cfg["ip"], port=cfg["porta"],
                        token=cfg["token"], key=cfg["key"], device_protocol=ProtocolVersion.V3,
                        model=cfg["modelo"], subtype=cfg["subtipo"])
    dev._unsupported_protocol = list(CONSULTAS_NAO_SUPORTADAS)
    pronto = asyncio.Event()
    loop = asyncio.get_running_loop()
    # só dá para mandar comando depois do primeiro status de verdade (conexão autenticada)
    dev.register_update(lambda st: loop.call_soon_threadsafe(pronto.set) if "power" in st else None)
    await dev.open()

    print("Conectando ao Midea… (pode levar até 40 s)")
    try:
        await asyncio.wait_for(pronto.wait(), 60)
    except asyncio.TimeoutError:
        await dev.close()
        sys.exit("Não conectou. O painel está fechado? Feche e tente de novo.")
    a = dev.attributes
    print(f"Conectado. Ligado={a.get('power')} | visor informado={a.get('screen_display')} "
          f"| visor (alternativo)={a.get('screen_display_alternate')}\n")
    print("Olhe para o visor do ar do Escritório. Para cada tentativa, responda s (mudou) ou n (não mudou).\n")

    tentativas = [
        ("1) Comando de alternar o visor (sem bip)", lambda: alternar(dev, False)),
        ("2) Comando de alternar o visor (com bip)", lambda: alternar(dev, True)),
        ("3) Visor pelo protocolo novo (apagar)",
         lambda: dev.set_attribute("screen_display_alternate", False)),
        ("4) Visor pelo protocolo novo (acender)",
         lambda: dev.set_attribute("screen_display_alternate", True)),
        ("5) Visor pelo comando normal (apagar)", lambda: dev.set_attribute("screen_display", False)),
        ("6) Visor pelo comando normal (acender)", lambda: dev.set_attribute("screen_display", True)),
    ]
    funcionou = []
    for nome, acao in tentativas:
        print(f"{nome}: enviando…")
        try:
            acao()
        except Exception as e:  # noqa: BLE001
            print(f"   erro ao enviar: {e}")
            continue
        await asyncio.sleep(4)
        resp = (await asyncio.to_thread(input, "   O visor mudou (apagou ou acendeu)? [s/n]: ")).strip().lower()
        if resp.startswith("s"):
            funcionou.append(nome)
        print(f"   visor informado agora={dev.attributes.get('screen_display')} "
              f"| alternativo={dev.attributes.get('screen_display_alternate')}\n")

    await dev.close()
    print("=" * 60)
    print("Funcionou:", ", ".join(funcionou) if funcionou else "nenhum")
    print("Mande um print desta tela para o Claude.")


asyncio.run(main())
