import cocotb
from cocotb.triggers import RisingEdge, FallingEdge, Timer
from cocotb.clock import Clock
import pyuvm
from pyuvm import *
import random


# -----------------------------------------------------------------------------
# 1. Sequence Item
# -----------------------------------------------------------------------------
class UartItem(uvm_sequence_item):
    def __init__(self, name="UartItem", data=0):
        super().__init__(name)
        self.data = data

    def __str__(self):
        return f"UartItem(data=0x{self.data:02X})"


# -----------------------------------------------------------------------------
# 2. Bus Functional Model (BFM)
# -----------------------------------------------------------------------------
class UartBFM:
    def __init__(self, dut):
        self.dut = dut
        self.rx_listeners = []

    async def reset(self):
        self.dut.rst.value = 1
        self.dut.i_valid_s.value = 0
        self.dut.i_data_s.value = 0
        self.dut.i_ready_m.value = 1
        self.dut.i_rxd.value = 1
        await Timer(100, units="ns")
        await RisingEdge(self.dut.clk)
        self.dut.rst.value = 0
        await RisingEdge(self.dut.clk)

    async def send_tx_byte(self, byte_val):
        while not self.dut.o_ready_s.value:
            await RisingEdge(self.dut.clk)
        
        self.dut.i_data_s.value = byte_val
        self.dut.i_valid_s.value = 1
        await RisingEdge(self.dut.clk)
        self.dut.i_valid_s.value = 0

        while self.dut.o_ready_s.value:
            await RisingEdge(self.dut.clk)

    async def monitor_rx(self):
        while True:
            await RisingEdge(self.dut.clk)
            if self.dut.o_valid_m.value and self.dut.i_ready_m.value:
                received_byte = int(self.dut.o_data_m.value)
                for listener in self.rx_listeners:
                    listener(received_byte)

    async def loopback_wire(self):
        """Connect o_txd directly to i_rxd on falling clock edges for stability."""
        while True:
            await FallingEdge(self.dut.clk)
            self.dut.i_rxd.value = self.dut.o_txd.value


# -----------------------------------------------------------------------------
# 3. Driver
# -----------------------------------------------------------------------------
class UartDriver(uvm_driver):
    def build_phase(self):
        self.ap = uvm_analysis_port("ap", self)
        self.bfm = ConfigDB().get(self, "", "BFM")

    async def run_phase(self):
        while True:
            item = await self.seq_item_port.get_next_item()
            self.logger.info(f"[TX DRIVER] Transmitting byte: 0x{item.data:02X}")
            await self.bfm.send_tx_byte(item.data)
            self.ap.write(item)  # Publish EXPECTED item via TLM Analysis Port
            self.seq_item_port.item_done()


# -----------------------------------------------------------------------------
# 4. Monitor
# -----------------------------------------------------------------------------
class UartMonitor(uvm_monitor):
    def build_phase(self):
        self.ap = uvm_analysis_port("ap", self)
        self.bfm = ConfigDB().get(self, "", "BFM")

    def connect_phase(self):
        self.bfm.rx_listeners.append(self.on_rx_byte)

    def on_rx_byte(self, byte_val):
        self.logger.info(f"[RX MONITOR] Sampled byte: 0x{byte_val:02X}")
        item = UartItem("rx_item", data=byte_val)
        self.ap.write(item)  # Publish ACTUAL item via TLM Analysis Port


# -----------------------------------------------------------------------------
# 5. Scoreboard (Canonical Dual TLM FIFO)
# -----------------------------------------------------------------------------
class UartScoreboard(uvm_scoreboard):
    def build_phase(self):
        self.expected_fifo = uvm_tlm_analysis_fifo("expected_fifo", self)
        self.actual_fifo = uvm_tlm_analysis_fifo("actual_fifo", self)
        
        self.expected_export = self.expected_fifo.analysis_export
        self.actual_export = self.actual_fifo.analysis_export
        
        self.passed_count = 0
        self.failed_count = 0

    def check_phase(self):
        while self.expected_fifo.can_get() and self.actual_fifo.can_get():
            _, exp_item = self.expected_fifo.try_get()
            _, act_item = self.actual_fifo.try_get()

            if exp_item.data == act_item.data:
                self.logger.info(f"[SCOREBOARD PASS] Expected=0x{exp_item.data:02X}, Received=0x{act_item.data:02X}")
                self.passed_count += 1
            else:
                self.logger.error(f"[SCOREBOARD FAIL] Expected=0x{exp_item.data:02X}, Got=0x{act_item.data:02X}")
                self.failed_count += 1

        if self.expected_fifo.can_get():
            self.logger.error(f"[SCOREBOARD FAIL] Unmatched expected bytes remaining in FIFO!")
            self.failed_count += 1

        if self.actual_fifo.can_get():
            self.logger.error(f"[SCOREBOARD FAIL] Unmatched actual bytes remaining in FIFO!")
            self.failed_count += 1

        if self.failed_count == 0:
            self.logger.info(f"[SCOREBOARD SUMMARY] All {self.passed_count} items matched successfully!")


# -----------------------------------------------------------------------------
# 6. Agent
# -----------------------------------------------------------------------------
class UartAgent(uvm_agent):
    def build_phase(self):
        self.driver = UartDriver("driver", self)
        self.sequencer = uvm_sequencer("sequencer", self)
        self.monitor = UartMonitor("monitor", self)

    def connect_phase(self):
        self.driver.seq_item_port.connect(self.sequencer.seq_item_export)


# -----------------------------------------------------------------------------
# 7. Environment
# -----------------------------------------------------------------------------
class UartEnv(uvm_env):
    def build_phase(self):
        self.agent = UartAgent("agent", self)
        self.scoreboard = UartScoreboard("scoreboard", self)

    def connect_phase(self):
        # Canonical UVM Connections:
        # 1. Driver ap -> Scoreboard expected_export
        self.agent.driver.ap.connect(self.scoreboard.expected_export)
        # 2. Monitor ap -> Scoreboard actual_export
        self.agent.monitor.ap.connect(self.scoreboard.actual_export)


# -----------------------------------------------------------------------------
# 8. Sequence
# -----------------------------------------------------------------------------
class UartRandomSequence(uvm_sequence):
    def __init__(self, name="UartRandomSequence", num_items=10):
        super().__init__(name)
        self.num_items = num_items

    async def body(self):
        for _ in range(self.num_items):
            val = random.randint(0, 255)
            item = UartItem("item", data=val)
            await self.start_item(item)
            await self.finish_item(item)


# -----------------------------------------------------------------------------
# 9. Test
# -----------------------------------------------------------------------------
@pyuvm.test()
class UartLoopbackTest(uvm_test):
    def build_phase(self):
        self.env = UartEnv("env", self)
        self.bfm = UartBFM(cocotb.top)
        ConfigDB().set(self, "*", "BFM", self.bfm)

    async def run_phase(self):
        self.raise_objection()
        
        # Start clock
        cocotb.start_soon(Clock(cocotb.top.clk, 20, units="ns").start())
        
        # Start BFM background monitors (loopback wiring & RX monitor)
        cocotb.start_soon(self.bfm.loopback_wire())
        cocotb.start_soon(self.bfm.monitor_rx())
        
        # Reset DUT
        await self.bfm.reset()
        
        # Run Sequence
        seq = UartRandomSequence("random_seq", num_items=5)
        await seq.start(self.agent_sequencer())
        
        # Wait for last byte to transmit & receive over serial link
        await Timer(600, units="us")
        
        self.drop_objection()

    def agent_sequencer(self):
        return self.env.agent.sequencer
