"""Entry point: avvia la GUI (mani.app), che guida internamente il resto del backend."""

import sys
import traceback

from mani.app import App


def main():
    try:
        App().mainloop()
    except Exception:
        _mostra_errore_avvio(traceback.format_exc())
        sys.exit(1)


def _mostra_errore_avvio(dettagli):
    """
    Fallback per un errore avvenuto prima che la finestra principale possa
    gestirlo da sola (es. un problema di import/DLL nell'eseguibile
    distribuito): con --windowed l'utente altrimenti non vedrebbe nulla.
    """
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            0,
            "M.A.N.I. non e' riuscito ad avviarsi.\n\n" + dettagli[-1500:],
            "Errore di avvio",
            0x10,  # MB_ICONERROR
        )
    except Exception:
        print(dettagli)


if __name__ == "__main__":
    main()
