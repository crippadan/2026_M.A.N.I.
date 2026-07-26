# Frontend (GUI desktop)

Descrive `mani/app.py` e `mani/dialogs.py`: l'interfaccia desktop
(CustomTkinter) che guida l'operatore attraverso `esegui_pipeline` senza
bisogno di toccare codice. Per il backend che questa interfaccia richiama vedi
[ARCHITETTURA.md](ARCHITETTURA.md) e [VINCOLI.md](VINCOLI.md).

## Avvio

```
main.py: from mani.app import App; App().mainloop()
```

Un solo comando (`uv run python main.py`) avvia tutto: non c'è un passaggio
separato per backend e frontend. `app.py` importa `esegui_pipeline` da
`mani.pipeline` e la chiama in un thread separato (vedi sotto).

`ctk.set_appearance_mode("system")` e `ctk.set_default_color_theme("blue")`
sono impostati una volta sola, in cima a `app.py`, prima di costruire
qualunque widget.

## Struttura della finestra

Una finestra singola (760×780, minsize 680×640), senza tab, con le sezioni
costruite in quest'ordine da `_costruisci_ui`:

1. **File di input** (`_costruisci_sezione_file`) - due righe ("Classi
   esistenti", "Nuovi ingressi"), ciascuna con un'etichetta col nome del file
   scelto e un bottone "Sfoglia..." che apre
   `tkinter.filedialog.askopenfilename(filetypes=[("File Excel", "*.xlsx")])` -
   mai testo da incollare a mano.
2. **Parametri** (`_costruisci_sezione_parametri`) - `Anno di ingresso`
   (`CTkEntry`), `Capienza massima classe` (`CTkEntry`, default 28),
   `Precedenza per la scelta` (`CTkSegmentedButton`, valori da
   `PRECEDENZA_LABELS = {"Anticipatari": 1, "Maschi e femmine": 2}`, default
   "Anticipatari") e `Bilanciamento M/F su` (`CTkSegmentedButton`, valori da
   `BILANCIO_MF_LABELS = {"Tutti gli allievi": False, "Solo i nuovi arrivi":
   True}`, default "Tutti gli allievi") - ciascuno dei due segmented button ha
   sotto una riga di didascalia in grigio che lo spiega in linguaggio semplice,
   pensata per un utente che non conosce i dettagli tecnici (vedi
   [VINCOLI.md](VINCOLI.md) per cosa scelgono davvero).
3. **Output** (`_costruisci_sezione_output`) - bottone "Salva con nome..." →
   `tkinter.filedialog.asksaveasfilename`, con un nome suggerito
   (`risultato_{anno_ingresso}.xlsx`) e cartella iniziale uguale a quella del
   file "Nuovi ingressi" scelto.
4. **Esecuzione** (`_costruisci_sezione_esecuzione`) - bottone "Esegui",
   `CTkProgressBar` in modalità indeterminata (visibile solo durante
   l'esecuzione), etichetta di stato, e il pannello inline per lo spareggio DSA
   (vedi sotto).
5. **Risultati** (`_costruisci_sezione_risultati` / `_mostra_risultato`) -
   nascosto finché non c'è un esito, popolato a fine esecuzione.

Tutti i widget interattivi (bottoni, entry, segmented button) sono raccolti in
`self._controlli` via `.append(...)` man mano che vengono creati, così
`_imposta_controlli_abilitati(False/True)` può disabilitarli/riabilitarli tutti
insieme durante un'esecuzione, con una sola riga per sezione invece di doverli
elencare a mano.

## Validazione input (`_leggi_parametri`)

Prima di avviare l'esecuzione, `_leggi_parametri` controlla che: entrambi i
file di input e il percorso di output siano stati scelti, `Anno di ingresso` e
`Capienza massima classe` siano interi validi, ed entrambi i segmented button
abbiano un valore mappabile (`PRECEDENZA_LABELS`/`BILANCIO_MF_LABELS`, sempre
vero in pratica dato che i segmented button partono già con un default). Se
qualcosa non va, mostra un unico `messagebox.showwarning` con l'elenco di tutto
ciò che manca/non va bene, e non avvia nulla (ritorna `None`).

## Il thread di lavoro e le due code

`esegui_pipeline` può richiedere qualche secondo (il solve CP-SAT) e può dover
chiedere una scelta all'operatore a metà esecuzione (spareggio DSA): viene
quindi eseguita in un `threading.Thread(daemon=True)` separato, mai sul thread
principale di Tkinter - altrimenti la UI si bloccherebbe e non potrebbe nemmeno
disegnare il pannello di scelta.

**Regola seguita ovunque nel file**: nessuna chiamata a un metodo Tk/CTk viene
mai fatta dal worker thread, nemmeno `after(...)`. Tutto lo scambio dati passa
per due `queue.Queue`:

- **`_worker_to_ui`** (illimitata): il worker vi mette tuple
  `("chiedi_classe", nome, candidates)`, `("done", classi_dict, report)` o
  `("error", nome_eccezione, messaggio, traceback)`.
- **`_ui_to_worker`** (`maxsize=1`): l'unico verso in cui il thread principale
  scrive, per rispondere a una domanda `chiedi_classe`. Il limite a 1 non è una
  funzionalità voluta ma una guardia di design: può esserci al più una
  domanda DSA in sospeso alla volta, dato che il callback `chiedi_classe`
  passato a `esegui_pipeline` blocca sincronamente il worker
  (`self._ui_to_worker.get()`) finché non arriva una risposta.

Il thread principale legge `_worker_to_ui` tramite polling
(`self.after(50, self._poll_worker_queue)`, che si rischedula da solo finché
`self._running` è vero): ogni 50ms controlla se c'è qualcosa in coda, e agisce
di conseguenza (mostra il pannello di scelta DSA, mostra il risultato, mostra
l'errore).

`self._running` non serve solo a sapere se mostrare la progress bar: disabilita
anche il bottone "Esegui" e tutto il form per l'intera durata dell'esecuzione
(`_imposta_controlli_abilitati(False)`), evitando che un secondo click avvii un
secondo thread di lavoro che condividerebbe lo stesso canale `_ui_to_worker` -
una vera race condition, non solo un doppio lavoro sprecato.

## Spareggio DSA: pannello inline invece di un popup

Quando `assegna_nuovi_dsa` ha bisogno di una scelta a parità (vedi
[VINCOLI.md](VINCOLI.md)), il callback `chiedi_classe` passato dalla GUI mette
`("chiedi_classe", nome, candidates)` su `_worker_to_ui` e si blocca in lettura
su `_ui_to_worker`. Il thread principale, alla prossima iterazione di
`_poll_worker_queue`, chiama `_mostra_scelta_dsa(nome, candidates)`: un
`CTkFrame` con bordo giallo/ambra (`self._frame_scelta_dsa`, creato ma non
impacchettato finché non serve), popolato con un bottone per ogni classe
candidata. Cliccando un bottone si disabilitano subito tutti i bottoni (evita
doppi click), il pannello si nasconde (`pack_forget()`), e la scelta viene
messa su `_ui_to_worker` - il worker si sblocca e continua.

Questo sostituisce un dialog modale separato (rimosso da `dialogs.py`): la
scelta obbligatoria resta dentro la finestra principale invece di aprire un
popup, per un'interfaccia più semplice.

## Gestione errori (`_messaggio_amichevole`)

Le eccezioni che il worker cattura vengono tradotte in un messaggio leggibile
prima di essere mostrate (`mostra_dialog_errore`, in `dialogs.py`):

- `RuntimeError`/`ValueError`: passati così come sono - i messaggi che il
  backend solleva (es. "Vincolo capienza violato", o il dettaglio di
  infeasibility con la capienza residua) sono già frasi pensate per
  l'operatore.
- `KeyError`: "Colonna mancante nel file Excel: {e}".
- `PermissionError`: "Il file di output è aperto in un'altra applicazione (es.
  Excel): chiuderlo e riprovare."
- `FileNotFoundError`: "File non trovato: {e}".
- Qualunque altra eccezione: `f"{type(e).__name__}: {e}"` come fallback
  generico.

`mostra_dialog_errore` (unica funzione rimasta in `dialogs.py`) mostra il
messaggio principale e una sezione "Dettagli tecnici" collassabile (traceback
completo in un `CTkTextbox`, con un bottone "Copia dettagli") - utile perché
chi usa l'app è personale di segreteria, non sviluppatori, che potrebbe dover
inoltrare l'errore così com'è.

### Dettagli CTkToplevel da preservare (in `dialogs.py`)

- `grab_set()` va posticipato con `dialog.after(10, dialog.grab_set)`, non
  chiamato subito dopo la creazione del dialog, altrimenti può fallire con
  `"grab failed: window not viewable"` (quirk noto di CustomTkinter/Tk).
- `dialog.transient(master)` + `dialog.lift()` + `dialog.focus_force()` dopo
  aver popolato il contenuto, per evitare che il dialog nasca dietro la
  finestra principale.

## Chiusura durante un'esecuzione

`self.protocol("WM_DELETE_WINDOW", self._on_close)`: se `self._running`, chiede
conferma (`messagebox.askyesno`) prima di chiudere. Essendo il worker thread
`daemon=True`, un'uscita forzata non blocca il processo — semplicemente
abbandona il run in corso. Non c'è però una cancellazione reale del solve
CP-SAT in corso: `assegna_rimanenti_ottimamente` non espone un handle al
solver per interromperlo a metà.

## Pannello risultati: convenzioni di rendering

Il pannello risultati (`_mostra_risultato`) segue due regole fisse, pensate per
un pubblico non tecnico:

- **Mai una struttura dati grezza a video** (niente `{'Verdi': 28, ...}` o
  liste stampate direttamente): ogni metrica passa per `_crea_metrica(titolo,
  spiegazione)`, che mostra un titolo leggibile e una spiegazione sintetica in
  grigio sotto.
- **Esiti soddisfatta/non soddisfatta sempre colorati**: `_crea_riga_dettaglio`
  mostra un badge verde "✓ Soddisfatta" (`COLORE_OK`) o rosso "✗ Non
  soddisfatta" (`COLORE_KO`) - mai solo `True`/`False`.

Le metriche mostrate, in ordine (lo stesso ordine di priorità dei vincoli soft,
vedi [VINCOLI.md](VINCOLI.md)): dimensioni finali delle classi + precedenza
usata, bilanciamento anticipatari, bilanciamento M/F (con l'ambito usato),
classi con DSA non sovraffollate (o "nessuna" se non ce ne sono), preferenza di
sezione (percentuale + conteggio, o "nessuna richiesta"), preferenze compagni
(idem).

Sotto le metriche, una `CTkScrollableFrame` ("Dettaglio preferenze") elenca le
singole richieste di preferenza di sezione/compagni: **di default mostra solo
quelle non soddisfatte** (le uniche davvero utili all'operatore), con un
`CTkCheckBox` ("Mostra anche le preferenze soddisfatte") per rivelare anche il
resto. Non include le classi con DSA (quello resta solo una metrica di
sintesi, non una lista per-classe).

Se un percorso di output è stato scelto, un bottone "Apri file risultato"
(`os.startfile`) chiude il pannello.

## Limiti noti

- **Nessuna cancellazione reale di un solve CP-SAT in corso** (vedi sopra).
- **`verbose=True` non è collegato alla GUI**: il backend supporta un flag
  `verbose` che stampa i dettagli di ogni stadio, ma stampa solo su stdout,
  invisibile in un'app windowed - la GUI chiama sempre `esegui_pipeline` con
  `verbose=False`. Un pannello di log richiederebbe un punto di iniezione
  analogo a `chiedi_classe`.
