# Simulation and lint targets (Icarus Verilog 12+, Yosys).  Run from the repo root:
#   make -C sim list
IVERILOG ?= iverilog
VVP      ?= vvp
YOSYS    ?= yosys
FLAGS    := -g2012 -Wall -Wno-timescale
BUILD    := build
RTL      := ../cdc/rtl
TB       := ../cdc/tb

.PHONY: all list ch03 ch03-rtl ch03-phys ch04 ch04-rtl ch04-meta lint clean

all: ch03 ch04 lint

list:
	@echo "ch03   Chapter 3: functional CDC bugs, zero-delay RTL vs physical model"
	@echo "ch04   Chapter 4: synchronizer, plain RTL vs metastability model (~15 s)"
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

lint:
	$(YOSYS) -q -p 'read_verilog -sv $(RTL)/cdc_sync_ff.sv $(RTL)/cdc_sync.sv; \
	  hierarchy -check -top cdc_sync; synth -flatten -top cdc_sync; \
	  select -assert-count 2 t:*DFF*; select -assert-none t:* t:*DFF* %d t:$$scopeinfo %d'
	@echo "lint: OK (cdc_sync synthesizes to 2 flops and nothing else)"

$(BUILD):
	mkdir -p $(BUILD)

clean:
	rm -rf $(BUILD)
