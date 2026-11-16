# Laborator 3 - Varianta 1 si 1.1 (MPI, MPI_Send/MPI_Recv)

## Implementare
- `src/v1.cpp`: procesul 0 nu aduna. Citeste din fisiere, chunk cu chunk, la cerere (seekg la sfarsitul liniei de cifre, deoarece fisierul e msd-first), trimite chunk-ul worker-ului curent (A apoi B), apoi primeste segmentele in ordinea 1..p-1 si scrie fiecare segment imediat (seekp, fisier pre-dimensionat, presupunand lungime N). Daca ultimul transport e 1 (sau apar zerouri in fata) se face o singura corectie la final (rescriere fisier), astfel iesirea e identica byte-cu-byte cu `seq`.
- Worker i: `MPI_Recv` chunk (A, B) de la 0, apoi `MPI_Recv` carry de la i-1 (worker 1: carry 0), aduna, `Send` carry la i+1, `Send` segment la 0. Ultimul worker trimite segmentul + 1 octet (carry final). N se comunica prin `MPI_Bcast`. Chunk = N/(p-1), restul distribuit primilor workeri.
- Fara deadlock: ordinea e aciclica. 0 trimite toate chunk-urile (workerii asteapta exact acestea), apoi doar primeste; carry-ul circula intr-un lant 1->2->...->p-1, fiecare receptor a postat deja Recv-ul pentru carry dupa ce a primit datele. Compilat cu `-DUSE_SSEND` (toate MPI_Send -> MPI_Ssend) si toate testele trec.
- `src/v1_opt.cpp` (Varianta 1.1): workerul aduna imediat cu carry-in 0 (suprapus cu asteptarea), apoi primeste carry-ul; daca e 1 face incrementare in lant (se opreste la prima cifra != 9; daca trece prin tot segmentul, carry-out = 1). Carry-out = carry local OR overflow.
- Ce impune 1.1: memorie pentru rezultatul partial, un pas de corectie (fix-up) cand carry-in = 1, iar carry-ul spre urmatorul proces se trimite abia dupa ce carry-in e cunoscut.

## Rezultate (ms, mediana din 3 rulari, WSL, 8 nuclee, --oversubscribe) - toate OK, identice cu seq
| test | p | v1 | v1 Ssend | v1_opt | v1_opt Ssend |
|---|---|---|---|---|---|
| t1 | 5 | 20.7 | 19.3 | 20.2 | 21.0 |
| t2 | 5 | 29.6 | 30.6 | 32.8 | 31.8 |
| t2 | 9 | 43.5 | 40.8 | 51.2 | 41.0 |
| t2 | 17 | 51.1 | 58.3 | 55.5 | 75.6 |
| t3 | 5 | 13.5 | 14.3 | 17.3 | 16.3 |
| t3 | 9 | 18.8 | 19.5 | 19.0 | 20.4 |
| t3 | 17 | 24.3 | 30.2 | 26.5 | 39.2 |

Teste suplimentare (carry nou 99999+1, N=1, p=2/3, N nedivizibil cu p-1, N<p-1, cifre de 9 pe 5000 pozitii, lant de 9 peste chunk-uri, zerouri in fata): toate OK (vezi `run_v1.sh`, `work/v1_results.txt`).

## Analiza
Marimile sunt mici (zeci de ms), dominate de pornirea MPI, citirea/scrierea fisierelor si oversubscription (p=17 pe 8 nuclee); cresterea lui p mareste timpul. Varianta 1.1 nu aduce un castig masurabil: adunarea locala dureaza O(n/p) microsecunde, mult sub costul comunicarii, iar lantul de carry ramane secvential. Beneficiul teoretic (fiecare hop devine O(1) in loc de O(n/p)) apare doar la numere mult mai mari. Ssend nu schimba semnificativ timpii, deci algoritmul nu depinde de buffering.
