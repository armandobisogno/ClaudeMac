#!/usr/bin/env python3
"""Atlante di Macchine Pensanti: scarica l'archivio pubblico di Substack,
lo unisce alle schede tematiche (SCHEDE) e scrive ../index.html dal template.

Uso: python3 build_atlante.py         → ../index.html (artifact) e ../sito/atlante-macchine-pensanti.zip
Sito: python3 "Siti e app Web/Sito/deploy.py" aggiorna-plugin <zip> atlante-macchine-pensanti/atlante-macchine-pensanti.php
      (la prima volta: deploy.py plugin <zip>, poi attiva-plugin) → armandobisogno.it/atlante-macchine-pensanti/
I numeri nuovi senza scheda finiscono in «Cantiere aperto» con il sottotitolo
come sintesi e vengono segnalati a terminale: aggiungere la loro scheda qui sotto.
"""
import json, sys, urllib.request, urllib.parse, zipfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "index.html"
UA = {"User-Agent": "Mozilla/5.0"}
BASE = "https://armandobisogno.substack.com/api/v1/archive?sort=new&limit=12"

TERRITORI = [
    ("ved", "Vedere e credere", "Deepfake, fiducia, verifica: come si costruisce un sapere affidabile quando l'immagine non fa più fede."),
    ("men", "Mente e linguaggio", "Il linguaggio come organo, la teoria della mente, la scrittura come pensiero portato fuori di noi."),
    ("cer", "Il cervello che cambia", "Plasticità, dopamina, il «sistema zero»: che cosa la rete fa alla nostra mente collettiva."),
    ("tec", "Tecnica e potere", "La tecnica come rimedio e veleno, le cosmotecniche, la geopolitica dei modelli, l'umano come essere mancante."),
    ("cre", "Creare, imitare, firmare", "Creatività, copia, autorialità: chi firma un testo, e che cosa significa ancora scrivere."),
    ("sac", "Il sacro e la macchina", "Oracoli, chat con Gesù, l'enciclica sull'IA: gli schemi religiosi con cui leggiamo le macchine."),
    ("scu", "Imparare e insegnare", "Scuola, università, tesi di laurea: dalla domanda punitiva alla responsabilità di chi impara."),
    ("hum", "Humanities ed ermenetica", "Filologia, dati, prodotti culturali: il sapere umanistico come esercizio di responsabilità."),
    ("pre", "Presenza e assenza", "Identità, solitudine, lutto, concerti: il valore di esserci in un'epoca che conserva tutto."),
    ("can", "Cantiere aperto", "Annunci, libri, incontri: i numeri che raccontano la newsletter mentre cresce."),
]

