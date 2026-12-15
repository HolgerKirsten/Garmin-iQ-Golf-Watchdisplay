package club.prayforpar.companion;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import com.garmin.android.connectiq.ConnectIQ;
import com.garmin.android.connectiq.IQApp;
import com.garmin.android.connectiq.IQDevice;
import java.io.InputStream;
import java.util.HashMap;
import java.util.List;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private static final String WATCH_ID = "7a4f3f58-4f3c-4b42-9c39-000000000103";
    private ConnectIQ sdk;
    private TextView status;
    private Button send;
    private boolean ready;
    private boolean busy;
    private HashMap<String, Object> payload;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        int padding = (int) (24 * getResources().getDisplayMetrics().density);
        layout.setPadding(padding, padding * 2, padding, padding);
        status = new TextView(this);
        status.setText("Garmin Connect wird verbunden …");
        layout.addView(status);
        Button open = new Button(this);
        open.setText("Runden-Snapshot öffnen");
        open.setOnClickListener(v -> startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE).setType("application/json"), 1));
        layout.addView(open);
        send = new Button(this);
        send.setText("An Garmin-Uhr senden");
        send.setOnClickListener(v -> chooseDevice());
        layout.addView(send);
        setContentView(layout);
        refreshButton();
        try {
            sdk = ConnectIQ.getInstance(this, ConnectIQ.IQConnectType.WIRELESS);
            sdk.initialize(this, true, new ConnectIQ.ConnectIQListener() {
                @Override public void onSdkReady() { setReady(true, "Garmin Connect bereit."); }
                @Override public void onSdkShutDown() { setReady(false, "Garmin Connect getrennt."); }
                @Override public void onInitializeError(ConnectIQ.IQSdkErrorStatus error) {
                    setReady(false, "Garmin Connect: " + error.name());
                }
            });
        } catch (Exception error) {
            status.setText("Garmin SDK konnte nicht gestartet werden.");
        }
    }

    private void refreshButton() { send.setEnabled(ready && !busy && payload != null); }

    private void setReady(boolean value, String message) {
        runOnUiThread(() -> {
            if (isDestroyed()) return;
            ready = value;
            status.setText(message);
            refreshButton();
        });
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != 1 || result != RESULT_OK || data == null || data.getData() == null) return;
        payload = null;
        try (InputStream stream = getContentResolver().openInputStream(data.getData())) {
            if (stream == null) throw new IllegalArgumentException();
            java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
            byte[] chunk = new byte[8192];
            int count;
            while ((count = stream.read(chunk)) != -1) {
                if (out.size() + count > 524288) throw new IllegalArgumentException();
                out.write(chunk, 0, count);
            }
            byte[] bytes = out.toByteArray();
            JSONObject storage = new JSONObject(new String(bytes, java.nio.charset.StandardCharsets.UTF_8)).getJSONObject("storage");
            HashMap<String, Object> message = new HashMap<>();
            message.put("version", 1);
            for (String key : new String[]{"score", "scoreRelation", "hcp", "fairways", "gir", "putts", "netScore"}) {
                Object value = storage.opt("lastRound." + key);
                if (value instanceof String && ((String) value).length() <= 32) message.put("lastRound." + key, value);
            }
            String score = (String) message.get("lastRound.score");
            String relation = (String) message.get("lastRound.scoreRelation");
            if (score == null || !score.matches("[0-9]{1,4}") || relation == null || !relation.matches("E|[+-][0-9]{1,4}")) {
                throw new IllegalArgumentException();
            }
            double avg = storage.optDouble("lastRound.puttsAvg", Double.NaN);
            if (avg >= 0 && avg < 99) message.put("lastRound.puttsAvg", (float) avg);
            payload = message;
            status.setText("Runde geladen: " + score + " Schläge (" + relation + ").");
        } catch (Exception error) {
            status.setText("Snapshot ungültig oder zu groß. Bitte die Ausgabe von round_sync.py auswählen.");
        }
        refreshButton();
    }

    private void chooseDevice() {
        try {
            List<IQDevice> devices = sdk.getConnectedDevices();
            if (devices == null || devices.isEmpty()) {
                status.setText("Keine Uhr verbunden. Bitte Garmin Connect prüfen.");
                return;
            }
            String[] names = new String[devices.size()];
            for (int i = 0; i < devices.size(); i++) names[i] = devices.get(i).getFriendlyName();
            new AlertDialog.Builder(this).setTitle("Garmin-Uhr auswählen")
                    .setItems(names, (dialog, which) -> transmit(devices.get(which))).show();
        } catch (Exception error) {
            status.setText("Verbundene Uhren konnten nicht abgefragt werden.");
        }
    }

    private void transmit(IQDevice device) {
        if (!ready || busy || payload == null) return;
        busy = true;
        refreshButton();
        status.setText("Snapshot wird gesendet …");
        try {
            sdk.sendMessage(device, new IQApp(WATCH_ID), payload, (target, app, result) ->
                    runOnUiThread(() -> {
                        if (isDestroyed()) return;
                        busy = false;
                        status.setText("Garmin-Übertragung: " + result.name() + ". Anzeige auf der Uhr prüfen.");
                        refreshButton();
                    }));
        } catch (Exception error) {
            busy = false;
            status.setText("Senden fehlgeschlagen. Verbindung und Watchface prüfen.");
            refreshButton();
        }
    }

    @Override protected void onDestroy() {
        if (sdk != null) {
            try { sdk.shutdown(this); } catch (Exception ignored) { }
        }
        super.onDestroy();
    }
}
