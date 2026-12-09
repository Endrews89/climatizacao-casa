"""Controladores (Controller): o meio de campo entre as telas e os aparelhos.

- Recebem os pedidos das telas (PC, celular, bandeja): "ligar", "temperatura +1"…
- Traduzem para o aparelho certo (LG ou Midea) usando as integrações de app/servicos.
- Guardam o estado atual (app/dominio) e avisam as telas quando ele muda.

Os controladores não conhecem a tela: recebem uma "agenda" para marcar tarefas no tempo,
o que permite testá-los sem abrir janela nenhuma.
"""
