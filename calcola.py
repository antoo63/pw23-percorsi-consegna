import csv
import sys
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

import percorsi

CARTELLA = Path(__file__).parent
IMMAGINI = CARTELLA / "sito" / "img"
COLORI = {"Autocarro": "tab:blue", "Furgone 1": "tab:green", "Furgone 2": "tab:orange"}

VARIAZIONI = {
	"prezzo_gasolio": ("Prezzo del gasolio", "€/litro", 1.5, 3.5),
	"costo_autista": ("Costo orario di un autista", "€/ora", 10, 50),
	"noleggio_grande": ("Noleggio dell'autocarro", "€/giorno", 50, 250),
	"noleggio_piccolo": ("Noleggio di un furgone", "€/giorno", 20, 120),
}


def numero(x, decimali=0):
	testo = f"{x:,.{decimali}f}"
	return testo.replace(",", "X").replace(".", ",").replace("X", ".")


def scrivi_csv(nome, intestazione, righe):
	cartella = CARTELLA / "risultati"
	cartella.mkdir(exist_ok=True)
	with open(cartella / nome, "w", newline="", encoding="utf-8-sig") as f:
		scrittore = csv.writer(f)
		scrittore.writerow(intestazione)
		scrittore.writerows(righe)


def percorso(grafo, giro):
	nomi = [grafo["nodi"][c]["nome"] for c in giro["ordine"]]
	return " -> ".join(["Deposito", *nomi, "Deposito"])


def conviene(autocarro, furgoni):
	return "conviene l'autocarro" if autocarro <= furgoni else "convengono i due furgoni"


def tabella(intestazione, righe):
	html = "<table>\n\t<tr>" + "".join(f"<th>{c}</th>" for c in intestazione) + "</tr>\n"
	for riga in righe:
		html += "\t<tr>" + "".join(f"<td>{c}</td>" for c in riga) + "</tr>\n"
	return textwrap.indent(html + "</table>", "\t\t\t\t")


def disegna_nodi(grafo, ax, con_nomi=True):
	g = nx.Graph()
	posizioni = {n: (d["lon"], d["lat"]) for n, d in grafo["nodi"].items()}
	g.add_nodes_from(posizioni)
	colori = ["lightgray" if n == grafo["deposito"] else "white" for n in g.nodes]
	nx.draw_networkx_nodes(g, posizioni, ax=ax, node_color=colori, edgecolors="black", node_size=350)
	nx.draw_networkx_labels(g, posizioni, ax=ax, font_size=9)
	if con_nomi:
		nomi = {n: "Deposito" if n == grafo["deposito"] else d["nome"] for n, d in grafo["nodi"].items()}
		sotto = {n: (x, y - 0.013) for n, (x, y) in posizioni.items()}
		nx.draw_networkx_labels(g, sotto, nomi, ax=ax, font_size=9)
	ax.margins(0.15)
	ax.axis("off")
	return posizioni


def disegna_grafo(grafo):
	fig, ax = plt.subplots(figsize=(7, 5.5))
	posizioni = disegna_nodi(grafo, ax, con_nomi=False)
	g = nx.Graph()
	for (a, b), arco in grafo["archi"].items():
		g.add_edge(a, b, km=arco["km"])
	nx.draw_networkx_edges(g, posizioni, ax=ax, edge_color="lightgray")
	etichette = {(a, b): numero(d["km"], 1) for a, b, d in g.edges(data=True)}
	nx.draw_networkx_edge_labels(g, posizioni, etichette, ax=ax, font_size=8, label_pos=0.4)
	fig.savefig(IMMAGINI / "grafo.png", dpi=120, bbox_inches="tight")
	plt.close(fig)


def disegna_soluzioni(grafo, autocarro, furgoni):
	fig, assi = plt.subplots(1, 2, figsize=(12, 5))
	for ax, titolo, scenario in zip(assi, ["Un autocarro", "Due furgoni"], [autocarro, furgoni]):
		posizioni = disegna_nodi(grafo, ax)
		for giro in scenario["giri"]:
			tappe = [grafo["deposito"], *giro["ordine"], grafo["deposito"]]
			g = nx.DiGraph(list(zip(tappe, tappe[1:])))
			nx.draw_networkx_edges(g, posizioni, ax=ax, edge_color=COLORI[giro["veicolo"]], width=2,
								   arrowsize=15, node_size=350)
			ax.plot([], [], color=COLORI[giro["veicolo"]], label=f"{giro['veicolo']}: {numero(giro['km'], 1)} km")
		ax.set_title(titolo)
		ax.legend(loc="upper left", fontsize=9)
	fig.savefig(IMMAGINI / "soluzioni.png", dpi=120, bbox_inches="tight")
	plt.close(fig)


