# ArCasa

> O clima da sua casa sob o seu controle.

Painel para controlar os ar-condicionados de casa — feito para o tablet (3ª tela do PC), mas a janela pode ser movida e redimensionada para qualquer monitor. Também funciona **no celular** (app Android com widget, ou pelo navegador no iPhone):

- **LG Dual Inverter 18.000** (Sala) — API oficial **LG ThinQ Connect** (nuvem da LG)
- **Springer Midea 9.000** (Escritório) — direto pela **rede Wi-Fi** (biblioteca `midea-local`)
- Previsão do tempo pelo **Open-Meteo** (grátis, sem cadastro)

## Prévia

> Imagens geradas com dados de exemplo.

**Painel do tablet** — previsão do tempo, os dois ares e as ações em conjunto

![Painel do tablet](docs/painel.png)

**Celular** — mesma tela no app Android e no navegador do iPhone

<img src="docs/celular.png" alt="Tela do celular" width="300">

**Manutenção e histórico**

<img src="docs/manutencao.png" alt="Janela de manutenção" width="480">

## Funcionalidades

- **Previsão do tempo**: agora + próximos 7 dias (com chance de chuva) e comparação com a temperatura dentro de casa
- **Um cartão por ar**: liga/desliga (botão ON/OFF), temperatura, modo, ventilação e extras
  - Midea: temperatura de 1 em 1 °C; Swing, Boost, ECO, Sono (o visor não aceita comando pela rede neste modelo) + temperaturas ambiente/externa e estado do **compressor** (ligado / em pausa)
  - LG: temperatura de 0,5 em 0,5 °C; Swing e timer de desligar (1h, 2h, 4h, 8h)
- **Selo da marca**: LG ThinQ com ícone de nuvem (pela internet) e Midea com ícone de Wi-Fi (pela rede de casa)
- **Avisos só quando precisa**: etiqueta amarela (Conectando), azul (Enviando) ou vermelha (Sem conexão / erro); o ar desligado fica esmaecido e o ligado ganha borda ciano
- **Barra de ações**: desligar os dois, ligar os dois, timer geral (30 min a 4 h) e **sincronizar** os dois (ex.: "Sincronizar Sala com Escritório" — copia modo, temperatura e ventilação do último ar mexido para o outro)
- **Botão ⟳**: pede o estado novo aos ares e mostra o floco do ArCasa girando enquanto atualiza
- **Manutenção** (clique na etiqueta de manutenção do cartão):
  - Limpeza do filtro (a cada 30 dias) com botão "Fiz hoje"
  - Higienização completa (a cada 360 dias) com formulário: data, valor, profissional, telefone e observação —
    com máscaras enquanto digita (data, valor e telefone) e o erro embaixo de cada campo
  - Histórico com total gasto e botão **WhatsApp** que abre a conversa com o profissional com mensagem pronta
