package br.endrews.climatizacao;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;

/**
 * App "casca": abre a tela do celular do painel (que roda no notebook) em tela cheia,
 * sem barra de endereço. Se o notebook não responder, mostra um aviso e tenta de novo sozinho.
 */
public class MainActivity extends Activity {
    private static final String ENDERECO_PADRAO = "http://192.168.1.194:8080";
    private static final int FUNDO = 0xFF0B111C;

    private WebView web;
    private SharedPreferences prefs;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean comErro = false;
    private Atualizador atualizador;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().setStatusBarColor(FUNDO);
        getWindow().setNavigationBarColor(FUNDO);
        prefs = getSharedPreferences("config", MODE_PRIVATE);

        web = new WebView(this);
        web.setBackgroundColor(FUNDO);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        web.addJavascriptInterface(new Ponte(), "App");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError err) {
                if (req.isForMainFrame()) {
                    mostrarErro();
                }
            }
        });
        setContentView(web);
        carregar();

        atualizador = new Atualizador(this);
        try {  // a conferência em segundo plano nunca pode impedir o app de abrir
            VerificaAtualizacao.agendar(this);
        } catch (Exception ignorada) {
            // segue sem o aviso automático
        }
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 1);
        }
        if (Atualizador.ACAO_ATUALIZAR.equals(getIntent().getAction())) {
            atualizador.procurar(true, true);
        } else {
            atualizador.conferirSozinho();
        }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (Atualizador.ACAO_STATUS.equals(intent.getAction())) {
            atualizador.tratarStatus(intent);
        } else if (Atualizador.ACAO_ATUALIZAR.equals(intent.getAction())) {
            atualizador.procurar(true, true);  // tocou em "Atualizar" na notificação
        }
    }

    private String endereco() {
        return prefs.getString("endereco", ENDERECO_PADRAO);
    }

    private void carregar() {
        comErro = false;
        web.loadUrl(endereco());
    }

    private void mostrarErro() {
        comErro = true;
        String html = "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
                + "<style>body{background:#0b111c;color:#f1f5f9;font-family:sans-serif;text-align:center;"
                + "padding:80px 24px}h2{font-size:20px}p{color:#94a3b8;line-height:1.5}"
                + "button{display:block;width:100%;margin-top:12px;padding:16px;border:0;border-radius:14px;"
                + "font-size:16px}.a{background:#38bdf8;color:#06202e;font-weight:bold}.b{background:#1e293a;"
                + "color:#94a3b8}</style></head><body><div style='font-size:48px;color:#38bdf8'>❄</div>"
                + "<h2>Sem conexão com o notebook</h2>"
                + "<p>Confira se o celular está no Wi-Fi de casa e se o painel está aberto no notebook.</p>"
                + "<p style='font-size:13px'>" + endereco() + "</p>"
                + "<button class='a' onclick='App.tentar()'>Tentar de novo</button>"
                + "<button class='b' onclick='App.mudar()'>Mudar endereço</button>"
                + "<button class='b' onclick='App.procurarAtualizacao()'>Procurar atualização do app</button>"
                + "<p style='font-size:12px'>Tentando de novo a cada 5 segundos…</p></body></html>";
        web.loadDataWithBaseURL(null, html, "text/html", "utf-8", null);
        handler.postDelayed(() -> {
            if (comErro) {
                carregar();
            }
        }, 5000);
    }

    private void mudarEndereco() {
        EditText campo = new EditText(this);
        campo.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        campo.setText(endereco());
        new AlertDialog.Builder(this)
                .setTitle("Endereço do painel")
                .setMessage("Aparece no painel ao clicar em \"Celular\".")
                .setView(campo)
                .setPositiveButton("Salvar", (d, w) -> {
                    String novo = campo.getText().toString().trim();
                    if (!novo.startsWith("http")) {
                        novo = "http://" + novo;
                    }
                    prefs.edit().putString("endereco", novo).apply();
                    carregar();
                })
                .setNegativeButton("Cancelar", null)
                .show();
    }

    /** Botões da tela de erro chamam estes métodos. */
    private class Ponte {
        @JavascriptInterface
        public void tentar() {
            handler.post(MainActivity.this::carregar);
        }

        @JavascriptInterface
        public String versao() {
            return Atualizador.nomeVersao(MainActivity.this);
        }

        @JavascriptInterface
        public void procurarAtualizacao() {
            handler.post(() -> atualizador.procurar(true));
        }

        /** Entrou ou saiu da conta: grava o login no disco e redesenha o widget com ele. */
        @JavascriptInterface
        public void sessaoMudou() {
            CookieManager.getInstance().flush();
            Intent i = new Intent(MainActivity.this, WidgetClima.class);
            i.setAction(WidgetClima.ATUALIZAR);
            sendBroadcast(i);
        }

        @JavascriptInterface
        public void mudar() {
            handler.post(MainActivity.this::mudarEndereco);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
        if (comErro) {
            carregar();
        }
    }

    @Override
    protected void onPause() {
        CookieManager.getInstance().flush();  // o widget usa o mesmo login do app
        web.onPause();
        super.onPause();
    }
}
