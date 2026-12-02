import csv
import itertools
from pathlib import Path

DATI = Path(__file__).parent / "dati"
CRITERIO = "km"
PARAMETRI = ["capacita_grande", "capacita_piccolo", "noleggio_grande", "noleggio_piccolo", "consumo_grande",
			 "consumo_piccolo", "prezzo_gasolio", "usura_grande", "usura_piccolo", "costo_autista", "tempo_scarico",
			 "durata_massima"]


def leggi_csv(nome):
	with open(DATI / nome, encoding="utf-8-sig") as f:
		righe = f.read().splitlines()
	separatore = ";" if ";" in righe[0] else ","
	return list(csv.DictReader(righe, delimiter=separatore))


def numero(testo, dove):
	try:
		return float(testo.replace(",", "."))
	except (ValueError, AttributeError):
		raise ValueError(f"{dove}: il valore '{testo}' non è un numero")


def leggi_dati():
	localita = leggi_csv("localita.csv")
	for l in localita:
		l["litri"] = int(numero(l["litri"], f"localita.csv, {l['nome']}"))
		l["lat"] = numero(l["lat"], f"localita.csv, {l['nome']}")
		l["lon"] = numero(l["lon"], f"localita.csv, {l['nome']}")
	parametri = {r["voce"]: numero(r["valore"], f"parametri.csv, {r['voce']}") for r in leggi_csv("parametri.csv")}
	mancanti = [p for p in PARAMETRI if p not in parametri]
	if mancanti:
		raise ValueError(f"In parametri.csv mancano: {', '.join(mancanti)}")
	return localita, parametri


def costruisci_grafo(localita):
	sigla = {l["nome"]: l["id"] for l in localita}
	archi = {}
	for r in leggi_csv("distanze.csv"):
		if r["origine"] not in sigla or r["destinazione"] not in sigla:
			raise ValueError(f"In distanze.csv c'è una località che non è in localita.csv: "
							 f"{r['origine']} - {r['destinazione']}")
		a = sigla[r["origine"]]
		b = sigla[r["destinazione"]]
		dove = f"distanze.csv, {r['origine']} - {r['destinazione']}"
		archi[a, b] = archi[b, a] = {"km": numero(r["km"], dove), "minuti": numero(r["minuti"], dove)}

	nodi = {l["id"]: l for l in localita}
	for a, b in itertools.combinations(nodi, 2):
		if (a, b) not in archi:
			raise ValueError(f"In distanze.csv manca la coppia {nodi[a]['nome']} - {nodi[b]['nome']}")

	return {
		"nodi": nodi,
		"archi": archi,
		"deposito": next(l["id"] for l in localita if l["ruolo"] == "deposito"),
		"clienti": [l["id"] for l in localita if l["ruolo"] == "cliente"],
	}


def misura_giro(grafo, ordine):
	if not ordine:
		return 0, 0
	tappe = [grafo["deposito"], *ordine, grafo["deposito"]]
	km = minuti = 0
	for a, b in zip(tappe, tappe[1:]):
		km += grafo["archi"][a, b]["km"]
		minuti += grafo["archi"][a, b]["minuti"]
	return km, minuti


def valuta(grafo, soluzione, capacita, parametri):
	giri = []
	for ordine in soluzione:
		km, minuti = misura_giro(grafo, ordine)
		giri.append({
			"ordine": list(ordine),
			"km": km,
			"minuti": minuti,
			"durata": minuti + parametri["tempo_scarico"] * len(ordine),
			"litri": sum(grafo["nodi"][c]["litri"] for c in ordine),
		})
	ammissibile = all(g["litri"] <= capacita and g["durata"] <= parametri["durata_massima"] for g in giri)
	return giri, ammissibile


def cerca_migliore(grafo, soluzioni, capacita, parametri, veicoli):
	migliore = None
	generate = ammissibili = 0
	for soluzione in soluzioni:
		generate += 1
		giri, ammissibile = valuta(grafo, soluzione, capacita, parametri)
		if not ammissibile:
			continue
		ammissibili += 1
		if migliore is None or sum(g[CRITERIO] for g in giri) < sum(g[CRITERIO] for g in migliore):
			migliore = giri

	if migliore is None:
		raise ValueError(f"Nessuna soluzione rispetta i vincoli di capacità e durata per: {', '.join(veicoli)}")
	for giro, veicolo in zip(migliore, veicoli):
		giro["veicolo"] = veicolo
	return {
		"giri": [g for g in migliore if g["ordine"]],
		"generate": generate,
		"ammissibili": ammissibili,
	}


def un_autocarro(grafo, parametri):
	soluzioni = [[ordine] for ordine in itertools.permutations(grafo["clienti"])]
	return cerca_migliore(grafo, soluzioni, parametri["capacita_grande"], parametri, ["Autocarro"])


def due_furgoni(grafo, parametri):
	clienti = grafo["clienti"]
	soluzioni = []
	for assegnazione in itertools.product([1, 2], repeat=len(clienti)):
		furgone1 = [c for c, f in zip(clienti, assegnazione) if f == 1]
		furgone2 = [c for c, f in zip(clienti, assegnazione) if f == 2]
		for ordine1 in itertools.permutations(furgone1):
			for ordine2 in itertools.permutations(furgone2):
				soluzioni.append([ordine1, ordine2])
	return cerca_migliore(grafo, soluzioni, parametri["capacita_piccolo"], parametri, ["Furgone 1", "Furgone 2"])


def verifica_vincoli(scenario, grafo, capacita, parametri):
	visitati = sorted(c for g in scenario["giri"] for c in g["ordine"])
	controlli = [("Ogni cliente è servito una sola volta", visitati == sorted(grafo["clienti"]))]
	for g in scenario["giri"]:
		controlli.append((f"{g['veicolo']}: {g['litri']} litri su {capacita:.0f}", g["litri"] <= capacita))
		controlli.append((f"{g['veicolo']}: {g['durata']:.0f} minuti su {parametri['durata_massima']:.0f}",
						  g["durata"] <= parametri["durata_massima"]))
	return controlli


def costi(scenario, parametri, tipo):
	voci = {"Noleggio": 0, "Gasolio": 0, "Usura e manutenzione": 0, "Autisti": 0}
	for g in scenario["giri"]:
		voci["Noleggio"] += parametri[f"noleggio_{tipo}"]
		voci["Gasolio"] += g["km"] * parametri[f"consumo_{tipo}"] / 100 * parametri["prezzo_gasolio"]
		voci["Usura e manutenzione"] += g["km"] * parametri[f"usura_{tipo}"]
		voci["Autisti"] += g["durata"] / 60 * parametri["costo_autista"]
	voci["Totale"] = sum(voci.values())
	return voci


def totali(autocarro, furgoni, parametri):
	return costi(autocarro, parametri, "grande")["Totale"], costi(furgoni, parametri, "piccolo")["Totale"]


def pareggio(autocarro, furgoni, parametri, voce):
	a0, f0 = totali(autocarro, furgoni, dict(parametri, **{voce: 0}))
	a1, f1 = totali(autocarro, furgoni, dict(parametri, **{voce: 1}))
	pendenza = (a1 - f1) - (a0 - f0)
	if pendenza == 0:
		return None
	return -(a0 - f0) / pendenza
