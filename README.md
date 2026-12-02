# Percorsi di consegna del latte fresco

Project Work PW 23, Corso di Laurea L-31.

Programma Python che pianifica un giro di consegne di latte fresco dallo stabilimento della
Centrale del Latte di Torino (via Filadelfia 220) a cinque punti vendita nei comuni confinanti:
Moncalieri, Collegno, Venaria Reale, Settimo Torinese e Pino Torinese.

Il problema è rappresentato come un grafo completo (6 nodi, 15 archi pesati con km e minuti) e
risolto per enumerazione completa: il programma genera tutte le soluzioni possibili, controlla
i vincoli di ciascuna (capacità, durata massima del giro, ogni cliente servito una volta) e
tiene la migliore. I due scenari sono:

1. un solo autocarro con capacità sufficiente per tutti i clienti: Traveling Salesman Problem, 120 soluzioni;
2. due furgoni identici di capacità inferiore, entrambi necessari: Vehicle Routing Problem, 720 soluzioni.

Le due soluzioni ottime vengono confrontate economicamente, anche al variare dei prezzi
unitari, e presentate in una pagina HTML.

Le distanze e i tempi sono quelli stradali rilevati con Google Maps. I prezzi (gasolio, autisti,
noleggio) sono aggiornati a novembre 2026. Clienti, quantità, veicoli, consumi e usura sono stime
costruite per l'esercizio, non dati reali dell'azienda.

## Pagina dei risultati

La pagina è pubblicata su GitHub Pages:
https://antoo63.github.io/pw23-percorsi-consegna/sito/

In alternativa si può scaricare il repository e aprire il file `sito/index.html` con un browser.

## Requisiti

Python 3 (provato con la versione 3.13) e le librerie networkx e matplotlib:

```
pip install -r requirements.txt
```

## Come eseguirlo

Dalla cartella del progetto:

```
python calcola.py
```

Il programma stampa a video i percorsi ottimi dei due scenari, l'esito della verifica dei
vincoli e il costo giornaliero, scrive i file della cartella `risultati/`, disegna i grafi e i grafici in
`sito/img/` e genera la pagina `sito/index.html`.

## File del progetto

| File | Contenuto |
|---|---|
| `percorsi.py` | lettura dei dati, enumerazione dei percorsi, verifica dei vincoli e calcolo dei costi |
| `calcola.py` | esecuzione dei due scenari, confronto economico, grafici e pagina HTML |
| `requirements.txt` | librerie da installare |
| `dati/localita.csv` | deposito e clienti: nome, tipo di cliente, litri da consegnare, coordinate approssimative per il disegno |
| `dati/distanze.csv` | distanze in km e tempi in minuti tra ogni coppia di località (Google Maps) |
| `dati/parametri.csv` | capacità dei veicoli, prezzi unitari e vincoli, con unità di misura e descrizione |
| `risultati/percorsi_ottimi.csv` | percorsi ottimi dei due scenari con km, minuti e carico |
| `risultati/costi.csv` | voci di costo dei due scenari |
| `risultati/sensibilita.csv` | costo dei due scenari al variare di ogni prezzo unitario |
| `sito/index.html`, `sito/stile.css` | pagina dei risultati e relativo foglio di stile |
| `sito/img/` | grafo completo, percorsi ottimi e grafici dei costi (networkx e matplotlib) |

## Come modificare i dati

- **Distanze:** in `dati/distanze.csv`.
- **Quantità e clienti:** in `dati/localita.csv`. Il programma controlla che un furgone da solo
  non basti, che l'autocarro sì e che nessun cliente superi la capacità di un furgone.
- **Prezzi e vincoli:** in `dati/parametri.csv`.

Dopo ogni modifica va rilanciato `python calcola.py`.

## Parametri principali

| Parametro | Valore |
|---|---|
| Criterio per scegliere il percorso | minimo numero di chilometri (costante `CRITERIO` in `percorsi.py`) |
| Capacità dell'autocarro / di un furgone | 1.800 / 1.000 litri |
| Litri da consegnare in totale | 1.600 |
| Durata massima di un giro | 240 minuti, soste comprese |
| Prezzi fatti variare nel confronto | gasolio, costo orario dell'autista, noleggio dell'autocarro, noleggio di un furgone |

## Fonti

- Centrale del Latte di Torino & C., [presentazione agli analisti, Star Conference 2013](https://centralelatteitalia.com/wp-content/uploads/2016/07/analyst_presentation_star2013.pdf): storia, canali di vendita e punti vendita serviti.
- Beverfood, [scheda di Centrale del Latte d'Italia](https://www.beverfood.com/caseificio/centrale-del-latte-d-italia.html): prodotti dello stabilimento di Torino e prodotti di terzi venduti con i marchi dell'azienda.
- Alimentando, [relazione finanziaria al 30 giugno 2025](https://www.alimentando.info/centrale-del-latte-ditalia-ha-approvato-la-relazione-finanziaria-al-30-giugno-fatturato-e-margini-in-aumento/), 9 settembre 2025: ricavi per canale.
- Comunicaffè, [risultati del primo trimestre 2026](https://www.comunicaffe.it/centrale-del-latte-italia-risultati-primo-trimestre-2026/), 14 maggio 2026: posizione di mercato.
- Teleborsa, [utile netto e Ebit in calo per maggiori costi di distribuzione](https://www.teleborsa.it/News/2026/05/14/centrale-del-latte-d-italia-utile-netto-e-ebit-in-calo-per-maggiori-costi-di-distribuzione-9.html), 14 maggio 2026: risultati del primo trimestre 2026.
- Teleborsa (dati MIMIT), [prezzo medio self del gasolio al 13 novembre 2026](https://www.teleborsa.it/News/2026/11/13/carburanti-prezzo-medio-self-benzina-scende-a-1-969-euro-e-gasolio-2-213-euro-41.html): 2,213 €/litro.
- [CCNL Logistica, trasporto merci e spedizione, tabelle retributive 2026](https://www.contrattotrasporti.it/tabelle-retributive/): minimo mensile dell'autista B3.
- Narder, [tariffe dei noleggi mensili](https://www.narder.it/noleggio/noleggi-mensili.php): furgone frigo e autocarro con cella frigo, fascia 220 km al giorno.
- Google Maps: distanze e tempi stradali, percorso in auto.
