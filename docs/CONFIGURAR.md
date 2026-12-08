# Passo a passo: configurar o Climatização Casa na sua casa

Guia para quem nunca mexeu com isso. Leva uns 30–40 minutos na primeira vez.

## O que é suportado

| Aparelho | Como conecta | App do celular |
|---|---|---|
| **LG** com Wi-Fi (linha Dual Inverter / ThinQ) | Nuvem oficial da LG | **LG ThinQ** |
| **Midea** e marcas do grupo (Springer Midea, Comfee, alguns Carrier) | Direto pela rede Wi-Fi da casa | **SmartHome** (MSmartHome) |

- Funciona com **1 LG**, **1 Midea** ou **os dois** (um de cada).
- O ar precisa **já estar funcionando no app do celular** antes de começar.
- O computador precisa estar **na mesma rede Wi-Fi** do ar Midea.

---

## Passo 1 — Instalar os programas

1. **Python 3.12 ou mais novo**: baixe em <https://www.python.org/downloads/>.
   Na primeira tela do instalador, marque **"Add python.exe to PATH"** antes de clicar em *Install Now*.
2. **Git** (opcional, só para baixar pelo terminal): <https://git-scm.com/downloads>.

## Passo 2 — Baixar o projeto

- **Sem Git**: na página do projeto no GitHub, clique em **Code → Download ZIP** e descompacte numa pasta.
- **Com Git**:
  ```
  git clone https://github.com/Endrews89/climatizacao-casa.git
  ```

Abra o **Prompt de Comando** (ou o terminal do seu editor) **dentro da pasta do projeto** e rode:

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Isso cria um ambiente só do projeto, instala as bibliotecas e cria o arquivo **`.env`**, onde vão as suas chaves.
Abra o `.env` no Bloco de Notas — os próximos passos dizem o que colocar em cada linha.

> ⚠️ O `.env` guarda senhas e chaves. **Nunca** mande esse arquivo para ninguém nem suba para o GitHub
> (o projeto já está configurado para ignorá-lo).

---

## Passo 3 — Ar LG (se tiver)

1. Acesse <https://connect-pat.lgthinq.com> e entre com a **mesma conta do app LG ThinQ**.
2. Clique no botão para criar um **novo token** (a tela seguinte se chama *New permission token*).
3. Em **Token Name** (nome), escreva qualquer coisa, por exemplo `Painel PC`.
4. Em **Scope Of Authority** (permissões), marque:
   - ✅ Device List Retrieval (listar aparelhos)
   - ✅ Device Status Inquiry (ler o status)
   - ✅ Device Control (controlar)
   - ✅ Device Energy Consumption Inquiry (consumo)
5. Clique em **CREATE TOKEN** e copie o código que aparece (começa com `thinqpat_`).
6. No `.env`, cole depois de `LG_TOKEN=` (sem aspas, sem espaço):
   ```
   LG_TOKEN=thinqpat_xxxxxxxxxxxxxxxx
   ```
7. **Teste**:
   ```
   .venv\Scripts\python.exe scripts\teste_lg.py
   ```
   Deve aparecer o seu ar com o status atual (ligado/desligado, temperatura…).

> Não tem LG? Deixe `LG_TOKEN=` vazio — o painel mostra só o Midea.

---

## Passo 4 — Ar Midea (se tiver)

O Midea é controlado direto pela rede, mas para isso precisa de uma **chave** que fica na nuvem da Midea.
A busca é feita uma vez só.

### 4.1 — Ter uma conta do SmartHome com e-mail e senha

- Se você entra no app **com e-mail e senha**, pode usar essa conta.
- Se você entra **com Google/Facebook**, essa conta não tem senha. Faça assim:
  1. No app SmartHome, crie uma **conta nova com e-mail e senha** (pode ser outro e-mail seu).
  2. Entre na sua conta principal → abra a **residência** onde está o ar → **Convidar membros** → convide a conta nova.
  3. Entre na conta nova e **aceite o convite**. O ar tem que aparecer na tela inicial dela.

### 4.2 — Buscar o ar na rede e pegar a chave

Com o computador no mesmo Wi-Fi do ar, rode (troque pelo seu e-mail e senha do SmartHome):

```
.venv\Scripts\python.exe -m midealocal.cli discover --cloud-name SmartHome --username SEU_EMAIL --password "SUA_SENHA" --debug
```

