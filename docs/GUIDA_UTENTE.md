# Guida per l'utente finale

Questa guida è per chi **usa** il programma M.A.N.I., non richiede alcuna
conoscenza tecnica. 

## Cos'è M.A.N.I.

M.A.N.I. (Modulo Automatico per i Nuovi Ingressi) assegna automaticamente i
nuovi iscritti alle classi esistenti a partire da due file Excel, rispettando
alcune regole (es. i fratelli non vengono mai messi nella stessa classe) e
cercando di accontentare al meglio le preferenze espresse (classe richiesta,
volontà di stare con un compagno), e produce un terzo file Excel con il
risultato.

## Come decide le assegnazioni

Il programma lavora in due fasi, in quest'ordine.

### Fase 1 - Regole dirette

Prima di tutto vengono sistemati i casi con una regola univoca, senza bisogno
di "ottimizzare" nulla:

- chi entra come **grande** o **mezzano** (in base all'anno dichiarato) va
  nella classe che ne ha di meno, per pareggiare i numeri tra le classi;
- chi ha una **disabilità (DSA)** va nella classe che ne ha di meno, per lo
  stesso motivo.

In entrambi i casi, una classe dove è già presente un fratello viene sempre
esclusa. Se due o più classi risultano equivalenti per un bambino DSA, il
programma chiede a te quale scegliere (vedi più sotto, "Esecuzione").

### Fase 2 - Assegnazione ottimale di tutti gli altri

Chi resta (la maggior parte dei nuovi iscritti) viene assegnato in modo da
rispettare sempre alcune regole obbligatorie, e da soddisfare il più possibile
altre preferenze, in un ordine di importanza preciso.

**Regole obbligatorie (non vengono mai violate):**

- ogni classe ha un numero massimo di bambini (la "capienza");
- due fratelli non finiscono mai nella stessa classe;
- se un bambino ha chiesto di **non** stare con un altro, questo viene sempre
  rispettato.

**Preferenze, dalla più alla meno importante** (una preferenza meno
importante non viene mai soddisfatta a scapito di una più importante):

1. i bambini anticipatari vengono distribuiti in modo equilibrato
   tra le classi;
2. le classi hanno un numero simile di maschi e femmine;
3. le classi con almeno un bambino DSA non restano più affollate delle classi
   senza nessun DSA;
4. chi ha chiesto una classe specifica (perché conosce già l'insegnante) viene
   accontentato, se possibile;
5. chi ha chiesto di stare con un compagno viene messo nella stessa classe, se
   possibile.

Tra i punti 1 e 2 sei tu a scegliere quale conta di più in caso di conflitto
(vedi "Parametri" più sotto) - gli altri punti seguono sempre in questo
ordine. Può succedere che una preferenza non venga soddisfatta pur essendoci
"posto libero": succede quando accontentarla peggiorerebbe anche di poco una
preferenza più importante, e il programma non lo fa mai.

## Come devono essere fatti i file Excel di partenza

### File delle classi esistenti

Un file con **un foglio per classe** (il nome del foglio è il nome della
classe, es. "Verdi"). Ogni foglio deve avere queste colonne:

| Colonna | Cosa contiene |
|---|---|
| Nome | Nome del bambino |
| Cognome | Cognome del bambino |
| Data di nascita | Data di nascita |
| Sesso | `M` oppure `F` |
| Disabilità | Vuota, oppure un valore qualsiasi se il bambino ha DSA (es. valore "X") |
| In uscita | Vuota, oppure un valore qualsiasi se il bambino non ci sarà più il prossimo anno (es. valore "X") |
| Mail | L'email di famiglia - **va sempre compilata**, anche per un figlio unico, con un valore diverso da quello di qualsiasi altra famiglia. Due bambini con la stessa Mail vengono considerati fratelli |

### File dei nuovi ingressi

Un file con i nuovi iscritti dell'anno (nel primo foglio). Colonne:

| Colonna | Cosa contiene |
|---|---|
| Nome, Cognome, Data di nascita, Sesso, Disabilità, Mail | Stesso significato di sopra |
| Anno di ingresso | `4` = mezzano, `5` = grande, vuota per un ingresso normale |
| Preferenza di sezione | Vuota, oppure il nome **esatto** di una classe esistente (es. "Verdi") |
| Preferenze compagni | Vuota, oppure uno o più nomi separati da virgola (es. "Mario Rossi, Anna Bianchi") |
| Preferenze separazioni | Stesso formato di "Preferenze compagni", ma per chi **non** deve stare insieme |

Un nome scritto in modo diverso da come compare altrove (refuso, spazi in più)
o una classe inesistente vengono semplicemente ignorati per quella richiesta,
senza bloccare il programma - se un risultato ti sembra strano, controlla
prima possibili errori di battitura in questi campi.

## Come ricevere e avviare il programma

1. Ricevi una cartella (o un file `.zip` da estrarre prima) chiamata `MANI`.
   Se è uno `.zip`: tasto destro → "Estrai tutto..." e scegli dove salvarla
   (es. sul Desktop).
2. Apri la cartella `MANI` e fai doppio click su **`MANI.exe`**.

### "Windows ha protetto il PC" al primo avvio

Al primissimo avvio (su un PC che non ha mai eseguito questo programma prima)
è **normale** che Windows mostri una schermata blu con scritto qualcosa come
*"Windows ha protetto il PC"* o *"L'app non è comunemente scaricata"*. Non
significa che il programma sia dannoso: succede per qualunque programma nuovo
non ancora "conosciuto" da Windows, se non è firmato con un certificato
digitale a pagamento. Per procedere:

1. Clicca su **"Ulteriori informazioni"** (o "More info").
2. Clicca sul bottone **"Esegui comunque"** che compare.

Se il tuo antivirus segnala il file, per lo stesso motivo, e sei sicuro di
averlo ricevuto dalla persona giusta, puoi indicarlo come eccezione/attendibile
- rivolgiti a chi gestisce il programma nella tua scuola/ufficio in caso di
dubbio.

## Come si usa

L'interfaccia è divisa in sezioni, dall'alto verso il basso.

### 1. File di input

- **Classi esistenti**: clicca "Sfoglia..." e scegli il file Excel con le
  classi già esistenti.
- **Nuovi ingressi**: clicca "Sfoglia..." e scegli il file Excel con i nuovi
  iscritti dell'anno.

### 2. Parametri

- **Anno di ingresso**: l'anno scolastico per cui si sta facendo
  l'assegnazione (es. `2026`).
- **Capienza massima classe**: quanti bambini può avere al massimo ogni
  classe (default `28`).
- **Precedenza per la scelta**: tra "bambini in anticipo bilanciati" e
  "maschi/femmine bilanciati" (i punti 1 e 2 di sopra), quale conta di più in
  caso di conflitto. Se non sei sicuro, lascia il valore proposto.
- **Bilanciamento M/F**: se, per il punto 2, contare tutti i bambini della
  classe oppure solo i nuovi arrivi di quest'anno. Se non sei sicuro, lascia
  il valore proposto.

### 3. Output

- **Salva risultato in**: clicca "Salva con nome..." e scegli dove salvare il
  file Excel con il risultato (viene già proposto un nome/percorso
  ragionevole).

### 4. Esecuzione

Clicca **"Esegui"**. Compare una barra di avanzamento: l'elaborazione può
richiedere da pochi secondi a qualche minuto, a seconda di quanti bambini ci
sono da assegnare - è normale, non serve richiudere e riprovare.

**Se compare un riquadro con bordo giallo**: il programma ha bisogno di una
tua decisione (due o più classi sono equivalenti per un bambino con DSA, fase
1 di sopra, e non sa quale scegliere). Leggi il messaggio e clicca sul nome
della classe in cui vuoi inserirlo - l'elaborazione riprende subito dopo.

**Se compare una finestra di errore**: leggi il messaggio principale, che
spiega cosa non ha funzionato in linguaggio semplice (es. "una classe
supererebbe la capienza massima"). Se non è chiaro come risolvere, clicca
"Mostra dettagli tecnici", poi "Copia dettagli", e incolla il contenuto in un
messaggio a chi gestisce il programma nella tua scuola/ufficio.

### 5. Risultato

A elaborazione conclusa, compare un riepilogo con: quanti allievi ha ogni
classe, quanto sono bilanciate per età ed equilibrio maschi/femmine, quante
classi con alunni DSA non sono più affollate delle altre, e quante preferenze
(di sezione e di compagno) sono state rispettate - con un'etichetta verde
("✓ Soddisfatta") o rossa ("✗ Non soddisfatta") per ogni singola richiesta. Di
default vengono mostrate solo le richieste **non** soddisfatte; c'è una
casella per far comparire anche quelle soddisfatte.

In fondo, il bottone **"Apri file risultato"** apre direttamente il file Excel
appena creato.

## Domande frequenti

**Il programma sembra fermo, non succede nulla.**
Se la barra di avanzamento si muove, sta ancora lavorando - con molti bambini
da assegnare può richiedere qualche minuto. Se invece è comparso un riquadro
giallo (spareggio DSA, vedi sopra) senza che tu l'abbia notato, il programma è
in attesa di una tua scelta, non bloccato.

**Non trovo il file Excel di input.**
Assicurati di sapere dove sono salvati i due file (classi esistenti e nuovi
ingressi) prima di aprire il programma - la finestra "Sfoglia..." parte
solitamente dalla cartella usata l'ultima volta.

**Una preferenza non è stata rispettata pur essendoci posto.**
È normale (vedi "Come decide le assegnazioni" sopra): significa che
rispettarla avrebbe peggiorato una preferenza più importante, o rotto una
regola obbligatoria.

**Ho chiuso il programma mentre stava elaborando, va bene?**
Il programma chiede conferma se provi a chiudere la finestra durante
un'elaborazione. Se confermi, l'elaborazione viene interrotta e il file di
output non viene creato - puoi semplicemente riavviare e rieseguire.

**Voglio rifare l'elaborazione con parametri diversi (es. un'altra
precedenza).**
Basta cambiare i parametri desiderati nella stessa finestra (senza richiudere
il programma) e premere di nuovo "Esegui" - puoi anche scegliere un nome di
file di output diverso per confrontare i due risultati.

**Il file di output è aperto in Excel e il programma dà errore nel
salvarlo.**
Chiudi il file in Excel e premi di nuovo "Esegui" - il messaggio d'errore lo
segnala esplicitamente.
