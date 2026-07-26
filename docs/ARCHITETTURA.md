# Architettura

Questo documento descrive come è organizzato il codice di M.A.N.I., come i dati
attraversano la pipeline di assegnazione, e le scelte di design che spiegano
*perché* alcune cose sono fatte in un certo modo. Per i dettagli sui singoli
vincoli soft/hard vedi [VINCOLI.md](VINCOLI.md), per il formato dei file Excel
[DATI.md](DATI.md), per la GUI [FRONTEND.md](FRONTEND.md), per come viene
verificato il tutto [VALIDAZIONE.md](VALIDAZIONE.md).

## In breve

M.A.N.I. (Modulo Automatico per i Nuovi Ingressi) prende in input due file Excel
(le classi esistenti e i nuovi iscritti dell'anno), assegna i nuovi iscritti alle
classi rispettando alcune regole obbligatorie e cercando di soddisfare al meglio
alcune preferenze (in un ordine di priorità preciso), e produce un terzo file
Excel con il risultato — un foglio per classe. È pensato per essere usato da
personale di segreteria scolastica tramite un'interfaccia desktop, senza bisogno
di toccare codice o Excel a mano.

## Storia: dal prototipo al pacchetto

Il programma è nato come un unico notebook, [`test.ipynb`](../test.ipynb): tutte
le celle, eseguite in ordine, caricavano i dati, applicavano le regole dirette
(mezzani/grandi, DSA) e infine ottimizzavano l'assegnazione dei rimanenti con
OR-Tools CP-SAT. Quel notebook resta **il prototipo originale e non viene più
modificato**: è la prova storica che il comportamento del pacchetto `mani/`
(nato scomponendolo in moduli) è equivalente, ed è tenuto com'è a scopo di
riferimento.

Il pacchetto `mani/` è quella stessa logica, riorganizzata in moduli con
responsabilità singole, con due correzioni deliberate rispetto al prototipo
(documentate anche nei docstring dei moduli coinvolti):

- **`ingressi_data` esplicito**: nel notebook era una variabile globale usata
  implicitamente dentro la cella di ottimizzazione; in un modulo separato
  solleverebbe `NameError`, quindi in `optimization.py` è un parametro esplicito
  di `assegna_rimanenti_ottimamente`.
- **Doppio inserimento DSA**: nel prototipo, un allievo con sia `Anno di
  ingresso` in `{4, 5}` sia `Disabilità` valorizzata veniva inserito due volte
  (una da mezzani/grandi, una da DSA). `pipeline.py` corregge questo escludendo
  dal pool passato a `assegna_nuovi_dsa` chi è già stato assegnato da
  `assegna_nuovi_mezzanigrandi`. Il bug viene volutamente riprodotto e verificato
  in `validation.ipynb` (vedi [VALIDAZIONE.md](VALIDAZIONE.md)), a documentazione
  del perché il filtro serve.

Sopra il pacchetto backend è stata poi costruita una GUI desktop (CustomTkinter),
descritta in [FRONTEND.md](FRONTEND.md). Backend e frontend convivono nello
stesso pacchetto `mani/` (nessuna cartella `frontend/` separata), per scelta
esplicita di semplicità del progetto.

## Mappa del pacchetto

```
main.py                  # entry point: from mani.app import App; App().mainloop()
mani/
├── __init__.py          # espone solo esegui_pipeline (vedi sotto, "Perché __init__.py non importa la GUI")
├── io_excel.py          # caricamento/salvataggio Excel
├── preprocessing.py     # filtri e selezioni sui nuovi ingressi, indipendenti da classi_dict
├── constraints.py       # invarianti su classi_dict (fratelli, separazioni)
├── rules.py             # regole di assegnazione diretta (mezzani/grandi, DSA)
├── optimization.py      # motore CP-SAT per i rimanenti (il cuore del programma)
├── pipeline.py          # orchestrazione end-to-end: esegui_pipeline
├── app.py                # GUI (CustomTkinter)
└── dialogs.py            # dialog di errore della GUI
test.ipynb               # prototipo originale, frozen, mai più modificato
validation.ipynb         # suite di verifica "vivente" del pacchetto mani/
docs/                    # questa documentazione
```

| Modulo | Responsabilità | Funzioni pubbliche principali |
|---|---|---|
| `io_excel.py` | Leggere `old.xlsx`/`new.xlsx`, scrivere il risultato | `carica_dati`, `salva_classi_in_excel` |
| `preprocessing.py` | Filtri/selezioni sui nuovi ingressi, nessuna dipendenza da `classi_dict` | `seleziona_nuove_priorita`, `rimuovi_uscite`, `valuta_classi`, `estrai_anticipatari`, `seleziona_rimanenti_per_ottimizzazione` |
| `constraints.py` | Invarianti su `classi_dict`, usate sia dalle regole dirette sia dal motore CP-SAT | `trova_classi_fratelli`, `classi_hanno_fratelli`, `nessuna_separazione_violata` |
| `rules.py` | Regole di assegnazione diretta (non ottimizzazione) per chi ha una regola univoca | `assegna_nuovi_mezzanigrandi`, `assegna_nuovi_dsa` |
| `optimization.py` | Assegna otticamente (CP-SAT) chi resta, con vincoli hard/soft (vedi [VINCOLI.md](VINCOLI.md)) | `assegna_rimanenti_ottimamente`, `cerca_persona_per_nome`, `percentuale_soddisfatte` |
| `pipeline.py` | Orchestrazione end-to-end, unico punto d'ingresso pensato per la GUI e per i test | `esegui_pipeline` |
| `app.py` / `dialogs.py` | Interfaccia desktop (vedi [FRONTEND.md](FRONTEND.md)) | `App`, `mostra_dialog_errore` |

### Perché `__init__.py` non importa la GUI

`mani/__init__.py` fa solo `from .pipeline import esegui_pipeline`. Non importa
`app.py`/`dialogs.py` deliberatamente: così chi usa `mani` solo come backend
(`validation.ipynb`, con `import mani` o import diretti dei singoli moduli) non
ha bisogno di `customtkinter` installato. `app.py`/`dialogs.py` vengono importati
esplicitamente solo da `main.py`.

### Perché non c'è un `[build-system]` in `pyproject.toml`

Il pacchetto `mani/` non è installato come libreria (niente `pip install -e .`):
`main.py` e i notebook funzionano perché vengono eseguiti dalla root del
repository, che Python/Jupyter aggiungono automaticamente (o esplicitamente, nei
notebook, con `sys.path.insert(0, str(REPO_ROOT))`) al `sys.path` — `mani`
risulta quindi un pacchetto di primo livello normalmente importabile, senza
bisogno di packaging formale. `pyproject.toml` esiste solo per dichiarare le
dipendenze (gestite con `uv`) ed è a cura esclusiva dell'utente del progetto.

## Flusso dati end-to-end (`esegui_pipeline`)

`esegui_pipeline` (in `pipeline.py`) è l'unico punto d'ingresso pensato per
essere chiamato dall'esterno (GUI, notebook di validazione, futuri script). Fa,
in ordine:

```mermaid
flowchart TD
    A["carica_dati(old_path, new_path)"] --> B["rimuovi_uscite(classi_dict)"]
    B --> C["valuta_classi(classi_dict) -> info"]
    C --> D["assegna_nuovi_mezzanigrandi<br/>(Anno di ingresso in 4/5)"]
    D --> E["assegna_nuovi_dsa<br/>(esclude chi già assegnato da D)"]
    E --> F["seleziona_rimanenti_per_ottimizzazione<br/>(esclude mezzani/grandi/DSA)"]
    F --> G["assegna_rimanenti_ottimamente<br/>(CP-SAT, hard + 5 stadi soft)"]
    G --> H{"vincoli hard<br/>ancora rispettati?"}
    H -->|no| I["RuntimeError"]
    H -->|sì| J["salva_classi_in_excel<br/>(se output_path fornito)"]
    J --> K["return classi_dict, report"]
```

Passo per passo:

1. **`carica_dati`** legge `old.xlsx` (un foglio per classe) e `new.xlsx` (un
   foglio, i nuovi ingressi), normalizzando `Data di nascita` a datetime in
   entrambi.
2. **`rimuovi_uscite`** toglie dalle classi esistenti chi ha un valore in
   `In uscita` (studenti che non ci saranno più il prossimo anno).
3. **`valuta_classi`** calcola, per ogni classe, quanti grandi/mezzani/DSA ci
   sono già (dizionario `info`, mutato in place dai passi successivi).
4. **`assegna_nuovi_mezzanigrandi`** piazza direttamente (senza ottimizzazione)
   chi ha `Anno di ingresso` 5 (grandi) o 4 (mezzani), nella classe con meno
   allievi di quel tipo (a parità, quella con meno grandi; a ulteriore parità,
   scelta casuale non seedata), rispettando il vincolo fratelli.
5. **`assegna_nuovi_dsa`** piazza direttamente chi ha `Disabilità` valorizzata,
   nella classe con meno DSA (a parità, chiede all'operatore tramite il
   parametro iniettabile `chiedi_classe`). Riceve solo gli ingressi **non** già
   assegnati al passo 4 (vedi "Storia" sopra, sul bug del doppio inserimento).
6. **`seleziona_rimanenti_per_ottimizzazione`** individua chi non è stato
   toccato dai passi 4-5: sono loro che passano per l'ottimizzazione CP-SAT.
7. **`assegna_rimanenti_ottimamente`** assegna otticamente i rimanenti,
   rispettando i vincoli hard e cercando di soddisfare i vincoli soft nel loro
   ordine di priorità (vedi [VINCOLI.md](VINCOLI.md) per tutti i dettagli).
8. **Controllo finale dei vincoli hard**: `esegui_pipeline` ricontrolla
   capienza/fratelli/separazioni sul risultato finale e solleva `RuntimeError`
   se qualcosa non torna — una rete di sicurezza indipendente dal solver
   (`nessuna_separazione_violata` e `classi_hanno_fratelli`, in
   `constraints.py`, esistono apposta per questo controllo a posteriori).
9. **`salva_classi_in_excel`** (opzionale, solo se `output_path` è fornito)
   scrive il risultato, un foglio per classe, aggiungendo due colonne calcolate
   (`Anno`, `Anticipatario`).

Il `report` restituito viene arricchito da `esegui_pipeline` con due chiavi che
`assegna_rimanenti_ottimamente` da sola non conosce: `classi_info` (il
dizionario `info` finale) e `classi_sizes` (dimensione finale di ogni classe).

## Iniezione di dipendenza per le scelte a parità (`chiedi_classe`)

Sia `assegna_nuovi_dsa` sia (indirettamente, tramite lo stesso parametro
passato attraverso `esegui_pipeline`) il resto della pipeline usano un
parametro `chiedi_classe(nome, candidates) -> classe_scelta` invece di chiamare
`input()` direttamente. Questo permette di usare la stessa funzione:

- da console (`_chiedi_classe_da_console`, il default, blocca su `input()`);
- da `validation.ipynb` (uno stub che sceglie sempre la prima candidata, senza
  bloccarsi su una console reale);
- dalla GUI (`app.py` passa un callback che sospende il thread di lavoro
  mettendo la domanda su una coda e aspettando la risposta dell'utente — vedi
  [FRONTEND.md](FRONTEND.md)).

Lo stesso pattern non serve per `precedenza_soft`/`bilancio_mf_solo_nuovi`:
sono scelte singole per l'intera esecuzione (non ripetute per ogni allievo),
quindi vengono risolte **prima** di chiamare `assegna_rimanenti_ottimamente`
(un valore fisso passato come parametro), non tramite un callback.
