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

PYTHONPATH := $(CURDIR)/dv:$(CURDIR)/sw:$(PYTHONPATH)
export PYTHONPATH

include $(shell cocotb-config --makefiles)/Makefile.sim
