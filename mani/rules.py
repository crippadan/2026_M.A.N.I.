"""Regole di assegnazione diretta (non ottimizzazione) per mezzani/grandi e DSA.

Porting da test.ipynb: _assign_new_mezzanigrandi, _assign_new_dsa.

_chiedi_classe_da_console sostituisce l'input() diretto di _assign_new_dsa con un
parametro iniettabile a firma strutturata (nome, candidates) -> classe_scelta,
cosi' validation.ipynb e una futura GUI possono fornire una risposta senza
bloccarsi su una console reale, senza dover fare parsing del testo del prompt.
"""

import random

import pandas as pd

from .constraints import trova_classi_fratelli
from .preprocessing import seleziona_nuove_priorita


def assegna_nuovi_mezzanigrandi(dict_old, df_new, info, verbose=False):
    """
    Aggiorna le classi inserendo i nuovi allievi (mezzani e grandi) nelle classi esistenti.

    - I nuovi grandi (anno di ingresso 5) vengono assegnati alla classe con meno grandi (random a parità).
    - I nuovi mezzani (anno di ingresso 4) vengono assegnati alla classe con meno mezzani
      (a parità quella con meno grandi, a ulteriore parità scelta casuale).
    - In ogni caso si escludono le classi in cui è già presente un fratello (stessa Mail).
    """
    priority_dict = seleziona_nuove_priorita(df_new)
    classi_dict_updated = {c: df.copy() for c, df in dict_old.items()}

    if verbose:
        print(f"Situazione di partenza: {info}")

    def _assign(df_students, key, tie_keys, label):
        for _, row in df_students.iterrows():
            nome = f"{row.get('Nome', '')} {row.get('Cognome', '')}".strip()

            conflict = trova_classi_fratelli(row.get('Mail'), classi_dict_updated)
            candidates = [c for c in info.keys() if c not in conflict]
            if not candidates:
                candidates = list(info.keys())
                if verbose:
                    print(f"[WARN] Nessuna classe libera da fratelli per {nome}, vincolo fratelli ignorato.")

            min_val = min(info[c][key] for c in candidates)
            candidates = [c for c in candidates if info[c][key] == min_val]
            for tie_key in tie_keys:
                min_tie = min(info[c][tie_key] for c in candidates)
                candidates = [c for c in candidates if info[c][tie_key] == min_tie]
            chosen = random.choice(candidates)
            classi_dict_updated[chosen] = pd.concat(
                [classi_dict_updated[chosen], row.to_frame().T], ignore_index=True
            )
            info[chosen][key] += 1

            if verbose:
                nota_parita = f" (candidati in parità: {candidates})" if len(candidates) > 1 else ""
                print(f"[{label}] {nome} -> classe '{chosen}'{nota_parita} | nuovi conteggi: {info[chosen]}")

    if 5.0 in priority_dict:
        _assign(priority_dict[5.0], 'grandi', [], 'grande')
    if 4.0 in priority_dict:
        _assign(priority_dict[4.0], 'mezzani', ['grandi'], 'mezzano')

    if verbose:
        print(f"Situazione finale: {info}")

    return classi_dict_updated


def _chiedi_classe_da_console(nome, candidates):
    scelta = None
    while scelta not in candidates:
        scelta = input(
            f"Allievo DSA '{nome}': parità di DSA tra le classi {candidates}. "
            f"Scegli una classe: "
        ).strip()
    return scelta


def assegna_nuovi_dsa(classi_dict, df_new, info, verbose=False, chiedi_classe=_chiedi_classe_da_console):
    """
    Aggiorna classi_dict inserendo i nuovi allievi DSA nelle classi esistenti.

    Ogni nuovo allievo con 'Disabilità' non nulla viene assegnato alla classe con meno DSA,
    escludendo le classi in cui è già presente un fratello (stessa Mail).
    A parità di DSA, la scelta tra le classi candidate viene delegata a chiedi_classe
    (default: chiede all'operatore via console); chiedi_classe deve restituire una
    delle classi in candidates, altrimenti viene richiamata di nuovo.

    Nota: df_new va già filtrato dal chiamante per escludere gli allievi già
    piazzati da assegna_nuovi_mezzanigrandi (chi ha sia 'Anno di ingresso' in {4, 5}
    sia 'Disabilità' valorizzata non deve essere passato qui, altrimenti verrebbe
    inserito due volte in classi_dict).
    """
    dsa_new = df_new[df_new['Disabilità'].notna()]
    classi_dict_updated = {c: df.copy() for c, df in classi_dict.items()}

    if verbose:
        print(f"Situazione di partenza: {info}")

    for _, row in dsa_new.iterrows():
        nome = f"{row.get('Nome', '')} {row.get('Cognome', '')}".strip()

        conflict = trova_classi_fratelli(row.get('Mail'), classi_dict_updated)
        eligible = [c for c in info if c not in conflict]
        if not eligible:
            eligible = list(info.keys())
            if verbose:
                print(f"[WARN] Nessuna classe libera da fratelli per {nome}, vincolo fratelli ignorato.")

        min_val = min(info[c]['dsa'] for c in eligible)
        candidates = [c for c in eligible if info[c]['dsa'] == min_val]

        if len(candidates) > 1:
            chosen = chiedi_classe(nome, candidates)
        else:
            chosen = candidates[0]

        classi_dict_updated[chosen] = pd.concat(
            [classi_dict_updated[chosen], row.to_frame().T], ignore_index=True
        )
        info[chosen]['dsa'] += 1

        if verbose:
            nota_parita = f" (candidati in parità: {candidates})" if len(candidates) > 1 else ""
            print(f"[dsa] {nome} -> classe '{chosen}'{nota_parita} | nuovi conteggi: {info[chosen]}")

    if verbose:
        print(f"Situazione finale: {info}")

    return classi_dict_updated