- **Janela**: arrastar pela barra de cima, redimensionar pela alça ◢ no canto (mínimo 1200×780; lembra tamanho e posição), ⤢ volta para a tela do tablet, – minimiza
- **Uma cópia por vez**: abrir o atalho de novo traz o painel que já está aberto para a frente (o Midea aceita uma conexão local por vez)
- **Ícone perto do relógio** (bandeja do Windows): o ✕ esconde o painel e ele continua rodando ali, com o celular funcionando. Clique duplo abre o painel; o menu liga/desliga cada ar, liga/desliga os dois e tem "Sair" para fechar de vez
- **Atualiza sozinho**: quando um arquivo do projeto muda (código, tela do celular, `config.json` ou `.env`), o painel se reinicia com a versão nova — sem precisar fechar e abrir
- **Celular** (no mesmo Wi-Fi, com o painel aberto no PC) — ver [Usar no celular](#usar-no-celular):
  - **Android**: app próprio em tela cheia + **widget** na tela inicial (liga/desliga e − / + de cada ar) + atualização pelo próprio app
  - **iPhone** (ou qualquer celular): pelo navegador, com ícone na tela inicial
  - **Login com aprovação no PC**: cada pessoa cria sua conta (nome e senha) e só entra depois de aprovada —
    ver [Contas e login](#contas-e-login)
- **Botão 📱🛡 no topo do painel** (logo depois do relógio): abre "Celulares e contas". Bolinha verde = celulares
  conectados; bolinha amarela piscando = cadastro esperando aprovação

## Estrutura

O código segue o padrão **MVC** (Modelo, Visão, Controlador), em camadas que só conversam "para baixo":
a tela chama o controlador, o controlador usa o domínio e as integrações. Detalhes em
**[docs/ARQUITETURA.md](docs/ARQUITETURA.md)**.

```
climatizacao-casa/
├── app/
│   ├── __main__.py         abre o painel:  python -m app
│   ├── config.py           lê o .env e o config/config.json
│   ├── versao.py           versão única (painel, celular, Android e instalador)
│   ├── dominio/            MODEL: regras puras, sem tela e sem rede
│   │   ├── ar.py           estado do ar, modos, ventilação, limites de temperatura
│   │   ├── clima.py        previsão do tempo e dica de abrir a janela
│   │   ├── manutencao.py   filtro, higienização, histórico e validação do formulário
│   │   └── formatos.py     números e textos no padrão brasileiro
│   ├── servicos/           INTEGRAÇÕES: tudo que fala com o mundo de fora
│   │   ├── lg.py           LG ThinQ (nuvem)
│   │   ├── midea.py        Midea (rede de casa)
│   │   ├── clima.py        Open-Meteo
│   │   ├── atualizador.py  versão nova no GitHub (instalador do PC)
│   │   └── motor.py        loop assíncrono compartilhado
│   ├── controle/           CONTROLLER: recebe os pedidos e comanda os aparelhos
│   │   ├── ar.py           interface comum a todas as marcas
│   │   ├── ar_lg.py        tradução ArCasa <-> LG
│   │   ├── ar_midea.py     tradução ArCasa <-> Midea
│   │   ├── casa.py         os dois juntos: timer geral, sincronizar, comandos do celular
│   │   ├── clima.py        busca a previsão de tempos em tempos
│   │   └── agenda.py       tarefas no tempo, sem depender da tela (permite testar)
│   ├── desktop/            VIEW do PC (CustomTkinter)
│   │   ├── principal.py    monta tudo e abre a janela
│   │   ├── janela.py       a janela: junta clima, cartões e barras
│   │   ├── cartao_ar.py    cartão de um ar (serve para qualquer marca)
│   │   ├── painel_clima.py faixa do clima
│   │   ├── barras.py       barra de cima e de baixo
│   │   ├── manutencao.py   janela de manutenção e formulário de higienização
│   │   ├── componentes.py  botão de modo, mostrador, etiqueta
│   │   ├── tema.py         cores, fontes e ícones
│   │   ├── bandeja.py      ícone perto do relógio do Windows
│   │   ├── atualizacao.py  atualização da versão instalada
│   │   └── processo.py     uma cópia só, reinício e atualização automática
│   └── celular/            VIEW do celular
│       ├── servidor.py     site na rede de casa (roda junto com o painel)
│       ├── estado.py       JSON que a página e o widget do Android leem
│       └── static/         a página do celular e os ícones
├── tests/                  testes automáticos (pytest)
├── android/                app Android (abre a tela do celular em tela cheia + widget)
├── instalador/             receita do instalador do Windows
├── .github/workflows/      monta o APK e o instalador, e roda os testes, no GitHub
├── assets/                 ícones e imagem de abertura
├── docs/                   passo a passo, arquitetura e imagens do README
├── atalhos/                abrir sem terminal e criar o atalho da barra de tarefas
├── config/config.json      preferências: título, cômodos, cidade do clima, intervalos de manutenção
├── dados/                  gerado ao rodar: histórico de manutenção, logs, posição da janela  (fora do Git)
├── scripts/                diagnósticos (teste_lg, teste_midea) e guia das chaves do Midea
├── .env                    segredos: tokens, chaves e IP  (fora do Git)
├── .env.example            modelo do .env, sem valores
├── pyproject.toml          configuração dos testes e do verificador de código
├── requirements.txt        dependências para rodar
└── requirements-dev.txt    dependências para desenvolver (pytest, ruff)
```

## Testes

```
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe -m ruff check app tests
```

Os testes usam aparelhos falsos (nada liga de verdade) e cobrem as regras do domínio, a tradução de cada marca,
os comandos do celular, o timer, o sincronizar e a validação do formulário de higienização.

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

### Instalador do Windows (sem precisar de Python)

Em **[Releases → Instalador Windows](../../releases/tag/app-windows)** tem o **Instalar-Climatizacao.exe**, montado
pelo GitHub Actions a cada mudança no código. Ele instala na pasta do usuário (sem senha de administrador), cria o
atalho e pode abrir o painel junto com o Windows.

- Na primeira vez, o painel avisa que falta configurar e abre a pasta
  `%LOCALAPPDATA%\Climatizacao Casa`: preencha o `.env` ali (mesmas chaves do passo a passo) e abra de novo.
- O Windows pode mostrar **"O Windows protegeu o computador"** (o instalador não tem assinatura paga):
  clique em **Mais informações → Executar assim mesmo**.
- **Atualizações**: o programa confere o GitHub ao abrir e a cada 3 h. Quando sai versão nova, o ícone ❄ avisa e o
  menu ganha **"Atualizar para a versão…"**: ele baixa, instala por cima e abre de novo sozinho (o `.env` e os dados
  ficam guardados). No menu do ❄ também tem **"Procurar atualização"**.

## Uso

- Pelo atalho **ArCasa** (barra de tarefas ou Área de Trabalho), ou
- `atalhos/iniciar_painel.bat`, ou
- no terminal, na raiz: `.venv/Scripts/python.exe -m app`

Ao abrir, o painel procura uma tela de 1280×800 (o tablet) e ocupa ela inteira. Sem essa tela, abre como janela
normal — e lembra o último tamanho e posição usados.

## Usar no celular

O painel também abre um pequeno site na rede de casa. O app Android e o navegador do iPhone usam esse site, então
**o PC precisa estar ligado com o painel aberto** e o celular no **mesmo Wi-Fi**.

Para ver o endereço, clique no botão **📱🛡** no topo do painel, logo depois do relógio
(ex.: `http://192.168.1.50:8080`).

**Primeira vez no PC:** quando o painel abrir, o Windows pergunta se libera o acesso na rede: marque
**Redes privadas** e clique em **Permitir acesso**. (A rede Wi-Fi do PC precisa estar como **Rede privada** nas
configurações do Windows.)

### Android — app com widget

1. No celular, abra a página **[Releases → App Android](../../releases/tag/app-android)** deste repositório e baixe o
   **Climatizacao.apk**.
2. Abra o arquivo e permita instalar desta fonte. Se o Play Protect avisar, toque em **Mais detalhes → Instalar mesmo
   assim** (o aviso aparece porque o app não vem da Play Store).
3. Abra o app **ArCasa**. Se ele não achar o painel, toque em **Mudar endereço** e coloque o endereço do seu PC.
   Depois, crie sua conta ou entre (ver [Contas e login](#contas-e-login)).
4. **Widget**: segure o dedo num espaço vazio da tela inicial → **Widgets** → **ArCasa**. Ele usa o mesmo login do
   app (se aparecer "Entre na sua conta", abra o app e entre). Ele mostra os ares com
   ⏻ (liga/desliga) e − / + (temperatura). Toque em ⟳ para atualizar na hora; sozinho, o Android atualiza a cada ~30 min.
5. **Atualizações**: o app confere sozinho ao abrir (no máximo a cada 6 h) e pergunta se quer instalar. Também dá para
   tocar em **Procurar atualização**, no fim da tela. Instala por cima, sem desinstalar.

> **Usando em outro repositório (fork)?** Troque, em `android/app/src/main/java/br/endrews/climatizacao/`, o endereço
> padrão (`ENDERECO_PADRAO` em `MainActivity.java`) e o repositório das atualizações (`RELEASE` em `Atualizador.java`).
> O APK é montado pelo GitHub Actions a cada push em `android/` e publicado em Releases.

### iPhone (ou qualquer celular pelo navegador)

1. No Safari, abra o endereço do painel (ex.: `http://192.168.1.50:8080`).
2. Crie a conta (ou entre, se já tiver) e espere a aprovação no PC.
3. **Compartilhar → Adicionar à Tela de Início**. Abre em tela cheia, como um app. O iPhone guarda o login do
   ícone separado do Safari: entre uma vez também pelo ícone.

Dicas:
- Fixe o IP do PC no roteador (reserva de DHCP), senão o endereço pode mudar. Vale fixar o do Midea também.
- O PC precisa estar ligado com o painel aberto. Em notebook, ajuste "Ao fechar a tampa → Não fazer nada" (na tomada).
- Funciona só dentro de casa (no mesmo Wi-Fi).
- Para desligar ou mudar a porta: `"celular": {"ativo": false}` ou `"celular": {"porta": 8090}` no `config/config.json`.

### Contas e login

Sem login, o celular não vê nem controla nada.

1. **Primeiro acesso**: o app (ou o navegador) abre direto em **Criar conta** — nome e senha (mínimo 6 caracteres,
   com uma letra maiúscula, um número e um caractere especial; a tela mostra cada regra ficando verde e avisa se as
   duas senhas não são iguais). O botão de olho mostra a senha enquanto digita.
2. **Aprovação no PC**: aparece um balão do Windows, o painel vem para a frente e abre **Celulares e contas** com
   **Aprovar** / **Recusar**. A bolinha amarela no botão 📱🛡 fica piscando até você decidir.
3. **Entrar**: depois de aprovado, entre com nome e senha. O celular lembra o login; **Sair** fica no rodapé.

**Admin**

- A **primeira conta aprovada vira Admin**. No app, o Admin vê o botão 📱🛡 ao lado do ⟳ (com a bolinha amarela
  quando alguém se cadastra) e aprova, recusa, remove contas e dá/tira o cargo de Admin — direto do celular.
- Contas comuns não veem esse botão, e o PC recusa o pedido mesmo se alguém tentar pelo navegador.
- Nunca fica sem Admin: o último não pode ser removido nem perder o cargo (torne outra conta Admin antes).
- **Remover** uma conta desconecta na hora os celulares dela (útil ao trocar ou perder um celular).

**Segurança**

- A senha nunca é guardada: só um *hash* (PBKDF2-SHA256 com sal) — nem o PC consegue ler a senha de volta.
- Cada celular recebe uma chave de sessão própria; o arquivo guarda só o hash dela.
- 5 senhas erradas seguidas bloqueiam novas tentativas por 5 minutos.
- As contas ficam em `dados/usuarios.json` (fora do Git).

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
- **Esqueci a senha / ninguém consegue entrar**: no PC, abra **Celulares e contas** (botão 📱🛡), remova a conta e
  crie de novo pelo celular. Se for a única conta Admin, torne outra conta Admin antes — ou, com o painel fechado,
  apague `dados/usuarios.json` para começar do zero
- **Widget mostra "Entre na sua conta"**: abra o app ArCasa e entre; o widget usa o mesmo login
- **Erros**: ficam em `dados/climatizacao.log`
- **Diagnóstico**:
  - `scripts/teste_lg.py` — lista o que a API da LG expõe (salva em `dados/resultado_lg.json`)
  - `scripts/teste_midea.py` — testa a conexão local com o Midea por 60 s
