"""Dialog modale di errore della GUI.

Lo spareggio DSA non usa più un dialog separato: la scelta viene mostrata
inline nella finestra principale (vedi App._mostra_scelta_dsa in app.py), per
mantenere l'interfaccia più semplice e fruibile invece di aprire popup.

Note su CTkToplevel/Tk da preservare:
- grab_set() va posticipato con after(...), non chiamato subito dopo la
  creazione, altrimenti puo' fallire con "grab failed: window not viewable".
- transient(master) + lift() + focus_force() evitano che il dialog nasca
  dietro la finestra principale.
"""

import customtkinter as ctk


def mostra_dialog_errore(master, nome_eccezione, messaggio, dettagli):
    """
    Mostra un dialog modale di errore: un messaggio principale leggibile
    dall'operatore, con una sezione "Dettagli tecnici" opzionale (traceback)
    da rivelare su richiesta e copiare per segnalazioni.
    """
    dialog = ctk.CTkToplevel(master)
    dialog.title("Errore")
    dialog.transient(master)

    ctk.CTkLabel(
        dialog, text="Impossibile completare l'assegnazione",
        font=ctk.CTkFont(weight="bold"),
    ).pack(padx=24, pady=(20, 4))

    ctk.CTkLabel(dialog, text=messaggio, wraplength=420, justify="left").pack(
        padx=24, pady=(0, 12)
    )

    dettagli_frame = ctk.CTkFrame(dialog, fg_color="transparent")
    dettagli_testo = f"{nome_eccezione}\n\n{dettagli}"
    dettagli_box = ctk.CTkTextbox(dettagli_frame, height=140, width=420, wrap="word")
    dettagli_box.insert("1.0", dettagli_testo)
    dettagli_box.configure(state="disabled")
    dettagli_box.pack(fill="both", expand=True, pady=(0, 8))

    def copia_dettagli():
        dialog.clipboard_clear()
        dialog.clipboard_append(dettagli_testo)

    ctk.CTkButton(dettagli_frame, text="Copia dettagli", command=copia_dettagli).pack()

    def mostra_nascondi_dettagli():
        if dettagli_frame.winfo_ismapped():
            dettagli_frame.pack_forget()
            bottone_dettagli.configure(text="Mostra dettagli tecnici")
        else:
            dettagli_frame.pack(padx=24, pady=(0, 12), fill="both", expand=True, before=bottone_chiudi)
            bottone_dettagli.configure(text="Nascondi dettagli tecnici")

    bottone_dettagli = ctk.CTkButton(
        dialog, text="Mostra dettagli tecnici", fg_color="transparent",
        border_width=1, command=mostra_nascondi_dettagli,
    )
    bottone_dettagli.pack(padx=24, pady=(0, 8))

    bottone_chiudi = ctk.CTkButton(dialog, text="Chiudi", command=dialog.destroy)
    bottone_chiudi.pack(padx=24, pady=(0, 20))

    dialog.after(10, dialog.grab_set)
    dialog.lift()
    dialog.focus_force()
