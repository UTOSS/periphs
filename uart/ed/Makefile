SIM             = verilator
TOPLEVEL_LANG   = verilog
VERILOG_SOURCES = \
	$(CURDIR)/rtl/uart_rx.sv \
	$(CURDIR)/rtl/uart_tx.sv \
	$(CURDIR)/rtl/uart.sv \
	$(CURDIR)/rtl/uart_bus_master.sv \
	$(CURDIR)/rtl/uart_top.sv
TOPLEVEL        = uart_top
MODULE          = test_uart_master

EXTRA_ARGS += --timing -Wno-PINMISSING -Wno-WIDTHEXPAND

PYTHONPATH := $(CURDIR)/dv:$(CURDIR)/sw:$(PYTHONPATH)
export PYTHONPATH

include $(shell cocotb-config --makefiles)/Makefile.sim

# ===========================
# Linting
# ===========================
svlint:
	bash -o pipefail -c 'svlint $(if $(CI),--github-actions) $(VERILOG_SOURCES) $(if $(CI),| sed "s/::error/::warning/g")'

.PHONY: svlint
