package com.loxpanel.spike

import android.Manifest
import android.app.Activity
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.PowerManager
import android.provider.Settings
import android.text.InputType
import android.util.TypedValue
import android.view.Gravity
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/**
 * Einrichtung als Begleit-Tablet (eigene Version, Marco) – ohne adb: Server und Name
 * eintragen, dann Schritt für Schritt die Android-Berechtigungen erteilen. Danach läuft
 * die App nur im Hintergrund; vorn bleibt die andere App (Loxone). Alles Weitere stellt
 * man im LoxPanel-Konfigurator unter Geräte → „Begleit-Tablets“ ein.
 *
 * Erreichbar über die Ersteinrichtung („Nur im Hintergrund“) und danach jederzeit über
 * das App-Symbol von LoxPanel.
 */
class BegleiterEinrichtung : Activity() {

    private lateinit var server: EditText
    private lateinit var name: EditText
    private lateinit var schritte: LinearLayout
    private lateinit var stand: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val pr = getSharedPreferences("begleiter", Context.MODE_PRIVATE)
        val spalte = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(24), dp(24), dp(24), dp(24)) }
        spalte.addView(text(tx("Begleit-Tablet", "Companion tablet"), 22f, true))
        spalte.addView(text(tx("LoxPanel läuft auf diesem Tablet nur im Hintergrund, vorn bleibt eine andere App " +
            "(z. B. die Loxone-App). LoxPanel blendet dort das Wetter ein, schaltet das Display über den " +
            "Bewegungsmelder und arbeitet als BLE-Scanner. Eingestellt wird das im LoxPanel-Konfigurator " +
            "unter Geräte → „Begleit-Tablets“.",
            "LoxPanel only runs in the background on this tablet; another app stays in front " +
            "(e.g. the Loxone app). LoxPanel shows the weather on top of it, switches the display via the " +
            "motion sensor and works as a BLE scanner. This is set up in the LoxPanel configurator " +
            "under Devices → “Companion tablets”."), 15f, false))

        spalte.addView(text(tx("Adresse des LoxPanel-Servers", "Address of the LoxPanel server"), 15f, true))
        server = feld(pr.getString("server", "") ?: "", tx("z. B. ", "e.g. ") + "192.168.1.10:${Visu.PORT}")
        spalte.addView(server)
        spalte.addView(text(tx("Name dieses Tablets (so erscheint es im Konfigurator)", "Name of this tablet (as shown in the configurator)"), 15f, true))
        name = feld(pr.getString("name", "") ?: "", tx("z. B. Flur", "e.g. Hallway"))
        spalte.addView(name)

        spalte.addView(text(tx("Berechtigungen", "Permissions"), 18f, true))
        schritte = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        spalte.addView(schritte)

        stand = text("", 14f, false)
        spalte.addView(stand)
        val knoepfe = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.END }
        knoepfe.addView(Button(this).apply {
            text = tx("Begleit-Modus beenden", "Leave companion mode")
            setOnClickListener { beenden() }
        })
        knoepfe.addView(Button(this).apply {
            text = tx("Speichern und starten", "Save and start")
            setOnClickListener { starten() }
        })
        spalte.addView(knoepfe)
        setContentView(ScrollView(this).apply { addView(spalte) })
    }

    override fun onResume() {
        super.onResume()
        schritteZeichnen()
    }

    // ---- Schritte: Status und Knopf, der die passende Android-Seite öffnet ----

    private class Schritt(val titel: String, val wozu: String, val erledigt: Boolean, val knopf: String, val tun: () -> Unit)

    private fun schritteListe(): List<Schritt> {
        val l = ArrayList<Schritt>()
        l += Schritt(tx("Über anderen Apps einblenden", "Display over other apps"), tx("für das Wetterfeld über der Loxone-App", "for the weather box over the Loxone app"),
            Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(this), tx("Erlauben", "Allow")) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
        }
        val vorne = mutableListOf(Manifest.permission.ACCESS_FINE_LOCATION)
        if (Build.VERSION.SDK_INT >= 31) vorne += Manifest.permission.BLUETOOTH_SCAN
        if (Build.VERSION.SDK_INT >= 33) vorne += Manifest.permission.POST_NOTIFICATIONS
        l += Schritt(tx("Standort, Bluetooth, Benachrichtigungen", "Location, Bluetooth, notifications"),
            tx("für den BLE-Scanner (Android verlangt dafür den Standort)", "for the BLE scanner (Android requires location for it)"),
            vorne.all { erlaubt(it) }, tx("Erlauben", "Allow")) { requestPermissions(vorne.toTypedArray(), 1) }
        if (Build.VERSION.SDK_INT >= 29) {
            l += Schritt(tx("Standort „Immer erlauben“", "Location “Allow all the time”"),
                tx("damit der Scanner auch nach einem Neustart im Hintergrund startet", "so the scanner also starts in the background after a restart"),
                erlaubt(Manifest.permission.ACCESS_BACKGROUND_LOCATION), tx("Erlauben", "Allow")) {
                if (!erlaubt(Manifest.permission.ACCESS_FINE_LOCATION)) stand.text = tx("Zuerst „Standort, Bluetooth …“ erlauben.", "First allow “Location, Bluetooth …”.")
                else requestPermissions(arrayOf(Manifest.permission.ACCESS_BACKGROUND_LOCATION), 2)
            }
        }
        val pm = getSystemService(POWER_SERVICE) as PowerManager
        l += Schritt(tx("Akku-Optimierung aus", "Battery optimization off"), tx("damit Android LoxPanel nicht schlafen legt", "so Android does not put LoxPanel to sleep"),
            Build.VERSION.SDK_INT < 23 || pm.isIgnoringBatteryOptimizations(packageName), tx("Ausnehmen", "Exempt")) {
            startActivity(Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:$packageName")))
        }
        val dpm = getSystemService(DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val admin = ComponentName(this, LockAdmin::class.java)
        l += Schritt(tx("Display ausschalten dürfen", "Allow turning the display off"),
            tx("Geräteadministrator, nur „Bildschirm sperren“ – für Display aus per Bewegungsmelder",
                "Device admin, only “Lock screen” – for display off via motion sensor"),
            dpm.isAdminActive(admin), tx("Aktivieren", "Activate")) {
            startActivity(Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN)
                .putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, admin)
                .putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, tx("LoxPanel schaltet das Display aus, wenn der Bewegungsmelder niemanden sieht.",
                    "LoxPanel turns the display off when the motion sensor sees nobody.")))
        }
        val dienste = Settings.Secure.getString(contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES) ?: ""
        l += Schritt(tx("Bedienungshilfe „LoxPanel“ (optional)", "Accessibility service “LoxPanel” (optional)"),
            tx("blendet das Wetter aus, wenn das Menü der Loxone-App offen ist. " +
                "Dort unter „Installierte Apps“ → LoxPanel einschalten.",
                "hides the weather while the Loxone app menu is open. " +
                "Turn on LoxPanel there under “Installed apps”."),
            dienste.contains("$packageName/"), tx("Öffnen", "Open")) { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
        return l
    }

    private fun schritteZeichnen() {
        schritte.removeAllViews()
        for (s in schritteListe()) {
            val zeile = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(0, dp(6), 0, dp(6)) }
            val t = TextView(this).apply {
                text = (if (s.erledigt) "✓  " else "○  ") + s.titel + "\n" + s.wozu
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f)
                setTextColor(if (s.erledigt) Color.rgb(46, 160, 67) else Color.DKGRAY)
            }
            zeile.addView(t, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
            if (!s.erledigt) zeile.addView(Button(this).apply { text = s.knopf; setOnClickListener { s.tun() } })
            schritte.addView(zeile)
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        schritteZeichnen()
    }

    private fun erlaubt(p: String) = checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED

    // ---- Speichern ----

    private fun starten() {
        val s = Visu.serverEingabe(server.text.toString())
        val n = name.text.toString().trim()
        if (s == null) { stand.text = tx("Bitte die Adresse des LoxPanel-Servers eintragen, z. B. ", "Please enter the address of the LoxPanel server, e.g. ") +
            "192.168.1.10:${Visu.PORT}."; return }
        if (!Regex("^[\\wäöüÄÖÜß .\\-]{1,40}$").matches(n)) { stand.text = tx("Bitte einen Namen eintragen (Buchstaben, Zahlen, Leerzeichen).", "Please enter a name (letters, digits, spaces)."); return }
        // Voreinstellungen beim ersten Mal: Loxone-App nach dem Hochfahren öffnen, Weckdienst an
        val sa = getSharedPreferences("startapp", Context.MODE_PRIVATE)
        if (sa.getString("paket", "").isNullOrEmpty() && installiert("com.loxone.kerberos"))
            sa.edit().putString("paket", "com.loxone.kerberos").apply()
        if (!WachDienst.an(this)) WachDienst.setzen(this, true)
        BegleiterDienst.setzen(this, Intent().putExtra("begleiterServer", s).putExtra("begleiterName", n))
        stand.text = tx("Gespeichert. „$n“ meldet sich gleich im LoxPanel-Konfigurator unter Geräte → „Begleit-Tablets“. " +
            "Dort Wetter, Farbe und BLE-Scanner einstellen.",
            "Saved. “$n” will appear shortly in the LoxPanel configurator under Devices → “Companion tablets”. " +
            "Set weather, color and BLE scanner there.")
        // die eingestellte App nach vorn
        StartApp.oeffnen(this)
    }

    private fun beenden() {
        BegleiterDienst.setzen(this, Intent().putExtra("begleiterServer", "").putExtra("begleiterName", ""))
        WetterOverlay.setzen(this, Intent().putExtra("wetter", ""))
        startActivity(Intent(this, ServerActivity::class.java))
        finish()
    }

    private fun installiert(paket: String) = try { packageManager.getPackageInfo(paket, 0); true } catch (_: Exception) { false }

    private fun feld(wert: String, hinweis: String) = EditText(this).apply {
        setText(wert); hint = hinweis; isSingleLine = true
        inputType = InputType.TYPE_CLASS_TEXT
        setTextSize(TypedValue.COMPLEX_UNIT_SP, 16f)
    }

    private fun text(inhalt: String, sp: Float, fett: Boolean) = TextView(this).apply {
        text = inhalt; setTextSize(TypedValue.COMPLEX_UNIT_SP, sp)
        if (fett) setTypeface(typeface, Typeface.BOLD)
        setPadding(0, dp(8), 0, dp(4))
    }

    private fun dp(w: Int) = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, w.toFloat(), resources.displayMetrics).toInt()
}
