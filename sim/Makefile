# Simulation targets (Icarus Verilog 12+).  Run from the repo root: make -C sim ch04
IVERILOG ?= iverilog
VVP      ?= vvp
FLAGS    := -g2012 -Wall -Wno-timescale
BUILD    := build
TB_DIR   := ../cdc/tb

.PHONY: all ch04 ch04-rtl ch04-phys clean

all: ch04

# Chapter 4: CDC failure modes, zero-delay RTL vs physical model
ch04: ch04-rtl ch04-phys

ch04-rtl: | $(BUILD)
	$(IVERILOG) $(FLAGS) -o $(BUILD)/ch04_rtl.vvp $(TB_DIR)/tb_cdc_failures.sv
	$(VVP) -n $(BUILD)/ch04_rtl.vvp

ch04-phys: | $(BUILD)
	$(IVERILOG) $(FLAGS) -DPHYS -o $(BUILD)/ch04_phys.vvp $(TB_DIR)/tb_cdc_failures.sv
	$(VVP) -n $(BUILD)/ch04_phys.vvp

$(BUILD):
	mkdir -p $(BUILD)

clean:
	rm -rf $(BUILD)
