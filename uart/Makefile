SIM           = icarus
TOPLEVEL_LANG = verilog
VERILOG_SOURCES = \
	$(PWD)/uart_rx.sv \
	$(PWD)/uart_tx.sv \
	$(PWD)/uart.sv \
	$(PWD)/uart_bus_master.sv \
	$(PWD)/uart_top.sv
TOPLEVEL      = uart_top
MODULE = test_uart_master

include $(shell cocotb-config --makefiles)/Makefile.sim
