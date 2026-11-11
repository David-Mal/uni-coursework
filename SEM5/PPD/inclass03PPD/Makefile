CC = mpicc
CFLAGS = -O2 -Wall
PROGS = vector_p2p vector_scatter_gather scalar_v1_1 scalar_v1_2 scalar_v2
NP ?= 4
N ?= 1003

all: $(PROGS)

%: %.c
	$(CC) $(CFLAGS) -o $@ $<

run: all
	for p in $(PROGS); do echo "== $$p"; mpirun -np $(NP) ./$$p $(N); done

clean:
	rm -f $(PROGS)

.PHONY: all run clean