def disegna_sensibilita(sensibilita, parametri, autocarro, furgoni):
	fig, assi = plt.subplots(2, 2, figsize=(11, 8))
	for ax, (voce, (punti, valore)) in zip(assi.flat, sensibilita.items()):
		titolo, unita, minimo, massimo = VARIAZIONI[voce]
		prezzi = [p[0] for p in punti]
		ax.plot(prezzi, [p[1] for p in punti], color=COLORI["Autocarro"], label="Un autocarro")
		ax.plot(prezzi, [p[2] for p in punti], color=COLORI["Furgone 1"], label="Due furgoni")
		ax.axvline(parametri[voce], color="gray", linestyle="--", label="Prezzo attuale")
		if valore is not None and minimo <= valore <= massimo:
			costo = percorsi.totali(autocarro, furgoni, dict(parametri, **{voce: valore}))[0]
			ax.plot(valore, costo, "ko")
			ax.annotate(f"pareggio: {numero(valore)}", (valore, costo), xytext=(8, -15), textcoords="offset points")
		ax.set_title(f"Se cambia il {titolo[0].lower() + titolo[1:]}")
		ax.set_xlabel(f"{titolo} ({unita})")
		ax.set_ylabel("Costo di una giornata (€)")
		ax.grid(alpha=0.3)
		ax.legend(fontsize=8)
	fig.tight_layout()
	fig.savefig(IMMAGINI / "sensibilita.png", dpi=120)
	plt.close(fig)


def main():
	try:
		localita, parametri = percorsi.leggi_dati()
		grafo = percorsi.costruisci_grafo(localita)
	except FileNotFoundError as errore:
		sys.exit(f"Manca il file {Path(errore.filename).name} nella cartella dati")
	except KeyError as errore:
		sys.exit(f"Errore nei dati: manca la colonna {errore}")
	except ValueError as errore:
		sys.exit(f"Errore nei dati: {errore}")

	litri = [grafo["nodi"][c]["litri"] for c in grafo["clienti"]]
	if sum(litri) > parametri["capacita_grande"]:
		sys.exit("L'autocarro non basta per tutti i clienti")
	if sum(litri) <= parametri["capacita_piccolo"]:
		sys.exit("Basterebbe un solo furgone: le quantità devono rendere necessari entrambi")
	if max(litri) > parametri["capacita_piccolo"]:
		sys.exit("Un cliente da solo supera la capacità di un furgone")

	try:
		autocarro = percorsi.un_autocarro(grafo, parametri)
		furgoni = percorsi.due_furgoni(grafo, parametri)
	except ValueError as errore:
		sys.exit(str(errore))
	vincoli = {
		"Un autocarro": percorsi.verifica_vincoli(autocarro, grafo, parametri["capacita_grande"], parametri),
		"Due furgoni": percorsi.verifica_vincoli(furgoni, grafo, parametri["capacita_piccolo"], parametri),
	}
	costi = {
		"Un autocarro": percorsi.costi(autocarro, parametri, "grande"),
		"Due furgoni": percorsi.costi(furgoni, parametri, "piccolo"),
	}

	sensibilita = {}
	for voce, (_, _, minimo, massimo) in VARIAZIONI.items():
		punti = []
		for i in range(5):
			valore = minimo + (massimo - minimo) * i / 4
			punti.append((valore, *percorsi.totali(autocarro, furgoni, dict(parametri, **{voce: valore}))))
		sensibilita[voce] = (punti, percorsi.pareggio(autocarro, furgoni, parametri, voce))

	righe = []
	for scenario, s in (("Un autocarro", autocarro), ("Due furgoni", furgoni)):
		for g in s["giri"]:
			righe.append([scenario, g["veicolo"], percorso(grafo, g), round(g["km"], 1), round(g["minuti"]),
						  round(g["durata"]), g["litri"]])
	scrivi_csv("percorsi_ottimi.csv",
			   ["scenario", "veicolo", "percorso", "km", "minuti_guida", "durata_minuti", "litri"], righe)
	scrivi_csv("costi.csv", ["voce", "un_autocarro", "due_furgoni"],
			   [[v, round(costi["Un autocarro"][v], 2), round(costi["Due furgoni"][v], 2)] for v in costi["Un autocarro"]])
	scrivi_csv("sensibilita.csv", ["prezzo", "valore", "un_autocarro", "due_furgoni"],
			   [[voce, v, round(a, 2), round(f, 2)] for voce, (punti, _) in sensibilita.items() for v, a, f in punti])

	IMMAGINI.mkdir(parents=True, exist_ok=True)
	disegna_grafo(grafo)
	disegna_soluzioni(grafo, autocarro, furgoni)
	disegna_sensibilita(sensibilita, parametri, autocarro, furgoni)

	pagina = crea_pagina(grafo, parametri, autocarro, furgoni, vincoli, costi, sensibilita)
	(CARTELLA / "sito" / "index.html").write_text(pagina, encoding="utf-8")

	for scenario, s in (("Un autocarro", autocarro), ("Due furgoni", furgoni)):
		print(f"{scenario}: {s['generate']} soluzioni generate, {s['ammissibili']} ammissibili")
		for g in s["giri"]:
			print(f"  {g['veicolo']}: {percorso(grafo, g)}, {g['km']:.1f} km, {g['litri']} litri")
		esito = "rispettati" if all(ok for _, ok in vincoli[scenario]) else "NON rispettati"
		print(f"  Vincoli {esito}, costo {costi[scenario]['Totale']:.2f} euro al giorno")
	print("Con i prezzi di riferimento " + conviene(costi["Un autocarro"]["Totale"], costi["Due furgoni"]["Totale"]))


