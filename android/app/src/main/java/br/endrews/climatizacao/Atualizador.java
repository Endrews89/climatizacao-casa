package br.endrews.climatizacao;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageInstaller;
import android.os.Build;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * Procura uma versão nova do app no GitHub (Releases → "App Android") e instala por cima,
 * sem precisar desinstalar. O Android mostra a tela de confirmação de sempre.
 */
public class Atualizador {
    static final String ACAO_STATUS = "br.endrews.climatizacao.STATUS_INSTALACAO";
    static final String ACAO_ATUALIZAR = "br.endrews.climatizacao.ATUALIZAR_AGORA";
    private static final String RELEASE =
            "https://api.github.com/repos/Endrews89/climatizacao-casa/releases/tags/app-android";
    private static final long INTERVALO_AUTOMATICO = 10L * 60 * 1000;  // ao abrir o app: no máximo a cada 10 min

    private final Activity act;
    private final SharedPreferences prefs;
    private boolean ocupado = false;

    Atualizador(Activity act) {
        this.act = act;
        this.prefs = act.getSharedPreferences("config", Context.MODE_PRIVATE);
    }

    static int versaoAtual(Context ctx) {
        try {
            PackageInfo pi = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0);
            return pi.versionCode;
        } catch (Exception e) {
            return 0;
        }
    }

    static String nomeVersao(Context ctx) {
        try {
            return ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "?";
        }
    }

    /** Ao abrir o app: confere em silêncio. */
    void conferirSozinho() {
        long ultima = prefs.getLong("ultima_conferencia", 0);
        if (System.currentTimeMillis() - ultima > INTERVALO_AUTOMATICO) {
            procurar(false);
        }
    }

    /** @param avisar mostra mensagem mesmo quando não há nada novo (botão "Procurar atualização"). */
    void procurar(boolean avisar) {
        procurar(avisar, false);
    }

    /** @param direto vindo da notificação "Atualizar": instala sem perguntar de novo. */
    void procurar(boolean avisar, boolean direto) {
        if (ocupado) {
            return;
        }
        ocupado = true;
        if (avisar) {
            aviso("Procurando atualização…");
        }
        new Thread(() -> {
            try {
                prefs.edit().putLong("ultima_conferencia", System.currentTimeMillis()).apply();
                PackageInfo novo = checar(act, avisar);
                File apk = arquivo(act);
                if (novo == null) {
                    if (avisar) {
                        aviso("O app já está na versão mais nova (" + nomeVersao(act) + ")");
                    }
                    ocupado = false;
                    return;
                }
                if (direto) {
                    instalar(apk);
                    return;
                }
                String nome = novo.versionName;
                act.runOnUiThread(() -> new AlertDialog.Builder(act)
                        .setTitle("Atualização disponível")
                        .setMessage("Versão " + nome + " do Climatização. Instalar agora?")
                        .setPositiveButton("Atualizar", (d, w) -> instalar(apk))
                        .setNegativeButton("Depois", (d, w) -> ocupado = false)
                        .setOnCancelListener(d -> ocupado = false)
                        .show());
            } catch (Exception e) {
                ocupado = false;
                if (avisar) {
                    aviso("Não consegui procurar atualização: " + e.getMessage());
                }
            }
        }).start();
    }

    static File arquivo(Context ctx) {
        return new File(ctx.getCacheDir(), "Climatizacao.apk");
    }

    /**
     * Confere o GitHub e baixa o APK se ele mudou. Devolve os dados da versão nova se ela for
     * mais nova que a instalada; senão, null. Usado pelo app e pela conferência em segundo plano.
     */
    static PackageInfo checar(Context ctx, boolean forcar) throws Exception {
        SharedPreferences p = ctx.getSharedPreferences("config", Context.MODE_PRIVATE);
        JSONObject rel = new JSONObject(texto(RELEASE));
        JSONArray assets = rel.getJSONArray("assets");
        String url = null;
        String carimbo = null;
        for (int i = 0; i < assets.length(); i++) {
            JSONObject a = assets.getJSONObject(i);
            if (a.optString("name").endsWith(".apk")) {
                url = a.optString("browser_download_url");
                carimbo = a.optString("updated_at");
            }
        }
        if (url == null) {
            throw new Exception("APK não encontrado no GitHub");
        }
        File apk = arquivo(ctx);
        if (!forcar && carimbo.equals(p.getString("apk_conferido", "")) && apk.exists()) {
            PackageInfo ja = ctx.getPackageManager().getPackageArchiveInfo(apk.getAbsolutePath(), 0);
            return ja != null && ja.versionCode > versaoAtual(ctx) ? ja : null;
        }
        baixar(url, apk);
        p.edit().putString("apk_conferido", carimbo).apply();
        PackageInfo novo = ctx.getPackageManager().getPackageArchiveInfo(apk.getAbsolutePath(), 0);
        return novo != null && novo.versionCode > versaoAtual(ctx) ? novo : null;
    }

    private void instalar(File apk) {
        new Thread(() -> {
            try {
                PackageInstaller pi = act.getPackageManager().getPackageInstaller();
                PackageInstaller.SessionParams params =
                        new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
                int id = pi.createSession(params);
                try (PackageInstaller.Session sessao = pi.openSession(id)) {
                    try (OutputStream out = sessao.openWrite("Climatizacao", 0, apk.length());
                         InputStream in = new FileInputStream(apk)) {
                        byte[] buf = new byte[65536];
                        int n;
                        while ((n = in.read(buf)) > 0) {
                            out.write(buf, 0, n);
                        }
                        sessao.fsync(out);
                    }
                    Intent volta = new Intent(act, MainActivity.class).setAction(ACAO_STATUS);
                    int flags = PendingIntent.FLAG_UPDATE_CURRENT
                            | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);
                    PendingIntent pend = PendingIntent.getActivity(act, 2000, volta, flags);
                    sessao.commit(pend.getIntentSender());
                }
            } catch (Exception e) {
                aviso("Falha ao instalar: " + e.getMessage());
            } finally {
                ocupado = false;
            }
        }).start();
    }

    /** Resposta do Android sobre a instalação (chega em MainActivity.onNewIntent). */
    void tratarStatus(Intent intent) {
        int status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent confirmar = intent.getParcelableExtra(Intent.EXTRA_INTENT);
            if (confirmar != null) {
                confirmar.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                act.startActivity(confirmar);
            }
        } else if (status != PackageInstaller.STATUS_SUCCESS) {
            String msg = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE);
            aviso("Atualização não instalada" + (msg != null ? ": " + msg : ""));
        }
    }

    private void aviso(String msg) {
        act.runOnUiThread(() -> Toast.makeText(act, msg, Toast.LENGTH_LONG).show());
    }

    private static String texto(String url) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(8000);
        c.setReadTimeout(10000);
        c.setRequestProperty("Accept", "application/vnd.github+json");
        try (InputStream in = c.getInputStream()) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
            return out.toString("UTF-8");
        } finally {
            c.disconnect();
        }
    }

    private static void baixar(String url, File destino) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setInstanceFollowRedirects(true);  // o GitHub redireciona para o servidor de arquivos
        c.setConnectTimeout(8000);
        c.setReadTimeout(30000);
        try (InputStream in = c.getInputStream(); OutputStream out = new FileOutputStream(destino)) {
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
        } finally {
            c.disconnect();
        }
    }
}
