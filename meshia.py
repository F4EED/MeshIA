import asyncio, glob, json, logging, os, re, sqlite3, sys, time, unicodedata, urllib.error, urllib.request
from commandes import prendre as prendre_commande
from commandes import reprendre_en_cours
from commandes import terminer as terminer_commande
from demandes import enregistrer
from noeuds import decision_mp, marquer_refuse_notifie

PORT = os.environ.get("MESHIA_SERIAL", "/dev/ttyACM0")
DB = os.environ.get("MESHIA_DB", "/opt/meshia/meshia.db")
LLM = os.environ.get("MESHIA_LLM", "0") == "1"
LLM_MODEL = os.environ.get("MESHIA_MODEL", "qwen2.5:0.5b")
LLM_URL = os.environ.get("MESHIA_OLLAMA", "http://127.0.0.1:11434/api/generate")
LLM_TIMEOUT = float(os.environ.get("MESHIA_LLM_TIMEOUT", "45"))
LLM_PREDICT = max(1, int(os.environ.get("MESHIA_LLM_PREDICT", "48")))
LLM_CTX = max(128, int(os.environ.get("MESHIA_LLM_CTX", "512")))
LLM_THREADS = max(1, int(os.environ.get("MESHIA_LLM_THREADS", "2")))
MAX_OCTETS = int(os.environ.get("MESHIA_MAXLEN", "130"))
MAX_PARTS = int(os.environ.get("MESHIA_MAXPARTS", "3"))
AVIS_DEFAUT = (
    "Limites : fiches d'exemple, Meshia ne peut pas être tenue responsable. "
    "-> Urgence : 15/18/112. Se former (association agréée)."
)
AVIS_RADIO = os.environ.get("MESHIA_AVIS", AVIS_DEFAUT).strip()
PAUSE = float(os.environ.get("MESHIA_PAUSE", "4"))
AVIS_INTERVALLE = float(os.environ.get("MESHIA_AVIS_INTERVALLE", "86400"))
ATTENTE_INTERVALLE = float(os.environ.get("MESHIA_ATTENTE_INTERVALLE", "600"))
MATCH_RADIO_MAX = max(1, int(os.environ.get("MESHIA_MATCH_MAX", "3")))
ADVERT_LOCAL_S = float(os.environ.get("MESHIA_ADVERT_LOCAL", "3600"))
ADVERT_FLOOD_S = float(os.environ.get("MESHIA_ADVERT_FLOOD", "7200"))
ADVERT_PREMIER_S = float(os.environ.get("MESHIA_ADVERT_PREMIER", "15"))
REGION_FLOOD = (os.environ.get("MESHIA_FLOOD_REGION", "fr-42") or "fr-42").strip().lower()
SERIAL_PAUSE = float(os.environ.get("MESHIA_SERIAL_PAUSE", "20"))
SERIAL_ESSAIS = max(1, int(os.environ.get("MESHIA_SERIAL_ESSAIS", "2")))
SERIAL_ATTENTE = max(1.0, float(os.environ.get("MESHIA_SERIAL_ATTENTE", "45")))
SERIAL_LOCK = os.environ.get("MESHIA_SERIAL_LOCK", "/opt/meshia/serial.lock")
_SERIAL_LOCK_FD = None

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("meshia")

MOTS_VIDES = {
    "les", "des", "une", "est", "que", "qui", "quoi", "comment", "pour", "dans",
    "sur", "avec", "pas", "par", "aux", "ces", "ses", "mon", "ton", "son", "mes",
    "tes", "nous", "vous", "ils", "elles", "faire", "fait", "dois", "peut", "puis",
    "the", "and",
}


def _mots_question(question):
    return [m for m in re.findall(r"\w+", _norm(question))
            if len(m) >= 3 and m not in MOTS_VIDES]


def _lev(a, b):
    if a == b:
        return 0
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            ins, sup, sub = cur[-1] + 1, prev[j] + 1, prev[j - 1] + (ca != cb)
            cur.append(min(ins, sup, sub))
        prev = cur
    return prev[-1]


