# Como pegar de novo as chaves do Midea

Só é preciso se o ar for resetado/pareado de novo no app SmartHome ou se o IP mudar.

1. Na raiz do projeto, rode (conta com e-mail e senha do SmartHome que tem acesso ao ar):

   ```
   .venv/Scripts/python.exe -m midealocal.cli discover --cloud-name SmartHome --username SEU_EMAIL --password 'SUA_SENHA' --debug
   ```

2. Ele cria o arquivo `midea-devices.json` na raiz com `device_id`, `token` e `key`.
3. Copie esses valores (e o IP que aparece no log) para o `.env`:
   `MIDEA_DEVICE_ID`, `MIDEA_TOKEN`, `MIDEA_KEY`, `MIDEA_IP`.
4. Apague o `midea-devices.json` (ele já está no .gitignore, mas não precisa ficar).
