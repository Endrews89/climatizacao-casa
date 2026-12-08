package br.endrews.climatizacao;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.os.Build;

/**
 * Confere o GitHub a cada ~3 horas, mesmo com o app fechado. Se tiver versão nova,
 * mostra uma notificação com o botão "Atualizar".
 */
public class VerificaAtualizacao extends JobService {
    private static final int ID_TAREFA = 42;
    private static final int ID_NOTIFICACAO = 7;
    private static final String CANAL = "atualizacoes";

    /** Chamado ao abrir o app: agenda a conferência periódica (uma vez só). */
    static void agendar(Context ctx) {
        JobScheduler js = (JobScheduler) ctx.getSystemService(Context.JOB_SCHEDULER_SERVICE);
        if (js == null || js.getPendingJob(ID_TAREFA) != null) {
            return;
        }
        JobInfo tarefa = new JobInfo.Builder(ID_TAREFA, new ComponentName(ctx, VerificaAtualizacao.class))
                .setPeriodic(3L * 60 * 60 * 1000)
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setPersisted(true)  // continua depois de reiniciar o celular
                .build();
        js.schedule(tarefa);
    }

    @Override
    public boolean onStartJob(JobParameters params) {
        new Thread(() -> {
            try {
                PackageInfo novo = Atualizador.checar(this, false);
                SharedPreferences p = getSharedPreferences("config", MODE_PRIVATE);
                if (novo != null && p.getInt("notificado", 0) != novo.versionCode) {
                    notificar(this, novo.versionName);
                    p.edit().putInt("notificado", novo.versionCode).apply();
                }
            } catch (Exception ignorada) {
                // sem internet agora: tenta na próxima
            }
            jobFinished(params, false);
        }).start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters params) {
        return true;
    }

    static void notificar(Context ctx, String versao) {
        NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) {
            return;
        }
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel(CANAL, "Atualizações do app",
                    NotificationManager.IMPORTANCE_DEFAULT));
        }
        Intent abrir = new Intent(ctx, MainActivity.class).setAction(Atualizador.ACAO_ATUALIZAR)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        PendingIntent pi = PendingIntent.getActivity(ctx, 3000, abrir,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(ctx, CANAL) : new Notification.Builder(ctx);
        b.setSmallIcon(android.R.drawable.stat_sys_download_done)
                .setContentTitle("Atualização do Climatização")
                .setContentText("Versão " + versao + " disponível. Toque para atualizar.")
                .setContentIntent(pi)
                .setAutoCancel(true)
                .addAction(new Notification.Action.Builder(null, "Atualizar", pi).build());
        nm.notify(ID_NOTIFICACAO, b.build());
    }
}
