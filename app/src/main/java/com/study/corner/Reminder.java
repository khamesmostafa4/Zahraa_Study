package com.study.corner;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONObject;

/** Reminds when the app has not been opened for a while; every visit pushes the alarm back. */
public class Reminder extends BroadcastReceiver {
    static final int ID = 1;
    private static final String ACTION = "com.study.corner.REMIND";
    private static final String ACTION_UPD = "com.study.corner.UPDCHECK";
    private static final String CHANNEL = "remind";
    private static final String CHANNEL_UPD = "update";
    private static final long UPD_EVERY_MS = 6L * 3600 * 1000;
    private static final int QUIET_FROM = 23, QUIET_TO = 9;
    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("reminder", Context.MODE_PRIVATE);
    }

    static void setHours(Context c, int hours) {
        prefs(c).edit().putInt("hours", hours).apply();
        schedule(c);
    }

    static void setUser(Context c, String name, boolean female) {
        prefs(c).edit().putString("name", name).putBoolean("female", female).apply();
    }

    private static String message(Context c) {
        String name = prefs(c).getString("name", "");
        String ya = name.isEmpty() ? "" : " يا " + name;
        String you = prefs(c).getBoolean("female", false) ? "ي" : "";
        String[] all = {
            (name.isEmpty() ? "" : "يا " + name + "، ") + "فين المذاكرة؟",
            "جلسة صغيرة واحدة وخلاص" + ya + "، يلا بينا",
            "المحاضرات مستنياك" + you + ya,
            "خطوة صغيرة دلوقتي" + ya + " أحسن من كتير بعدين"
        };
        return all[(int) (Math.random() * all.length)];
    }

    static void schedule(Context c) {
        AlarmManager alarms = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        PendingIntent pi = PendingIntent.getBroadcast(c, 0, new Intent(c, Reminder.class).setAction(ACTION),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        alarms.cancel(pi);
        int hours = prefs(c).getInt("hours", 3);
        if (hours <= 0) return;
        Calendar t = Calendar.getInstance();
        t.add(Calendar.HOUR_OF_DAY, hours);
        if (quiet(t)) {
            if (t.get(Calendar.HOUR_OF_DAY) >= QUIET_FROM) t.add(Calendar.DAY_OF_MONTH, 1);
            t.set(Calendar.HOUR_OF_DAY, QUIET_TO);
            t.set(Calendar.MINUTE, 0);
        }
        alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t.getTimeInMillis(), pi);
    }

    private static boolean quiet(Calendar t) {
        int h = t.get(Calendar.HOUR_OF_DAY);
        return h >= QUIET_FROM || h < QUIET_TO;
    }

    /** The app hands over where to look for new releases; a background check then runs every few hours. */
    static void setUpdateCfg(Context c, String repo, String token, boolean notify) {
        prefs(c).edit().putString("repo", repo == null ? "" : repo).putString("token", token == null ? "" : token)
                .putBoolean("updnotify", notify).apply();
        scheduleUpdate(c);
    }

    static void scheduleUpdate(Context c) {
        AlarmManager alarms = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        PendingIntent pi = PendingIntent.getBroadcast(c, 2, new Intent(c, Reminder.class).setAction(ACTION_UPD),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        alarms.cancel(pi);
        SharedPreferences p = prefs(c);
        if (!p.getBoolean("updnotify", true) || p.getString("repo", "").isEmpty()) return;
        alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, System.currentTimeMillis() + UPD_EVERY_MS, pi);
    }

    private static int[] nums(String s) {
        ArrayList<Integer> l = new ArrayList<>();
        Matcher m = Pattern.compile("\\d+").matcher(s == null ? "" : s);
        while (m.find()) {
            try { l.add(Integer.parseInt(m.group())); } catch (NumberFormatException e) { l.add(0); }
        }
        int[] r = new int[l.size()];
        for (int i = 0; i < r.length; i++) r[i] = l.get(i);
        return r;
    }

    private static boolean isNewer(String a, String b) {
        int[] x = nums(a), y = nums(b);
        for (int i = 0; i < Math.max(x.length, y.length); i++) {
            int d = (i < x.length ? x[i] : 0) - (i < y.length ? y[i] : 0);
            if (d != 0) return d > 0;
        }
        return false;
    }

    /** Runs off the main thread. Tells the person about a new release once, and only while the app is closed. */
    private static void checkUpdate(Context c) throws Exception {
        SharedPreferences p = prefs(c);
        String repo = p.getString("repo", "");
        if (!p.getBoolean("updnotify", true) || !repo.matches("[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")) return;
        HttpURLConnection h = (HttpURLConnection) new URL("https://api.github.com/repos/" + repo + "/releases/latest").openConnection();
        h.setConnectTimeout(10000);
        h.setReadTimeout(15000);
        h.setRequestProperty("Accept", "application/vnd.github+json");
        h.setRequestProperty("User-Agent", "yalla-mozakra");
        String k = p.getString("token", "").replaceAll("[^\\x21-\\x7E]", "");
        if (!k.isEmpty()) h.setRequestProperty("Authorization", "Bearer " + k);
        if (h.getResponseCode() != 200) return;
        ByteArrayOutputStream buf = new ByteArrayOutputStream();
        try (InputStream in = h.getInputStream()) {
            byte[] b = new byte[16384];
            int n;
            while ((n = in.read(b)) > 0 && buf.size() < 2000000) buf.write(b, 0, n);
        }
        String tag = new JSONObject(buf.toString("UTF-8")).optString("tag_name", "");
        String cur = c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName;
        if (tag.isEmpty() || !isNewer(tag, cur) || tag.equals(p.getString("seen", ""))) return;
        if (MainActivity.visible || quiet(Calendar.getInstance())) return; // tried again at the next check
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (!nm.areNotificationsEnabled()) return;
        nm.createNotificationChannel(new NotificationChannel(CHANNEL_UPD, "تحديثات التطبيق", NotificationManager.IMPORTANCE_DEFAULT));
        String you = p.getBoolean("female", false) ? "ي" : "";
        PendingIntent open = PendingIntent.getActivity(c, 3,
                c.getPackageManager().getLaunchIntentForPackage(c.getPackageName()), PendingIntent.FLAG_IMMUTABLE);
        nm.notify(2, new Notification.Builder(c, CHANNEL_UPD)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle("تحديث جديد لـ YallaStudy")
                .setContentText("نزلت نسخة " + tag + ". افتح" + you + " التطبيق واضغط" + you + " نزّل وثبّت")
                .setContentIntent(open)
                .setAutoCancel(true)
                .build());
        p.edit().putString("seen", tag).apply();
    }

    // also runs after a reboot or an update, which clear alarms
    @Override public void onReceive(Context c, Intent intent) {
        if (ACTION_UPD.equals(intent.getAction())) {
            scheduleUpdate(c);
            final PendingResult pending = goAsync();
            new Thread(() -> {
                try { checkUpdate(c); } catch (Exception ignored) { } finally { pending.finish(); }
            }).start();
            return;
        }
        if (ACTION.equals(intent.getAction()) && !MainActivity.visible && !quiet(Calendar.getInstance())) show(c);
        schedule(c);
        scheduleUpdate(c);
    }

    private static void show(Context c) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL, "تذكير المذاكرة", NotificationManager.IMPORTANCE_DEFAULT));
        PendingIntent open = PendingIntent.getActivity(c, 1,
                c.getPackageManager().getLaunchIntentForPackage(c.getPackageName()), PendingIntent.FLAG_IMMUTABLE);
        nm.notify(ID, new Notification.Builder(c, CHANNEL)
                .setSmallIcon(R.drawable.ic_note)
                .setContentTitle("YallaStudy")
                .setContentText(message(c))
                .setContentIntent(open)
                .setAutoCancel(true)
                .build());
    }
}
