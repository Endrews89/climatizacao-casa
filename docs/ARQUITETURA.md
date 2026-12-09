# Arquitetura do ArCasa

O ArCasa segue o padrão **MVC** (Modelo, Visão, Controlador), com uma camada a mais para as integrações.
Cada camada só usa as que estão abaixo dela:

```
  desktop/ (PC)      celular/ (página + API)        ← VIEW: só desenha e repassa cliques
          \              /
           controle/                                ← CONTROLLER: comandos, estado atual, avisos
           /        \
   dominio/        servicos/                        ← MODEL (regras puras)  e  INTEGRAÇÕES (LG, Midea, clima, GitHub)
```

## Regras do jogo

1. **dominio/** é Python puro: não importa tela, rede nem aparelho. Tudo ali tem teste.
2. **servicos/** fala com o mundo de fora e não conhece tela.
3. **controle/** não importa CustomTkinter. Para marcar tarefas no tempo usa uma *agenda*
   (`depois(ms, fn)` e `na_tela(fn)`): na janela é a do Tk; nos testes, a `AgendaManual`.
4. **desktop/** e **celular/** não têm regra de negócio: leem o estado do controlador e chamam os comandos dele.
5. Os controladores **avisam** as telas quando o estado muda (`ouvir`). As telas não ficam perguntando.

## Como um comando anda

Tocar "+" no celular:

1. `index.html` manda `POST /api/comando {"acao": "temp", "i": 0, "valor": 1}`
2. `celular/servidor.py` entrega o comando para a thread da tela (`agenda.na_tela`)
3. `controle/casa.py` (`Casa.executar`) confere o comando e chama `ar.mudar_temp(+1)`
4. `controle/ar_midea.py` traduz para o Midea e chama `servicos/midea.py`
5. O aparelho responde → o controlador gera um `EstadoAr` novo → avisa as telas
6. `desktop/cartao_ar.py` redesenha o cartão, e o estado do celular é montado de novo (`celular/estado.py`)

O mesmo caminho serve para o PC, o widget do Android e o ícone da bandeja.

## Incluir outra marca de ar

1. Criar `servicos/<marca>.py` (como conversar com o aparelho).
2. Criar `controle/ar_<marca>.py` herdando de `ControladorAr` (tradução das chaves neutras e comandos).
3. Registrar em `desktop/principal.py` (`criar_ares`).
4. Escrever os testes com um aparelho falso, como em `tests/test_ar_midea.py`.

As telas não mudam: o cartão do PC e a página do celular servem para qualquer marca.

## Login do celular

- Cadastro pelo app do celular (nome e senha) → aviso no painel do PC → **Aprovar** ou **Recusar**
  (botão 📱🛡 no topo do painel, logo depois do relógio; bolinha amarela = cadastro esperando).
- A primeira conta aprovada vira **Admin**: no app, ela vê o mesmo botão 📱🛡 e aprova, recusa e remove contas
  pelo celular. O PC confere o cargo em cada pedido. Nunca fica sem Admin (o último não sai nem perde o cargo).
- Sem login o celular não vê nem controla nada; no primeiro acesso ele abre direto no cadastro.
- A senha nunca é guardada: só um *hash* PBKDF2-SHA256 com sal (`app/dominio/contas.py`).
- Cada celular recebe uma chave de sessão própria (cookie `HttpOnly`); o arquivo guarda só o hash dela.
- 5 senhas erradas seguidas bloqueiam novas tentativas por 5 minutos (por nome e por aparelho).
- Remover uma conta desconecta na hora os celulares dela.
- Arquivo: `dados/usuarios.json` (fora do Git). O widget do Android usa o mesmo login do app.

## Contratos que não podem quebrar

- **`/api/estado` e `/api/comando`**: o app Android instalado nos celulares usa estes campos
  (`tests/test_celular.py` confere).
- **1ª linha de `app/versao.py`** no formato `VERSAO = "1.9"`: o instalador e o build do Android leem dela
  (`tests/test_versao.py` confere).
- **`python -m app.ui.painel`** continua abrindo o painel, para os atalhos antigos funcionarem.