# slug: (territorio, sintesi, [riferimenti])
SCHEDE = {
    "il-mio-clone-immortale": ("ved", "Cloni digitali e identità dopo la morte: che cosa accade quando affidiamo a un software il ricordo di noi.", []),
    "speravo-de-mori-prima": ("ved", "I video generati dall'IA parlano al Sistema 1: l'immagine falsa ci raggiunge prima che la ragione possa scartarla.", ["Daniel Kahneman"]),
    "speravo-de-mori-prima2": ("ved", "Il rimedio è antico: il probabilismo di Carneade, accettare solo ciò che offre molti elementi di conferma.", ["Cicerone", "Carneade"]),
    "il-nostro-teatro-quotidiano": ("ved", "La vita sociale è già una recita: la verifica scettica diventa una competenza di tutti i giorni.", ["Erving Goffman"]),
    "cittadinanza-digitale": ("scu", "Quattro domande per un'alfabetizzazione critica: come ragiona l'algoritmo, da dove vengono i dati, con quale etica, con quali valori.", []),
    "cinquemila-anni-di-tecnologia": ("men", "Scrivere è portare il pensiero fuori di sé: i testi come compost per il pensiero che verrà.", ["Luciano Floridi"]),
    "falsa-mente": ("men", "Attribuiamo una mente a peluche e chatbot: la teoria della mente lavora anche quando dall'altra parte non c'è nessuno.", []),
    "e-gli-elefanti-muti": ("men", "Il linguaggio come organo evoluto per mutazioni casuali, e l'IA che entra nel nostro spazio simbolico.", ["Steven Pinker"]),
    "una-cultura-definita": ("men", "Diciamo che una macchina «pensa» o ha una «cultura», ma non abbiamo definizioni condivise nemmeno per noi.", []),
    "oltre-loccidente": ("tec", "Apre la serie d'agosto: imperi e nazioni, e l'illusione occidentale di un progresso universale.", ["Dario Fabbri"]),
    "lacuraeilveleno": ("tec", "La tecnica come pharmakon, rimedio e veleno insieme: dal sapere condiviso alla sorveglianza.", ["Bernard Stiegler"]),
    "cosmotecniche": ("tec", "Una monocultura tecnologica rischia di cancellare altre tradizioni di pensiero sulla tecnica.", ["Yuk Hui"]),
    "una-impossibile-neutralita": ("tec", "L'IA non è neutrale: etichette «nutrizionali» politiche per rendere visibili i valori incorporati nei modelli.", []),
    "mind-change": ("cer", "La tecnologia modifica il cervello: plasticità, tassisti di Londra, stili cognitivi come eredità sociale.", ["Susan Greenfield"]),
    "neuroweb": ("cer", "I quattro inneschi dopaminergici della rete e la mente collettiva che ne nasce.", ["Susan Weinschenk"]),
    "system-zero": ("cer", "Un'infrastruttura invisibile filtra il mondo prima della coscienza: la giustizia cognitiva come questione pubblica.", ["Giuseppe Riva"]),
    "letteratura-artificiale": ("cre", "Un'epoca post-autoriale? L'IA non sostiene ma rischia di sostituire la nostra capacità di rappresentare.", ["Terrence Deacon"]),
    "cose-la-creativita1": ("cre", "Non un dono magico ma un meccanismo cognitivo: creatività psicologica e creatività storica.", ["Margaret Boden"]),
    "cose-la-creativita2": ("cre", "Combinare, esplorare, trasformare: la differenza umana sta in un metabolismo esistenziale.", ["Margaret Boden"]),
    "ermenetica": ("hum", "Ermeneutica più etica: la soggettività come metodo e la domanda che la guida, come rispondo di quello che so?", []),
    "un-tempo-libero-pieno-e-responsabile": ("hum", "L'IA libera l'umanista dal lavoro sui dati: il rigore non è la fatica, è la responsabilità interpretativa.", []),
    "prof-non-ho-capito": ("scu", "Il docente come regista: la domanda passa da «l'hai fatto tu?» a «sai spiegarlo e difenderlo?».", ["Luca Scalzullo", "Alessandro Baricco"]),
    "parliamo-e-non-ci-capiamo": ("men", "I concetti delle macchine non sono i nostri, dalla mossa 37 di AlphaGo in poi: servono neologismi come strumenti cognitivi.", []),
    "venti-minuti-con-gesu": ("sac", "Una chat con Gesù ricicla soluzioni teologiche antiche e, alla fine, ripiega sul mistero.", ["Agostino", "Tommaso d'Aquino"]),
    "altre-macchine-1": ("can", "Nasce la rassegna del lunedì: letture altrui su tecnologia, immagini, psicologia.", []),
    "una-bellissima-impresa-infinita": ("hum", "La filologia non è una scienza esatta: l'IA allarga le ipotesi, all'umano resta la responsabilità.", ["Luigi Battezzato"]),
    "andate-al-diavolo": ("sac", "Teoscettici e tecnoentusiasti si somigliano proprio nel rifiuto reciproco.", ["Beth Singler", "Isaac Asimov", "Sigmund Freud"]),
    "dio-prompt": ("sac", "Parlare con un modello linguistico riattiva schemi religiosi: dalla biblioteca all'oracolo.", ["Beth Singler"]),
    "quali-scrittori-vogliamo-formare": ("scu", "Non smascherare, ma chiedersi che cosa significhi scrivere per imparare: la fluidità contro la voce.", ["Ken Hyland"]),
    "insieme-ma-soli": ("pre", "L'effetto Riccioli d'oro: gli altri alla distanza giusta, più richieste alle macchine e meno agli umani.", ["Sherry Turkle"]),
    "giovanotto-documenti": ("pre", "La biometria confonde ciò che siamo con ciò che abbiamo.", ["Luciano Floridi", "Amy Kind", "Derek Parfit"]),
    "un-posto-conveniente": ("pre", "Il Salone del Libro prospera grazie al suo anacronismo: il valore migra dagli oggetti alle esperienze condivise.", ["Yuk Hui"]),
    "parliamo-di-magnifica-humanitas": ("sac", "Invito alla lettura condivisa dell'enciclica di Leone XIV sull'intelligenza artificiale.", ["Leone XIV"]),
    "oggi-leggiamo-lenciclica-sulla-ia": ("sac", "L'appuntamento online per leggere insieme Magnifica Humanitas.", ["Leone XIV"]),
    "magnifica-fragile-umanita": ("sac", "Una lettura dell'enciclica di Leone XIV e dell'umanità fragile che difende.", ["Leone XIV"]),
    "una-intelligenza-fantastica": ("can", "Primo compleanno della newsletter: in regalo un libro sull'IA, che fa da trama ai numeri dell'estate.", []),
    "un-oracolo-nel-mio-computer": ("sac", "Interroghiamo un'entità di cui ignoriamo il funzionamento e ci fidiamo: lo schema antico dell'oracolo.", ["Beth Singler", "Walter J. Ong"]),
    "ce-labbiamo-fatta": ("tec", "L'umano come essere mancante che costruisce protesi, dal mito di Prometeo in poi: perché l'IA è un collaboratore.", ["Bernard Stiegler", "Platone"]),
    "il-gioco-di-claude": ("men", "Perché l'IA sembra magica: il mulino di Leibniz, Shannon e la previsione della parola successiva.", ["Leibniz", "Claude Shannon"]),
    "la-bella-copia": ("cre", "Imitazione icastica e fantastica: ci commuove la copia fatta bene.", ["Platone", "Aristotele"]),
    "senza-gli-altri": ("pre", "L'IA come «strumento animato» e due derive tossiche che non sono colpa sua.", ["Aristotele"]),
    "substack-pangram-e-cyrano-de-bergerac": ("ved", "L'AI detection come esercizio di sospetto: da Cyrano a oggi, chi parla davvero dietro un testo?", []),
    "tormentoni-e-format": ("cre", "Lo slop artificiale era già slop umano: l'IA è un selfie dei nostri gusti.", []),
    "vuoto-a-perdere": ("pre", "Griefbot e intolleranza al vuoto: solo un'assenza vera lascia spazio a un racconto nuovo.", []),
    "a-che-ora-pranza-lintelligenza-artificiale": ("hum", "L'IA produce prodotti culturali: trentotto studiosi propongono di valutarla con l'ermeneutica filosofica.", []),
    "levento-jova-a-tutti": ("pre", "Otto ore di concerto e un elogio dell'esserci, nell'epoca del «salva per dopo».", []),
    "apocalypse-boh": ("ved", "Tra annunci apocalittici, una domanda aperta: si può firmare un contenuto che non si saprebbe produrre da soli?", ["Dario Amodei"]),
    "streghe-macchine-e-tesi-di-laurea": ("scu", "Il dialogo con Raffaele Gaito a What's Next: la caccia alle streghe dice molto di noi.", ["Raffaele Gaito"]),
    "lo-specchio-e-la-finestra": ("cre", "Delegata in bianco, l'IA appiattisce; usata come finestra, moltiplica le prospettive sulle nostre storie.", ["Jane Austen", "Virginia Woolf"]),
    "finzioni": ("cre", "Una raccolta di testi prodotti con l'IA, da leggere con l'occhio del referee.", []),
    "il-male-scritto-bene": ("hum", "La tossicità storica dei classici e i limiti dei classificatori: la Chanson de Roland sotto esame.", ["Delphine Demelas"]),
    "datificazione": ("hum", "Un numero in video: il dato non è neutrale, perché nessuno sguardo viene da nessun luogo.", ["Johanna Drucker"]),
    "lhai-copiato-da-wikipedia": ("scu", "Da Wikipedia all'IA, le stesse domande punitive: si copia quando si pensa che nessuno leggerà.", ["Julian Lucas"]),
    "come-lavoro-con-lia": ("can", "Augustinus artificialis: un incontro all'Università di Salerno su come un umanista usa Claude Code ogni giorno.", []),
}

