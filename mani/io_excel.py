"""Caricamento e salvataggio dei dati da/verso Excel.

Porting da test.ipynb: celle di caricamento + normalizzazione date iniziali,
_save_classi_to_excel.
"""

import pandas as pd

from .preprocessing import estrai_anticipatari


def carica_dati(old_path, new_path):
    """
    Carica classi esistenti (un foglio per classe) e nuovi ingressi da Excel,
    normalizzando 'Data di nascita' a datetime in entrambi.

    Ritorna (classi_dict, ingressi_data).
    """
    classi_dict = pd.read_excel(old_path, sheet_name=None)
    ingressi_data = pd.read_excel(new_path, sheet_name=0)

    ingressi_data['Data di nascita'] = pd.to_datetime(ingressi_data['Data di nascita'], errors='coerce')
    for c in classi_dict:
        classi_dict[c]['Data di nascita'] = pd.to_datetime(classi_dict[c]['Data di nascita'], errors='coerce')

    return classi_dict, ingressi_data


def salva_classi_in_excel(classi_dict, output_path, anno_ingresso):
    """
    Salva le classi in un file Excel (un foglio per classe), aggiungendo:
    - 'Anno': livello dell'allievo (Grandi = anno di nascita minimo, Mezzani = anno
      successivo ai grandi, Piccoli = tutti gli altri) - stessa logica di valuta_classi;
    - 'Anticipatario': 'X' se l'allievo rientra nella finestra di nascita degli
      anticipatari (stessa logica di estrai_anticipatari), altrimenti vuoto.

    Nota: dopo i vari pd.concat di riga singola (row.to_frame().T) la colonna
    'Data di nascita' può perdere il dtype datetime (diventa object); la si
    riconverte qui per poter usare .dt in sicurezza.
    """
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        for c, df in classi_dict.items():
            df_out = df.copy()
            df_out['Data di nascita'] = pd.to_datetime(df_out['Data di nascita'], errors='coerce')

            grandi_year = df_out['Data di nascita'].dt.year.min()
            mezzani_year = grandi_year + 1

            anno_nascita = df_out['Data di nascita'].dt.year
            df_out['Anno'] = 'Piccoli'
            df_out.loc[anno_nascita == mezzani_year, 'Anno'] = 'Mezzani'
            df_out.loc[anno_nascita == grandi_year, 'Anno'] = 'Grandi'

            anticipatari_idx = estrai_anticipatari(df_out, anno_ingresso=anno_ingresso).index
            df_out['Anticipatario'] = ''
            df_out.loc[anticipatari_idx, 'Anticipatario'] = 'X'

            df_out.to_excel(writer, sheet_name=c, index=False)
