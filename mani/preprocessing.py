"""Filtri e selezioni sui nuovi ingressi, indipendenti da classi_dict.

Porting da test.ipynb: _select_new_priorities, _drop_uscite, _evaluate_classes,
_extract_anticipatari, _select_remaining_for_optimization.
"""

import pandas as pd


def seleziona_nuove_priorita(df_new):
    """Trova nuovi ingressi che vogliano entrare nei mezzani (4) o nei grandi (5) e li raggruppa in un dizionario per anno di ingresso."""
    priority_dict = {}
    for i in df_new['Anno di ingresso'].dropna().unique():
        priority_dict[i] = df_new[df_new['Anno di ingresso'] == i]
    return priority_dict


def rimuovi_uscite(dict_old):
    """
    Rimuove gli studenti in uscita dalle classi esistenti.

    Si considerano in uscita tutti quelli che hanno un qualsiasi valore nella colonna "In uscita".
    """
    _classi = list(dict_old.keys())
    dict_old_updated = dict_old.copy()
    for c in _classi:
        dict_old_updated[c] = dict_old_updated[c][dict_old_updated[c]['In uscita'].isna()]
    return dict_old_updated


def valuta_classi(dict_old):
    """
    Valuta le classi esistenti e restituisce un dizionario con numero di mezzani, grandi e DSA per ognuna.

    Grandi: quelli con anno minimo nella data di nascita.
    Mezzani: quelli nati l'anno successivo ai grandi.
    DSA: quelli con valore non nullo nella colonna "Disabilità".
    """
    _classi = list(dict_old.keys())
    _classi_dict = {}

    for c in _classi:
        _grandi_year = dict_old[c]['Data di nascita'].dt.year.min()
        _grandi_num = dict_old[c][dict_old[c]['Data di nascita'].dt.year == _grandi_year].shape[0]

        _mezzani_year = _grandi_year + 1
        _mezzani_num = dict_old[c][dict_old[c]['Data di nascita'].dt.year == _mezzani_year].shape[0]

        _dsa_num = int(dict_old[c]['Disabilità'].notna().sum())

        _classi_dict[c] = {'grandi': _grandi_num, 'mezzani': _mezzani_num, 'dsa': _dsa_num}

    return _classi_dict


def estrai_anticipatari(df_new, anno_ingresso=None):
    """Estrae gli anticipatari dai nuovi ingressi, ovvero chi compie 3 anni tra gennaio e aprile dell'anno successivo all'anno di ingresso."""
    _date_min = pd.to_datetime(f"{anno_ingresso + 1}-01-01")
    _date_max = pd.to_datetime(f"{anno_ingresso + 1}-04-30")

    # traduco condizione sull'anno di ingresso in condizione sulla data di nascita
    _date_min = _date_min - pd.DateOffset(years=3)
    _date_max = _date_max - pd.DateOffset(years=3)

    _anticipatari_df = df_new[(df_new['Data di nascita'] >= _date_min) & (df_new['Data di nascita'] <= _date_max)]
    return _anticipatari_df


def seleziona_rimanenti_per_ottimizzazione(df_new):
    """Nuovi iscritti non ancora assegnati da regole (non mezzani/grandi, non DSA)."""
    mask_handled = df_new['Anno di ingresso'].isin([4.0, 5.0]) | df_new['Disabilità'].notna()
    return df_new[~mask_handled].copy()
