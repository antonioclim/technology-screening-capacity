# Sensibilitatea frontierei la omiterea unei țări

Scriptul recalculează media cu ponderi egale între țările raportate și intervalele exacte ale politicilor pentru ambele modele, toate cele patru cote, două măsuri ale efortului de interogare și meniurile cu șase și șapte politici. India este deja o singură unitate în intrarea la nivel de țară. Cele 12 configurații sunt media integrală și fiecare dintre cele 11 omiteri.

Din rădăcina depozitului, rulează comanda de mai jos. Directorul de ieșire trebuie să fie nou și situat în afara depozitului.

```bash
python -B h7_capacity/country_deletion_sensitivity.py --input h7_capacity/diagnostics/input/country_policy_results.csv --outdir ../country_omission_check
```

Intrarea este agregatul H7 de 616 rânduri, cu SHA256 `837bb28022c93bad2e4016c4550b1ba79f1cc3666917e046d00490c5bf579505`. Scriptul folosește numai biblioteca standard Python. Valorile zecimale sunt interpretate ca raționale exacte. Intersecțiile inegalităților sunt confruntate cu ordinea utilităților la toate intersecțiile nenegative, în fiecare interval deschis și în coada nelimitată.

Utilitatea este `A_pp − r_pct × s`, unde `A_pp` reprezintă avantajul ancorat al capacității, `s` proporția interogată și `r_pct` penalizarea exprimată în procente. Valorile rezultate nu sunt costuri observate. Varianta bazată pe numărul firmelor este o sensibilitate cu o măsură diferită a efortului; nu este automat un raport fiscal.

Rezultatul cuprinde 384 de meniuri și 2.496 de intervale pe politici. Dintre cele 352 de meniuri cu o țară omisă, 94 schimbă succesiunea opțiunilor optime. Selected nu are interval optim în niciunul dintre cele 384 de meniuri. Acesta este un rezultat al configurațiilor evaluate, nu o imposibilitate universală.

La logistic și cota de 50%, în meniul cu șase politici și efort ponderat, eliminarea Braziliei sau Ghanei scoate Band_0.1 de pe frontieră. Pragul Full–Band_0.5 variază între 0,292409% și 2,443253% în cele 11 omiteri. Limitele celorlalte politici sunt condiționate de existența intervalului lor; nu trebuie citite ca intervale pentru o tranziție care există în fiecare omitere.

Politicile cu același interval optim sunt afișate împreună, cu `=` între ele. Simbolul `>` indică succesiunea pe măsură ce penalizarea crește, nu dominanța unei politici asupra alteia. Patru meniuri conțin egalitatea dintre Band_0.1 și Band_0.25 după eliminarea Georgiei la arbore și cota de 35%.

Omiterea păstrează predicțiile și alocările estimate anterior. Nu reantrenează modelele, nu modifică selectorul și nu produce intervale de încredere. Rezultatele complete păstrează fiecare țară, politică și interval gol. Fișierul `FRONTIER_SENSITIVITY_RECEIPT.json` din directorul de ieșire consemnează identitatea intrării, numărul meniurilor și verificările efectuate.

Pentru refacerea diagnosticelor agregate și compararea automată a celor șapte CSV-uri rezultate cu referințele livrate, folosește comanda de mai jos, tot din rădăcina depozitului:

```bash
python -B reproduce.py --mode diagnostics --output ../new_diagnostics
```

Această rută include analiza omiterilor, verificarea separată a regimurilor pentru meniurile complete și diagnosticele selectorului. Rapoartele sunt scrise în directorul nou de ieșire.
