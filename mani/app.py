"""GUI desktop (CustomTkinter) per il backend di assegnazione classi.

Esegue mani.pipeline.esegui_pipeline in un thread separato (il CP-SAT solve puo'
richiedere qualche secondo, e puo' chiamare chiedi_classe a meta' esecuzione).
Nessuna chiamata a un metodo Tk/CTk viene mai fatta dal worker thread: lo scambio
dati avviene solo tramite due queue.Queue, lette dal thread principale tramite
polling (self.after(50, ...)) - il pattern piu' conservativo per evitare qualunque
ambiguita' sulla thread-safety di Tkinter.
"""

import os
import queue
import threading
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .dialogs import mostra_dialog_errore
from .pipeline import esegui_pipeline

ctk.set_appearance_mode("system")
ctk.set_default_color_theme("blue")

PRECEDENZA_LABELS = {"Anticipatari": 1, "Maschi e femmine": 2}
BILANCIO_MF_LABELS = {"Tutti gli allievi": False, "Solo i nuovi arrivi": True}
COLORE_OK = ("#1a7f37", "#4caf6f")
COLORE_KO = ("#c1121f", "#ff6b6b")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("M.A.N.I. - Assegnazione classi")
        self.geometry("760x780")
        self.minsize(680, 640)

        self._old_path = None
        self._new_path = None
        self._output_path = None
        self._running = False

        self._worker_to_ui = queue.Queue()
        self._ui_to_worker = queue.Queue(maxsize=1)

        self._controlli = []  # widget da disabilitare durante l'esecuzione

        self._costruisci_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ UI

    def _costruisci_ui(self):
        container = ctk.CTkScrollableFrame(self, label_text="")
        container.pack(fill="both", expand=True, padx=16, pady=16)

        self._costruisci_sezione_file(container)
        self._costruisci_sezione_parametri(container)
        self._costruisci_sezione_output(container)
        self._costruisci_sezione_esecuzione(container)
        self._costruisci_sezione_risultati(container)

    def _costruisci_sezione_file(self, parent):
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(frame, text="File di input", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=12, pady=(10, 4)
        )

        self._label_old_path = self._riga_selezione_file(
            frame, "Classi esistenti", self._scegli_old_path
        )
        self._label_new_path = self._riga_selezione_file(
            frame, "Nuovi ingressi", self._scegli_new_path
        )

    def _riga_selezione_file(self, parent, etichetta, comando):
        riga = ctk.CTkFrame(parent, fg_color="transparent")
        riga.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(riga, text=etichetta, width=180, anchor="w").pack(side="left")
        label_percorso = ctk.CTkLabel(riga, text="(nessun file selezionato)", anchor="w", text_color="gray")
        label_percorso.pack(side="left", fill="x", expand=True, padx=8)
        bottone = ctk.CTkButton(riga, text="Sfoglia...", width=100, command=comando)
        bottone.pack(side="right")
        self._controlli.append(bottone)
        return label_percorso

    def _scegli_old_path(self):
        percorso = filedialog.askopenfilename(
            title="Seleziona il file delle classi esistenti",
            filetypes=[("File Excel", "*.xlsx")],
        )
        if percorso:
            self._old_path = percorso
            self._label_old_path.configure(text=os.path.basename(percorso), text_color=("black", "white"))

    def _scegli_new_path(self):
        percorso = filedialog.askopenfilename(
            title="Seleziona il file dei nuovi ingressi",
            filetypes=[("File Excel", "*.xlsx")],
        )
        if percorso:
            self._new_path = percorso
            self._label_new_path.configure(text=os.path.basename(percorso), text_color=("black", "white"))

    def _costruisci_sezione_parametri(self, parent):
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(frame, text="Parametri", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=12, pady=(10, 4)
        )

        riga_anno = ctk.CTkFrame(frame, fg_color="transparent")
        riga_anno.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(riga_anno, text="Anno di ingresso", width=180, anchor="w").pack(side="left")
        self._entry_anno = ctk.CTkEntry(riga_anno, placeholder_text="es. 2026")
        self._entry_anno.pack(side="left", fill="x", expand=True)
        self._controlli.append(self._entry_anno)

        riga_capacity = ctk.CTkFrame(frame, fg_color="transparent")
        riga_capacity.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(riga_capacity, text="Capienza massima classe", width=180, anchor="w").pack(side="left")
        self._entry_capacity = ctk.CTkEntry(riga_capacity)
        self._entry_capacity.insert(0, "28")
        self._entry_capacity.pack(side="left", fill="x", expand=True)
        self._controlli.append(self._entry_capacity)

        riga_precedenza = ctk.CTkFrame(frame, fg_color="transparent")
        riga_precedenza.pack(fill="x", padx=12, pady=(4, 0))
        ctk.CTkLabel(riga_precedenza, text="Precedenza per la scelta", width=180, anchor="w").pack(side="left")
        self._segmented_precedenza = ctk.CTkSegmentedButton(
            riga_precedenza, values=list(PRECEDENZA_LABELS.keys())
        )
        self._segmented_precedenza.set("Anticipatari")
        self._segmented_precedenza.pack(side="left", fill="x", expand=True)
        self._controlli.append(self._segmented_precedenza)

        ctk.CTkLabel(
            frame,
            text="In caso di conflitto, quale delle due esigenze viene rispettata per prima nella scelta della classe.",
            anchor="w", justify="left", text_color="gray", font=ctk.CTkFont(size=11), wraplength=520,
        ).pack(anchor="w", padx=12, pady=(2, 4), fill="x")

        riga_bilancio_mf = ctk.CTkFrame(frame, fg_color="transparent")
        riga_bilancio_mf.pack(fill="x", padx=12, pady=(4, 0))
        ctk.CTkLabel(riga_bilancio_mf, text="Bilanciamento M/F su", width=180, anchor="w").pack(side="left")
        self._segmented_bilancio_mf = ctk.CTkSegmentedButton(
            riga_bilancio_mf, values=list(BILANCIO_MF_LABELS.keys())
        )
        self._segmented_bilancio_mf.set("Tutti gli allievi")
        self._segmented_bilancio_mf.pack(side="left", fill="x", expand=True)
        self._controlli.append(self._segmented_bilancio_mf)

        ctk.CTkLabel(
            frame,
            text="Se calcolare l'equilibrio maschi/femmine confrontando tutti i bambini della classe "
                 "oppure solo i nuovi iscritti che vengono smistati ora.",
            anchor="w", justify="left", text_color="gray", font=ctk.CTkFont(size=11), wraplength=520,
        ).pack(anchor="w", padx=12, pady=(2, 10), fill="x")

    def _costruisci_sezione_output(self, parent):
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(frame, text="Output", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=12, pady=(10, 4)
        )
        riga = ctk.CTkFrame(frame, fg_color="transparent")
        riga.pack(fill="x", padx=12, pady=(4, 10))
        ctk.CTkLabel(riga, text="Salva risultato in", width=180, anchor="w").pack(side="left")
        self._label_output_path = ctk.CTkLabel(riga, text="(nessun percorso scelto)", anchor="w", text_color="gray")
        self._label_output_path.pack(side="left", fill="x", expand=True, padx=8)
        bottone = ctk.CTkButton(riga, text="Salva con nome...", width=150, command=self._scegli_output_path)
        bottone.pack(side="right")
        self._controlli.append(bottone)

    def _scegli_output_path(self):
        nome_suggerito = "risultato.xlsx"
        cartella_iniziale = None
        if self._new_path:
            cartella_iniziale = str(Path(self._new_path).parent)
            anno = self._entry_anno.get().strip()
            if anno:
                nome_suggerito = f"risultato_{anno}.xlsx"

        percorso = filedialog.asksaveasfilename(
            title="Salva il risultato con nome",
            defaultextension=".xlsx",
            filetypes=[("File Excel", "*.xlsx")],
            initialfile=nome_suggerito,
            initialdir=cartella_iniziale,
        )
        if percorso:
            self._output_path = percorso
            self._label_output_path.configure(text=os.path.basename(percorso), text_color=("black", "white"))

    def _costruisci_sezione_esecuzione(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", pady=(0, 12))

        self._bottone_esegui = ctk.CTkButton(
            frame, text="Esegui", height=40, font=ctk.CTkFont(weight="bold"), command=self._on_esegui
        )
        self._bottone_esegui.pack(fill="x")
        self._controlli.append(self._bottone_esegui)

        self._progress = ctk.CTkProgressBar(frame, mode="indeterminate")
        # non impacchettata finche' non serve: occupa spazio solo durante l'esecuzione

        self._label_stato = ctk.CTkLabel(frame, text="", text_color="gray")
        self._label_stato.pack(pady=(6, 0))

        # pannello di scelta inline per lo spareggio DSA (sostituisce un popup):
        # non impacchettato finche' non serve, vedi _mostra_scelta_dsa
        self._frame_scelta_dsa = ctk.CTkFrame(
            frame, border_width=2, border_color=("#c99a2e", "#c99a2e")
        )

    def _mostra_scelta_dsa(self, nome, candidates):
        """Mostra, dentro la finestra principale, la scelta obbligatoria per uno spareggio DSA."""
        for widget in self._frame_scelta_dsa.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self._frame_scelta_dsa,
            text=f"È necessaria una scelta: parità di posti per '{nome}'.\nIn quale classe inserirlo?",
            anchor="w", justify="left", font=ctk.CTkFont(weight="bold"), wraplength=500,
        ).pack(anchor="w", padx=12, pady=(10, 8), fill="x")

        riga_bottoni = ctk.CTkFrame(self._frame_scelta_dsa, fg_color="transparent")
        riga_bottoni.pack(fill="x", padx=12, pady=(0, 12))

        bottoni = []

        def scegli(classe):
            for b in bottoni:
                b.configure(state="disabled")
            self._frame_scelta_dsa.pack_forget()
            self._ui_to_worker.put(classe)

        for classe in candidates:
            bottone = ctk.CTkButton(riga_bottoni, text=classe, command=lambda c=classe: scegli(c))
            bottone.pack(side="left", expand=True, fill="x", padx=4)
            bottoni.append(bottone)

        self._frame_scelta_dsa.pack(fill="x", pady=(8, 0))

    def _costruisci_sezione_risultati(self, parent):
        self._frame_risultati = ctk.CTkFrame(parent)
        # non impacchettato finche' non c'e' un esito

    # ------------------------------------------------------------- esecuzione

    def _leggi_parametri(self):
        """Valida gli input del form. Ritorna un dict di parametri o None (e mostra un errore) se non validi."""
        errori = []
        if not self._old_path:
            errori.append("seleziona il file delle classi esistenti")
        if not self._new_path:
            errori.append("seleziona il file dei nuovi ingressi")
        if not self._output_path:
            errori.append("scegli dove salvare il risultato")

        anno_ingresso = None
        try:
            anno_ingresso = int(self._entry_anno.get().strip())
        except ValueError:
            errori.append("'Anno di ingresso' deve essere un numero intero")

        capacity = None
        try:
            capacity = int(self._entry_capacity.get().strip())
        except ValueError:
            errori.append("'Capienza massima classe' deve essere un numero intero")

        precedenza_label = self._segmented_precedenza.get()
        precedenza_soft = PRECEDENZA_LABELS.get(precedenza_label)
        if precedenza_soft is None:
            errori.append("scegli una precedenza soft valida")

        bilancio_mf_label = self._segmented_bilancio_mf.get()
        bilancio_mf_solo_nuovi = BILANCIO_MF_LABELS.get(bilancio_mf_label)
        if bilancio_mf_solo_nuovi is None:
            errori.append("scegli un ambito valido per il bilanciamento M/F")

        if errori:
            messagebox.showwarning("Dati mancanti o non validi", "- " + "\n- ".join(errori))
            return None

        return {
            "old_path": self._old_path,
            "new_path": self._new_path,
            "output_path": self._output_path,
            "anno_ingresso": anno_ingresso,
            "capacity": capacity,
            "precedenza_soft": precedenza_soft,
            "bilancio_mf_solo_nuovi": bilancio_mf_solo_nuovi,
        }

    def _imposta_controlli_abilitati(self, abilitati):
        stato = "normal" if abilitati else "disabled"
        for widget in self._controlli:
            widget.configure(state=stato)

    def _on_esegui(self):
        if self._running:
            return

        parametri = self._leggi_parametri()
        if parametri is None:
            return

        self._running = True
        self._imposta_controlli_abilitati(False)
        self._label_stato.configure(text="Esecuzione in corso...")
        self._progress.pack(fill="x", pady=(8, 0))
        self._progress.start()

        def chiedi_classe(nome, candidates):
            self._worker_to_ui.put(("chiedi_classe", nome, candidates))
            risposta = self._ui_to_worker.get()  # blocca il worker finche' l'utente non sceglie
            if risposta is None:
                raise RuntimeError("Operazione annullata dall'utente")
            return risposta

        def worker():
            try:
                classi_dict, report = esegui_pipeline(
                    parametri["old_path"], parametri["new_path"], parametri["anno_ingresso"],
                    capacity=parametri["capacity"], precedenza_soft=parametri["precedenza_soft"],
                    bilancio_mf_solo_nuovi=parametri["bilancio_mf_solo_nuovi"],
                    chiedi_classe=chiedi_classe, output_path=parametri["output_path"], verbose=False,
                )
                self._worker_to_ui.put(("done", classi_dict, report))
            except Exception as e:
                self._worker_to_ui.put(("error", type(e).__name__, self._messaggio_amichevole(e), traceback.format_exc()))

        threading.Thread(target=worker, daemon=True).start()
        self.after(50, self._poll_worker_queue)

    @staticmethod
    def _messaggio_amichevole(e):
        """Traduce le eccezioni non gia' pensate per l'operatore in un messaggio leggibile."""
        if isinstance(e, (RuntimeError, ValueError)):
            return str(e)
        if isinstance(e, KeyError):
            return f"Colonna mancante nel file Excel: {e}"
        if isinstance(e, PermissionError):
            return "Il file di output è aperto in un'altra applicazione (es. Excel): chiuderlo e riprovare."
        if isinstance(e, FileNotFoundError):
            return f"File non trovato: {e}"
        return f"{type(e).__name__}: {e}"

    def _poll_worker_queue(self):
        try:
            while True:
                evento, *dati = self._worker_to_ui.get_nowait()
                if evento == "chiedi_classe":
                    nome, candidates = dati
                    self._mostra_scelta_dsa(nome, candidates)
                elif evento == "done":
                    classi_dict, report = dati
                    self._mostra_risultato(classi_dict, report)
                    self._fine_esecuzione("Esecuzione completata.")
                    return
                elif evento == "error":
                    nome_eccezione, messaggio, dettagli = dati
                    mostra_dialog_errore(self, nome_eccezione, messaggio, dettagli)
                    self._fine_esecuzione("Esecuzione interrotta per un errore.")
                    return
        except queue.Empty:
            pass

        if self._running:
            self.after(50, self._poll_worker_queue)

    def _fine_esecuzione(self, messaggio_stato):
        self._running = False
        self._imposta_controlli_abilitati(True)
        self._progress.stop()
        self._progress.pack_forget()
        self._label_stato.configure(text=messaggio_stato)

    def _on_close(self):
        if self._running:
            if not messagebox.askyesno("Conferma", "Elaborazione in corso. Uscire comunque?"):
                return
        self.destroy()

    # ---------------------------------------------------------------- esito

    def _crea_metrica(self, titolo, spiegazione):
        """Riga di sintesi: un titolo leggibile + una spiegazione sintetica in grigio, mai un dizionario grezzo."""
        ctk.CTkLabel(self._frame_risultati, text=titolo, anchor="w", justify="left", wraplength=560).pack(
            anchor="w", padx=12, pady=(6, 0), fill="x"
        )
        ctk.CTkLabel(
            self._frame_risultati, text=spiegazione, anchor="w", justify="left",
            text_color="gray", font=ctk.CTkFont(size=11), wraplength=560,
        ).pack(anchor="w", padx=12, pady=(0, 2), fill="x")

    @staticmethod
    def _crea_riga_dettaglio(parent, testo, soddisfatta):
        """Riga di dettaglio con esito colorato (verde = soddisfatta, rosso = non soddisfatta)."""
        riga = ctk.CTkFrame(parent, fg_color="transparent")
        riga.pack(fill="x", padx=4, pady=2)
        ctk.CTkLabel(riga, text=testo, anchor="w", justify="left", wraplength=380).pack(
            side="left", fill="x", expand=True
        )
        testo_esito, colore = ("✓ Soddisfatta", COLORE_OK) if soddisfatta else ("✗ Non soddisfatta", COLORE_KO)
        ctk.CTkLabel(riga, text=testo_esito, text_color=colore, font=ctk.CTkFont(weight="bold")).pack(side="right")

    def _mostra_risultato(self, classi_dict, report):
        for widget in self._frame_risultati.winfo_children():
            widget.destroy()
        self._frame_risultati.pack(fill="both", expand=True, pady=(0, 12))

        ctk.CTkLabel(self._frame_risultati, text="Risultato", font=ctk.CTkFont(weight="bold", size=16)).pack(
            anchor="w", padx=12, pady=(10, 6)
        )

        precedenza_nome = "gli anticipatari" if report.get("precedenza_soft") == 1 else "maschi e femmine"
        dimensioni = report.get("classi_sizes") or {}
        dimensioni_testo = " · ".join(f"{classe}: {n} allievi" for classe, n in dimensioni.items())

        self._crea_metrica(
            f"Classi finali — {dimensioni_testo}",
            f"Precedenza data a: {precedenza_nome}.",
        )
        self._crea_metrica(
            f"Bilanciamento per età (anticipatari): scarto {report.get('anticipatari_spread')}",
            "Differenza tra la classe con più bambini in anticipo e quella con meno. 0 = perfettamente bilanciato.",
        )
        ambito_mf = "solo i nuovi iscritti" if report.get("bilancio_mf_solo_nuovi") else "tutti gli allievi della classe"
        self._crea_metrica(
            f"Bilanciamento maschi/femmine ({ambito_mf}): scarto totale {report.get('mf_abs_diff_totale')}",
            "Quanto ogni classe si discosta dall'avere lo stesso numero di maschi e femmine. Più vicino a 0 = più equilibrato.",
        )

        dsa_totale = report.get("dsa_classi_totale") or 0
        if dsa_totale > 0:
            self._crea_metrica(
                f"Classi con DSA non sovraffollate: {report.get('dsa_classi_bilanciate')} su {dsa_totale}",
                "Quante classi con almeno un alunno DSA non hanno più studenti di ogni altra classe senza DSA.",
            )
        else:
            self._crea_metrica("Classi con DSA: nessuna", "Nessuna classe ha alunni con DSA.")

        pref_sezione = report.get("preferenza_sezione") or []
        pct_sezione = report.get("preferenza_sezione_pct")
        if pct_sezione is not None:
            soddisfatte = sum(1 for r in pref_sezione if r["soddisfatta"])
            self._crea_metrica(
                f"Preferenze di sezione rispettate: {pct_sezione}% ({soddisfatte} su {len(pref_sezione)})",
                "Bambini messi nella classe specifica che avevano richiesto.",
            )
        else:
            self._crea_metrica("Preferenze di sezione: nessuna richiesta", "Nessun bambino aveva richiesto una classe specifica.")

        pref_compagni = report.get("preferenze_compagni") or []
        pct_compagni = report.get("preferenze_compagni_pct")
        if pct_compagni is not None:
            soddisfatte = sum(1 for r in pref_compagni if r["soddisfatta"])
            self._crea_metrica(
                f"Preferenze compagni rispettate: {pct_compagni}% ({soddisfatte} su {len(pref_compagni)})",
                "Richieste di stare nella stessa classe di un compagno che sono state accontentate.",
            )
        else:
            self._crea_metrica("Preferenze compagni: nessuna richiesta", "Nessun bambino aveva chiesto di stare con un compagno.")

        mostra_tutte_var = ctk.BooleanVar(value=False)
        lista_scrollabile = ctk.CTkScrollableFrame(self._frame_risultati, height=180, label_text="Dettaglio preferenze")

        def aggiorna_lista():
            for widget in lista_scrollabile.winfo_children():
                widget.destroy()

            righe = []
            for r in pref_sezione:
                if mostra_tutte_var.get() or not r["soddisfatta"]:
                    righe.append((f"{r['nome']} voleva la classe '{r['classe_preferita']}'", r["soddisfatta"]))
            for r in pref_compagni:
                if mostra_tutte_var.get() or not r["soddisfatta"]:
                    righe.append((f"{r['nome']} voleva stare con '{r['compagno_richiesto']}'", r["soddisfatta"]))

            if not righe:
                testo = "Nessuna preferenza non soddisfatta." if not mostra_tutte_var.get() else "Nessuna preferenza registrata."
                ctk.CTkLabel(lista_scrollabile, text=testo, text_color="gray").pack(anchor="w", padx=4, pady=4)
            for testo, soddisfatta in righe:
                self._crea_riga_dettaglio(lista_scrollabile, testo, soddisfatta)

        ctk.CTkCheckBox(
            self._frame_risultati, text="Mostra anche le preferenze soddisfatte",
            variable=mostra_tutte_var, command=aggiorna_lista,
        ).pack(anchor="w", padx=12, pady=(10, 4))
        lista_scrollabile.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        aggiorna_lista()

        if self._output_path:
            ctk.CTkButton(
                self._frame_risultati, text="Apri file risultato",
                command=lambda: os.startfile(self._output_path),
            ).pack(padx=12, pady=(0, 12))
