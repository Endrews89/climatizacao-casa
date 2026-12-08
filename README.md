# Climatização Casa

Painel para controlar os ar-condicionados de casa — feito para o tablet (3ª tela do PC), mas a janela pode ser movida e redimensionada para qualquer monitor:

- **LG Dual Inverter 18.000** (Sala) — API oficial **LG ThinQ Connect** (nuvem da LG)
- **Springer Midea 9.000** (Escritório) — direto pela **rede Wi-Fi** (biblioteca `midea-local`)
- Previsão do tempo pelo **Open-Meteo** (grátis, sem cadastro)

## Prévia

> Imagens geradas com dados de exemplo.

**Painel do tablet** — previsão do tempo, os dois ares e as ações em conjunto

![Painel do tablet](docs/painel.png)

**Manutenção e histórico**

<img src="docs/manutencao.png" alt="Janela de manutenção" width="480">

## Funcionalidades

- **Previsão do tempo**: agora + próximos 7 dias (com chance de chuva) e comparação com a temperatura dentro de casa
- **Um cartão por ar**: liga/desliga (botão ON/OFF), temperatura de 0,5 em 0,5 °C, modo, ventilação e extras
  - Midea: Swing, Boost, ECO, Sono, Display + temperaturas ambiente/externa e estado do **compressor** (ligado / em pausa)
  - LG: Swing, Display e timer de desligar (1h, 2h, 4h, 8h)
- **Estado claro**: etiqueta verde (Ligado), vermelha (Desligado), laranja (Conectando) ou vermelha (Sem conexão)
- **Barra de ações**: desligar os dois, ligar os dois, timer geral (30 min a 4 h) e **igualar** os dois (o botão mostra a direção, ex.: "Escritório → Sala", e copia modo, temperatura e ventilação do último ar mexido para o outro)
- **Manutenção** (clique na etiqueta de manutenção do cartão):
  - Limpeza do filtro (a cada 30 dias) com botão "Fiz hoje"
  - Higienização completa (a cada 360 dias) com formulário: data, valor, profissional, telefone e observação
  - Histórico com total gasto e botão **WhatsApp** que abre a conversa com o profissional com mensagem pronta
