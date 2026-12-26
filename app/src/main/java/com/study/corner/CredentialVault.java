package com.study.corner;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.security.KeyStore;
import java.nio.charset.StandardCharsets;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Only opaque presence flags cross back to the WebView. */
final class CredentialVault {
    private static final String ALIAS = "ys.credentials.v1";
    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("credentials", Context.MODE_PRIVATE);
    }

    private static SecretKey key() throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if (store.containsAlias(ALIAS)) return (SecretKey) store.getKey(ALIAS, null);
        KeyGenerator gen = KeyGenerator.getInstance("AES", "AndroidKeyStore");
        gen.init(new KeyGenParameterSpec.Builder(ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
        return gen.generateKey();
    }

    static synchronized boolean put(Context c, String slot, String value) {
        if (!"github".equals(slot) && !"gemini".equals(slot) && !"openai".equals(slot)) return false;
        try {
            SharedPreferences.Editor edit = prefs(c).edit();
            if (value.isEmpty()) return edit.remove(slot).commit();
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE, key());
            cipher.updateAAD(slot.getBytes(StandardCharsets.UTF_8));
            String record = Base64.encodeToString(cipher.getIV(), Base64.NO_WRAP) + "."
                    + Base64.encodeToString(cipher.doFinal(value.getBytes(StandardCharsets.UTF_8)), Base64.NO_WRAP);
            return edit.putString(slot, record).commit() && value.equals(get(c, slot));
        } catch (Exception error) { return false; }
    }

    static synchronized String get(Context c, String slot) throws Exception {
        String record = prefs(c).getString(slot, "");
        if (record.isEmpty()) return "";
        int split = record.indexOf('.');
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, key(), new GCMParameterSpec(128,
                Base64.decode(record.substring(0, split), Base64.NO_WRAP)));
        cipher.updateAAD(slot.getBytes(StandardCharsets.UTF_8));
        return new String(cipher.doFinal(Base64.decode(record.substring(split + 1), Base64.NO_WRAP)),
                StandardCharsets.UTF_8);
    }
}
