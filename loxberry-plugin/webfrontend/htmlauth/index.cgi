#!/usr/bin/perl
# LoxBerry-Plugin-Seite fuer LoxPanel – laeuft im LoxBerry-Rahmen (lbheader/
# lbfooter) und LoxBerry-Design (Bootstrap-Klassen).
#  - zeigt den Container-Status (gestoppt, Port belegt ...)
#  - Miniserver-Zugang -> wird an den laufenden Container weitergereicht
#    (POST http://localhost:<port>/api/settings/miniserver), aber nur, wenn
#    dort wirklich LoxPanel antwortet
#  - Buttons zur vollen Oberflaeche (/config, /settings) und Container-Steuerung
#  - Port am LoxBerry einstellen (loxpanel-ctl.sh port, loxpanel_plugin.cfg)
#  - Texte in der Sprache des LoxBerry: templates/lang/language_<sprache>.ini
use strict;
use warnings;
use CGI;
use Encode qw(decode_utf8 encode_utf8);
use JSON qw(encode_json decode_json);
use LWP::UserAgent;
use POSIX qw(strftime);
use LoxBerry::System;
use LoxBerry::Web;

my $cgi     = CGI->new;
my $version = LoxBerry::System::pluginversion() // "";
my $ctl     = "REPLACELBPBINDIR/loxpanel-ctl.sh";
my $log     = "REPLACELBPDATADIR/last_action.log";   # Verlauf der letzten Container-Aktion
my $bdir    = "REPLACELBPDATADIR/backups";           # Konfig-Sicherungen (pre-/postroot.sh nehmen sie ueber Plugin-Updates mit)
my $lbhost  = LoxBerry::System::get_localip() // "localhost";

