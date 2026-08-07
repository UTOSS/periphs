SIM             = verilator
TOPLEVEL_LANG   = verilog
VERILOG_SOURCES = \
	$(CURDIR)/rtl/uart_rx.sv \
	$(CURDIR)/rtl/uart_tx.sv \
	$(CURDIR)/rtl/uart.sv

SVLINT_SOURCES  = $(wildcard $(CURDIR)/rtl/*.sv)

TOPLEVEL        = uart
MODULE          = test_uart_pyuvm

WAVES           = 1
EXTRA_ARGS     += --timing --trace --trace-structs -Wno-PINMISSING -Wno-WIDTHEXPAND
PLUSARGS       += --trace --trace-file dv/dump.vcd

PYTHONPATH := $(CURDIR)/dv:$(CURDIR)/sw:$(PYTHONPATH)
export PYTHONPATH

include $(shell cocotb-config --makefiles)/Makefile.sim

# Post-simulation VCD to FST conversion
post_waves: sim
	@if [ -f dv/dump.vcd ]; then \
		vcd2fst dv/dump.vcd dv/dump.fst; \
		echo "Generated dv/dump.fst ($$(du -h dv/dump.fst | cut -f1))"; \
	fi

# ===========================
# Linting
# ===========================
svlint:
	bash -o pipefail -c 'svlint $(if $(CI),--github-actions) $(SVLINT_SOURCES) $(if $(CI),| sed "s/::error/::warning/g")'

.PHONY: svlint post_waves
