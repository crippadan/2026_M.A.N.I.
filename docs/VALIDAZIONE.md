# Come viene verificato il programma

Il progetto ha due notebook con ruoli molto diversi. Confonderli porta a
modificare quello sbagliato - questo documento chiarisce quale sia quale.

## `test.ipynb` - il prototipo originale, **frozen**

Il primo prototipo del programma: un unico notebook, tutte le celle eseguite
in ordine, nessuna funzione richiamabile da fuori. **Non viene più modificato,
per scelta esplicita** - resta com'è, a scopo di riferimento storico e come
prova che il pacchetto `mani/` (nato scomponendolo in moduli, vedi
[ARCHITETTURA.md](ARCHITETTURA.md)) si comporta in modo equivalente sugli
stessi dati.

## `validation.ipynb` - la suite di verifica del pacchetto `mani/`

Non è frozen: è la suite di test "vivente" del pacchetto, e va aggiornata ogni
volta che si aggiunge o si modifica un comportamento in `mani/` (come già
successo per `bilancio_mf_solo_nuovi` e per il vincolo sulle classi con DSA).
Usa gli stessi dati fittizi `old.xlsx`/`new.xlsx` della root come fixture.

Convenzione seguita in ogni cella: **`assert` veri, non solo `print`**. Se una
cella va in errore, qualcosa nel pacchetto si è rotto rispetto al comportamento
atteso - non basta leggere l'output, deve fallire rumorosamente.

### Come eseguirlo

`nbformat`/`nbclient`/`nbconvert` **non sono installati** nell'ambiente del
progetto (e `pyproject.toml` è gestito esclusivamente dall'utente del
progetto, non va aggiunta questa dipendenza solo per uno strumento di verifica
interno). Due modi per eseguirlo:

1. **Interattivamente**, cella per cella, nell'interfaccia notebook di
   Jupyter/VS Code - il modo normale per lavorarci.
2. **Come script**, per verifiche automatizzate senza un kernel Jupyter:
   estrarre le celle di codice dal file `.ipynb` (che è JSON) concatenando
   `cell['source']` per ogni cella con `cell_type == "code"`, scrivere il
   risultato in un file `.py` temporaneo ed eseguirlo con `uv run python`. Non
   richiede alcuna dipendenza aggiuntiva, solo `json` (libreria standard).

### Convenzioni interne al notebook

- **`chiedi_classe_stub`**: sostituisce `_chiedi_classe_da_console` nelle
  celle che passano per `assegna_nuovi_dsa` - sceglie sempre la prima classe
  candidata, così uno spareggio DSA non blocca l'esecuzione su un `input()`
  reale.
- **Copie esplicite prima di mutare**: `info` viene mutato in place dalle
  funzioni di `rules.py`, mentre `classi_dict` viene invece copiato e
  restituito aggiornato - le celle che rieseguono la stessa funzione più volte
  (es. per confrontare `precedenza_soft=1` vs `=2`) passano sempre una copia
  fresca di `classi_dict`/`info` a ogni iterazione, altrimenti il secondo run
  partirebbe già alterato dal primo.
- **Riproduzione deliberata di un bug del prototipo**: la cella
  "Assegnazione DSA" costruisce apposta un allievo con sia `Anno di ingresso`
  in `{4, 5}` sia `Disabilità` valorizzata, e verifica che senza il filtro
  usato da `pipeline.py` finirebbe inserito due volte (il comportamento di
  `test.ipynb`), mentre con il filtro (il comportamento di `pipeline.py`) viene
  inserito una volta sola - documenta *perché* quel filtro esiste, non solo
  *che* esiste.
- **Invarianti di ottimizzazione lessicografica**: le celle sui soft
  constraint non si fidano mai solo del numero riportato nel `report` - lo
  ricalcolano dall'esito effettivo (dimensioni finali delle classi, mappa
  allievo→classe) e confrontano i due, così un `report` inconsistente con
  l'assegnazione reale farebbe fallire l'assert anche se il numero "sembra
  giusto".

### Cosa copre, sezione per sezione

| Sezione | Cosa verifica |
|---|---|
| Setup | Import dei moduli, presenza di `old.xlsx`/`new.xlsx` |
| Caricamento dati | Colonne attese, normalizzazione `Data di nascita` a datetime |
| Preprocessing | `rimuovi_uscite` + `valuta_classi` coerenti con i dati fittizi |
| Assegnazione mezzani/grandi | Vincolo fratelli rispettato, conteggi `info` coerenti (a meno di quale classe vince uno spareggio non deterministico) |
| Assegnazione DSA | Spareggio risolto via `chiedi_classe` senza bloccarsi; riproduzione + fix del bug del doppio inserimento (vedi sopra) |
| `precedenza_soft=1` vs `=2` | Entrambe producono assegnazioni valide; invariante lessicografico (chi ha la precedenza ottiene un risultato quantomeno buono quanto quello ottenuto quando non ce l'ha) |
| `bilancio_mf_solo_nuovi` | Con uno squilibrio M/F pre-esistente marcato e artificiale, la modalità "solo nuovi" produce un'assegnazione diversa da quella "tutti gli allievi" - non è solo un numero diverso nel report |
| `dsa_classi_bilanciate` (Stage 3) | Il conteggio riportato combacia con l'invariante ricalcolato direttamente sulle dimensioni finali delle classi (confrontando ogni classe DSA solo con le classi senza DSA); gli stadi 1-2 (anticipatari/M/F), già bloccati in una cella precedente con la stessa `precedenza_soft`, non vengono peggiorati dall'aggiunta di questo stadio |
| `percentuale_soddisfatte` | Caso lista vuota (`None`) e caso misto |
| `remaining_df` vuoto | Con nessun allievo da ottimizzare, il report torna "a zero" invece di girare il solver (vedi [VINCOLI.md](VINCOLI.md), "Caso particolare") |
| Pipeline end-to-end | `esegui_pipeline` completa e salva un file Excel con un foglio per classe, senza sollevare eccezioni (che indicherebbe un vincolo hard violato) |
