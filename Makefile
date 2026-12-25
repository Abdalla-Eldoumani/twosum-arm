# On 64-bit ARM Linux this builds and runs with the machine's own compiler. Anywhere else it
# cross-compiles and runs under qemu-aarch64.
ifeq ($(shell uname -m),aarch64)
CC := gcc
else
CC := aarch64-linux-gnu-gcc
RUN := qemu-aarch64
endif

.PHONY: run test clean
.DELETE_ON_ERROR:

two_sum_viz: two_sum_viz.s
	$(CC) -static $< -o $@

two_sum_viz.s: two_sum_viz.asm
	m4 $< > $@

run: two_sum_viz
	$(RUN) ./two_sum_viz

test: two_sum_viz
	python3 tests/check.py $(RUN) ./two_sum_viz

clean:
	rm -f two_sum_viz two_sum_viz.s
