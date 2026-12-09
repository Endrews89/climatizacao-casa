package br.endrews.climatizacao;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.view.View;
import android.webkit.CookieManager;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * Widget da tela inicial: os ares com temperatura, estado e botão de ligar/desligar.
 * Lê e envia comandos para o painel que roda no notebook (mesmo endereço do app).
 */
public class WidgetClima extends AppWidgetProvider {
    private static final String LIGAR = "br.endrews.climatizacao.LIGAR";
    private static final String TEMP = "br.endrews.climatizacao.TEMP";
    static final String ATUALIZAR = "br.endrews.climatizacao.ATUALIZAR";

    private static final int[] LINHA = {R.id.linha0, R.id.linha1, R.id.linha2};
    private static final int[] CORPO = {R.id.corpo0, R.id.corpo1, R.id.corpo2};
    private static final int[] NOME = {R.id.nome0, R.id.nome1, R.id.nome2};
    private static final int[] INFO = {R.id.info0, R.id.info1, R.id.info2};
    private static final int[] ALVO = {R.id.alvo0, R.id.alvo1, R.id.alvo2};
    private static final int[] POWER = {R.id.power0, R.id.power1, R.id.power2};
    private static final int[] MENOS = {R.id.menos0, R.id.menos1, R.id.menos2};
    private static final int[] MAIS = {R.id.mais0, R.id.mais1, R.id.mais2};

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        trabalhar(ctx, null);
    }

    @Override
    public void onReceive(Context ctx, Intent intent) {
        super.onReceive(ctx, intent);
        String acao = intent.getAction();
        if (LIGAR.equals(acao) || TEMP.equals(acao) || ATUALIZAR.equals(acao)) {
            trabalhar(ctx, intent);
        }
    }

    /** Rede não pode rodar na thread principal: faz tudo numa thread à parte. */
    private void trabalhar(Context ctx, Intent intent) {
        final PendingResult pendente = goAsync();
        final Context app = ctx.getApplicationContext();
        new Thread(() -> {
            try {
                if (intent != null && LIGAR.equals(intent.getAction())) {
                    int i = intent.getIntExtra("i", 0);
                    boolean valor = intent.getBooleanExtra("valor", true);
                    // resposta imediata na tela; o estado real chega logo depois
                    RemoteViews rv = new RemoteViews(app.getPackageName(), R.layout.widget_clima);
                    rv.setTextViewText(INFO[i], "⟳ Enviando…");
                    rv.setImageViewResource(POWER[i], valor ? R.drawable.ic_power_on : R.drawable.ic_power_off);
                    rv.setInt(POWER[i], "setBackgroundResource", valor ? R.drawable.botao_on : R.drawable.botao_off);
                    aplicarParcial(app, rv);
                    enviar(app, "{\"acao\":\"ligar\",\"i\":" + i + ",\"valor\":" + valor + "}");
                    Thread.sleep(2500);
                    desenhar(app);
                    Thread.sleep(3500);  // o LG demora um pouco mais para confirmar
                } else if (intent != null && TEMP.equals(intent.getAction())) {
                    int i = intent.getIntExtra("i", 0);
                    int passo = intent.getIntExtra("passo", 1);
                    SharedPreferences w = app.getSharedPreferences("widget", Context.MODE_PRIVATE);
                    double atual = Double.longBitsToDouble(w.getLong("alvo" + i, Double.doubleToLongBits(Double.NaN)));
                    if (Double.isNaN(atual)) {
                        enviar(app, "{\"acao\":\"temp\",\"i\":" + i + ",\"valor\":" + passo + "}");
                    } else {
                        // mostra a temperatura nova na hora e manda o valor exato (vários toques seguidos somam)
                        double degrau = Double.longBitsToDouble(w.getLong("passo" + i, Double.doubleToLongBits(0.5)));
                        double novo = Math.max(16, Math.min(30, atual + passo * degrau));
                        w.edit().putLong("alvo" + i, Double.doubleToLongBits(novo))
                                .putLong("pend" + i, Double.doubleToLongBits(novo))
                                .putLong("pend_t" + i, System.currentTimeMillis()).commit();
                        RemoteViews rv = new RemoteViews(app.getPackageName(), R.layout.widget_clima);
                        rv.setTextViewText(ALVO[i], numero(novo) + "°");
                        rv.setTextViewText(INFO[i], "⟳ Enviando…");
                        aplicarParcial(app, rv);
                        enviar(app, "{\"acao\":\"temp_alvo\",\"i\":" + i + ",\"valor\":" + novo + "}");
                    }
                    Thread.sleep(3000);
                    desenhar(app);
                    Thread.sleep(4000);
                } else if (intent != null) {
                    mostrar(app, R.id.status, "Atualizando…");
                }
                desenhar(app);
            } catch (Exception ignorada) {
                // sem rede: desenhar() já mostra o aviso
            } finally {
                pendente.finish();
            }
        }).start();
    }

    private static String endereco(Context ctx) {
        return ctx.getSharedPreferences("config", Context.MODE_PRIVATE)
                .getString("endereco", "http://192.168.1.194:8080");
    }

    private static void mostrar(Context ctx, int id, String texto) {
        RemoteViews rv = new RemoteViews(ctx.getPackageName(), R.layout.widget_clima);
        rv.setTextViewText(id, texto);
        aplicarParcial(ctx, rv);
    }

    private static void aplicarParcial(Context ctx, RemoteViews rv) {
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        mgr.partiallyUpdateAppWidget(mgr.getAppWidgetIds(new ComponentName(ctx, WidgetClima.class)), rv);
    }

    private static void desenhar(Context ctx) {
        RemoteViews rv = new RemoteViews(ctx.getPackageName(), R.layout.widget_clima);
        rv.setOnClickPendingIntent(R.id.topo, abrirApp(ctx));
        rv.setOnClickPendingIntent(R.id.atualizar, transmitir(ctx, ATUALIZAR, 0, false, 99));
        rv.setOnClickPendingIntent(R.id.aviso, transmitir(ctx, ATUALIZAR, 0, false, 99));
        try {
            JSONObject estado = new JSONObject(baixar(ctx));
            JSONArray ares = estado.getJSONArray("ares");
            SharedPreferences w = ctx.getSharedPreferences("widget", Context.MODE_PRIVATE);
            SharedPreferences.Editor ed = w.edit();
            int ligados = 0;
            for (int i = 0; i < LINHA.length; i++) {
                if (i >= ares.length()) {
                    rv.setViewVisibility(LINHA[i], View.GONE);
                    continue;
                }
                JSONObject a = ares.getJSONObject(i);
                boolean on = a.optBoolean("ligado");
                if (on) {
                    ligados++;
                }
                rv.setViewVisibility(LINHA[i], View.VISIBLE);
                rv.setTextViewText(NOME[i], a.optString("icone") + "  " + a.optString("comodo"));
                String status = on ? "● Ligado" : "● Desligado";
                String pill = a.optJSONArray("pill") != null ? a.getJSONArray("pill").optString(0) : "";
                if (!pill.contains("Ligado") && !pill.contains("Desligado") && !pill.isEmpty()) {
                    status = pill;  // conectando, enviando, erro...
                }
                rv.setTextViewText(INFO[i], status + " · Ambiente " + numero(a, "ambiente") + "°");
                rv.setTextColor(INFO[i], on ? 0xFF34D399 : 0xFF94A3B8);
                // guarda a temperatura e o degrau (Midea: 1 °C, LG: 0,5 °C) para o − / + responder na hora
                double alvo = a.isNull("alvo") ? Double.NaN : a.optDouble("alvo", Double.NaN);
                double pend = Double.longBitsToDouble(w.getLong("pend" + i, Double.doubleToLongBits(Double.NaN)));
                boolean esperando = System.currentTimeMillis() - w.getLong("pend_t" + i, 0) < 10000;
                if (esperando && !Double.isNaN(pend) && pend != alvo) {
                    alvo = pend;  // o ar ainda não confirmou o último toque: mantém o valor pedido
                }
                ed.putLong("alvo" + i, Double.doubleToLongBits(alvo));
                ed.putLong("passo" + i, Double.doubleToLongBits(a.optString("marca").contains("Midea") ? 1.0 : 0.5));
                rv.setTextViewText(ALVO[i], (Double.isNaN(alvo) ? "--" : numero(alvo)) + "°");
                rv.setTextColor(ALVO[i], on ? 0xFFF1F5F9 : 0xFF5B677A);
                rv.setImageViewResource(POWER[i], on ? R.drawable.ic_power_on : R.drawable.ic_power_off);
                rv.setInt(POWER[i], "setBackgroundResource", on ? R.drawable.botao_on : R.drawable.botao_off);
                rv.setOnClickPendingIntent(POWER[i], transmitir(ctx, LIGAR, i, !on, i * 2 + (on ? 1 : 0)));
                rv.setOnClickPendingIntent(CORPO[i], abrirApp(ctx));
                rv.setOnClickPendingIntent(MENOS[i], temperatura(ctx, i, -1));
                rv.setOnClickPendingIntent(MAIS[i], temperatura(ctx, i, 1));
            }
            ed.apply();
            rv.setViewVisibility(R.id.aviso, View.GONE);
            rv.setTextViewText(R.id.titulo, ligados + " de " + ares.length() + " ligado" + (ligados == 1 ? "" : "s"));
            String hora = estado.optString("hora", "");
            rv.setTextViewText(R.id.status, hora.length() >= 5 ? hora.substring(0, 5) : hora);
        } catch (Exception e) {
            for (int linha : LINHA) {
                rv.setViewVisibility(linha, View.GONE);
            }
            rv.setViewVisibility(R.id.aviso, View.VISIBLE);
            if (e instanceof SemLogin) {
                rv.setTextViewText(R.id.aviso, "🔒 Entre na sua conta\nToque para abrir o app");
                rv.setOnClickPendingIntent(R.id.aviso, abrirApp(ctx));
            } else {
                rv.setTextViewText(R.id.aviso, "Sem conexão com o notebook\nWi-Fi de casa? Toque para tentar de novo");
            }
            rv.setTextViewText(R.id.titulo, "ArCasa");
            rv.setTextViewText(R.id.status, "");
        }
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        mgr.updateAppWidget(new ComponentName(ctx, WidgetClima.class), rv);
    }

    private static String numero(JSONObject a, String chave) {
        if (a.isNull(chave)) {
            return "--";
        }
        double v = a.optDouble(chave, Double.NaN);
        if (Double.isNaN(v)) {
            return "--";
        }
        return numero(v);
    }

    private static String numero(double v) {
        if (v == Math.floor(v)) {
            return String.valueOf((int) v);
        }
        return String.format(new Locale("pt", "BR"), "%.1f", v);
    }

    private static PendingIntent abrirApp(Context ctx) {
        Intent i = new Intent(ctx, MainActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        return PendingIntent.getActivity(ctx, 1000, i,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private static PendingIntent transmitir(Context ctx, String acao, int i, boolean valor, int codigo) {
        Intent intent = new Intent(ctx, WidgetClima.class);
        intent.setAction(acao);
        intent.putExtra("i", i);
        intent.putExtra("valor", valor);
        return PendingIntent.getBroadcast(ctx, codigo, intent,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private static PendingIntent temperatura(Context ctx, int i, int passo) {
        Intent intent = new Intent(ctx, WidgetClima.class);
        intent.setAction(TEMP);
        intent.putExtra("i", i);
        intent.putExtra("passo", passo);
        return PendingIntent.getBroadcast(ctx, 100 + i * 2 + (passo > 0 ? 1 : 0), intent,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    /** Pediu login e este celular não está conectado: o app precisa ser aberto para entrar. */
    static class SemLogin extends Exception {
    }

    /** O widget usa o mesmo login do app (o cookie guardado pelo WebView). */
    private static void login(Context ctx, HttpURLConnection c) {
        try {
            String cookie = CookieManager.getInstance().getCookie(endereco(ctx));
            if (cookie != null) {
                c.setRequestProperty("Cookie", cookie);
            }
        } catch (Exception ignorada) {
            // sem WebView no aparelho: segue sem login
        }
    }

    private static String baixar(Context ctx) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(endereco(ctx) + "/api/estado").openConnection();
        c.setConnectTimeout(2500);
        c.setReadTimeout(3000);
        login(ctx, c);
        if (c.getResponseCode() == 401) {
            c.disconnect();
            throw new SemLogin();
        }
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

    private static void enviar(Context ctx, String json) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(endereco(ctx) + "/api/comando").openConnection();
        c.setConnectTimeout(2500);
        c.setReadTimeout(3000);
        c.setRequestMethod("POST");
        c.setDoOutput(true);
        c.setRequestProperty("Content-Type", "application/json");
        login(ctx, c);
        try (OutputStream out = c.getOutputStream()) {
            out.write(json.getBytes(StandardCharsets.UTF_8));
        }
        c.getResponseCode();
        c.disconnect();
    }
}
