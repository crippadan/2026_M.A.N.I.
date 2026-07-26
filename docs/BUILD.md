# Generare l'eseguibile distribuibile

Questo documento spiega cosa fa `build.bat` (nella root del progetto) e come
usarlo. Per la guida rivolta a chi **riceve**
l'eseguibile già pronto vedi [GUIDA_UTENTE.md](GUIDA_UTENTE.md).

## Prerequisiti

Solo `uv` installato e nel `PATH` - nient'altro da installare a mano.
`PyInstaller` è già una dipendenza dichiarata in `pyproject.toml`
(`pyinstaller>=6.21.0`, gestito dall'utente del progetto come tutte le altre
dipendenze): `build.bat` lo richiama con `uv run`, senza bisogno di
installarlo separatamente né di modificare `pyproject.toml`.

## Uso

Dalla root del progetto:

```
.\build
```

(da `cmd.exe` è sufficiente `build`; da PowerShell, la shell primaria di
questo ambiente, serve il prefisso `.\` perché la cartella corrente non è nel
`PATH` di PowerShell).

## Cosa fa, passo per passo

1. **`uv sync`** - sincronizza l'ambiente virtuale con `pyproject.toml`/
   `uv.lock`, per assicurarsi che la build parta da dipendenze coerenti e
   aggiornate (non dipende da cosa capita a essere già installato).
2. **`uv run pyinstaller main.py ...`** - genera l'eseguibile in modalità
   *one-folder* (`--onedir`, esplicito anche se è già il default di
   PyInstaller): una cartella `dist\MANI\` con `MANI.exe` e tutte le
   dipendenze accanto, invece di un singolo file `--onefile` che si
   estrarrebbe in una cartella temporanea a ogni avvio (più lento, e più
   soggetto a falsi positivi antivirus).
   - `--windowed`: nessuna finestra di console dietro la GUI.
   - `--noconfirm --clean`: build non interattiva (nessun prompt Y/N) e
     sempre a partire da una cache pulita.
   - `--distpath dist --workpath build --specpath build`: l'artefatto da
     distribuire resta `dist\MANI\`; tutti i file di lavoro intermedi,
     incluso il `.spec` che PyInstaller rigenera a ogni run, finiscono in
     `build\` invece che sporcare la root (`build/`, `dist/` e `*.spec` sono
     in `.gitignore`).
   - `--collect-all customtkinter --collect-all ortools`: inclusione
     "per intero" di questi due pacchetti. CustomTkinter porta con sé file di
     tema JSON e OR-Tools librerie native C++ - un hook mancante o parziale
     per uno dei due è la causa più comune di un eseguibile PyInstaller che
     si avvia sull'ambiente di sviluppo ma fallisce (asset/DLL non trovati)
     sulla macchina di destinazione. Sono flag deliberatamente "generosi"
     (eseguibile un po' più grande) per minimizzare questo rischio.
3. **`Compress-Archive`** (via PowerShell, richiamato da dentro il `.bat`) -
   comprime `dist\MANI\` in `dist\MANI.zip`, un unico file pronto da
   condividere invece della sola cartella. Se questo passo fallisce, la build
   non viene considerata fallita: la cartella `dist\MANI\` resta comunque
   utilizzabile così com'è. Il comando forza `-ErrorAction Stop` ed elimina
   uno zip parziale in caso di errore, cosicché un fallimento venga sempre
   segnalato correttamente (senza `-ErrorAction Stop`, `Compress-Archive` può
   incontrare un file bloccato, scriverlo come errore non bloccante e uscire
   comunque con codice `0` - il `.bat` riporterebbe "Archivio creato" anche se
   lo zip non esiste).

   Se il progetto si trova in una cartella sincronizzata da OneDrive (come in
   sviluppo), è comune che `Compress-Archive` incontri un file appena creato
   da PyInstaller ancora "in uso" da OneDrive mentre lo sta sincronizzando -
   osservato più volte durante lo sviluppo di questo script, su file diversi
   ogni volta. Per questo lo step ritenta fino a 3 volte, con una pausa di 5
   secondi tra un tentativo e l'altro, prima di arrendersi. Se anche dopo 3
   tentativi lo zip non si crea, la cartella `dist\MANI\` resta comunque
   pronta: si può comprimerla a mano (tasto destro → "Invia a" → "Cartella
   compressa") o rilanciare `.\build` più tardi, quando OneDrive ha finito di
   sincronizzare.

## Perché `main.py` ha un `try/except` attorno a `App().mainloop()`

Con `--windowed` non c'è una console su cui un errore imprevisto potrebbe
stampare un traceback: se qualcosa va storto *prima* che la finestra principale
possa gestirlo da sola (es. un problema di import/DLL specifico
dell'eseguibile distribuito, che non si presenta durante lo sviluppo), il
programma si chiuderebbe in silenzio, senza alcun segnale visibile per
l'utente. `main.py` avvolge `App().mainloop()` in un `try/except` che, in
quel caso, mostra un `MessageBoxW` nativo di Windows (`ctypes.windll`, nessuna
dipendenza aggiuntiva) con gli ultimi ~1500 caratteri del traceback - non è
un'alternativa al dialog di errore della GUI (`mostra_dialog_errore`, vedi
[FRONTEND.md](FRONTEND.md)), che gestisce gli errori avvenuti **durante**
l'esecuzione della pipeline: è una rete di sicurezza solo per la fase
precedente, prima che la finestra esista.

## Limiti noti

- **L'eseguibile non è firmato digitalmente**: su una macchina che non ha mai
  visto l'eseguibile, Windows SmartScreen mostrerà quasi certamente l'avviso
  "Windows ha protetto il PC", e alcuni antivirus potrebbero segnalarlo come
  sospetto (falso positivo comune per i binari PyInstaller, non firmati e non
  ancora "noti"). Firmare il codice richiederebbe l'acquisto di un
  certificato di firma - fuori scope per ora. La sezione corrispondente in
  [GUIDA_UTENTE.md](GUIDA_UTENTE.md) spiega come procedere comunque.
- **Dimensione dell'eseguibile**: OR-Tools e i flag `--collect-all` rendono
  `dist\MANI\` piuttosto grande (centinaia di MB) - normale per questo tipo di
  dipendenze, non un errore di build.
