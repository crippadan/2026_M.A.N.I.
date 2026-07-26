"""Motore di ottimizzazione CP-SAT per l'assegnazione dei nuovi ingressi rimanenti.

Porting da test.ipynb (cella con _match_companion, _pct_soddisfatte,
_assign_remaining_optimally). L'unica differenza rispetto al prototipo e'
meccanica: ingressi_data era una variabile globale del notebook usata
implicitamente dentro _assign_remaining_optimally; qui e' un parametro esplicito
di assegna_rimanenti_ottimamente (altrimenti, spostata in un modulo, solleverebbe
NameError alla prima chiamata).
"""

import pandas as pd
from ortools.sat.python import cp_model

from .constraints import trova_classi_fratelli
from .preprocessing import estrai_anticipatari


def cerca_persona_per_nome(nome_completo, ingressi_data, remaining_df):
    """
    Cerca 'Nome Cognome' in ingressi_data (case/spazi-insensitive).

    Ritorna ('var', idx) se la persona e' ancora da assegnare (in remaining_df),
    ('mail', mail) se già assegnata altrove (mezzani/grandi/DSA) - da risolvere con
    trova_classi_fratelli - oppure None se non trovata tra i nuovi iscritti.

    Usata sia per "Preferenze compagni" sia per "Preferenze separazioni" (e'
    generica: fa solo matching di nome, indipendente dal tipo di preferenza).
    """
    target = nome_completo.strip().casefold()
    full_names = (ingressi_data['Nome'] + ' ' + ingressi_data['Cognome']).str.strip().str.casefold()
    match = ingressi_data[full_names == target]
    if match.empty:
        return None
    idx = match.index[0]
    if idx in remaining_df.index:
        return ('var', idx)
    return ('mail', match.loc[idx, 'Mail'])


def percentuale_soddisfatte(richieste):
    """Percentuale di richieste soddisfatte (0-100), o None se non ce n'erano."""
    if not richieste:
        return None
    return round(100 * sum(1 for r in richieste if r['soddisfatta']) / len(richieste), 1)


