# Simulation and lint targets (Icarus Verilog 12+, Yosys).  Run from the repo root:
#   make -C sim list
IVERILOG ?= iverilog
VVP      ?= vvp
YOSYS    ?= yosys
FLAGS    := -g2012 -Wall -Wno-timescale
BUILD    := build
RTL      := ../cdc/rtl
TB       := ../cdc/tb

.PHONY: all list ch03 ch03-rtl ch03-phys ch04 ch04-rtl ch04-meta ch05 ch05-rtl ch05-meta ch06 ch06-rtl ch06-meta ch07 ch07-rtl ch07-meta lint clean

all: ch03 ch04 ch05 ch06 ch07 lint

list:
	@echo "ch03   Chapter 3: functional CDC bugs, zero-delay RTL vs physical model"
	@echo "ch04   Chapter 4: synchronizer, plain RTL vs metastability model (~15 s)"
	@echo "ch05   Chapter 5: pulse width, toggle synchronizer, handshakes, both builds"
	@echo "ch06   Chapter 6: binary vs Gray counter, MCP with ack, held bus without ack, both builds"
	@echo "ch07   Chapter 7: async FIFO at four clock ratios, binary-pointer mistake, depth sizing, both builds"
	@echo "lint   Yosys synthesis check of cdc/rtl (structure asserted)"
	@echo "all    everything above"

# Chapter 3: functional CDC bugs, zero-delay RTL vs physical model
ch03: ch03-rtl ch03-phys

ch03-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch03_rtl.vvp $(TB)/tb_cdc_failures.sv
	$(VVP) -n $(BUILD)/ch03_rtl.vvp

ch03-phys: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DPHYS -o $(BUILD)/ch03_phys.vvp $(TB)/tb_cdc_failures.sv
	$(VVP) -n $(BUILD)/ch03_phys.vvp

# Chapter 4: the stage flop is swapped by file list, as a library cell would be
ch04: ch04-rtl ch04-meta

ch04-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch04_rtl.vvp \
	  $(RTL)/cdc_sync.sv $(RTL)/cdc_sync_ff.sv $(TB)/tb_cdc_sync.sv
	$(VVP) -n $(BUILD)/ch04_rtl.vvp

ch04-meta: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DMETA_MODEL -o $(BUILD)/ch04_meta.vvp \
	  $(RTL)/cdc_sync.sv $(TB)/cdc_sync_ff_model.sv $(TB)/tb_cdc_sync.sv
	$(VVP) -n $(BUILD)/ch04_meta.vvp

# Chapter 5: event crossings, plain flops and the chapter-4 metastability model
CH05_RTL := $(RTL)/cdc_sync.sv $(RTL)/cdc_pulse_sync.sv $(RTL)/cdc_handshake.sv
ch05: ch05-rtl ch05-meta

ch05-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch05_rtl.vvp \
	  $(CH05_RTL) $(RTL)/cdc_sync_ff.sv $(TB)/tb_cdc_single_bit.sv
	$(VVP) -n $(BUILD)/ch05_rtl.vvp

ch05-meta: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DMETA_MODEL -o $(BUILD)/ch05_meta.vvp \
	  $(CH05_RTL) $(TB)/cdc_sync_ff_model.sv $(TB)/tb_cdc_single_bit.sv
	$(VVP) -n $(BUILD)/ch05_meta.vvp

# Chapter 6: multi-bit crossings, plain flops and the chapter-4 metastability model
CH06_RTL := $(CH05_RTL) $(RTL)/cdc_mcp.sv $(RTL)/cdc_gray_sync.sv
ch06: ch06-rtl ch06-meta

ch06-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch06_rtl.vvp \
	  $(CH06_RTL) $(RTL)/cdc_sync_ff.sv $(TB)/tb_cdc_multi_bit.sv
	$(VVP) -n $(BUILD)/ch06_rtl.vvp

ch06-meta: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DMETA_MODEL -o $(BUILD)/ch06_meta.vvp \
	  $(CH06_RTL) $(TB)/cdc_sync_ff_model.sv $(TB)/tb_cdc_multi_bit.sv
	$(VVP) -n $(BUILD)/ch06_meta.vvp

# Chapter 7: asynchronous FIFO, plain flops and the chapter-4 metastability model
CH07_RTL := $(RTL)/cdc_sync.sv $(RTL)/cdc_async_fifo.sv
ch07: ch07-rtl ch07-meta

ch07-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch07_rtl.vvp \
	  $(CH07_RTL) $(RTL)/cdc_sync_ff.sv $(TB)/tb_cdc_async_fifo.sv
	$(VVP) -n $(BUILD)/ch07_rtl.vvp

ch07-meta: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DMETA_MODEL -o $(BUILD)/ch07_meta.vvp \
	  $(CH07_RTL) $(TB)/cdc_sync_ff_model.sv $(TB)/tb_cdc_async_fifo.sv
	$(VVP) -n $(BUILD)/ch07_meta.vvp

lint:
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(RTL)/cdc_sync.sv; \
	  hierarchy -check -top cdc_sync; synth -flatten -top cdc_sync; \
	  select -assert-count 2 t:*DFF*; select -assert-none t:* t:*DFF* %d t:$$scopeinfo %d'
	@echo "lint: OK (cdc_sync synthesizes to 2 flops and nothing else)"
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(CH05_RTL); \
	  hierarchy -check -top cdc_pulse_sync; synth -flatten -top cdc_pulse_sync; \
	  select -assert-count 4 t:*DFF*'
	@echo "lint: OK (cdc_pulse_sync synthesizes to 4 flops)"
	for fp in 0 1; do $(YOSYS) -q -p "read_verilog -sv $(RTL)/cdc_sync_ff.sv $(CH05_RTL); \
	  chparam -set FOUR_PHASE $$fp cdc_handshake; hierarchy -check -top cdc_handshake; \
	  synth -flatten -top cdc_handshake; select -assert-count 6 t:*DFF*" || exit 1; done
	@echo "lint: OK (cdc_handshake synthesizes to 6 flops, 2-phase and 4-phase)"
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(CH06_RTL); \
	  chparam -set W 32 cdc_mcp; hierarchy -check -top cdc_mcp; synth -flatten -top cdc_mcp; \
	  select -assert-count 71 t:*DFF*'
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(CH06_RTL); \
	  chparam -set W 32 -set READY_ACK 1 cdc_mcp; hierarchy -check -top cdc_mcp; synth -flatten -top cdc_mcp; \
	  select -assert-count 71 t:*DFF*'
	@echo "lint: OK (cdc_mcp, 32 bits: 2 x 32 data flops + valid + 6 handshake flops = 71, both modes)"
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(CH06_RTL); \
	  chparam -set W 8 cdc_gray_sync; hierarchy -check -top cdc_gray_sync; synth -flatten -top cdc_gray_sync; \
	  select -assert-count 24 t:*DFF*'
	@echo "lint: OK (cdc_gray_sync, 8 bits: 8 Gray flops + 8 x 2 synchronizer flops = 24)"
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(CH07_RTL); \
	  chparam -set W 32 -set AW 4 cdc_async_fifo; hierarchy -check -top cdc_async_fifo; \
	  synth -flatten -top cdc_async_fifo; select -assert-count 552 t:*DFF*'
	@echo "lint: OK (cdc_async_fifo, 16 x 32: 512 RAM + 2 x (5 binary + 4 Gray, MSB shared) + 2 flags + 2 x 5 x 2 sync = 552)"

$(BUILD):
	mkdir -p $(BUILD)

clean:
	rm -rf $(BUILD)