PERCORSI = [
    ("Se arrivi adesso", "Cinque numeri per capire da dove guarda questa newsletter.",
     ["ermenetica", "speravo-de-mori-prima2", "cinquemila-anni-di-tecnologia", "lo-specchio-e-la-finestra", "lhai-copiato-da-wikipedia"]),
    ("Per chi insegna", "Dalla paura della copia alla domanda su che cosa voglia dire imparare.",
     ["cittadinanza-digitale", "prof-non-ho-capito", "quali-scrittori-vogliamo-formare", "substack-pangram-e-cyrano-de-bergerac", "lhai-copiato-da-wikipedia"]),
    ("Per chi scrive", "Creatività, imitazione e firma: che cosa resta nostro quando scrive una macchina.",
     ["letteratura-artificiale", "cose-la-creativita1", "cose-la-creativita2", "tormentoni-e-format", "lo-specchio-e-la-finestra", "finzioni"]),
    ("Per chi crede, o dubita", "Gli schemi religiosi con cui interroghiamo le macchine.",
     ["venti-minuti-con-gesu", "andate-al-diavolo", "dio-prompt", "un-oracolo-nel-mio-computer", "magnifica-fragile-umanita"]),
]


SLUG = "atlante-macchine-pensanti"
PLUGIN_VER = "1.0.0"
PHP = """<?php
/**
 * Plugin Name: Atlante di Macchine Pensanti
 * Description: Mappa interattiva dei numeri della newsletter, servita su /%(slug)s/.
 * Version: %(ver)s
 * Author: Armando Bisogno
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }
add_action( 'parse_request', function () {
	$path = trim( (string) parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH ), '/' );
	if ( '%(slug)s' !== $path ) { return; }
	$file = __DIR__ . '/app/index.html';
	if ( ! is_readable( $file ) ) { return; }
	status_header( 200 );
	header( 'Content-Type: text/html; charset=utf-8' );
	header( 'Cache-Control: public, max-age=300' );
	readfile( $file );
	exit;
}, 0 );
"""