def assegna_rimanenti_ottimamente(
    classi_dict, remaining_df, ingressi_data, anno_ingresso,
    capacity=28, verbose=False, precedenza_soft=None,
    bilancio_mf_solo_nuovi=False,
):
    """
    Assegna in modo ottimo (OR-Tools CP-SAT) i rimanenti nuovi iscritti alle classi.

    Hard:
    - capienza massima per classe (capacity);
    - niente fratelli nella stessa classe (stessa Mail), sia verso chi è già stato
      assegnato dalle regole precedenti (mezzani/grandi, DSA) sia tra i rimanenti stessi;
    - preferenze separazioni: un allievo elencato nella colonna "Preferenze separazioni"
      di un altro non può finire nella sua stessa classe, sia verso chi è già stato
      assegnato dalle regole precedenti sia tra i rimanenti stessi.

    Soft, in ordine di priorità (ottimizzazione lessicografica a cinque stadi):
    1-2. anticipatari bilanciati (minimizza lo scarto max-min del conteggio di
       anticipatari per classe) e M/F bilanciati (minimizza la somma, su tutte le
       classi, di |maschi - femmine|) - quale dei due viene ottimizzato per primo
       è deciso da precedenza_soft: 1 = precedenza anticipatari, 2 = precedenza
       M/F. Se precedenza_soft è None, viene chiesto all'operatore via input().
       Il bilanciamento M/F considera, per default (bilancio_mf_solo_nuovi=False),
       tutti gli allievi della classe (già presenti + nuovi assegnati); se
       bilancio_mf_solo_nuovi=True, ignora gli allievi già presenti e bilancia
       solo tra i nuovi iscritti assegnati in questo run.
    3. classi con DSA non più numerose di ogni altra classe senza DSA (massimizza il
       numero di classi con almeno un allievo DSA la cui dimensione finale è <= a
       quella di ciascuna delle classi senza DSA; tra due classi che hanno entrambe
       DSA non c'è alcun vincolo di precedenza reciproca). Le classi "con DSA" sono
       già fisse prima di questo stadio (assegna_nuovi_dsa gira prima, e
       seleziona_rimanenti_per_ottimizzazione esclude i DSA da remaining_df).
    4. preferenza di sezione espressa dal nuovo iscritto, se compatibile con una classe
       esistente (minimizza il numero di preferenze non soddisfatte);
    5. preferenze compagni: ogni nome indicato è una richiesta indipendente (credito
       parziale), risolta contro gli altri nuovi iscritti (in remaining_df o già fissati
       da mezzani/grandi/DSA) - minimizza il numero di richieste non soddisfatte.

    Ritorna (classi_dict_updated, report), dove report riassume quali preferenze soft
    sono state effettivamente soddisfatte, con anche la percentuale di soddisfazione
    per le preferenze di sezione e compagni (preferenza_sezione_pct, preferenze_compagni_pct;
    None se non c'erano richieste di quel tipo) e la precedenza soft effettivamente
    usata (report['precedenza_soft']).
    """
    classi = list(classi_dict.keys())
    classi_dict_updated = {c: df.copy() for c, df in classi_dict.items()}

    if remaining_df.empty:
        if verbose:
            print("Nessun allievo rimanente da assegnare.")
        return classi_dict_updated, {
            'anticipatari_spread': 0, 'mf_abs_diff_totale': 0,
            'dsa_classi_bilanciate': None, 'dsa_classi_totale': 0,
            'preferenza_sezione': [], 'preferenza_sezione_pct': None,
            'preferenze_compagni': [], 'preferenze_compagni_pct': None,
            'precedenza_soft': None, 'bilancio_mf_solo_nuovi': bilancio_mf_solo_nuovi,
        }

    if precedenza_soft is None:
        scelta = None
        while scelta not in ('1', '2'):
            scelta = input(
                "Precedenza tra i soft constraint di bilanciamento - "
                "1 = anticipatari, 2 = M/F: "
            ).strip()
        precedenza_soft = int(scelta)
    elif precedenza_soft not in (1, 2):
        raise ValueError("precedenza_soft deve essere 1, 2 o None (per chiedere all'operatore).")

    if verbose:
        print(f"Precedenza soft: {'anticipatari' if precedenza_soft == 1 else 'M/F'} per primo.")

    anticipatari_idx = set(estrai_anticipatari(remaining_df, anno_ingresso=anno_ingresso).index)

    current_size = {c: len(classi_dict[c]) for c in classi}
    current_male = {c: int((classi_dict[c]['Sesso'] == 'M').sum()) for c in classi}
    current_female = {c: int((classi_dict[c]['Sesso'] == 'F').sum()) for c in classi}

    if verbose:
        print(f"Dimensioni attuali: {current_size}")
        print(f"Anticipatari da assegnare: {len(anticipatari_idx)}")

    # gruppi di fratelli interni al pool rimanente (stessa Mail tra due o più nuovi iscritti)
    mail_groups = remaining_df.groupby('Mail').groups

    model = cp_model.CpModel()
    x = {}
    for i, row in remaining_df.iterrows():
        conflict = trova_classi_fratelli(row['Mail'], classi_dict_updated)
        for c in classi:
            x[i, c] = model.NewBoolVar(f"x_{i}_{c}")
            if c in conflict:
                model.Add(x[i, c] == 0)

    for i in remaining_df.index:
        model.AddExactlyOne(x[i, c] for c in classi)

    for c in classi:
        model.Add(current_size[c] + sum(x[i, c] for i in remaining_df.index) <= capacity)

    for mail, idxs in mail_groups.items():
        if len(idxs) > 1:
            for c in classi:
                model.Add(sum(x[i, c] for i in idxs) <= 1)

    # variabile intera "classe assegnata" per ogni rimanente, utile per confronti
    # "stessa classe" nelle preferenze compagni/separazioni, senza moltiplicazioni tra BoolVar
    class_index = {c: idx for idx, c in enumerate(classi)}
    class_var = {}
    for i in remaining_df.index:
        class_var[i] = model.NewIntVar(0, len(classi) - 1, f"class_{i}")
        model.Add(class_var[i] == sum(class_index[c] * x[i, c] for c in classi))

    # Hard: preferenze separazioni - un nome elencato non può finire nella stessa
    # classe dell'allievo titolare della riga (ogni nome è un vincolo indipendente,
    # nessun credito parziale: qui è obbligatorio, non un desiderio).
    separation_pairs_seen = set()
    for i, row in remaining_df.iterrows():
        lista = row.get('Preferenze separazioni')
        if pd.isna(lista):
            continue
        for nome_separazione in [n.strip() for n in str(lista).split(',') if n.strip()]:
            match = cerca_persona_per_nome(nome_separazione, ingressi_data, remaining_df)
            if match is None:
                if verbose:
                    print(f"[WARN] Persona da separare '{nome_separazione}' non trovata tra i nuovi iscritti, richiesta ignorata.")
                continue
            kind, ref = match
            if kind == 'var':
                j = ref
                if j == i:
                    continue
                key = frozenset({i, j})
                if key in separation_pairs_seen:
                    continue
                separation_pairs_seen.add(key)
                model.Add(class_var[i] != class_var[j])
            else:  # 'mail': persona già fissata da mezzani/grandi/DSA
                fixed_classes = trova_classi_fratelli(ref, classi_dict)
                if len(fixed_classes) == 1:
                    fixed_class = next(iter(fixed_classes))
                    model.Add(x[i, fixed_class] == 0)
                elif verbose:
                    print(f"[WARN] Impossibile determinare la classe fissa di '{nome_separazione}', richiesta ignorata.")

    solver = cp_model.CpSolver()

    # Stage 1-2: bilanciamento anticipatari e M/F, nell'ordine scelto da precedenza_soft
    def _build_anticipatari_objective():
        anticip_count = {c: sum(x[i, c] for i in anticipatari_idx) for c in classi}
        max_a = model.NewIntVar(0, len(anticipatari_idx), 'max_a')
        min_a = model.NewIntVar(0, len(anticipatari_idx), 'min_a')
        for c in classi:
            model.Add(anticip_count[c] <= max_a)
            model.Add(anticip_count[c] >= min_a)
        return max_a - min_a

    def _build_mf_objective():
        abs_diff = {}
        for c in classi:
            base_m = 0 if bilancio_mf_solo_nuovi else current_male[c]
            base_f = 0 if bilancio_mf_solo_nuovi else current_female[c]
            male_c = base_m + sum(
                x[i, c] for i in remaining_df.index if remaining_df.loc[i, 'Sesso'] == 'M'
            )
            female_c = base_f + sum(
                x[i, c] for i in remaining_df.index if remaining_df.loc[i, 'Sesso'] == 'F'
            )
            d = model.NewIntVar(-capacity, capacity, f"diff_{c}")
            model.Add(d == female_c - male_c)
            ad = model.NewIntVar(0, capacity, f"absdiff_{c}")
            model.AddAbsEquality(ad, d)
            abs_diff[c] = ad
        return sum(abs_diff.values())

    def _solve_and_lock(objective_expr, label, is_first_stage):
        model.Minimize(objective_expr)
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            if is_first_stage:
                residua = sum(capacity - current_size[c] for c in classi)
                raise RuntimeError(
                    f"{label} infeasible: impossibile assegnare {len(remaining_df)} bambini "
                    f"rispettando capienza, vincolo fratelli e vincolo separazioni "
                    f"(capienza residua totale: {residua})."
                )
            raise RuntimeError(f"{label} infeasible (inatteso).")
        best = solver.Value(objective_expr)
        model.Add(objective_expr <= best)
        if verbose:
            print(f"[{label}] valore ottimo: {best}")
        return best

    stage_builders = [('anticipatari', _build_anticipatari_objective), ('mf', _build_mf_objective)]
    if precedenza_soft == 2:
        stage_builders = list(reversed(stage_builders))

    risultati_soft = {}
    for idx_stage, (nome_stage, builder) in enumerate(stage_builders):
        risultati_soft[nome_stage] = _solve_and_lock(builder(), nome_stage, is_first_stage=(idx_stage == 0))

    best_spread = risultati_soft['anticipatari']
    best_mf = risultati_soft['mf']

    # Stage 3: classi con DSA non piu' numerose di ogni altra classe senza DSA
    # (il confronto e' solo contro le classi senza DSA: tra due classi che hanno
    # entrambe DSA non c'e' alcun vincolo di precedenza reciproca).
    size_totale = {c: current_size[c] + sum(x[i, c] for i in remaining_df.index) for c in classi}
    classi_con_dsa = [c for c in classi if classi_dict[c]['Disabilità'].notna().any()]
    classi_senza_dsa = [c for c in classi if c not in classi_con_dsa]

    dsa_ok_vars = {}
    for c in classi_con_dsa:
        if not classi_senza_dsa:
            # nessuna classe senza DSA con cui confrontarsi: soddisfatta banalmente
            ok = model.NewBoolVar(f"dsa_ok_{c}")
            model.Add(ok == 1)
            dsa_ok_vars[c] = ok
            continue
        leq_indicatori = []
        for c2 in classi_senza_dsa:
            leq = model.NewBoolVar(f"dsa_leq_{c}_{c2}")
            model.Add(size_totale[c] <= size_totale[c2]).OnlyEnforceIf(leq)
            model.Add(size_totale[c] > size_totale[c2]).OnlyEnforceIf(leq.Not())
            leq_indicatori.append(leq)
        ok = model.NewBoolVar(f"dsa_ok_{c}")
        model.AddMinEquality(ok, leq_indicatori)  # ok=1 solo se la classe c e' <= a TUTTE le classi senza DSA
        dsa_ok_vars[c] = ok

    best_dsa_ok = None
    if classi_con_dsa:
        model.Maximize(sum(dsa_ok_vars.values()))
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise RuntimeError("Stage 3 (classi DSA) infeasible (inatteso).")
        best_dsa_ok = sum(solver.Value(v) for v in dsa_ok_vars.values())
        model.Add(sum(dsa_ok_vars.values()) >= best_dsa_ok)
        if verbose:
            print(f"[stage 3] classi con DSA equilibrate: {best_dsa_ok}/{len(classi_con_dsa)}")

    # Stage 4: preferenza di sezione
    sezione_requests = []  # (i, classe_preferita)
    for i, row in remaining_df.iterrows():
        pref = row.get('Preferenza di sezione')
        if pd.notna(pref) and pref in classi:
            sezione_requests.append((i, pref))
        elif pd.notna(pref) and verbose:
            print(f"[WARN] Preferenza di sezione '{pref}' non valida per {row['Nome']} {row['Cognome']}, ignorata.")

    if sezione_requests:
        model.Minimize(len(sezione_requests) - sum(x[i, c] for i, c in sezione_requests))
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise RuntimeError("Stage 4 infeasible (inatteso).")
        best_sezione_viol = len(sezione_requests) - sum(solver.Value(x[i, c]) for i, c in sezione_requests)
        model.Add(len(sezione_requests) - sum(x[i, c] for i, c in sezione_requests) <= best_sezione_viol)
        if verbose:
            n_ok = len(sezione_requests) - best_sezione_viol
            print(f"[stage 4] preferenze di sezione soddisfatte: {n_ok}/{len(sezione_requests)}")

    # Stage 5: preferenze compagni (credito parziale, un termine per nome richiesto)
    compagni_requests = []  # (i, nome_compagno, termine_bool_soddisfazione)
    pair_same_cache = {}

    for i, row in remaining_df.iterrows():
        lista = row.get('Preferenze compagni')
        if pd.isna(lista):
            continue
        for nome_compagno in [n.strip() for n in str(lista).split(',') if n.strip()]:
            match = cerca_persona_per_nome(nome_compagno, ingressi_data, remaining_df)
            if match is None:
                if verbose:
                    print(f"[WARN] Compagno '{nome_compagno}' non trovato tra i nuovi iscritti, richiesta ignorata.")
                continue
            kind, ref = match
            if kind == 'var':
                j = ref
                if j == i:
                    continue
                key = frozenset({i, j})
                if key not in pair_same_cache:
                    same = model.NewBoolVar(f"same_{i}_{j}")
                    model.Add(class_var[i] == class_var[j]).OnlyEnforceIf(same)
                    model.Add(class_var[i] != class_var[j]).OnlyEnforceIf(same.Not())
                    pair_same_cache[key] = same
                compagni_requests.append((i, nome_compagno, pair_same_cache[key]))
            else:  # 'mail': compagno già fissato da mezzani/grandi/DSA
                fixed_classes = trova_classi_fratelli(ref, classi_dict)
                if len(fixed_classes) == 1:
                    fixed_class = next(iter(fixed_classes))
                    compagni_requests.append((i, nome_compagno, x[i, fixed_class]))
                elif verbose:
                    print(f"[WARN] Impossibile determinare la classe fissa di '{nome_compagno}', richiesta ignorata.")

    if compagni_requests:
        model.Minimize(len(compagni_requests) - sum(term for _, _, term in compagni_requests))
        status = solver.Solve(model)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise RuntimeError("Stage 5 infeasible (inatteso).")
        if verbose:
            n_ok = sum(solver.Value(term) for _, _, term in compagni_requests)
            print(f"[stage 5] preferenze compagni soddisfatte: {n_ok}/{len(compagni_requests)}")

    for i, row in remaining_df.iterrows():
        chosen = next(c for c in classi if solver.Value(x[i, c]) == 1)
        classi_dict_updated[chosen] = pd.concat(
            [classi_dict_updated[chosen], row.to_frame().T], ignore_index=True
        )
        if verbose:
            nome = f"{row.get('Nome', '')} {row.get('Cognome', '')}".strip()
            tag = " [anticipatario]" if i in anticipatari_idx else ""
            print(f"[opt] {nome}{tag} -> classe '{chosen}'")

    preferenza_sezione_list = [
        {
            'nome': f"{remaining_df.loc[i, 'Nome']} {remaining_df.loc[i, 'Cognome']}",
            'classe_preferita': c,
            'soddisfatta': bool(solver.Value(x[i, c])),
        }
        for i, c in sezione_requests
    ]
    preferenze_compagni_list = [
        {
            'nome': f"{remaining_df.loc[i, 'Nome']} {remaining_df.loc[i, 'Cognome']}",
            'compagno_richiesto': nome_compagno,
            'soddisfatta': bool(solver.Value(term)),
        }
        for i, nome_compagno, term in compagni_requests
    ]

    report = {
        'anticipatari_spread': best_spread,
        'mf_abs_diff_totale': best_mf,
        'dsa_classi_bilanciate': best_dsa_ok,
        'dsa_classi_totale': len(classi_con_dsa),
        'preferenza_sezione': preferenza_sezione_list,
        'preferenza_sezione_pct': percentuale_soddisfatte(preferenza_sezione_list),
        'preferenze_compagni': preferenze_compagni_list,
        'preferenze_compagni_pct': percentuale_soddisfatte(preferenze_compagni_list),
        'precedenza_soft': precedenza_soft,
        'bilancio_mf_solo_nuovi': bilancio_mf_solo_nuovi,
    }

    return classi_dict_updated, report
