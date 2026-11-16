# Varianta 3 - comunicare non-blocanta (MPI_Isend / MPI_Irecv)

Fisiere: `src/v3.cpp`, `run_v3.sh`, rezultate in `work/v3/results.txt`.

## Implementare
- Procesul 0 nu aduna. Dupa `MPI_Bcast(N1,N2)`, N = max(N1,N2), dimensiunea blocului c = ceil(N/(p-1)); lucratorul i
  primeste pozitiile lsd [(i-1)c, min(i*c,N)). Daca N < p-1, ultimii lucratori au bloc gol (nu primesc date, doar
  transmit mai departe transportul primit neschimbat).
- Citire la cerere: fisierele au cifrele msd-first, deci blocul lsd se afla aproape de sfarsitul liniei; se calculeaza
  lungimea header-ului (`tellg` dupa prima linie) si pentru fiecare bloc se face `seekg` la `hdr + n - e`. Cifrele mai
  scurte se completeaza cu 0. Fiecare bloc are propriul buffer (`sbuf[i]`), pastrat pana la `MPI_Waitall`, apoi `MPI_Isend`.
- Lucratori: `MPI_Irecv` pentru blocul de la 0 (TAG_DATA) si pentru carry de la id-1 (TAG_CARRY). Se asteapta blocul,
  se calculeaza suma locala cu carry 0, apoi se asteapta carry-ul si se aplica prin propagare (ripple) prin rezultatul local;
  carry-out = depasire locala OR depasire la ripple. Carry-out se trimite cu `MPI_Isend` la id+1. Ultimul lucrator
  adauga carry-out final ca cifra suplimentara in segmentul sau (TAG_RESULT).
- Agregare: procesul 0 posteaza `MPI_Irecv` pentru fiecare segment direct in felia sa din vectorul rezultat (p-1 cereri) si
  le proceseaza pe masura ce sosesc cu `MPI_Waitany`. Deoarece fisierul e msd-first, antetul N (fara zerouri
  nesemnificative) se cunoaste abia dupa cifra de la varful ultimului segment, deci scrierea efectiva se face o singura
  data, dupa ce toate segmentele au sosit (`write_number`, identic cu `seq`).
- Inainte de `MPI_Finalize` se asteapta toate `MPI_Isend` (Waitall la 0, Wait la lucratori).
- Timp: `MPI_Barrier`, apoi `MPI_Wtime` pe rank 0, include citirea, comunicarea si scrierea.

## Rezultate (mediana din 3 rulari, TIME_MS, `--oversubscribe`, 8 nuclee)
| config | p | TIME_MS | verificare |
|---|---|---|---|
| t1 (16) | 5 | 39.5 | OK |
| t2 (10000+10000) | 5 | 64.8 | OK |
| t2 | 9 | 140.8 | OK |
| t2 | 17 | 206.1 | OK |
| t3 (100+100000) | 5 | 126.7 | OK |
| t3 | 9 | 149.8 | OK |
| t3 | 17 | 194.4 | OK |

Toate rularile: `cmp.py` = OK si Numar3.txt identic byte cu iesirea `./out/seq`. Testele proprii (N nedivizibil cu p-1, p=2,3,5,8,
N1=1, 99..9+1, N=3 cu p=8, 0+0, N=17) sunt in `results.txt`; stres: 20 repetari t1 p=5, plus rulari cu
`btl_vader_single_copy_mechanism none` si `btl self,tcp` - toate OK.

## Observatii
Timpii sunt zgomotosi (variatii de ordinul a 10x intre rulari identice) deoarece p > 8 nuclee, iar la dimensiuni mici
domina initializarea MPI/oversubscription, nu calculul; adunarea e O(N) iar lantul de carry serializeaza doar propagarea
unui bit. Nu exista un castig clar de scalare pentru aceste dimensiuni.