# Texte der Seite in der Sprache des LoxBerry (templates/lang/language_<sprache>.ini;
# was dort fehlt, kommt aus language_en.ini). Erst nach CGI->new lesen: lblanguage
# legt selbst ein CGI-Objekt an und laese sonst die POST-Daten weg. Die Werte
# sind fertiges HTML; t() setzt fuer {1}, {2} ... die (schon maskierten)
# Argumente ein, tjs() zusaetzlich fuer einen JavaScript-Text in '...'.
my %L = LoxBerry::System::readlanguage(undef, "language.ini");
# Sprache fuer den Link zur Anleitung: deutsch bleibt deutsch, sonst englisch
my $hilfe_lang = (LoxBerry::System::lblanguage() // '') eq 'de' ? 'de' : 'en';
sub t {
    my ($k, @a) = @_;
    my $s = $L{"LP.$k"} // $k;
    $s =~ s/\{(\d)\}/defined $a[$1 - 1] ? $a[$1 - 1] : ''/ge;
    return $s;
}
sub tjs { my $s = t(@_); $s =~ s/\\/\\\\/g; $s =~ s/'/\\'/g; return $s; }

sub h { my $s = shift; $s = "" unless defined $s; $s =~ s/&/&amp;/g; $s =~ s/</&lt;/g; $s =~ s/>/&gt;/g; $s =~ s/"/&quot;/g; return $s; }

# Eine Auskunft von loxpanel-ctl.sh (port, keep, zustand) als Zeilen. Was das
# Plugin einstellt, steht nur dort; das Widget fragt es ab.
sub ctl_auskunft {
    my @zeilen;
    if (-x $ctl && open(my $fh, '-|', $ctl, @_)) {
        @zeilen = <$fh>;
        close $fh;
    }
    chomp @zeilen;
    return @zeilen;
}

# Port am LoxBerry, unter dem LoxPanel laeuft (loxpanel_plugin.cfg, sonst der
# Standard des Skripts)
my ($port) = grep { /^\d+$/ } ctl_auskunft('port');
my $api    = defined $port ? "http://localhost:$port" : undef;

# Schluessel, mit dem diese Seite (hinter der LoxBerry-Anmeldung) die
# Einstellungen von LoxPanel lesen und schreiben darf: LoxPanel legt ihn beim
# Start im Config-Ordner an (bin/zugang.py, plugin-token).
sub plugin_token {
    open(my $fh, '<', "REPLACELBPDATADIR/config/plugin-token") or return '';
    my $t = <$fh> // '';
    close $fh;
    $t =~ s/\s+//g;
    return $t =~ /^[0-9a-f]{32,}$/ ? $t : '';
}
sub lp_ua {
    my ($timeout) = @_;
    my $ua = LWP::UserAgent->new(timeout => $timeout);
    $ua->default_header('X-LoxPanel-Plugin' => plugin_token());
    return $ua;
}

# Antwortet unter $api LoxPanel? -> Einstellungen (Hash) oder undef. Erkannt an
# /api/settings mit "miniserver" und "version" (api_settings in webvisu.py): Belegt
# ein anderes Programm den Port, bekommt es keine Zugangsdaten.
sub loxpanel_einstellungen {
    return undef unless $api;
    my $r = lp_ua(5)->get("$api/api/settings");
    return undef unless $r->is_success;
    my $j = eval { decode_json($r->decoded_content) };
    return (ref($j) eq 'HASH' && ref($j->{miniserver}) eq 'HASH' && ref($j->{version}) eq 'HASH') ? $j : undef;
}

# Warum LoxPanel nicht antwortet, aus "loxpanel-ctl.sh zustand": (Text, Art der
# Meldung). Gestoppt und Port belegt nennen den Weg zurueck.
sub nicht_erreichbar {
    my %z = map { /^(\w+)=(.*)$/ ? ($1 => $2) : () } ctl_auskunft('zustand');
    my $p = h($z{port} // $port // '');
    return (t('DOWN_PORT_BUSY', $p, h($z{belegt})), 'danger') if ($z{belegt} // '') ne '';
    return (t('DOWN_STOPPED', h($z{gestoppt})), 'warning') if ($z{gestoppt} // '') ne '';
    return (t('DOWN_NOT_ANSWERING', $p), 'warning') if ($z{laeuft} // '') eq '1';
    return (t('DOWN_UNREACHABLE'), 'danger');
}

# Eine Steuer-Aktion nicht-blockierend im Hintergrund starten (Ausgabe -> $log,
# das unten live angezeigt wird). Alle drei Standard-Fds umleiten, damit Apache
# die Anfrage sofort abschliesst (sonst Timeout/Fehler 500 bei laengeren Docker-
# Aktionen). Argumente muessen vorab geprueft/shell-sicher sein.
sub launch_bg {
    my ($label, @args) = @_;
    my $q = join(' ', map { "'$_'" } @args);
    my ($los, $fertig) = (t('LOG_STARTED'), t('LOG_DONE'));
    s/['%]//g for ($label, $los, $fertig);   # stehen in date '+...' (Sprachdatei)
    my $sh = "{ date '+[%d.%m %H:%M:%S] $label $los'; $q; "
           . "date '+[%d.%m %H:%M:%S] $label $fertig'; } "
           . "> '$log' 2>&1 < /dev/null &";
    system("/bin/bash", "-c", $sh);
}

# LoxBerry-Zugangsdaten robust auslesen: bevorzugt die dekodierte *_RAW-Variante,
# sonst die (moeglicherweise URL-kodierte) Standardvariante selbst dekodieren.
sub _lox_cred {
    my ($raw, $enc) = @_;
    return $raw if defined $raw && $raw ne '';
    $enc = '' unless defined $enc;
    $enc =~ s/\+/ /g;
    $enc =~ s/%([0-9A-Fa-f]{2})/chr(hex($1))/ge;
    return $enc;
}

# Port des Miniservers aus der LoxBerry-Konfiguration: bei "HTTPS bevorzugen"
# (PreferHttps) der HTTPS-Port, sonst der HTTP-Port. Das Schema waehlt der
# Server am Port (80 = HTTP, sonst HTTPS: _ms_https in webvisu.py).
# PreferHttps kommt je nach LoxBerry als JSON-Wahrheitswert oder als Text.
sub _lox_port {
    my ($m) = @_;
    my $https = $m->{PreferHttps};
    $https = ref($https) ? ($https ? 1 : 0)
           : (defined $https && $https =~ /^\s*(?:1|true|on|yes)\s*$/i ? 1 : 0);
    my $p = ($https && ($m->{PortHttps} // '') =~ /^\s*\d+\s*$/) ? $m->{PortHttps} : $m->{Port};
    return int($p || 443);
}

# Miniserver-Zugang an den Container weiterreichen und Ergebnis-HTML liefern.
# Antwort von /api/settings/miniserver: "error" ist ein fester Text, der Fehler
# des Miniservers steht getrennt in "fehler". "gespeichert" = Miniserver nicht
# erreichbar, Zugang trotzdem gespeichert -> Warnung statt Fehler. Fehlende
# Eingaben kommen als 400 mit JSON: der Container laeuft also.
# decode_json liefert Zeichen, die Seite geht aber ohne Kodierungsschicht als
# UTF-8-Bytes hinaus (der Text unten steht als Bytes im Skript, lbheader setzt
# nur charset=utf-8): die Texte des Servers deshalb selbst nach UTF-8, sonst
# kommt "Port ungueltig" als Latin-1 an.
sub apply_miniserver {
    my ($data) = @_;
    unless (loxpanel_einstellungen()) {
        my ($text, $art) = nicht_erreichbar();
        return "<div class='alert alert-$art'>" . t('MS_NOT_SENT') . " $text</div>";
    }
    my $ua = lp_ua(25);
    my $r  = $ua->post("$api/api/settings/miniserver",
        'Content-Type' => 'application/json', Content => encode_json($data));
    my $j = eval { decode_json($r->decoded_content) };
    if (ref($j) ne 'HASH') {
        return "<div class='alert alert-danger'>" . t('ERROR') . " " . t('MS_BAD_ANSWER') . "</div>" if $r->is_success;
        return "<div class='alert alert-danger'>" . t('DOWN_UNREACHABLE') . "</div>";
    }
    return "<div class='alert alert-success'>" . t('MS_CONNECTED', int($j->{nControls} // 0)) . "</div>"
        if $j->{ok};
    my $text = defined $j->{error} ? h(encode_utf8($j->{error})) : t('UNKNOWN');
    $text .= "<br><small>" . h(encode_utf8($j->{fehler})) . "</small>" if defined $j->{fehler} && $j->{fehler} ne '';
    return $j->{gespeichert} ? "<div class='alert alert-warning'>$text</div>"
                             : "<div class='alert alert-danger'>" . t('ERROR') . " $text</div>";
}

# ---- POST verarbeiten (vor jeder Ausgabe) ----
my $msg = "";
my $refresh = 0;   # nach einer Aktion die Seite per GET nachladen (Live-Verlauf)
# Aktionen nur per POST: ein Link (GET) von woanders loest nichts aus
my $action = ($ENV{REQUEST_METHOD} // '') eq 'POST' ? ($cgi->param('action') // '') : '';
# Formularwerte kommen als UTF-8-Bytes, encode_json erwartet Zeichen (sonst wird
# aus "Küche1" doppelt umgewandelt ein anderes Kennwort)
sub feld { my $v = scalar($cgi->param($_[0])) // ''; return decode_utf8($v); }

if ($action eq 'miniserver') {
    $msg = apply_miniserver({
        host       => feld('host'),
        user       => feld('user'),
        pass       => feld('pass'),
        port       => int((scalar($cgi->param('port')) || 443)),
        verify_tls => ($cgi->param('tls') ? JSON::true : JSON::false),
    });
}
elsif ($action eq 'fromlox') {
    # Miniserver-Zugang aus der zentralen LoxBerry-Konfiguration uebernehmen
    # (erster/niedrigster Miniserver). Admin_RAW/Pass_RAW sind die dekodierten
    # Zugangsdaten.
    my %ms = LoxBerry::System::get_miniservers();
    my $m;
    for my $k (sort { $a <=> $b } keys %ms) { $m = $ms{$k}; last; }
    my $user = $m ? _lox_cred($m->{Admin_RAW}, $m->{Admin}) : '';
    if ($m && ($m->{IPAddress} // '') ne '' && $user eq '') {
        $msg = "<div class='alert alert-danger'>" . t('MS_NO_USER') . "</div>";
    } elsif ($m && ($m->{IPAddress} // '') ne '') {
        $msg = apply_miniserver({
            host       => $m->{IPAddress},
            user       => $user,
            pass       => _lox_cred($m->{Pass_RAW},  $m->{Pass}),
            port       => _lox_port($m),
            verify_tls => JSON::false,
        });
    } else {
        $msg = "<div class='alert alert-danger'>" . t('MS_NONE') . "</div>";
    }
}
elsif ($action eq 'zugang' || $action eq 'zugang_reset') {
    # Kennwort des Konfigurators festlegen oder zuruecksetzen (bin/routen/schutz.py).
    # Diese Seite liegt hinter der LoxBerry-Anmeldung, darum darf sie das ohne
    # das alte Kennwort.
    if (!loxpanel_einstellungen()) {
        my ($text, $art) = nicht_erreichbar();
        $msg = "<div class='alert alert-$art'>" . t('PW_NOT_SENT') . " $text</div>";
    } elsif ($action eq 'zugang_reset') {
        my $r = lp_ua(10)->post("$api/api/zugang/zuruecksetzen", 'Content-Type' => 'application/json', Content => '{}');
        $msg = $r->is_success
            ? "<div class='alert alert-success'>" . t('PW_RESET_OK') . "</div>"
            : "<div class='alert alert-danger'>" . t('PW_RESET_FAIL') . "</div>";
    } else {
        my $pw  = feld('kennwort');
        my $pw2 = feld('kennwort2');
        if ($pw ne $pw2) {
            $msg = "<div class='alert alert-danger'>" . t('PW_DIFFER') . "</div>";
        } else {
            my $r = lp_ua(10)->post("$api/api/zugang/kennwort", 'Content-Type' => 'application/json',
                                    Content => encode_json({kennwort => $pw}));
            my $j = eval { decode_json($r->decoded_content) } || {};
            $msg = ($r->is_success && $j->{ok})
                ? "<div class='alert alert-success'>" . t('PW_SAVED') . "</div>"
                : "<div class='alert alert-danger'>" . t('ERROR') . " "
                  . (defined $j->{error} ? h(encode_utf8($j->{error})) : t('UNKNOWN')) . "</div>";
        }
    }
}
elsif ($action =~ /^(start|stop|restart)$/) {
    my $act = $1;   # durch Regex begrenzt -> shell-sicher
    launch_bg(t('LOG_ACTION', "\"$act\""), $ctl, $act);
    $msg = "<div class='alert alert-info'>" . t('ACT_RUNNING', $act) . "</div>";
    $refresh = 1;
}
elsif ($action eq 'port') {
    my $neu = scalar($cgi->param('lbport')) // '';
    $neu =~ s/^\s+|\s+$//g;
    if ($neu =~ /^\d{1,5}$/) {       # nur Ziffern -> shell-sicher, den Bereich prueft loxpanel-ctl.sh
        launch_bg(t('LOG_PORT', $neu), $ctl, "port", $neu);
        $msg = "<div class='alert alert-info'>" . t('PORT_CHANGING') . "</div>";
        $refresh = 1;
    } else {
        $msg = "<div class='alert alert-danger'>" . t('PORT_INVALID', h($neu)) . "</div>";
    }
}
elsif ($action eq 'hostnamen') {
    my $neu = scalar($cgi->param('hostnamen')) // '';
    $neu =~ s/^\s+|\s+$//g;
    if ($neu =~ /^[A-Za-z0-9.,; \-]*$/) {   # shell-sicher, den Rest prueft loxpanel-ctl.sh
        launch_bg(t('LOG_HOSTNAMES'), $ctl, "hostnamen", $neu);
        $msg = "<div class='alert alert-info'>" . t('HN_CHANGING') . "</div>";
        $refresh = 1;
    } else {
        $msg = "<div class='alert alert-danger'>" . t('HN_INVALID') . "</div>";
    }
}
elsif ($action eq 'backup') {
    launch_bg(t('LOG_BACKUP'), $ctl, "backup");
    $msg = "<div class='alert alert-info'>" . t('BK_RUNNING') . "</div>";
    $refresh = 1;
}
elsif ($action eq 'restore') {
    my $file = scalar($cgi->param('file')) // '';
    $file =~ s{.*[\\/]}{};   # nur Basename, keine Pfad-Tricks
    if ($file =~ /^loxpanel-config-[\w.\-]+\.tar\.gz$/ && -f "$bdir/$file") {
        launch_bg(t('LOG_RESTORE', $file), $ctl, "restore", $file);
        $msg = "<div class='alert alert-info'>" . t('RS_RUNNING') . "</div>";
        $refresh = 1;
    } else {
        $msg = "<div class='alert alert-danger'>" . t('RS_INVALID') . "</div>";
    }
}
elsif ($action eq 'delete_backup') {
    my $file = scalar($cgi->param('file')) // '';
    $file =~ s{.*[\\/]}{};
    if ($file =~ /^loxpanel-config-[\w.\-]+\.tar\.gz$/ && -f "$bdir/$file") {
        unlink "$bdir/$file";
        $msg = "<div class='alert alert-success'>" . t('BK_DELETED', h($file)) . "</div>";
    } else {
        $msg = "<div class='alert alert-danger'>" . t('BK_NOT_FOUND') . "</div>";
    }
}

# ---- Status vom Container holen ----
my ($running, $conn, $mhost, $muser, $mport, $haspass) = (0, 0, '', '', 443, 0);
my $j = loxpanel_einstellungen();
my $zugang_gesetzt = $j && ref($j->{zugang}) eq 'HASH' && $j->{zugang}{eingerichtet} ? 1 : 0;
if ($j) {
    $running = 1;
    $conn = $j->{connected} ? 1 : 0;
    my $m = $j->{miniserver};
    $mhost = $m->{host} // ''; $muser = $m->{user} // '';
    $mport = $m->{port} // 443; $haspass = $m->{hasPass} ? 1 : 0;
}
my $stat = $running
    ? ($conn ? "<span style='color:#3c763d'>" . t('STATUS_CONNECTED') . "</span>"
             : "<span style='color:#8a6d3b'>" . t('STATUS_NO_MS') . "</span>")
    : "<span style='color:#a94442'>" . t('STATUS_DOWN') . "</span>";
# Laeuft LoxPanel nicht, steht der Grund im Status-Feld (ausser eine Aktion
# meldet gerade selbst etwas)
if (!$running && $msg eq '') {
    my ($text, $art) = nicht_erreichbar();
    $msg = "<div class='alert alert-$art'>$text</div>";
}

my ($hh, $hu, $hp) = (h(encode_utf8($mhost)), h(encode_utf8($muser)), h($mport));
my $lbport = h($port // '');
my ($hostnamen) = ctl_auskunft('hostnamen');
my $hn = h($hostnamen // '');
my $links = defined $port
    ? "<a class=\"lpbtn lpgreen\" href=\"http://$lbhost:$lbport/config\" target=\"_blank\">" . t('LINK_CONFIG') . "</a>\n"
    . "      <a class=\"lpbtn lpgreen\" href=\"http://$lbhost:$lbport/settings\" target=\"_blank\">" . t('LINK_SETTINGS') . "</a>\n"
    . "      <a class=\"lpbtn lpgrey\" href=\"http://$lbhost:$lbport/hilfe?lang=$hilfe_lang\" target=\"_blank\">" . t('LINK_GUIDE') . "</a>"
    : "<p style='color:#a94442;margin:0'>" . t('PORT_UNKNOWN', h($ctl)) . "</p>";
my $zugang_text = !$running ? t('PW_STATE_DOWN') : $zugang_gesetzt ? t('PW_STATE_SET') : t('PW_STATE_NONE');
my $passph = $haspass ? t('PASS_KEEP') : t('PASS_ENTER');

# ---- Verlauf der letzten Aktion (Tail) ----
my ($logtail, $busy) = ("", 0);
if (open(my $lf, '<', $log)) {
    my @lines = <$lf>;
    close $lf;
    # "busy", solange die Abschluss-Zeile noch fehlt -> Seite pollt dann weiter.
    my $last = @lines ? $lines[-1] : '';
    my $fertig = quotemeta(t('LOG_DONE'));
    $busy = ($last !~ /abgeschlossen|$fertig/) ? 1 : 0;
    @lines = splice(@lines, -25) if @lines > 25;
    $logtail = h(join('', @lines));
}
# Waehrend eine Aktion laeuft (frisch angestossen ODER Log noch offen) die Seite
# per GET nachladen (kein erneutes POST -> keine Doppel-Aktion).
my $poll = ($refresh || $busy) ? 1 : 0;
my $refresh_html = $poll
    ? "<script>setTimeout(function(){location.replace(location.pathname);},4000);</script>"
    : "";

my $log_html = "";
if ($logtail ne "") {
    my $spin = $busy ? " &middot; " . t('RUNNING') : "";
    my ($titel, $neu) = (t('LAST_ACTION'), t('REFRESH'));
    $log_html = <<"LOGH";
<div class="panel panel-default">
  <div class="panel-heading">$titel$spin</div>
  <div class="panel-body">
    <pre style="max-height:260px;overflow:auto;background:#1e1e1e;color:#d4d4d4;padding:10px;border-radius:6px;font-size:12px;line-height:1.45;white-space:pre-wrap">$logtail</pre>
    <a class="lpbtn lpgrey" href="#" onclick="location.replace(location.pathname);return false;">$neu</a>
  </div>
</div>
LOGH
}

# ---- Vorhandene Backups auflisten (neueste zuerst) ----
my @backups;
if (opendir(my $dh, $bdir)) {
    @backups = sort { $b cmp $a }
               grep { /^loxpanel-config-.*\.tar\.gz$/ } readdir($dh);
    closedir($dh);
}
my $blist = "";
for my $b (@backups) {
    my @st  = stat("$bdir/$b");
    my $kb  = @st ? int(($st[7] + 1023) / 1024) : 0;
    my $when= @st ? strftime("%d.%m.%Y %H:%M", localtime($st[9])) : "";
    my $hb  = h($b);
    $blist .= "<tr>"
        . "<td style='padding:5px 8px;font-family:monospace;font-size:12px'>$hb</td>"
        . "<td style='padding:5px 8px;color:#777;white-space:nowrap'>$when</td>"
        . "<td style='padding:5px 8px;color:#777;white-space:nowrap'>${kb}&nbsp;KB</td>"
        . "<td style='padding:5px 8px;white-space:nowrap'>"
          . "<form method='post' style='display:inline;margin:0' "
          . "onsubmit=\"return confirm('" . tjs('RS_CONFIRM') . "');\">"
          . "<input type='hidden' name='action' value='restore'>"
          . "<input type='hidden' name='file' value='$hb'>"
          . "<button class='lpbtn lpblue' style='padding:5px 12px;font-size:13px' type='submit'>" . t('RS_BUTTON') . "</button></form> "
          . "<form method='post' style='display:inline;margin:0' "
          . "onsubmit=\"return confirm('" . tjs('BK_DEL_CONFIRM') . "');\">"
          . "<input type='hidden' name='action' value='delete_backup'>"
          . "<input type='hidden' name='file' value='$hb'>"
          . "<button class='lpbtn lpgrey' style='padding:5px 10px;font-size:13px' type='submit'>&#215;</button></form>"
        . "</td></tr>";
}
# Wie viele Sicherungen behalten werden, legt nur loxpanel-ctl.sh fest (KEEP).
my ($keep) = ctl_auskunft('keep');
$keep //= '';
my $keep_html = $keep =~ /^\d+$/ ? " " . t('BK_KEEP', $keep) : "";
my $backups_html = $blist
    ? "<div style='overflow-x:auto'><table style='width:100%;border-collapse:collapse'>"
      . "<tr style='text-align:left;color:#999;font-size:12px'><th style='padding:4px 8px'>" . t('BK_FILE') . "</th>"
      . "<th style='padding:4px 8px'>" . t('BK_DATE') . "</th><th style='padding:4px 8px'>" . t('BK_SIZE') . "</th><th></th></tr>"
      . "$blist</table></div>"
    : "<p style='color:#777;margin:6px 0 0'>" . t('BK_NONE') . "</p>";

# ---- Ausgabe im LoxBerry-Rahmen ----
# Hilfe-Link im LoxBerry-Kopf: der Eintrag im LoxBerry-Plugin-Verzeichnis (wie bei
# anderen Plugins). Die Anleitung mit Suche oeffnet der Knopf "Anleitung" unten.
LoxBerry::Web::lbheader("LoxPanel V$version", "https://wiki.loxberry.de/plugins/loxpanel/start", "");

# Texte fuer die Seite unten (im Heredoc als $T{...})
my %T = map { $_ => t($_) } qw(STATUS MS_TITLE MS_HOST MS_USER MS_PASS MS_PORT MS_SCHEME MS_TLS MS_SAVE
    MS_FROMLOX PW_TITLE PW_NEW PW_REPEAT PW_SAVE PW_RESET CT_TITLE CT_RESTART CT_START CT_STOP
    CT_STOP_NOTE PORT_LABEL PORT_NOTE PORT_SAVE HN_LABEL HN_PLACEHOLDER HN_NOTE HN_SAVE BK_TITLE BK_CREATE);
$T{PW_RESET_CONFIRM} = tjs('PW_RESET_CONFIRM');
$T{BK_NOTE} = t('BK_NOTE', h($bdir));

print <<"HTML";
<style>
  .lpbtn{display:inline-block;padding:11px 20px;border-radius:6px;text-decoration:none;
    font-weight:600;font-size:14px;border:none;cursor:pointer;text-align:center;box-sizing:border-box;line-height:1.4}
  .lpgreen{background:#5cb85c;color:#000 !important}        .lpgreen:hover{background:#4cae4c;color:#000 !important}
  .lpblue{background:#337ab7;color:#fff}         .lpblue:hover{background:#2e6da4;color:#fff}
  .lpgrey{background:#f2f2f2;color:#333;border:1px solid #ccc}  .lpgrey:hover{background:#e6e6e6;color:#333}
  .lprow{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}
  .lprow .lpbtn,.lprow form{flex:1;min-width:170px}
  .lprow form{margin:0}  .lprow form .lpbtn{width:100%}
  .lpfields{display:flex;gap:10px;flex-wrap:wrap;margin-top:4px}
  .lpfields .lpf{display:flex;flex-direction:column;gap:3px;min-width:120px}
  .lpfields label{font-size:12px;color:#777;margin:0;font-weight:600}
  .lpfields .form-control{width:100%}
</style>
<div class="panel panel-default">
  <div class="panel-heading"><b>$T{STATUS}</b> $stat</div>
  <div class="panel-body">$msg</div>
</div>

<div class="panel panel-default">
  <div class="panel-heading">$T{MS_TITLE}</div>
  <div class="panel-body">
    <form method="post" id="msform">
      <input type="hidden" name="action" value="miniserver">
      <div class="lpfields">
        <div class="lpf" style="flex:2"><label>$T{MS_HOST}</label><input class="form-control" name="host" value="$hh" placeholder="192.168.1.50"></div>
        <div class="lpf" style="flex:1.4"><label>$T{MS_USER}</label><input class="form-control" name="user" value="$hu" autocomplete="off"></div>
        <div class="lpf" style="flex:1.4"><label>$T{MS_PASS}</label><input type="password" class="form-control" name="pass" placeholder="$passph"></div>
        <div class="lpf" style="flex:.6;min-width:80px"><label>$T{MS_PORT}</label><input class="form-control" name="port" value="$hp"></div>
      </div>
      <p style="color:#777;font-size:12px;margin:7px 0 8px">$T{MS_SCHEME}</p>
      <div class="checkbox" style="margin:2px 0 12px"><label>
        <input type="checkbox" name="tls"> $T{MS_TLS}
      </label></div>
    </form>
    <div class="lprow" style="margin-top:0">
      <button class="lpbtn lpblue" type="submit" form="msform">$T{MS_SAVE}</button>
      <form method="post"><input type="hidden" name="action" value="fromlox"><button class="lpbtn lpgrey" type="submit">$T{MS_FROMLOX}</button></form>
    </div>
    <hr>
    <div class="lprow">
      $links
    </div>
  </div>
</div>

<div class="panel panel-default">
  <div class="panel-heading">$T{PW_TITLE}</div>
  <div class="panel-body">
    <p style="color:#777;font-size:13px;margin:0 0 10px">$zugang_text</p>
    <form method="post" id="zgform">
      <input type="hidden" name="action" value="zugang">
      <div class="lpfields">
        <div class="lpf" style="flex:1"><label>$T{PW_NEW}</label><input type="password" class="form-control" name="kennwort" minlength="6" autocomplete="new-password"></div>
        <div class="lpf" style="flex:1"><label>$T{PW_REPEAT}</label><input type="password" class="form-control" name="kennwort2" minlength="6" autocomplete="new-password"></div>
      </div>
    </form>
    <div class="lprow" style="margin-top:10px">
      <button class="lpbtn lpblue" type="submit" form="zgform">$T{PW_SAVE}</button>
      <form method="post" onsubmit="return confirm('$T{PW_RESET_CONFIRM}');"><input type="hidden" name="action" value="zugang_reset"><button class="lpbtn lpgrey" type="submit">$T{PW_RESET}</button></form>
    </div>
  </div>
</div>

<div class="panel panel-default">
  <div class="panel-heading">$T{CT_TITLE}</div>
  <div class="panel-body">
    <div class="lprow">
      <form method="post"><input type="hidden" name="action" value="restart"><button class="lpbtn lpgrey" type="submit">$T{CT_RESTART}</button></form>
      <form method="post"><input type="hidden" name="action" value="start"><button class="lpbtn lpgrey" type="submit">$T{CT_START}</button></form>
      <form method="post"><input type="hidden" name="action" value="stop"><button class="lpbtn lpgrey" type="submit">$T{CT_STOP}</button></form>
    </div>
    <p style="color:#777;font-size:12px;margin:7px 0 0">$T{CT_STOP_NOTE}</p>
    <hr>
    <form method="post" id="portform">
      <input type="hidden" name="action" value="port">
      <div class="lpfields">
        <div class="lpf" style="flex:.6;min-width:110px"><label>$T{PORT_LABEL}</label><input class="form-control" name="lbport" value="$lbport" inputmode="numeric"></div>
      </div>
    </form>
    <p style="color:#777;font-size:12px;margin:7px 0 8px">$T{PORT_NOTE}</p>
    <div class="lprow" style="margin-top:0">
      <button class="lpbtn lpgrey" type="submit" form="portform">$T{PORT_SAVE}</button>
    </div>
    <hr>
    <form method="post" id="hnform">
      <input type="hidden" name="action" value="hostnamen">
      <div class="lpfields">
        <div class="lpf" style="flex:1"><label>$T{HN_LABEL}</label><input class="form-control" name="hostnamen" value="$hn" placeholder="$T{HN_PLACEHOLDER}"></div>
      </div>
    </form>
    <p style="color:#777;font-size:12px;margin:7px 0 8px">$T{HN_NOTE}</p>
    <div class="lprow" style="margin-top:0">
      <button class="lpbtn lpgrey" type="submit" form="hnform">$T{HN_SAVE}</button>
    </div>
  </div>
</div>

<div class="panel panel-default">
  <div class="panel-heading">$T{BK_TITLE}</div>
  <div class="panel-body">
    <p style="color:#777;margin-top:0">$T{BK_NOTE}$keep_html</p>
    <form method="post" style="margin-bottom:12px"><input type="hidden" name="action" value="backup"><button class="lpbtn lpgreen" type="submit">$T{BK_CREATE}</button></form>
    $backups_html
  </div>
</div>
$log_html
$refresh_html
HTML

LoxBerry::Web::lbfooter();
