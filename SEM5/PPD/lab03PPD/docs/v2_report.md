# Varianta 2 - MPI_Scatter / MPI_Gather (procesul 0 participa la adunare)

## Implementare (src/v2.cpp)
- Procesul 0 citeste ambele numere (cifra cea mai putin semnificativa la indicele 0), completeaza cu zerouri numarul mai scurt si extinde N la urmatorul multiplu de p.
- Distribuire cu `MPI_Scatter` (cate un apel pe numar, blocuri egale N/p, rangul 0 primeste blocul 0).
- Fiecare proces aduna local blocul cu transport 0; apoi (rang > 0) primeste transportul de la rang-1 si il propaga local (ripple); daca trece prin tot blocul, transportul de iesire devine 1. Transport_iesire = overflow local SAU overflow la propagare. Apoi trimite transportul la rang+1 (lantul este aciclic: rang i asteapta doar dupa i-1, deci nu apar deadlock-uri nici cu `MPI_Ssend`, verificat cu `-DUSE_SSEND`).
- Transportul final (cel mai de sus) al ultimului rang ajunge la rangul 0 printr-un mesaj punct-la-punct suplimentar (rangul 0 il primeste dupa ce a trimis catre rangul 1). Rezultatul se aduna cu `MPI_Gather`; rangul 0 adauga cifra 1 daca e cazul, elimina zerourile de la inceput si scrie Numar3.txt.
- Timp: `MPI_Wtime` pe rangul 0, dupa `MPI_Barrier`, incluzand citirea si scrierea.

## Rezultate (mediana din 3 rulari, ms, `--oversubscribe`, 8 nuclee)
Toate rularile: `cmp.py` OK si fisier identic cu `./out/seq`, pentru ambele build-uri.

| Test | p | v2 (Send) | v2s (Ssend) |
|---|---|---|---|
| t1 (16) | 4 | 28.6 | 32.0 |
| t4 (1000+1000) | 4 | 41.1 | 37.2 |
| t4 | 8 | 38.4 | 174.0 |
| t4 | 16 | 161.7 | 247.2 |
| t5 (100+100000) | 4 | 68.7 | 85.1 |
| t5 | 8 | 145.8 | 90.9 |
| t5 | 16 | 226.8 | 252.9 |

Teste suplimentare (N nedivizibil cu p, p=1, p=2, N1=1, 999..9+1, p>N) sunt in `work/v2/results.txt`; toate OK.

## Observatii
Adunarea este O(N), foarte ieftina, deci timpul este dominat de I/O si de costul de pornire/sincronizare MPI; cresterea lui p nu aduce castig. Cu 16 procese pe 8 nuclee (oversubscribe), procesele concureaza pentru CPU, iar asteptarea in lantul de transporturi si in operatiile colective creste timpul. Masuratorile sunt zgomotoase (WSL).