def _seuil_faute(mot):
    n = len(mot)
    if n < 5:
        return 0
    if n < 8:
        return 1
    return 2


def _vocabulaire(con):
    mots = set()
    try:
        rows = con.execute("SELECT titre, mots FROM fiches")
    except sqlite3.OperationalError:
        rows = con.execute("SELECT titre, '' FROM fiches")
    for titre, extra in rows:
        for morceau in (titre or "", extra or ""):
            for m in re.findall(r"\w+", _norm(morceau)):
                if len(m) >= 4 and m not in MOTS_VIDES:
                    mots.add(m)
    return mots


def _corriger(mots, vocab):
    """Remplace un mot mal tapé par le mot connu le plus proche. None si rien à changer."""
    if not vocab:
        return None
    corriges = []
    change = False
    for mot in mots:
        seuil = _seuil_faute(mot)
        if seuil == 0 or mot in vocab:
            corriges.append(mot)
            continue
        candidats = []
        for connu in vocab:
            if abs(len(connu) - len(mot)) > seuil:
                continue
            d = _lev(mot, connu)
            if 0 < d <= seuil:
                candidats.append((d, connu))
        if not candidats:
            corriges.append(mot)
            continue
        candidats.sort()
        meilleur = candidats[0][0]
        corriges.extend(c for d, c in candidats if d == meilleur)
        change = True
    if not change:
        return None
    return corriges[:12]


def _fts(con, requete, limite, avec_mots):
    if avec_mots:
        sql = (
            "SELECT titre, contenu FROM fiches WHERE fiches MATCH ? "
            "ORDER BY bm25(fiches, 5.0, 1.0, 3.0) LIMIT ?"
        )
    else:
        sql = (
            "SELECT titre, contenu FROM fiches WHERE fiches MATCH ? "
            "ORDER BY bm25(fiches, 5.0, 1.0) LIMIT ?"
        )
    return con.execute(sql, (requete, limite)).fetchall()


def chercher(question):
    lignes = chercher_tous(question, limite=1)
    return lignes[0] if lignes else None


def _preferer_titre(hits, mots):
    """Un seul mot identique à un titre : cette fiche, pas celles qui la citent."""
    if len(mots) != 1 or len(hits) < 2:
        return hits
    cible = mots[0]
    strict = [h for h in hits if _norm(h[0]) == cible]
    return strict or hits


def _par_titre(con, mot):
    try:
        rows = con.execute("SELECT titre, contenu FROM fiches").fetchall()
    except sqlite3.OperationalError:
        return None
    strict = [r for r in rows if _norm(r[0]) == mot]
    return strict if len(strict) == 1 else None


def chercher_tous(question, limite=20):
    mots = _mots_question(question)
    if not mots:
        return []
    requete = " OR ".join(f'"{m}"*' for m in mots)
    lim = max(1, int(limite))
    con = sqlite3.connect(DB)
    try:
        if len(mots) == 1:
            une = _par_titre(con, mots[0])
            if une:
                return une
        avec_mots = True
        try:
            hits = _fts(con, requete, lim, True)
        except sqlite3.OperationalError:
            avec_mots = False
            hits = _fts(con, requete, lim, False)
        if hits:
            return _preferer_titre(hits, mots)
        alt = _corriger(mots, _vocabulaire(con))
        if not alt:
            return []
        alt = list(dict.fromkeys(alt))
        if len(alt) == 1:
            une = _par_titre(con, alt[0])
            if une:
                return une
        requete = " OR ".join(f'"{m}"*' for m in alt)
        return _preferer_titre(_fts(con, requete, lim, avec_mots), alt)
    finally:
        con.close()


def lister_titres():
    con = sqlite3.connect(DB)
    try:
        return [r[0] for r in con.execute("SELECT titre FROM fiches ORDER BY titre")]
    finally:
        con.close()


