"""Fetch http(s) pour proposer une fiche. Pas de file://."""
from __future__ import annotations

import html as htmlmod
import ipaddress
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

MAX_OCTETS = 1_000_000
TIMEOUT = 15
MAX_TEXTE = 40000
UA = "MeshIA-LAN/1.7"


class FetchError(Exception):
    pass


class _HtmlTexte(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip = 0
        self._main = 0
        self._vu_main = False
        self._zone = None
        self._buf: list[str] = []
        self.title = ""
        self.h1 = ""
        self.parts: list[str] = []
        self._avant: list[str] = []

    def _ajouter(self, morceau: str) -> None:
        if self._main > 0:
            self.parts.append(morceau)
        elif not self._vu_main:
            self._avant.append(morceau)

    def handle_starttag(self, tag, attrs):
        if tag == "main" and self._skip == 0:
            self._main += 1
            self._vu_main = True
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
            return
        if tag in ("title", "h1") and self._skip == 0:
            self._zone = tag
            self._buf = []
        if tag in ("p", "div", "br", "li", "h2", "h3", "tr", "section", "article"):
            self._ajouter("\n")

    def handle_startendtag(self, tag, attrs):
        if tag == "br" and self._skip == 0:
            self._ajouter("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1
            return
        if tag in ("title", "h1") and self._zone == tag:
            texte = htmlmod.unescape(" ".join("".join(self._buf).split()))
            if tag == "title" and not self.title:
                self.title = texte
            if tag == "h1" and not self.h1:
                self.h1 = texte
            self._zone = None
            self._buf = []
        if tag in ("p", "div", "li", "h2", "h3", "tr", "section", "article"):
            self._ajouter("\n")
        if tag == "main" and self._main:
            self._main -= 1

    def handle_data(self, data):
        if self._skip:
            return
        if self._zone:
            self._buf.append(data)
        else:
            self._ajouter(data)

    def texte_brut(self) -> str:
        morceaux = self.parts if self._vu_main and any(m.strip() for m in self.parts) else self._avant
        return "".join(morceaux)


def _ip_interdite(ip) -> bool:
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _hote_interdit(hote: str) -> bool:
    nom = (hote or "").strip().strip("[]").rstrip(".").lower()
    if not nom or nom == "localhost" or nom.endswith(".localhost") or nom.endswith(".local"):
        return True
    try:
        return _ip_interdite(ipaddress.ip_address(nom))
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(nom, None)
    except socket.gaierror as e:
        raise FetchError("Nom d'hôte introuvable.") from e
    adresses = []
    for info in infos:
        try:
            adresses.append(ipaddress.ip_address(info[4][0]))
        except ValueError:
            continue
    if not adresses:
        raise FetchError("Nom d'hôte introuvable.")
    return any(_ip_interdite(ip) for ip in adresses)


def _url_ok(url: str) -> str:
    url = (url or "").strip()
    if not url:
        raise FetchError("Collez une URL http ou https.")
    if url.lower().startswith("file:"):
        raise FetchError("Les URL file:// sont refusées.")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise FetchError("Seules les URL http et https sont acceptées.")
    if not parsed.hostname:
        raise FetchError("URL incomplète.")
    if _hote_interdit(parsed.hostname):
        raise FetchError("Adresse locale ou privée refusée.")
    return url


class _Redirection(Exception):
    def __init__(self, url: str):
        super().__init__(url)
        self.url = url


class _UneRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise _Redirection(urllib.parse.urljoin(req.full_url, newurl))


def _lire_reponse(resp) -> tuple[bytes, str, str]:
    final = resp.geturl() or ""
    if final.lower().startswith("file:"):
        raise FetchError("Redirection vers file:// refusée.")
    ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    charset = "utf-8"
    m = re.search(r"charset=([\w-]+)", resp.headers.get("Content-Type") or "", re.I)
    if m:
        charset = m.group(1)
    data = resp.read(MAX_OCTETS + 1)
    if len(data) > MAX_OCTETS:
        raise FetchError("Page trop volumineuse (max 1 Mo).")
    return data, ctype, charset


_ESPACE = re.compile(r"[ \t\f\v\u00a0\u202f]+")


def normaliser_blancs(texte: str) -> str:
    """Une seule espace entre les mots, au plus une ligne vide entre les paragraphes."""
    texte = (texte or "").replace("\r\n", "\n").replace("\r", "\n")
    lignes = [_ESPACE.sub(" ", ligne).strip() for ligne in texte.split("\n")]
    texte = re.sub(r"\n{3,}", "\n\n", "\n".join(lignes))
    return texte.strip()


def extraire_html(raw: str) -> tuple[str, str]:
    p = _HtmlTexte()
    try:
        p.feed(raw)
        p.close()
    except Exception:
        pass
    titre = p.h1 or p.title or ""
    return titre.strip(), normaliser_blancs(p.texte_brut())


def fetch_fiche(url: str) -> dict:
    opener = urllib.request.build_opener(_UneRedirection)
    current = url
    resp = None
    try:
        for _essai in range(5):
            current = _url_ok(current)
            req = urllib.request.Request(
                current,
                headers={"User-Agent": UA, "Accept": "text/html,text/plain,text/markdown,*/*"},
            )
            try:
                resp = opener.open(req, timeout=TIMEOUT)
                break
            except _Redirection as e:
                current = e.url
                continue
        else:
            raise FetchError("Trop de redirections.")
        data, ctype, charset = _lire_reponse(resp)
        final = _url_ok(resp.geturl() or current)
    except FetchError:
        raise
    except urllib.error.HTTPError as e:
        raise FetchError(f"HTTP {e.code} pour {current}") from e
    except urllib.error.URLError as e:
        raise FetchError(f"Récupération impossible : {e.reason}") from e
    except TimeoutError as e:
        raise FetchError(f"Délai dépassé ({TIMEOUT} s).") from e
    except OSError as e:
        raise FetchError(str(e)) from e
    finally:
        if resp is not None:
            resp.close()

    try:
        brut = data.decode(charset, errors="replace")
    except LookupError:
        brut = data.decode("utf-8", errors="replace")

    if ctype in ("text/plain", "text/markdown") or final.lower().endswith((".txt", ".md")):
        titre = urllib.parse.unquote(urllib.parse.urlparse(final).path.rsplit("/", 1)[-1])
        titre = re.sub(r"\.(txt|md)$", "", titre, flags=re.I).replace("-", " ").strip() or "Import URL"
        texte = brut.strip()
    else:
        titre, texte = extraire_html(brut)
        if not titre:
            path = urllib.parse.urlparse(final).path.rsplit("/", 1)[-1]
            titre = urllib.parse.unquote(path).replace("-", " ").strip() or "Import URL"

    if not texte:
        raise FetchError("Aucun texte extractible à cette URL.")
    tronque = False
    if len(texte) > MAX_TEXTE:
        texte = texte[:MAX_TEXTE].rsplit(" ", 1)[0] + "\n[…] (texte tronqué)"
        tronque = True
    return {"source": final or url, "titre": titre[:120], "texte": texte, "tronque": tronque}