def crea_pagina(grafo, parametri, autocarro, furgoni, vincoli, costi, sensibilita):
	nodi = grafo["nodi"]
	sigle = list(nodi)

	tab_clienti = tabella(
		["Sigla", "Località", "Cliente", "Litri"],
		[[n, nodi[n]["nome"], nodi[n]["cliente"], nodi[n]["litri"] or "-"] for n in sigle])
	tab_distanze = tabella(
		["km / minuti", *sigle],
		[[a, *["-" if a == b else f"{numero(grafo['archi'][a, b]['km'], 1)} / {grafo['archi'][a, b]['minuti']:.0f}"
			   for b in sigle]] for a in sigle])
	tab_parametri = tabella(
		["Voce", "Valore", "Unità"],
		[[r["descrizione"], r["valore"].replace(".", ","), r["unita"]] for r in percorsi.leggi_csv("parametri.csv")])
	tab_giri = tabella(
		["Veicolo", "Percorso", "Km", "Minuti di guida", "Durata con le soste", "Litri"],
		[[g["veicolo"], percorso(grafo, g), numero(g["km"], 1), f"{g['minuti']:.0f}", f"{g['durata']:.0f}", g["litri"]]
		 for s in (autocarro, furgoni) for g in s["giri"]])
	tab_vincoli = tabella(
		["Scenario", "Controllo", "Esito"],
		[[scenario, controllo, "rispettato" if ok else "NON rispettato"]
		 for scenario, controlli in vincoli.items() for controllo, ok in controlli])
	tab_costi = tabella(
		["Voce di costo", "Un autocarro", "Due furgoni"],
		[[v, f"{numero(costi['Un autocarro'][v], 2)} €", f"{numero(costi['Due furgoni'][v], 2)} €"]
		 for v in costi["Un autocarro"]])

	differenza = abs(costi["Due furgoni"]["Totale"] - costi["Un autocarro"]["Totale"])
	esito = (f"Con i prezzi di oggi {conviene(costi['Un autocarro']['Totale'], costi['Due furgoni']['Totale'])}, "
			 f"con una differenza di {numero(differenza, 2)} € al giorno.")

	note = []
	for voce, (punti, valore) in sensibilita.items():
		titolo, unita, minimo, massimo = VARIAZIONI[voce]
		if valore is not None and minimo <= valore <= massimo:
			testo = (f"pareggio a {numero(valore)} {unita}: sotto {conviene(punti[0][1], punti[0][2])}, "
					 f"sopra {conviene(punti[-1][1], punti[-1][2])}")
		elif valore is not None and valore > 0:
			testo = f"pareggio solo a {numero(valore, 2)} {unita}, un valore irrealistico"
		else:
			testo = "nessun pareggio, conviene sempre l'autocarro"
		note.append(f"\t\t\t\t\t<li><b>{titolo}</b>: {testo}.</li>")
	note = "\n".join(note)

	totale_litri = sum(nodi[c]["litri"] for c in grafo["clienti"])
	return f"""<!doctype html>
<html lang="it">
	<head>
		<meta charset="utf-8">
		<meta name="viewport" content="width=device-width, initial-scale=1">
		<title>Percorsi di consegna del latte fresco</title>
		<link rel="stylesheet" href="stile.css">
	</head>
	<body>
		<header>
			<h1>Percorsi di consegna del latte fresco</h1>
			<p>Un autocarro o due furgoni per un giro di consegne con partenza da Torino</p>
		</header>
		<main>
			<section>
				<h2>Il contesto</h2>
				<p><b>L'impresa.</b> La Centrale del Latte di Torino opera dal 1950 e oggi fa parte di Centrale del
				Latte d'Italia, terzo operatore italiano del latte fresco e a lunga durata. Nello stabilimento di via
				Filadelfia 220 produce latte fresco e a lunga conservazione, yogurt e latti fermentati; con i suoi
				marchi vende anche uova, formaggi, pasta e dessert prodotti da altre aziende.</p>
				<p><b>La clientela.</b> Vende alla grande distribuzione, che è il primo canale (108,6 milioni di euro
				nel primo semestre 2025), ai negozi tradizionali e alle latterie, e alla ristorazione. Nel 2012
				serviva ogni giorno circa 1.250 punti vendita della grande distribuzione e 8.000 negozi tradizionali.</p>
				<p><b>La logistica.</b> Il latte fresco dura pochi giorni e viaggia refrigerato, quindi i punti vendita
				vanno riforniti ogni giorno. Nel primo trimestre 2026 utile netto ed Ebit del gruppo sono calati per
				l'aumento delle spese di vendita e distribuzione.</p>
				<p><b>Il caso di studio.</b> Un giro dallo stabilimento a cinque punti vendita in comuni confinanti
				con Torino. Distanze e tempi sono presi da Google Maps; gasolio, costo degli autisti e noleggi sono
				prezzi di novembre 2026; clienti, quantità, veicoli, consumi e usura sono stime, perché l'azienda non
				li pubblica.</p>
			</section>

			<section>
				<h2>I dati</h2>
				<h3>Deposito e clienti</h3>
{tab_clienti}
				<p>In tutto {numero(totale_litri)} litri: un furgone ne porta {numero(parametri["capacita_piccolo"])} e
				da solo non basta, l'autocarro ne porta {numero(parametri["capacita_grande"])}.</p>
				<h3>Distanze e tempi stradali</h3>
{tab_distanze}
				<h3>Parametri di costo e vincoli</h3>
{tab_parametri}
			</section>

			<section>
				<h2>Il modello</h2>
				<p>Il problema è un grafo completo: i nodi sono il deposito e i clienti, ogni coppia è collegata da un
				arco pesato con i chilometri e i minuti. Sei nodi e quindici archi. Le sigle sono quelle della tabella
				dei clienti.</p>
				<img src="img/grafo.png" alt="Grafo completo con le distanze in km">
				<p><b>Un autocarro: problema del commesso viaggiatore (TSP).</b> Un solo giro che parte dal deposito,
				passa una volta da ogni cliente e torna indietro facendo meno strada possibile.</p>
				<p><b>Due furgoni: problema di instradamento dei veicoli (VRP) con capacità.</b> I clienti vanno divisi
				tra due furgoni uguali, ognuno fa il suo giro e non può caricare più della sua capacità.</p>
				<p><b>Vincoli:</b> ogni cliente servito una volta, ogni giro parte e torna al deposito, carico entro
				la capacità e giro entro {parametri["durata_massima"]:.0f} minuti con le soste, perché il latte va
				consegnato entro la mattina.</p>
				<p><b>Enumerazione completa.</b> Il programma genera tutte le soluzioni, scarta quelle che violano un
				vincolo e tiene quella con meno {percorsi.CRITERIO}. Con l'autocarro sono {autocarro["generate"]}
				(ammissibili {autocarro["ammissibili"]}), con i due furgoni {furgoni["generate"]} (ammissibili
				{furgoni["ammissibili"]}).</p>
			</section>

			<section>
				<h2>Le soluzioni ottime</h2>
				<img src="img/soluzioni.png" alt="Percorsi ottimi dei due scenari">
{tab_giri}
				<h3>Verifica dei vincoli</h3>
{tab_vincoli}
			</section>

			<section>
				<h2>Il confronto economico</h2>
				<ul>
					<li><b>Noleggio</b>: costo fisso al giorno per ogni mezzo, quindi con due furgoni si paga due
					volte.</li>
					<li><b>Gasolio e usura</b>: dipendono dai chilometri. L'autocarro consuma di più, ma i due furgoni
					insieme fanno più strada.</li>
					<li><b>Autisti</b>: costo orario sulla durata del giro con le soste; ogni veicolo ha il suo
					autista.</li>
				</ul>
				<p>{esito}</p>
{tab_costi}
			</section>

			<section>
				<h2>Come cambia la convenienza</h2>
				<p>Ogni grafico fa variare un solo prezzo e lascia fermi gli altri. Sull'asse verticale c'è il costo di
				una giornata di consegne nei due scenari: dove le linee si incrociano costano uguale.</p>
				<img src="img/sensibilita.png" alt="Costo dei due scenari al variare dei prezzi">
				<ul>
{note}
				</ul>
			</section>

			<section>
				<h2>Ipotesi e limiti</h2>
				<ul>
					<li>Distanze uguali all'andata e al ritorno.</li>
					<li>Tempi di Google Maps per un'auto: un autocarro è un po' più lento.</li>
					<li>Quantità, capacità, consumi e usura sono stime.</li>
				</ul>
			</section>

			<section>
				<h2>Fonti</h2>
				<ul>
					<li><a href="https://centralelatteitalia.com/wp-content/uploads/2016/07/analyst_presentation_star2013.pdf">Centrale del Latte di Torino, presentazione Star Conference 2013</a></li>
					<li><a href="https://www.beverfood.com/caseificio/centrale-del-latte-d-italia.html">Beverfood, scheda di Centrale del Latte d'Italia</a></li>
					<li><a href="https://www.alimentando.info/centrale-del-latte-ditalia-ha-approvato-la-relazione-finanziaria-al-30-giugno-fatturato-e-margini-in-aumento/">Alimentando, relazione finanziaria al 30 giugno 2025</a></li>
					<li><a href="https://www.comunicaffe.it/centrale-del-latte-italia-risultati-primo-trimestre-2026/">Comunicaffè, risultati del primo trimestre 2026</a></li>
					<li><a href="https://www.teleborsa.it/News/2026/05/14/centrale-del-latte-d-italia-utile-netto-e-ebit-in-calo-per-maggiori-costi-di-distribuzione-9.html">Teleborsa, utile netto e Ebit in calo per maggiori costi di distribuzione (14 maggio 2026)</a></li>
					<li><a href="https://www.teleborsa.it/News/2026/11/13/carburanti-prezzo-medio-self-benzina-scende-a-1-969-euro-e-gasolio-2-213-euro-41.html">Teleborsa (dati MIMIT), prezzo medio self del gasolio al 13 novembre 2026</a></li>
					<li><a href="https://www.contrattotrasporti.it/tabelle-retributive/">CCNL Logistica, trasporto merci e spedizione, tabelle retributive 2026</a></li>
					<li><a href="https://www.narder.it/noleggio/noleggi-mensili.php">Narder, tariffe dei noleggi mensili di furgoni e autocarri frigo</a></li>
					<li>Google Maps, distanze e tempi in auto</li>
				</ul>
			</section>
		</main>
		<footer>Project Work PW 23, Corso di Laurea L-31</footer>
	</body>
</html>
"""


if __name__ == "__main__":
	main()
