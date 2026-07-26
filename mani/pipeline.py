"""Orchestrazione end-to-end: dal caricamento Excel al risultato finale.

Non esiste come funzione unica nel prototipo (test.ipynb esegue la stessa
sequenza eseguendo le celle in ordine) - e' il punto di ingresso pensato per una
futura GUI (e usato da validation.ipynb per il controllo end-to-end).
"""

from .constraints import classi_hanno_fratelli, nessuna_separazione_violata
from .io_excel import carica_dati, salva_classi_in_excel
from .optimization import assegna_rimanenti_ottimamente
from .preprocessing import rimuovi_uscite, seleziona_rimanenti_per_ottimizzazione, valuta_classi
from .rules import _chiedi_classe_da_console, assegna_nuovi_dsa, assegna_nuovi_mezzanigrandi


def esegui_pipeline(
    old_path, new_path, anno_ingresso, *,
    capacity=28,
    precedenza_soft=None,
    bilancio_mf_solo_nuovi=False,
    chiedi_classe=_chiedi_classe_da_console,
    output_path=None,
    verbose=False,
):
    """
    Esegue l'intera pipeline di assegnazione: caricamento dati, rimozione uscite,
    valutazione classi, assegnazione mezzani/grandi, assegnazione DSA,
    ottimizzazione dei rimanenti, controllo finale dei vincoli hard e
    (opzionale) salvataggio su Excel.

    A differenza del prototipo, gli allievi già assegnati da
    assegna_nuovi_mezzanigrandi (Anno di ingresso in {4, 5}) vengono esclusi dal
    pool passato ad assegna_nuovi_dsa, per evitare che un allievo con sia 'Anno
    di ingresso' sia 'Disabilità' valorizzati venga inserito due volte in
    classi_dict.

    Ritorna (classi_dict, report). Solleva RuntimeError se, al termine, uno dei
    vincoli hard (capienza, fratelli, separazioni) risulta violato.
    """
    classi_dict, ingressi_data = carica_dati(old_path, new_path)
    classi_dict = rimuovi_uscite(classi_dict)
    info = valuta_classi(classi_dict)

    classi_dict = assegna_nuovi_mezzanigrandi(classi_dict, ingressi_data, info, verbose=verbose)

    ingressi_per_dsa = ingressi_data[~ingressi_data['Anno di ingresso'].isin([4.0, 5.0])]
    classi_dict = assegna_nuovi_dsa(
        classi_dict, ingressi_per_dsa, info, verbose=verbose, chiedi_classe=chiedi_classe
    )

    remaining_df = seleziona_rimanenti_per_ottimizzazione(ingressi_data)
    classi_dict, report = assegna_rimanenti_ottimamente(
        classi_dict, remaining_df, ingressi_data, anno_ingresso,
        capacity=capacity, precedenza_soft=precedenza_soft,
        bilancio_mf_solo_nuovi=bilancio_mf_solo_nuovi, verbose=verbose,
    )

    sizes = {c: len(df) for c, df in classi_dict.items()}
    if not all(v <= capacity for v in sizes.values()):
        raise RuntimeError("Vincolo capienza violato")
    if classi_hanno_fratelli(classi_dict):
        raise RuntimeError("Vincolo fratelli violato")
    if not nessuna_separazione_violata(classi_dict, ingressi_data):
        raise RuntimeError("Vincolo separazioni violato")

    report['classi_info'] = info
    report['classi_sizes'] = sizes

    if output_path is not None:
        salva_classi_in_excel(classi_dict, output_path, anno_ingresso)

    return classi_dict, report
