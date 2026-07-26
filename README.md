# M.A.N.I.

**M**odulo **A**utomatico per i **N**uovi **I**ngressi: assegna i nuovi iscritti
alle classi di una scuola dell'infanzia/primaria a partire da due file Excel
(classi esistenti e nuovi ingressi), rispettando alcune regole obbligatorie
(capienza, fratelli, separazioni) e cercando di soddisfare al meglio alcune
preferenze in un ordine di priorità preciso (bilanciamento anticipatari e
maschi/femmine, classi con DSA non sovraffollate, preferenze di sezione e di
compagno). Pensato per essere usato da personale di segreteria tramite
un'interfaccia desktop, senza toccare codice o Excel a mano.

## Istruzioni per l'utente

[docs/GUIDA_UTENTE.md](docs/GUIDA_UTENTE.md)

## Avvio rapido

```
uv sync
uv run python main.py
```

Si apre l'interfaccia desktop: scegliere il file delle classi esistenti e
quello dei nuovi ingressi tramite i bottoni "Sfoglia...", impostare l'anno di
ingresso, scegliere dove salvare il risultato ("Salva con nome...") e premere
"Esegui".

## Generare l'eseguibile Windows

```
.\build
```

Produce un eseguibile standalone (nessun Python richiesto sul PC di
destinazione) in `dist\MANI\` e un archivio pronto da distribuire in
`dist\MANI.zip`.
