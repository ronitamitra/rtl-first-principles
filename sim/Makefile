# Simulation and lint targets (Icarus Verilog 12+, Yosys).  Run from the repo root:
#   make -C sim list
IVERILOG ?= iverilog
VVP      ?= vvp
YOSYS    ?= yosys
FLAGS    := -g2012 -Wall -Wno-timescale
BUILD    := build
RTL      := ../cdc/rtl
TB       := ../cdc/tb

.PHONY: all list ch04 ch04-rtl ch04-phys ch06 ch06-rtl ch06-meta lint clean

all: ch04 ch06 lint

list:
	@echo "ch04   Chapter 4: CDC failure modes, zero-delay RTL vs physical model"
	@echo "ch06   Chapter 6: synchronizer, plain RTL vs metastability model (~15 s)"
	@echo "lint   Yosys synthesis check of cdc/rtl (structure asserted)"
	@echo "all    everything above"

# Chapter 4: CDC failure modes, zero-delay RTL vs physical model
ch04: ch04-rtl ch04-phys

ch04-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch04_rtl.vvp $(TB)/tb_cdc_failures.sv
	$(VVP) -n $(BUILD)/ch04_rtl.vvp

ch04-phys: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DPHYS -o $(BUILD)/ch04_phys.vvp $(TB)/tb_cdc_failures.sv
	$(VVP) -n $(BUILD)/ch04_phys.vvp

# Chapter 6: the stage flop is swapped by file list, as a library cell would be
ch06: ch06-rtl ch06-meta

ch06-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch06_rtl.vvp \
	  $(RTL)/cdc_sync.sv $(RTL)/cdc_sync_ff.sv $(TB)/tb_cdc_sync.sv
	$(VVP) -n $(BUILD)/ch06_rtl.vvp

ch06-meta: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DMETA_MODEL -o $(BUILD)/ch06_meta.vvp \
	  $(RTL)/cdc_sync.sv $(TB)/cdc_sync_ff_model.sv $(TB)/tb_cdc_sync.sv
	$(VVP) -n $(BUILD)/ch06_meta.vvp

lint:
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(RTL)/cdc_sync.sv; \
	  hierarchy -check -top cdc_sync; synth -flatten -top cdc_sync; \
	  select -assert-count 2 t:*DFF*; select -assert-none t:* t:*DFF* %d t:$$scopeinfo %d'
	@echo "lint: OK (cdc_sync synthesizes to 2 flops and nothing else)"

$(BUILD):
	mkdir -p $(BUILD)

clean:
	rm -rf $(BUILD)
