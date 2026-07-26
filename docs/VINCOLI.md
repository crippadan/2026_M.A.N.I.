# Vincoli di assegnazione e come leggere il `report`

Questo documento spiega, senza tecnicismi, come `assegna_rimanenti_ottimamente`
(in [`mani/optimization.py`](../mani/optimization.py), chiamata da
`esegui_pipeline`) decide in quale classe mettere i nuovi iscritti rimanenti, e
come leggere il `report` che restituisce. Per il flusso completo della pipeline
(di cui questa funzione è solo l'ultimo passo di assegnazione) vedi
[ARCHITETTURA.md](ARCHITETTURA.md).

## Il problema, in una frase

Ci sono dei bambini ancora da smistare tra le classi (Verdi, Gialli, Rossi, ...).
Alcune regole sono obbligatorie e non si possono violare mai. Altre sono
desideri che si cerca di rispettare il più possibile, ma solo se non
costringono a rompere una regola obbligatoria o a peggiorare un desiderio più
importante.

## Le regole obbligatorie (vincoli hard)

Queste **non vengono mai violate**. Se non è possibile rispettarle tutte, il
programma si ferma con un errore invece di produrre un'assegnazione scorretta:

- ogni classe può avere al massimo `capacity` bambini (default 28);
- due fratelli (stessa email di famiglia, colonna `Mail`) non possono finire
  nella stessa classe — né tra i nuovi iscritti rimanenti, né rispetto a chi è
  già stato assegnato dai passi precedenti della pipeline (mezzani/grandi, DSA);
- se un bambino ha chiesto di **non** stare con uno o più altri nuovi iscritti
  (colonna "Preferenze separazioni"), quei bambini non vengono mai messi nella
  stessa classe — stessa logica di "verso chi è già stato assegnato" di sopra.

Questi tre vincoli sono garantiti per costruzione dentro il modello CP-SAT
durante il solve. Come rete di sicurezza indipendente, `esegui_pipeline`
(in `pipeline.py`) li ricontrolla anche a posteriori sul risultato finale
(`classi_hanno_fratelli`, `nessuna_separazione_violata` in `constraints.py`) e
solleva `RuntimeError` se qualcosa non torna.

## I desideri, in ordine di importanza (vincoli soft)

Questi si cerca di soddisfarli il più possibile, ma **solo dopo aver garantito
i vincoli hard sopra**, e **in questo preciso ordine di importanza** (il primo
vince sempre sul secondo, il secondo vince sempre sul terzo, e così via — cinque
stadi in tutto):

1. **Anticipatari bilanciati** - i bambini che entrano in anticipo (nati nei
   primi mesi dell'anno successivo) vengono distribuiti in modo il più
   possibile uniforme tra le classi, invece di finire tutti nella stessa.
2. **Maschi e femmine bilanciati per classe** - dentro ogni classe si cerca di
   avere un numero simile di maschi e femmine.

   Questi primi due punti non hanno un ordine fisso tra loro: a ogni
   esecuzione si sceglie (l'operatore, dalla GUI o passando `precedenza_soft`
   alla funzione) quale dei due debba vincere sull'altro in caso di conflitto
   (`1` = precedenza agli anticipatari, `2` = precedenza al bilanciamento M/F).
   Il resto della lista qui sotto segue sempre, con lo stesso ordine, dopo
   entrambi.

   Il bilanciamento M/F può inoltre essere calcolato in due modi diversi,
   scelti con `bilancio_mf_solo_nuovi`:
   - `False` (default): si guarda il numero di maschi e femmine **di tutta la
     classe**, inclusi gli allievi già presenti prima di questa esecuzione.
   - `True`: si ignorano gli allievi già presenti e si bilancia **solo tra i
     nuovi iscritti** assegnati in questa esecuzione. Utile se uno squilibrio
     M/F già esistente in una classe non deve "trascinarsi dietro" tutte le
     assegnazioni future.

3. **Classi con DSA non più numerose delle classi senza DSA** - le classi che
   hanno già almeno un allievo con DSA non dovrebbero, a parità delle
   condizioni sopra, ritrovarsi più affollate delle classi senza nessun
   allievo DSA. Il confronto è **solo** contro le classi senza DSA: tra due
   classi che hanno entrambe un allievo DSA non c'è alcun vincolo di
   precedenza reciproca (una non deve necessariamente essere più piccola
   dell'altra). Se una classe con DSA non ha nessuna classe senza DSA con cui
   confrontarsi (es. tutte le classi hanno un DSA), la condizione è considerata
   soddisfatta banalmente per quella classe.
4. **Preferenza di sezione** - se un bambino ha espresso una preferenza per una
   classe specifica (perché conosce già l'insegnante), si cerca di
   accontentarlo.
5. **Preferenze compagni** - se un bambino ha chiesto di stare con uno o più
   altri nuovi iscritti che già conosceva, si cerca di metterli nella stessa
   classe. Ogni nome indicato conta come richiesta a sé: se un bambino ne ha
   chiesti due e se ne riesce ad accontentare solo uno, è un risultato
   parziale, non un fallimento totale.

**Limite attuale di "Preferenze compagni" e "Preferenze separazioni"**: il
nome indicato viene cercato solo tra i nuovi iscritti (`new.xlsx`,
`cerca_persona_per_nome` in `optimization.py`), mai tra gli allievi già
presenti nelle classi esistenti (`old.xlsx`). Non è quindi possibile
esprimere oggi una preferenza (di compagnia o di separazione) tra un nuovo
iscritto e un allievo già frequentante che non compaia anche in `new.xlsx` -
il nome non verrebbe trovato e la richiesta sarebbe ignorata silenziosamente,
come un refuso (vedi [DATI.md](DATI.md)).

## Come funziona la strategia "a stadi", in parole povere

Il programma non cerca di ottimizzare tutto insieme mescolando i cinque
desideri (rischierebbe di sacrificare un desiderio importante per uno meno
importante). Invece procede **un passo alla volta**, come una serie di
trattative, in cui ogni passo blocca il risultato ottenuto prima di passare al
successivo:

1. Trova la *migliore soluzione possibile* per il desiderio scelto come
   prioritario tra anticipatari bilanciati e M/F bilanciati, ignorando gli
   altri quattro.
2. **Blocca** quel risultato (non si torna più indietro su quello) e cerca, tra
   tutte le soluzioni che lo mantengono, la migliore per l'altro dei due
   (quello non scelto al punto 1).
3. Blocca anche questo, e cerca la migliore per il terzo desiderio (classi con
   DSA non sovraffollate rispetto alle classi senza DSA), sempre senza toccare
   i primi due.
4. Blocca anche questo, e cerca la migliore per il quarto desiderio (preferenza
   di sezione).
5. Blocca anche questo, e infine cerca la migliore per il quinto desiderio
   (preferenze compagni).

Il risultato finale è quindi sempre il miglior compromesso possibile che **non
sacrifica mai un desiderio più importante per uno meno importante**. Può
succedere che un desiderio a bassa priorità (es. una preferenza compagni) non
venga soddisfatto pur essendoci "spazio libero", perché soddisfarlo avrebbe
richiesto di peggiorare anche di poco un desiderio più importante (es. il
bilanciamento M/F) - in quel caso il programma sceglie sempre di rispettare il
desiderio più importante.

## Come leggere il `report`

`assegna_rimanenti_ottimamente` restituisce `classi_dict_updated, report`.
Se chiamata tramite `esegui_pipeline` (il caso normale), il `report` contiene
anche due chiavi aggiunte dalla pipeline stessa (`classi_info`,
`classi_sizes`), non prodotte dalla funzione di ottimizzazione da sola.

- **`anticipatari_spread`**: un numero. Differenza tra la classe con più
  anticipatari e quella con meno, nel risultato finale. `0` = perfettamente
  bilanciato; più alto è, meno equilibrata è la distribuzione (spesso è il
  minimo possibile dato quanti anticipatari ci sono e quante classi esistono -
  es. 2 anticipatari su 3 classi non potranno mai dare spread 0).

- **`mf_abs_diff_totale`**: un numero. Somma, su tutte le classi, dello scarto
  tra numero di maschi e numero di femmine in ciascuna (calcolato su tutta la
  classe o solo sui nuovi iscritti, a seconda di `bilancio_mf_solo_nuovi`, vedi
  sopra). Più è vicino a `0`, più le classi sono bilanciate per genere. Non è
  detto che sia azzerabile: dipende da quanti maschi e femmine ci sono in
  totale.

- **`bilancio_mf_solo_nuovi`**: `True`/`False`. Quale modalità di calcolo è
  stata usata per `mf_abs_diff_totale` in questa esecuzione (vedi sopra).

- **`dsa_classi_bilanciate`**: un numero, o `None` se nessuna classe ha allievi
  DSA. Quante classi con almeno un allievo DSA soddisfano la condizione del
  punto 3 (non più numerose di nessuna classe senza DSA), nel risultato finale.

- **`dsa_classi_totale`**: un numero (`0` se nessuna classe ha DSA). Quante
  classi hanno almeno un allievo DSA - il denominatore di
  `dsa_classi_bilanciate`.

- **`precedenza_soft`**: `1` o `2` (`None` se non c'erano allievi da
  ottimizzare, vedi "Caso particolare" sotto). Indica quale tra anticipatari
  (`1`) e bilanciamento M/F (`2`) ha avuto la precedenza in questa esecuzione.
  Utile per capire a posteriori perché `anticipatari_spread` o
  `mf_abs_diff_totale` sono venuti in un certo modo.

- **`preferenza_sezione`**: una lista, una riga per ogni bambino che aveva
  espresso una preferenza di sezione valida (cioè il nome di una classe
  esistente). Ogni riga ha:
  - `nome`: il bambino;
  - `classe_preferita`: la classe che aveva chiesto;
  - `soddisfatta`: `True` se ci è stato messo, `False` se no.

- **`preferenza_sezione_pct`**: percentuale (0-100) di righe di
  `preferenza_sezione` con `soddisfatta = True`. `None` se non c'era nessuna
  preferenza di sezione valida da soddisfare (non `0`, per non confondere
  "nessuna richiesta" con "richieste tutte fallite").

- **`preferenze_compagni`**: una lista, una riga per ogni **singolo nome** di
  compagno richiesto (non una riga per bambino: se un bambino ne ha chiesti
  due, comparirà due volte). Ogni riga ha:
  - `nome`: chi ha fatto la richiesta;
  - `compagno_richiesto`: il nome del compagno chiesto;
  - `soddisfatta`: `True` se sono finiti nella stessa classe, `False` se no.

- **`preferenze_compagni_pct`**: percentuale (0-100) di righe di
  `preferenze_compagni` con `soddisfatta = True`, stesso significato di `None`
  spiegato sopra.

- **`classi_info`** *(aggiunta da `esegui_pipeline`, non presente se si chiama
  `assegna_rimanenti_ottimamente` direttamente)*: il dizionario `info` finale
  (uno per classe, con conteggi `grandi`/`mezzani`/`dsa`), lo stesso prodotto e
  aggiornato via `valuta_classi` + `assegna_nuovi_mezzanigrandi` +
  `assegna_nuovi_dsa` durante i passi precedenti della pipeline.

- **`classi_sizes`** *(idem)*: dizionario `{classe: numero di allievi finale}`.

### Cosa NON compare nel report

Se una preferenza di sezione indica una classe che non esiste (es. un refuso),
o un compagno/una separazione richiesti non vengono trovati tra i nuovi
iscritti (es. nome scritto male, oppure la persona non fa più parte di
`new.xlsx`), quella riga **non entra nel report**: non essendoci nulla che il
modello possa provare a soddisfare, non ha senso contarla come "non
soddisfatta". In questi casi, se la funzione è chiamata con `verbose=True`,
viene stampato un avviso `[WARN]` a video (solo su stdout, non nella GUI - vedi
[FRONTEND.md](FRONTEND.md)) - vale la pena controllarli, perché spesso
segnalano un errore di battitura nei dati in ingresso.

### Caso particolare: nessun allievo da ottimizzare

Se `remaining_df` è vuoto (tutti i nuovi iscritti sono stati già assegnati da
mezzani/grandi/DSA), la funzione ritorna subito senza girare il solver, con un
report "a zero": `anticipatari_spread`/`mf_abs_diff_totale` a `0`,
`dsa_classi_bilanciate` a `None`, `dsa_classi_totale` a `0`,
`preferenza_sezione_pct`/`preferenze_compagni_pct` a `None`, e
`precedenza_soft` a `None` **anche se era stato passato esplicitamente** (viene
ignorato, non c'è nulla da ottimizzare).

## Domande frequenti

**Una preferenza non è stata soddisfatta, ma la classe non era piena. Perché?**
Perché soddisfarla avrebbe richiesto di rompere o peggiorare un desiderio a
priorità più alta (bilanciamento anticipatari/M/F, o classi DSA non
sovraffollate), oppure un vincolo obbligatorio (fratelli o separazioni). Il
programma non lo fa mai: controlla `anticipatari_spread`,
`mf_abs_diff_totale` e `dsa_classi_bilanciate`/`dsa_classi_totale` per capire se
sono già al minimo/massimo possibile - se sì, è quello il motivo.

**Due bambini si vogliono, ma solo uno dei due è stato accontentato in una
richiesta con più nomi?**
È normale: ogni nome richiesto viene valutato indipendentemente (vedi punto 5
sopra), quindi è possibile un risultato parziale.

**Una classe con DSA è comunque più grande di un'altra classe con DSA. È un
bug?**
No: il vincolo del punto 3 confronta ogni classe con DSA solo contro le classi
**senza** DSA, mai contro altre classi con DSA (vedi sopra). Due classi con DSA
possono avere dimensioni diverse tra loro senza che il vincolo sia violato.

**Cosa succede se proprio non c'è posto per tutti (vincoli hard non
soddisfacibili)?**
Il programma solleva un errore invece di produrre un'assegnazione parziale o
scorretta - va rivista la capienza o i dati in ingresso prima di rieseguire.
