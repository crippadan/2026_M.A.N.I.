# Formato dei dati (file Excel)

Questo documento descrive le colonne attese nei due file di input e nel file di
output, con le convenzioni usate dal codice per interpretarle. Per la logica che
usa questi dati vedi [ARCHITETTURA.md](ARCHITETTURA.md) e
[VINCOLI.md](VINCOLI.md).

## File di input

### Classi esistenti (`old.xlsx`)

Un file Excel con **un foglio per classe** (il nome del foglio è il nome della
classe, es. "Verdi", "Gialli", "Rossi" — è il nome usato ovunque nel programma,
report e output inclusi). `carica_dati` (in `mani/io_excel.py`) legge tutti i
fogli con `pd.read_excel(old_path, sheet_name=None)`.

Colonne attese in ogni foglio:

| Colonna | Tipo/valori | Significato |
|---|---|---|
| `Nome`, `Cognome` | testo | Identificano l'allievo (insieme, case/spazi-insensitive, nei confronti con `new.xlsx`) |
| `Data di nascita` | data | Normalizzata a `datetime` al caricamento (`errors='coerce'`: date non valide diventano `NaT`) |
| `Sesso` | `'M'` / `'F'` | Usato per il bilanciamento M/F (vedi [VINCOLI.md](VINCOLI.md)) |
| `Disabilità` | vuoto o qualunque testo | Un valore **non nullo** marca l'allievo come DSA — il contenuto del testo non viene mai interpretato, solo la sua presenza/assenza |
| `In uscita` | vuoto o qualunque testo | Un valore **non nullo** marca l'allievo come in uscita (non ci sarà più): `rimuovi_uscite` lo toglie da `classi_dict` prima di ogni altro passo |
| `Mail` | testo | **Identificatore di famiglia**: due allievi con la stessa `Mail` sono considerati fratelli e non finiranno mai nella stessa classe (vedi sotto, "Nota su `Mail`") |

### Nuovi ingressi (`new.xlsx`)

Un file Excel con i nuovi iscritti dell'anno, letto dal **primo foglio**
qualunque sia il suo nome (`pd.read_excel(new_path, sheet_name=0)`).

Colonne attese:

| Colonna | Tipo/valori | Significato |
|---|---|---|
| `Nome`, `Cognome`, `Data di nascita`, `Sesso`, `Disabilità`, `Mail` | come sopra | Stesso significato delle colonne omonime in `old.xlsx` |
| `Anno di ingresso` | `4.0` / `5.0` / vuoto | `5` = "grande" (assegnato direttamente da `assegna_nuovi_mezzanigrandi`), `4` = "mezzano" (idem); qualunque altro valore o vuoto = ingresso "normale", passa per l'ottimizzazione CP-SAT. È un float (non un intero) perché la colonna contiene anche `NaN` per chi non è né mezzano né grande |
| `Preferenza di sezione` | vuoto o nome di una classe | Deve combaciare **esattamente** con il nome di una classe esistente (es. `"Verdi"`) per essere considerata: qualunque altro valore viene ignorato silenziosamente nel risultato (con un avviso `[WARN]` se `verbose=True`) |
| `Preferenze compagni` | vuoto o lista `"Nome Cognome, Nome Cognome, ..."` | Ogni nome è confrontato (case/spazi-insensitive) con `Nome`+`Cognome` di chiunque sia in `new.xlsx`, sia tra i rimanenti da ottimizzare sia tra chi è già stato assegnato da mezzani/grandi/DSA. Nomi non trovati vengono ignorati (idem, `[WARN]`) |
| `Preferenze separazioni` | stesso formato di `Preferenze compagni` | Stessa logica di ricerca nome, ma è un vincolo **hard**, non un desiderio (vedi [VINCOLI.md](VINCOLI.md)) |

Il parsing di `Preferenze compagni`/`Preferenze separazioni` è lo stesso per
entrambe le colonne (`cerca_persona_per_nome` in `optimization.py`): si separa
la stringa su virgola, si toglie lo spazio ai bordi di ogni nome, e si cerca
`Nome Cognome` case/spazi-insensitive in tutto `new.xlsx` — non solo tra chi
resta da ottimizzare.

**Limite attuale**: la ricerca del nome avviene **solo** in `new.xlsx`
(`ingressi_data`), mai in `old.xlsx` (`classi_dict`). Non è quindi possibile
esprimere una preferenza compagni/separazioni verso un allievo già iscritto
nelle classi esistenti che non compaia anche tra i nuovi ingressi: il nome
non verrebbe trovato, la richiesta verrebbe ignorata silenziosamente (con
`[WARN]` se `verbose=True`), e non comparirebbe nel `report`. Il meccanismo
copre solo relazioni tra due nuovi iscritti.

### Nota su `Mail`

`Mail` deve essere **sempre valorizzata**, anche per un figlio unico (con un
valore che non condivide con nessun altro, così da non risultare "fratello" di
nessuno). Questo perché `classi_hanno_fratelli` (in `mani/constraints.py`)
individua i fratelli con `df['Mail'].duplicated()`, e in pandas **due valori
mancanti (`NaN`) contano come duplicati tra loro**: se due allievi senza
famiglia in comune avessero entrambi `Mail` vuota, verrebbero scambiati per
fratelli e il controllo del vincolo hard fallirebbe erroneamente. Nei dati di
prova (`old.xlsx`/`new.xlsx`) `Mail` non è mai vuota per nessun allievo.

## File di output

`salva_classi_in_excel` (in `mani/io_excel.py`) scrive **un foglio per classe**,
con le stesse colonne del `classi_dict` finale più due colonne calcolate al
momento del salvataggio:

- **`Anno`**: `'Grandi'` (anno di nascita minimo nella classe), `'Mezzani'`
  (anno successivo), `'Piccoli'` (tutti gli altri) - stessa logica di
  `valuta_classi`, ma ricalcolata sul risultato finale.
- **`Anticipatario`**: `'X'` se l'allievo rientra nella finestra di nascita
  degli anticipatari per `anno_ingresso` (stessa logica di
  `estrai_anticipatari`), altrimenti vuoto.

Una cosa non ovvia da sapere: le righe dei nuovi iscritti vengono aggiunte alle
classi con `pd.concat` tra un DataFrame "vecchio schema" (colonne di
`old.xlsx`: `..., In uscita, Mail`) e una riga "nuovo schema" (colonne di
`new.xlsx`: `..., Preferenza di sezione, Preferenze compagni, Preferenze
separazioni, Anno di ingresso, Mail`). `pd.concat` unisce gli schemi: il file
di output finisce quindi per avere **tutte** queste colonne per ogni classe,
con `NaN` dove non applicabile (es. `In uscita` è sempre vuoto per i nuovi
iscritti, `Anno di ingresso`/`Preferenza di sezione`/... sono sempre vuoti per
chi era già in classe prima di questa esecuzione).
