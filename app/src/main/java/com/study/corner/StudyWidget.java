package com.study.corner;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.widget.RemoteViews;
import java.util.Calendar;
import org.json.JSONArray;
import org.json.JSONObject;

/** Home-screen widget: this week's study minutes and the nearest exam. */
public class StudyWidget extends AppWidgetProvider {
    static void save(Context c, String json) {
        c.getSharedPreferences("widget", Context.MODE_PRIVATE).edit().putString("data", json).apply();
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        draw(c, m, m.getAppWidgetIds(new ComponentName(c, StudyWidget.class)));
    }

    @Override public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        draw(c, m, ids);
    }

    private static Calendar midnight() {
        Calendar t = Calendar.getInstance();
        t.set(Calendar.HOUR_OF_DAY, 0);
        t.set(Calendar.MINUTE, 0);
        t.set(Calendar.SECOND, 0);
        t.set(Calendar.MILLISECOND, 0);
        return t;
    }

    private static String monday() {
        Calendar t = midnight();
        t.add(Calendar.DAY_OF_MONTH, -((t.get(Calendar.DAY_OF_WEEK) + 5) % 7));
        return String.format(java.util.Locale.US, "%04d-%02d-%02d", t.get(Calendar.YEAR), t.get(Calendar.MONTH) + 1, t.get(Calendar.DAY_OF_MONTH));
    }

    private static String dur(int m) {
        if (m < 60) return m + " دقيقة";
        int h = m / 60, r = m % 60;
        String hs = h == 1 ? "ساعة" : h == 2 ? "ساعتين" : h <= 10 ? h + " ساعات" : h + " ساعة";
        return r == 0 ? hs : hs + " و" + r + " دقيقة";
    }

    private static void draw(Context c, AppWidgetManager m, int[] ids) {
        if (ids == null || ids.length == 0) return;
        int min = 0, goal = 600;
        String exam = "";
        try {
            JSONObject d = new JSONObject(c.getSharedPreferences("widget", Context.MODE_PRIVATE).getString("data", "{}"));
            goal = Math.max(1, d.optInt("goal", 600));
            if (monday().equals(d.optString("week"))) min = d.optInt("min");
            JSONArray list = d.optJSONArray("exams");
            long best = -1;
            for (int i = 0; list != null && i < list.length(); i++) {
                JSONObject e = list.getJSONObject(i);
                String[] p = e.optString("d").split("-");
                if (p.length != 3) continue;
                Calendar t = midnight();
                t.set(Integer.parseInt(p[0]), Integer.parseInt(p[1]) - 1, Integer.parseInt(p[2]));
                long days = Math.round((t.getTimeInMillis() - midnight().getTimeInMillis()) / 86400000.0);
                if (days < 0 || (best >= 0 && days >= best)) continue;
                best = days;
                String when = days == 0 ? "النهارده" : days == 1 ? "بكرة" : "بعد " + days + " يوم";
                exam = "امتحان " + e.optString("n") + " " + when;
            }
        } catch (Exception ignored) { }
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget);
        v.setTextViewText(R.id.w_min, dur(min));
        v.setTextViewText(R.id.w_goal, "الأسبوع ده، من " + dur(goal));
        v.setProgressBar(R.id.w_bar, 100, Math.min(100, min * 100 / goal), false);
        v.setTextViewText(R.id.w_exam, exam.isEmpty() ? "يلا نذاكر" : exam);
        v.setOnClickPendingIntent(R.id.w_root, PendingIntent.getActivity(c, 4,
                c.getPackageManager().getLaunchIntentForPackage(c.getPackageName()), PendingIntent.FLAG_IMMUTABLE));
        m.updateAppWidget(ids, v);
    }
}
