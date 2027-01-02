package com.loxpanel.spike

import java.util.Locale

/**
 * Sprache der eigenen Bildschirme der App (Einrichtung, Begleit-Tablet,
 * Fehlerseite, Benachrichtigungen, Wetter-Einblendung): Deutsch, wenn das
 * Gerät auf Deutsch steht, sonst Englisch. Die Visu selbst folgt der Sprache
 * ihrer Ansicht im Konfigurator, nicht dieser.
 */
object Sprache {
    /** Steht das Gerät auf Deutsch? Wird bei jedem Aufruf gelesen, damit ein
     *  Sprachwechsel in Android ohne Neustart der App wirkt. */
    fun deutsch(): Boolean = Locale.getDefault().language == "de"

    /** Zahlenformat passend zur Sprache (Dezimalkomma nur auf Deutsch). */
    fun zahlen(): Locale = if (deutsch()) Locale.GERMANY else Locale.US
}

/** Text in der Sprache des Geräts: [de] auf deutschen Geräten, sonst [en]. */
fun tx(de: String, en: String): String = if (Sprache.deutsch()) de else en