def _coupe_radio(texte, limite):
    """Préfixe d'au plus `limite` octets, coupé en fin de phrase puis au mot."""
    if len(texte.encode()) <= limite:
        return texte
    coupe = texte.encode()[:limite].decode("utf-8", "ignore")
    meilleur = -1
    for sep in (". ", "? ", "! ", "; "):
        i = coupe.rfind(sep)
        if i >= max(12, limite // 4):
            meilleur = max(meilleur, i + 1)
    if meilleur > 0:
        return coupe[:meilleur]
    i = coupe.rfind(" ")
    if i > limite // 3:
        return coupe[:i]
    return coupe


def decouper(texte, limite, max_parts):
    limite -= 4  # marge pour le " …"
    texte = " ".join((texte or "").split())
    parts = []
    while texte and len(parts) < max_parts:
        if len(texte.encode()) <= limite:
            parts.append(texte)
            texte = ""
            break
        coupe = _coupe_radio(texte, limite)
        if not coupe:
            coupe = texte[:1]
        parts.append(coupe.rstrip())
        texte = texte[len(coupe):].lstrip()
    if texte and parts:
        parts[-1] += " …"
    return parts


def _options_llm(num_predict):
    return {
        "temperature": 0.2,
        "num_predict": num_predict,
        "num_ctx": LLM_CTX,
        "num_thread": LLM_THREADS,
    }


def chauffer_llm():
    """Charge le modèle une fois et le garde en RAM (keep_alive -1)."""
    if not LLM:
        return
    body = json.dumps(
        {
            "model": LLM_MODEL,
            "prompt": "ok",
            "stream": False,
            "keep_alive": -1,
            "options": _options_llm(1),
        }
    ).encode()
    req = urllib.request.Request(
        LLM_URL, data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as resp:
            resp.read()
        log.info("Ollama chaud (%s, memoire gardee)", LLM_MODEL)
    except Exception as e:
        log.warning("Préchauffage Ollama : %s", e)


def reformuler(question, titre, contenu):
    brut = f"{titre} : {contenu}"
    if not LLM:
        return brut
    if len(brut.encode()) <= MAX_OCTETS:
        log.info("Fiche dans un message (%d o), sans Ollama", len(brut.encode()))
        return brut
    prompt = (
        "Reformule UNIQUEMENT la fiche pour repondre a la question. "
        "N'ajoute aucun fait absent de la fiche. "
        "Francais, une ou deux phrases courtes, sans liste ni emoji. "
        "Maximum 120 caracteres.\n"
        f"Question: {question}\n"
        f"Fiche ({titre}): {contenu}\n"
        "Reponse:"
    )
    body = json.dumps(
        {
            "model": LLM_MODEL,
            "prompt": prompt,
            "stream": False,
            "keep_alive": -1,
            "options": _options_llm(LLM_PREDICT),
        }
    ).encode()
    req = urllib.request.Request(
        LLM_URL, data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as resp:
            data = json.loads(resp.read().decode())
        texte = (data.get("response") or "").strip()
        if not texte:
            log.warning("Ollama vide, fallback fiche")
            return brut
        return texte
    except Exception as e:
        log.warning("Ollama indisponible (%s), fallback fiche", e)
        return brut


def _type_ev(ev):
    t = getattr(ev, "type", None)
    return getattr(t, "value", t)


_DERNIER_TS = 0


def ts_suivant(maintenant=None):
    """Deux MP du même expéditeur avec la même seconde n'en font qu'un sur le récepteur."""
    global _DERNIER_TS
    if maintenant is None:
        maintenant = time.time()
    ts = int(maintenant)
    if ts <= _DERNIER_TS:
        ts = _DERNIER_TS + 1
    _DERNIER_TS = ts
    return ts


def code_erreur(ev):
    """None si le compagnon a accepté le MP. Sinon le code firmware (3 = file pleine)."""
    if ev is None:
        return None
    if _type_ev(ev) not in ("command_error", "error"):
        return None
    payload = getattr(ev, "payload", None)
    if isinstance(payload, dict) and payload.get("error_code") is not None:
        return int(payload["error_code"])
    return -1


def _texte_ev(ev):
    p = getattr(ev, "payload", None)
    if isinstance(p, dict):
        if p.get("text"):
            return str(p.get("text"))
        return " ".join(str(v) for v in p.values() if v not in (None, ""))
    return "" if p is None else str(p)


def _tag_region_present(texte, tag):
    tag = (tag or "").strip().lower().lstrip("#")
    if not tag:
        return False
    return re.search(r"(?<![a-z0-9])#?" + re.escape(tag) + r"(?![a-z0-9])", (texte or "").lower()) is not None


async def lire_region_noeud(mc):
    """Région du nœud, meshcore 2.3.17 : CLI region, sinon flood_scope Companion."""
    from meshcore import EventType
    morceaux = []
    for cmd in ("region home", "region"):
        try:
            ev = await mc.commands.run_cli_command(cmd)
        except Exception as e:
            log.warning("CLI %s impossible : %s", cmd, e)
            continue
        kind = _type_ev(ev)
        txt = _texte_ev(ev)
        if kind in ("command_error", "error") or (
            hasattr(EventType, "ERROR") and getattr(ev, "type", None) == EventType.ERROR
        ):
            log.info("CLI %s non supporté sur ce firmware : %s", cmd, txt or kind)
            continue
        if txt:
            morceaux.append(txt)
            log.info("Région (%s) : %s", cmd, " | ".join(txt.splitlines()))
    if hasattr(mc.commands, "get_default_flood_scope"):
        try:
            ev = await mc.commands.get_default_flood_scope()
            kind = _type_ev(ev)
            if kind in ("command_error", "error"):
                log.warning("get_default_flood_scope erreur : %s", ev)
            else:
                p = getattr(ev, "payload", None) or {}
                nom = str((p.get("scope_name") if isinstance(p, dict) else "") or "")
                log.info("Région (flood_scope) : %s", nom or "(aucune)")
                if nom:
                    morceaux.append(nom)
        except Exception as e:
            log.warning("get_default_flood_scope impossible : %s", e)
    if morceaux:
        return "\n".join(morceaux)
    try:
        ev = await mc.commands.get_custom_vars()
    except Exception as e:
        log.warning("get_custom_vars impossible : %s", e)
        return ""
    kind = _type_ev(ev)
    txt = _texte_ev(ev)
    if kind in ("command_error", "error"):
        log.info("get_custom_vars non supporté : %s", txt or kind)
        return ""
    if txt:
        log.info("Région (custom_vars) : %s", txt)
    return txt


async def flood_si_fr42(mc):
    brut = await lire_region_noeud(mc)
    if _tag_region_present(brut, REGION_FLOOD):
        return True
    log.info(
        "Advert flood ignoré : région lue %r, tag %s absent",
        " | ".join((brut or "").splitlines()) or "(vide)",
        REGION_FLOOD,
    )
    return False


def _prendre_verrou_serie():
    """Un seul process sur ACM0 : flock non bloquant, sinon arrêt."""
    global _SERIAL_LOCK_FD
    fd = os.open(SERIAL_LOCK, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except ImportError:
        _SERIAL_LOCK_FD = fd
        return
    except OSError:
        os.close(fd)
        log.error("Port série déjà pris (verrou %s). Un seul process. Arrêt.", SERIAL_LOCK)
        raise SystemExit(1)
    _SERIAL_LOCK_FD = fd


def _ports_serie():
    """Ports USB série présents : ttyACM* et ttyUSB*."""
    vus = []
    for motif in ("/dev/ttyACM*", "/dev/ttyUSB*"):
        vus.extend(glob.glob(motif))
    return sorted(set(p for p in vus if os.path.exists(p)))


def _mode_auto():
    return (PORT or "").strip().lower() in ("", "auto")


async def _attendre_ports():
    """Au démarrage, l'USB peut apparaître après le service."""
    voulu = (PORT or "").strip()
    t0 = time.monotonic()
    while True:
        ports = _ports_serie()
        if voulu and voulu.lower() != "auto":
            if voulu in ports:
                await asyncio.sleep(1.5)
                return _ports_serie()
        elif ports:
            await asyncio.sleep(1.5)
            return _ports_serie()
        if time.monotonic() - t0 >= SERIAL_ATTENTE:
            return _ports_serie()
        await asyncio.sleep(1)


def _candidats(ports):
    voulu = (PORT or "").strip()
    if voulu and voulu.lower() != "auto" and voulu in ports:
        return [voulu]
    if voulu and voulu.lower() != "auto":
        log.warning("Port configuré %s absent, recherche USB parmi %s", voulu, ports or "aucun")
    return list(ports)


async def _ouvrir_port(port):
    from meshcore import MeshCore

    log.info("Ouverture %s (un process, pas de boucle DTR)", port)
    try:
        return await MeshCore.create_serial(port, auto_reconnect=False)
    except Exception as e:
        log.warning("create_serial %s exception : %s", port, e)
        return None


async def ouvrir_noeud():
    """Cherche le modem MeshCore USB, puis create_serial au plus SERIAL_ESSAIS fois par port."""
    global PORT
    dernier = None
    for i in range(SERIAL_ESSAIS):
        ports = await _attendre_ports()
        candidats = _candidats(ports)
        if not candidats:
            log.warning("Aucun port USB série (essai %d/%d).", i + 1, SERIAL_ESSAIS)
            dernier = "aucun port"
        else:
            if _mode_auto() or len(candidats) > 1 or (PORT or "").strip() not in candidats:
                log.info("Recherche modem MeshCore sur %s", ", ".join(candidats))
            for port in candidats:
                mc = await _ouvrir_port(port)
                if mc is not None:
                    PORT = port
                    log.info("Modem MeshCore connecté sur %s", port)
                    return mc
                dernier = port
                log.warning("Pas de réponse MeshCore sur %s (essai %d/%d).", port, i + 1, SERIAL_ESSAIS)
        if i + 1 < SERIAL_ESSAIS:
            log.info("Pause %.0fs puis un seul retry.", SERIAL_PAUSE)
            await asyncio.sleep(SERIAL_PAUSE)
    log.error(
        "Nœud muet après %d essai(s) (%s). Arrêt propre. "
        "Dernier recours (pas automatique) : débrancher USB 5 s, rebrancher, "
        "puis sudo systemctl start meshia une fois.",
        SERIAL_ESSAIS,
        dernier,
    )
    raise SystemExit(1)


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.casefold().split())


def fiche_par_titre_exact(q):
    nq = _norm(q)
    if not nq:
        return None
    hits = []
    con = sqlite3.connect(DB)
    try:
        for titre, contenu in con.execute("SELECT titre, contenu FROM fiches"):
            if _norm(titre) == nq:
                hits.append((titre, contenu))
    finally:
        con.close()
    return hits[0] if len(hits) == 1 else None


def liste_choix_titres(titres):
    prefix, suffix = "Plusieurs : ", ". Lequel transférer ?"
    reserve = len(prefix.encode()) + len(suffix.encode())
    choisis = []
    for t in titres:
        essai = ", ".join(choisis + [t])
        if len(essai.encode()) + reserve <= MAX_OCTETS:
            choisis.append(t)
        elif not choisis:
            coupe = t.encode()[: max(8, MAX_OCTETS - reserve - 1)].decode("utf-8", "ignore")
            choisis.append(coupe.rstrip() + "…")
            break
        else:
            break
    return prefix + ", ".join(choisis) + suffix


def _reponse_radio(question):
    """Parts radio, issue (journal) et titre de fiche s'il y en a une seule."""
    q = question.strip()
    if q.lower() in ("aide", "?", "help", "liste"):
        titres = lister_titres()
        texte = "Sujets : " + ", ".join(titres) if titres else "Aucune fiche."
        return decouper(texte, MAX_OCTETS, MAX_PARTS), "aide", ""
    exact = fiche_par_titre_exact(q)
    if exact:
        titre, contenu = exact
        return decouper(reformuler(q, titre, contenu), MAX_OCTETS, MAX_PARTS), "trouve", titre
    trouves = chercher_tous(q, limite=MATCH_RADIO_MAX)
    if not trouves:
        titres = lister_titres()
        return (
            decouper(
                "Rien trouvé. Sujets : " + ", ".join(titres[:15]),
                MAX_OCTETS,
                MAX_PARTS,
            ),
            "vide",
            "",
        )
    if len(trouves) == 1:
        titre, contenu = trouves[0]
        return decouper(reformuler(q, titre, contenu), MAX_OCTETS, MAX_PARTS), "trouve", titre
    choix = liste_choix_titres([t for t, _ in trouves])
    return decouper(choix, MAX_OCTETS, 1), "choix", ""


def parts_pour_question(question):
    """Radio : 1 MATCH → fiche ; plusieurs → liste de titres ; 2e MP = le titre."""
    parts, _issue, _titre = _reponse_radio(question)
    return parts


def preparer_radio(question):
    """Envois (avis compris) et bilan pour le journal des demandes."""
    parts, issue, titre = _reponse_radio(question)
    avis = message_avis()
    envois = [avis, *parts] if avis else list(parts)
    return envois, issue, titre


def message_avis():
    """Un MP court avant la réponse. Chaîne vide : aucun envoi."""
    texte = AVIS_RADIO
    if not texte:
        return ""
    brut = texte.encode("utf-8")
    if len(brut) <= MAX_OCTETS:
        return texte
    return brut[:MAX_OCTETS].decode("utf-8", "ignore").rstrip()


def envois_radio(question):
    """Limites, puis les parties de la réponse. L'avis ne compte pas dans MAX_PARTS."""
    envois, _issue, _titre = preparer_radio(question)
    return envois


def construire_reponse(question):
    return " ".join(parts_pour_question(question))


def delai_ecoule(memoire, cle, intervalle, maintenant=None):
    """Vrai si rien n'a ete note pour ce noeud depuis `intervalle` secondes."""
    t = time.monotonic() if maintenant is None else maintenant
    dernier = memoire.get(cle)
    return dernier is None or t - dernier >= intervalle


def _ack_code(payload):
    if not isinstance(payload, dict):
        return ""
    raw = payload.get("expected_ack")
    if isinstance(raw, (bytes, bytearray)):
        return raw.hex()
    if raw:
        return str(raw)
    return ""


async def envoyer_texte(mc, contact, texte):
    """Un MP, puis la suite au plus tard après PAUSE secondes.

    L'ACK du M9 peut mettre longtemps à revenir. On ne l'attend pas au-delà
    de PAUSE : s'il arrive plus tôt, la suite part tout de suite. Un refus
    du compagnon (file pleine) est réessayé.
    """
    from meshcore import EventType

    for essai in range(1, 4):
        ts = ts_suivant()
        recus = set()
        voulu = {}

        def on_ack(event, _recus=recus, _voulu=voulu):
            attrs = getattr(event, "attributes", None) or {}
            code = str(attrs.get("code") or "")
            _recus.add(code)
            fut = _voulu.get("fut")
            attendu = _voulu.get("code") or ""
            if fut is not None and not fut.done() and (not attendu or code == attendu):
                fut.set_result(code)

        sub = None
        try:
            try:
                sub = mc.dispatcher.subscribe(EventType.ACK, on_ack)
            except Exception as e:
                log.warning("Abonnement ACK impossible : %s", e)
            try:
                try:
                    ev = await mc.commands.send_msg(contact, texte, timestamp=ts)
                except TypeError:
                    ev = await mc.commands.send_msg(contact, texte)
            except Exception as e:
                log.warning("Envoi impossible (essai %d/3) : %s — %s", essai, e, texte)
                await asyncio.sleep(PAUSE)
                continue

            err = code_erreur(ev)
            if err is not None:
                payload = getattr(ev, "payload", None)
                nom = payload.get("code_string", "") if isinstance(payload, dict) else ""
                log.warning("Envoi refusé %s (essai %d/3) : %s", nom or err, essai, texte)
                if err == 6:
                    return False
                await asyncio.sleep(PAUSE)
                continue

            payload = getattr(ev, "payload", None) or {}
            ack_code = _ack_code(payload)
            timeout = PAUSE
            log.info("MP en cours (suite dans %.0f s max) : %s", timeout, texte)
            if ack_code and ack_code in recus:
                log.info("ACK %s", ack_code)
                return True
            if sub is None:
                await asyncio.sleep(timeout)
                log.warning("Pas d'attente ACK, pause %.0f s : %s", timeout, texte)
                return True

            fut = asyncio.get_running_loop().create_future()
            voulu["fut"] = fut
            voulu["code"] = ack_code
            if ack_code and ack_code in recus and not fut.done():
                fut.set_result(ack_code)
            try:
                await asyncio.wait_for(fut, timeout)
            except asyncio.TimeoutError:
                log.info("Pas d'ACK après %.0f s (essai %d/3) : %s", timeout, essai, texte)
                if essai < 3:
                    continue
                log.warning("Suite sans ACK : %s", texte)
                return True
            log.info("ACK %s", ack_code or "reçu")
            return True
        finally:
            if sub is not None:
                sub.unsubscribe()
    return False


async def main():
    from meshcore import MeshCore, EventType

    _prendre_verrou_serie()
    mc = await ouvrir_noeud()

    await mc.ensure_contacts()
    perdu = asyncio.Event()
    radio = asyncio.Lock()
    avis_envoyes = {}
    attentes_envoyees = {}

    async def on_msg(event):
        p = event.payload
        question = (p.get("text") or "").strip()
        prefix = p.get("pubkey_prefix")
        if not question:
            return

        contact = mc.get_contact_by_key_prefix(prefix)
        if contact is None:
            try:
                async with radio:
                    await mc.commands.get_contacts()
            except Exception as e:
                log.warning("Rafraîchissement des contacts : %s", e)
            contact = mc.get_contact_by_key_prefix(prefix)

        try:
            action, texte_acl, ident, nom, pref = decision_mp(contact, prefix)
        except Exception as e:
            log.warning("ACL nœuds : %s", e)
            action, texte_acl, ident, nom, pref = "attente", "Inscription en attente.", prefix, prefix, prefix
        log.info("Question de %s (%s) : %s [%s]", nom, (ident or prefix or "")[:16], question, action)

        issue = action if action in ("attente", "refus", "silence") else "autre"
        titre_fiche = ""
        parts = []
        if action == "ok":
            if contact is None:
                issue = "erreur"
            else:
                parts, issue, titre_fiche = await asyncio.to_thread(preparer_radio, question)
        try:
            enregistrer("radio", nom or "?", question, issue, titre=titre_fiche, ident=ident or "")
        except Exception as e:
            log.warning("Journal demandes : %s", e)

        if action != "ok":
            if action == "silence":
                return
            if contact is None:
                log.warning("ACL %s sans contact, pas de MP (%s)", action, ident)
                return
            if action == "attente":
                if not delai_ecoule(attentes_envoyees, ident, ATTENTE_INTERVALLE):
                    return
                attentes_envoyees[ident] = time.monotonic()
            async with radio:
                ok = await envoyer_texte(mc, contact, texte_acl)
            log.info("ACL %s %s à %s : %s", action, "ok" if ok else "échec", nom, texte_acl)
            if action == "refus":
                marquer_refuse_notifie(ident, pref)
            return

        if contact is None:
            log.warning("Contact introuvable (%s), pas de réponse", prefix)
            return
        avis = message_avis()
        if avis and parts and parts[0] == avis and not delai_ecoule(avis_envoyes, ident, AVIS_INTERVALLE):
            parts = parts[1:]
        for i, part in enumerate(parts):
            async with radio:
                ok = await envoyer_texte(mc, contact, part)
            if ok and part == avis:
                avis_envoyes[ident] = time.monotonic()
            log.info("Partie %d/%d %s : %s", i + 1, len(parts), "ok" if ok else "échec", part)

    async def advert_local():
        async with radio:
            ev = await mc.commands.send_advert(flood=False)
        kind = _type_ev(ev)
        if kind in ("command_error", "error"):
            log.warning("Advert local erreur : %s", ev)
            return False, "Advert local en erreur."
        log.info("Advert local (%s)", kind or ev)
        return True, "Advert local envoyé."

    async def advert_flood():
        async with radio:
            if not await flood_si_fr42(mc):
                return False, "Advert flood ignoré : région fr-42 absente."
            ev = await mc.commands.send_advert(flood=True)
        kind = _type_ev(ev)
        if kind in ("command_error", "error"):
            log.warning("Advert flood erreur : %s", ev)
            return False, "Advert flood en erreur."
        log.info("Advert flood (%s)", kind or ev)
        return True, "Advert flood envoyé."

    async def boucle_advert(nom, premier, intervalle, fn):
        await asyncio.sleep(max(0.0, premier))
        while not perdu.is_set():
            try:
                await fn()
            except Exception as e:
                log.warning("%s échec : %s", nom, e)
            try:
                await asyncio.wait_for(perdu.wait(), timeout=max(1.0, intervalle))
                return
            except asyncio.TimeoutError:
                continue

    mc.subscribe(EventType.CONTACT_MSG_RECV, on_msg)
    if hasattr(EventType, "DISCONNECTED"):
        mc.subscribe(EventType.DISCONNECTED, lambda e: perdu.set())
    await mc.start_auto_message_fetching()

    log.info("MeshIA prête sur %s (LLM=%s)", PORT, LLM)
    t_chaud = asyncio.create_task(asyncio.to_thread(chauffer_llm))
    log.info(
        "Timers advert : local %.0fs, flood %.0fs si région %s (premier local %.0fs)",
        ADVERT_LOCAL_S,
        ADVERT_FLOOD_S,
        REGION_FLOOD,
        ADVERT_PREMIER_S,
    )
    t_local = asyncio.create_task(
        boucle_advert("Advert local", ADVERT_PREMIER_S, ADVERT_LOCAL_S, advert_local)
    )
    t_flood = asyncio.create_task(
        boucle_advert("Advert flood", ADVERT_PREMIER_S + 10, ADVERT_FLOOD_S, advert_flood)
    )

    async def traiter_commande(cmd):
        typ = cmd.get("type")
        if typ == "advert_local":
            return await advert_local()
        if typ == "advert_flood":
            return await advert_flood()
        if typ == "mp":
            pubkey = (cmd.get("pubkey") or "").strip().lower()
            texte = (cmd.get("texte") or "").strip()
            if not pubkey or not texte:
                return False, "Message incomplet."
            contact = mc.get_contact_by_key_prefix(pubkey)
            if contact is None:
                try:
                    async with radio:
                        await mc.commands.get_contacts()
                except Exception as e:
                    log.warning("Rafraîchissement des contacts : %s", e)
                contact = mc.get_contact_by_key_prefix(pubkey)
            if contact is None:
                return False, "Contact introuvable, message non envoyé."
            async with radio:
                ok = await envoyer_texte(mc, contact, texte)
            nom = ""
            if isinstance(contact, dict):
                nom = str(contact.get("adv_name") or contact.get("name") or "")
            if ok:
                log.info("MP portail à %s : %s", nom or pubkey[:16], texte)
                return True, "Message envoyé."
            return False, "Échec d'envoi du message."
        return False, "Commande inconnue."

    async def boucle_commandes():
        try:
            await asyncio.to_thread(reprendre_en_cours)
        except Exception as e:
            log.warning("Reprise des commandes : %s", e)
        while not perdu.is_set():
            try:
                cmd = await asyncio.to_thread(prendre_commande)
            except Exception as e:
                log.warning("Lecture des commandes : %s", e)
                cmd = None
            if cmd:
                try:
                    ok, detail = await traiter_commande(cmd)
                except Exception as e:
                    ok, detail = False, str(e)
                    log.warning("Commande %s échec : %s", cmd.get("id"), e)
                try:
                    await asyncio.to_thread(terminer_commande, cmd["id"], ok, detail)
                except Exception as e:
                    log.warning("Clôture commande %s : %s", cmd.get("id"), e)
                continue
            try:
                await asyncio.wait_for(perdu.wait(), timeout=1.0)
                return
            except asyncio.TimeoutError:
                continue

    t_cmd = asyncio.create_task(boucle_commandes())
    await perdu.wait()
    t_local.cancel()
    t_flood.cancel()
    t_cmd.cancel()
    t_chaud.cancel()
    log.error("Nœud déconnecté, arrêt (systemd relancera le service)")


if __name__ == "__main__":
    asyncio.run(main())