- **Janela**: arrastar pela barra de cima, redimensionar pela alça ◢ no canto (mínimo 1200×780; lembra tamanho e posição), ⤢ volta para a tela do tablet, – minimiza
- **Uma cópia por vez**: abrir o atalho de novo traz o painel que já está aberto para a frente (o Midea aceita uma conexão local por vez)
- **Celular** (Android e iPhone): enquanto o painel estiver aberto no PC, os celulares no mesmo Wi-Fi controlam os ares pelo navegador — ver [Usar no celular](#usar-no-celular)

## Estrutura

```
climatizacao-casa/
├── app/                    código
│   ├── config.py           lê o .env e o config/config.json
│   ├── motor.py            loop assíncrono compartilhado
│   ├── clima.py            previsão do tempo
│   ├── manutencao.py       filtro, higienização e histórico
│   ├── aparelhos/
│   │   ├── lg.py           LG ThinQ
│   │   └── midea.py        Midea pela rede local
│   ├── ui/
│   │   └── painel.py       o painel (janela principal)
│   └── web/
│       ├── servidor.py     site para o celular (roda junto com o painel)
│       └── static/         tela do celular e ícones
├── assets/                 ícone
├── docs/                   passo a passo de configuração e imagens do README
├── atalhos/                .bat para abrir sem terminal e criar o atalho da barra de tarefas
├── config/config.json      preferências: título, cômodos, cidade do clima, intervalos de manutenção
├── dados/                  gerado ao rodar: histórico de manutenção, logs, tamanho/posição da janela  (fora do Git)
├── scripts/                diagnósticos (teste_lg, teste_midea) e guia das chaves do Midea
├── .env                    segredos: tokens, chaves e IP  (fora do Git)
├── .env.example            modelo do .env, sem valores
└── requirements.txt        dependências
```

## Instalação (uma vez)

> 📘 **Primeira vez?** Siga o **[passo a passo completo](docs/CONFIGURAR.md)** — explica desde instalar o Python até
> pegar as chaves do LG e do Midea, com as mensagens de erro mais comuns.

Resumo para quem já está acostumado:

Requer **Python 3.12 ou mais novo**.

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Depois preencha o `.env`:

| Variável | De onde vem |
|---|---|
| `LG_TOKEN` | Token pessoal criado em https://connect-pat.lgthinq.com |
| `MIDEA_DEVICE_ID`, `MIDEA_TOKEN`, `MIDEA_KEY`, `MIDEA_IP` | Ver o [passo a passo](docs/CONFIGURAR.md#passo-4--ar-midea-se-tiver) |

Para criar o atalho com ícone na Área de Trabalho: `atalhos/criar_atalho.bat`
(depois: botão direito no atalho → Mostrar mais opções → Fixar na barra de tarefas).

## Uso

- Pelo atalho **Climatização Casa** (barra de tarefas ou Área de Trabalho), ou
- `atalhos/iniciar_painel.bat`, ou
- no terminal, na raiz: `.venv/Scripts/python.exe -m app.ui.painel`

Ao abrir, o painel procura uma tela de 1280×800 (o tablet) e ocupa ela inteira. Sem essa tela, abre como janela
normal — e lembra o último tamanho e posição usados.

## Usar no celular

O painel também abre um pequeno site na rede de casa. O endereço aparece no topo do painel, ao lado da data
(ex.: `📱 192.168.1.50:8080`).

1. Na primeira vez que o painel abrir, o Windows pergunta se libera o acesso na rede: marque **Redes privadas** e
   clique em **Permitir acesso**. (A rede Wi-Fi do PC precisa estar como **Rede privada** nas configurações do Windows.)
2. No celular, conectado ao **mesmo Wi-Fi**, abra o endereço no navegador: `http://192.168.1.50:8080`.
3. Para virar um ícone na tela inicial:
   - **iPhone (Safari)**: Compartilhar → **Adicionar à Tela de Início**
   - **Android (Chrome)**: menu ⋮ → **Adicionar à tela inicial**

Dicas:
- Fixe o IP do PC no roteador (reserva de DHCP), senão o endereço pode mudar.
- O PC precisa estar ligado com o painel aberto. Em notebook, ajuste "Ao fechar a tampa → Não fazer nada" (na tomada).
- Funciona só dentro de casa. Qualquer pessoa no seu Wi-Fi consegue abrir o site.
- Para desligar ou mudar a porta: `"celular": {"ativo": false}` ou `"celular": {"porta": 8090}` no `config/config.json`.

## Configuração (`config/config.json`)

- `titulo` — nome no topo do painel
- `comodos` — nome e ícone de cada cômodo
- `clima` — cidade, latitude e longitude da previsão
- `manutencao.intervalos_dias` — intervalo da limpeza do filtro e da higienização
- `manutencao.<aparelho>` — data inicial de cada manutenção (usada até o primeiro registro no painel)
- `celular` — `ativo` (padrão `true`) e `porta` (padrão `8080`) do site para o celular

## Solução de problemas

- **Midea em "Conectando" / "Sem conexão"**
  1. Veja se há cópias abertas: Gerenciador de Tarefas → finalize todos os processos **Python**
     (ou `taskkill /F /T /IM pythonw.exe` e `taskkill /F /T /IM python.exe`)
  2. Feche o app SmartHome do celular (ele também usa a conexão local do ar)
  3. Se o ar responde ao `ping` mas não conecta: desligue-o da tomada/disjuntor por 1 minuto
  4. Se o `ping` não responde: o IP pode ter mudado — refaça o [passo 4.2](docs/CONFIGURAR.md#42--buscar-o-ar-na-rede-e-pegar-a-chave)
- **Erros**: ficam em `dados/climatizacao.log`
- **Diagnóstico**:
  - `scripts/teste_lg.py` — lista o que a API da LG expõe (salva em `dados/resultado_lg.json`)
  - `scripts/teste_midea.py` — testa a conexão local com o Midea por 60 s