def zip_sito(html):
    out = HERE.parent / "sito" / f"{SLUG}.zip"
    out.parent.mkdir(exist_ok=True)
    desc = ('<meta name="description" content="Tutti i numeri di Macchine Pensanti, la newsletter di Armando Bisogno '
            'su intelligenza artificiale e umanesimo, disposti per territori lungo il tempo.">')
    page = html.replace("<title>", desc + "\n<title>", 1)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{SLUG}/{SLUG}.php", PHP % {"slug": SLUG, "ver": PLUGIN_VER})
        z.writestr(f"{SLUG}/app/index.html", page)
    return out


def fetch():
    out, cur = [], None
    for _ in range(40):
        u = BASE + (f"&cursor={urllib.parse.quote(str(cur))}" if cur else "")
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25) as r:
            d = json.load(r)
        items = d.get("posts") or [] if isinstance(d, dict) else d
        out += items
        cur = d.get("nextCursor") if isinstance(d, dict) else None
        if not cur or len(items) < 12:
            break
    return out


def main():
    posts, nuovi = [], []
    for p in sorted(fetch(), key=lambda p: p["post_date"]):
        s = p["slug"]
        if s in SCHEDE:
            lane, sint, refs = SCHEDE[s]
        else:
            lane, sint, refs = "can", (p.get("subtitle") or "").strip(), []
            nuovi.append(s)
        posts.append({
            "s": s, "d": p["post_date"][:10], "t": p["title"].strip(),
            "st": (p.get("subtitle") or "").strip(), "u": p.get("canonical_url"),
            "l": lane, "x": sint, "r": refs,
            "h": p.get("reaction_count") or 0, "c": p.get("comment_count") or 0,
            "w": p.get("wordcount") or 0,
        })
    data = {"g": date.today().isoformat(), "territori": [dict(k=k, n=n, x=x) for k, n, x in TERRITORI],
            "percorsi": [dict(n=n, x=x, s=s) for n, x, s in PERCORSI],
            "posts": posts}
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = (HERE / "atlante.template.html").read_text(encoding="utf-8").replace("__DATA__", js)
    OUT.write_text(html, encoding="utf-8")
    print(f"{len(posts)} numeri → {OUT}")
    print("plugin del sito →", zip_sito(html))
    if nuovi:
        print("Senza scheda (aggiungere a SCHEDE):", ", ".join(nuovi))


if __name__ == "__main__":
    main()
