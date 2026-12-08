# Climatização Casa

Painel (tablet) e widget (PC) para controlar os ar-condicionados de casa:

- **LG Dual Inverter 18.000** (Sala) — API oficial **LG ThinQ Connect** (nuvem da LG)
- **Springer Midea 9.000** (Escritório) — direto pela **rede Wi-Fi** (biblioteca `midea-local`)
- Previsão do tempo pelo **Open-Meteo** (grátis, sem cadastro)

## Estrutura

```
climatizacao-casa/
├── app/                    código
│   ├── config.py           lê o .env e o config/config.json
│   ├── motor.py            loop assíncrono compartilhado
│   ├── clima.py            previsão do tempo
│   ├── aparelhos/
│   │   ├── lg.py           LG ThinQ
│   │   └── midea.py        Midea pela rede local
│   └── ui/
│       ├── painel.py       painel em tela cheia (tablet 1280x800)
│       └── widget.py       widget flutuante compacto
├── assets/                 ícone
├── atalhos/                .bat para abrir sem terminal e criar o atalho da barra de tarefas
├── config/config.json      preferências (nomes dos cômodos, cidade do clima, título)
├── dados/                  gerado ao rodar: logs, ID da LG, posição do widget  (fora do Git)
├── scripts/                diagnósticos (teste_lg, teste_midea) e guia das chaves do Midea
├── .env                    segredos: tokens, chaves e IP  (fora do Git)
├── .env.example            modelo do .env, sem valores
└── requirements.txt        dependências
```

## Instalação (uma vez)

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
copy .env.example .env      (e preencha os valores)
```

Requer Python 3.12 ou mais novo.

## Uso

| O quê | Comando (na raiz) | Sem terminal |
|---|---|---|
| Painel do tablet | `.venv/Scripts/python.exe -m app.ui.painel` | `atalhos/iniciar_painel.bat` |
| Widget do PC | `.venv/Scripts/python.exe -m app.ui.widget` | `atalhos/iniciar_widget.bat` |
| Atalho na barra de tarefas | — | `atalhos/criar_atalho.bat` |

Use o painel **ou** o widget: o Midea aceita uma conexão local por vez.

## Diagnóstico

- `scripts/teste_lg.py` — lista o que a API da LG expõe (salva em `dados/resultado_lg.json`)
- `scripts/teste_midea.py` — testa a conexão local com o Midea por 60 s
- `scripts/descobrir_midea.md` — como pegar de novo as chaves do Midea
- Erros ficam em `dados/climatizacao.log`
