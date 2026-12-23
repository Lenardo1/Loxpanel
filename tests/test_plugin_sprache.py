"""LoxBerry-Plugin-Seite: Texte in Sprachdateien (Deutsch und Englisch)."""
import re
from pathlib import Path

BASIS = Path(__file__).resolve().parent.parent / "loxberry-plugin"
CGI = (BASIS / "webfrontend/htmlauth/index.cgi").read_text(encoding="utf-8")


def _lesen(sprache: str) -> dict[str, str]:
    """Wie LoxBerry::System::_parse_lang_file: Abschnitt.Schluessel = Wert."""
    werte, abschnitt = {}, "default"
    for zeile in (BASIS / f"templates/lang/language_{sprache}.ini").read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile or zeile[0] in "#/;":
            continue
        if zeile.startswith("["):
            abschnitt = zeile[1:zeile.index("]")]
            continue
        k, _, v = zeile.partition("=")
        werte.setdefault(f"{abschnitt}.{k.strip()}", v.strip())
    return werte


DE, EN = _lesen("de"), _lesen("en")


def _benutzt() -> set[str]:
    keys = set(re.findall(r"\bt(?:js)?\('([A-Z_]+)'", CGI))
    for liste in re.findall(r"qw\(([^)]*)\)", CGI):
        keys.update(w for w in liste.split() if re.fullmatch(r"[A-Z_]+", w))
    return {"LP." + k for k in keys}


def test_beide_sprachen_haben_dieselben_texte():
    assert set(DE) == set(EN), set(DE) ^ set(EN)


def test_jeder_benutzte_text_steht_in_den_dateien():
    fehlt = _benutzt() - set(DE)
    assert not fehlt, fehlt
    assert len(_benutzt()) > 60


def test_platzhalter_stimmen_ueberein():
    for k in DE:
        assert sorted(re.findall(r"\{\d\}", DE[k])) == sorted(re.findall(r"\{\d\}", EN[k])), k


def test_verlaufstexte_ohne_hochkomma_und_prozent():
    """Sie stehen in date '+...' auf der Kommandozeile."""
    for werte in (DE, EN):
        for k, v in werte.items():
            if k.startswith("LP.LOG_"):
                assert "'" not in v and "%" not in v, k


def test_seite_hat_keine_deutschen_texte_mehr():
    code = "\n".join(z for z in CGI.splitlines() if not z.lstrip().startswith("#"))
    assert not re.search(r"&[aouAOU]uml;|&szlig;|[äöüÄÖÜß]", code)


def test_sprachdatei_erst_nach_cgi_new():
    """lblanguage legt selbst ein CGI-Objekt an und liest sonst die POST-Daten weg."""
    assert CGI.index("CGI->new") < CGI.index("readlanguage(")