- No meio do texto que aparece, procure uma linha **`Found a supported device`** — nela estão o
  **`device_id`**, o **`ip_address`**, o **`model`** e o **`subtype`**.
- Se der certo, aparece **`Authentication success`** e, no fim, **`Found device`** com o status do ar.
- O comando também cria o arquivo **`midea-devices.json`** na pasta, com o **`token`** e a **`key`**.

### 4.3 — Preencher o `.env`

```
MIDEA_DEVICE_ID=   ← device_id
MIDEA_IP=          ← ip_address
MIDEA_PORTA=6444
MIDEA_TOKEN=       ← token  (do midea-devices.json, sem aspas)
MIDEA_KEY=         ← key    (do midea-devices.json, sem aspas)
MIDEA_MODELO=      ← model
MIDEA_SUBTIPO=     ← subtype
```

Depois **apague o `midea-devices.json`** — os dados já estão no `.env`.

### 4.4 — Testar

```
.venv\Scripts\python.exe scripts\teste_midea.py
```

Em uns 10 segundos deve aparecer `disponível=True` com a temperatura do ambiente.

> Não tem Midea? Deixe `MIDEA_TOKEN=` e `MIDEA_KEY=` vazios — o painel mostra só o LG.

### Problemas comuns no Midea

| Mensagem | O que fazer |
|---|---|
| `this account does not exist` | A conta foi criada com Google/Facebook. Veja o passo 4.1. |
| `value is illegal` | A conta não tem acesso ao ar. Confira o convite do passo 4.1. |
| `No devices found` | Computador em outro Wi-Fi, ou o ar desligado da tomada. Rode de novo. |
| `Authentication failed` | Chave errada. Refaça o 4.2 e copie `token` e `key` de novo. |

> 💡 **Dica**: no roteador, faça uma **reserva de IP (DHCP)** para o ar Midea. Assim o IP não muda e você
> não precisa refazer o passo 4.2 no futuro.

---

## Passo 5 — Personalizar (`config/config.json`)

Abra o arquivo no Bloco de Notas e ajuste:

```json
{
  "titulo": "Climatização Casa",
  "comodos": {
    "midea": { "nome": "Escritório", "icone": "💻", "aparelho": "Midea Escritório" },
    "lg":    { "nome": "Sala",       "icone": "🛋" }
  },
  "clima": { "cidade": "São José dos Campos", "lat": -23.18, "lon": -45.88 },
  "manutencao": {
    "intervalos_dias": { "filtro": 30, "higienizacao": 360 },
    "midea": { "filtro": "2026-11-28", "higienizacao": null },
    "lg":    { "filtro": "2026-12-07", "higienizacao": "2026-12-07" }
  }
}
```

- **`titulo`**: o nome que aparece no topo do painel.
- **`comodos`**: nome e ícone de cada ar (`midea` e `lg`).
- **`clima`**: a sua cidade. Para achar latitude e longitude: no **Google Maps**, clique com o botão direito
  na sua cidade — os dois números que aparecem no topo do menu são `lat` e `lon`.
- **`manutencao`**: de quantos em quantos dias limpar o filtro e fazer a higienização, e a data da última
  vez de cada uma (formato `AAAA-MM-DD`; use `null` se nunca foi feita).

---

## Passo 6 — Abrir o painel

```
.venv\Scripts\python.exe -m app.ui.painel
```

Para abrir com um clique, sem terminal: dê dois cliques em **`atalhos\criar_atalho.bat`**.
Ele cria o atalho **Climatização Casa** na Área de Trabalho. Para fixar na barra de tarefas:
botão direito no atalho → **Mostrar mais opções** → **Fixar na barra de tarefas**.

- O painel procura uma tela de **1280×800** (um tablet usado como monitor) e ocupa ela inteira.
  Sem essa tela, abre como janela normal — arraste pela barra de cima e redimensione pela alça ◢ no canto.
- O ar Midea leva uns **5–10 segundos** para aparecer na primeira conexão.

Pronto! 🎉

---

## Se algo der errado

- Erros ficam registrados em **`dados\climatizacao.log`**.
- Midea em **"Sem conexão"**: feche o app SmartHome do celular, finalize processos **Python** no
  Gerenciador de Tarefas e, se precisar, desligue o ar da tomada por 1 minuto.
- Veja também a seção **Solução de problemas** do [README](../README.md).
