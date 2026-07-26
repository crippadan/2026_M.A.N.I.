"""Vincoli/invarianti su classi_dict, usati sia dalle regole dirette (rules.py)
sia dal motore di ottimizzazione (optimization.py).

Porting da test.ipynb: _get_sibling_classes, _class_has_brothers.
nessuna_separazione_violata e' nuova: non esiste nel prototipo, dove il vincolo
"Preferenze separazioni" e' garantito solo per costruzione dentro il modello
CP-SAT durante il solve. Qui serve un controllo a posteriori, sul risultato finale.
"""

import pandas as pd


def trova_classi_fratelli(mail, classi_dict):
    """Restituisce le classi in cui è già presente un fratello (stessa Mail)."""
    if pd.isna(mail):
        return set()
    return {c for c, df in classi_dict.items() if (df['Mail'] == mail).any()}


def classi_hanno_fratelli(classi_trial):
    """
    Controlla se ci sono fratelli nelle classi esistenti, usando la mail per controllo.

    Restituisce vero se si verifica questa condizione in una qualsiasi classe, falso altrimenti.
    """
    for c, df in classi_trial.items():
        if df['Mail'].duplicated().any():
            return True
    return False


def _classe_di(nome_completo, classi_dict):
    """Cerca 'Nome Cognome' (case/spazi-insensitive) tra tutte le classi, restituisce il nome della classe o None."""
    target = nome_completo.strip().casefold()
    for c, df in classi_dict.items():
        full_names = (df['Nome'] + ' ' + df['Cognome']).str.strip().str.casefold()
        if (full_names == target).any():
            return c
    return None


def nessuna_separazione_violata(classi_dict, ingressi_data):
    """
    Verifica, sul risultato finale, che nessun allievo elencato nella colonna
    "Preferenze separazioni" di un altro sia finito nella sua stessa classe.

    Un nome non trovato tra le classi finali (es. refuso, o persona non più
    presente) viene ignorato, coerentemente con il comportamento del motore di
    ottimizzazione durante il solve.
    """
    for _, row in ingressi_data.iterrows():
        lista = row.get('Preferenze separazioni')
        if pd.isna(lista):
            continue
        nome_titolare = f"{row['Nome']} {row['Cognome']}"
        classe_titolare = _classe_di(nome_titolare, classi_dict)
        if classe_titolare is None:
            continue
        for nome_separazione in [n.strip() for n in str(lista).split(',') if n.strip()]:
            classe_separazione = _classe_di(nome_separazione, classi_dict)
            if classe_separazione is not None and classe_separazione == classe_titolare:
                return False
    return True
