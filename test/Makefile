# Cocotb simulation. Plain make runs the baseline pin-level smoke tests for CI.

SIM ?= icarus
FST ?= -fst
TOPLEVEL_LANG ?= verilog

SRC_DIR = $(CURDIR)/../src
BASELINE_RTL = controller.v activation_buffer.v weight_buffer.v mac_pe.v mac_array.v
PROJECT_SOURCES = $(addprefix baseline/,project.v $(BASELINE_RTL))

# Keep the original selectors usable for replaying archived runs.
ifeq ($(PHASE7_OPTION_A),1)
SUITE ?= option-a
else ifeq ($(PHASE1_MAC),1)
SUITE ?= mac
else ifeq ($(PHASE2_OPERANDS),1)
SUITE ?= operands
else ifeq ($(PHASE3_CONTROLLER),1)
SUITE ?= controller
else ifeq ($(PHASE5_DENSE),1)
SUITE ?= dense
endif
SUITE ?= smoke

TEST_PYTHON_DIR = $(CURDIR)/baseline
BUILD_DIR = $(SUITE)

ifeq ($(SUITE),smoke)
TOPLEVEL = tb
COCOTB_TEST_MODULES = test
HARNESS = baseline/tb.v
COMPILE_ARGS += -I$(SRC_DIR)
ifeq ($(GATES),yes)
BUILD_DIR = gl
COMPILE_ARGS += -DGL_TEST -DFUNCTIONAL -DUSE_POWER_PINS -DSIM -DUNIT_DELAY=\#1
GF180_MODELS = $(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/verilog
VERILOG_SOURCES += $(GF180_MODELS)/primitives.v $(GF180_MODELS)/gf180mcu_fd_sc_mcu7t5v0.v
# The Tiny Tapeout GDS workflow copies this netlist into the test directory.
VERILOG_SOURCES += $(CURDIR)/gate_level_netlist.v
else
BUILD_DIR = rtl
RTL_SOURCES = $(PROJECT_SOURCES)
endif
else ifeq ($(SUITE),dense)
TOPLEVEL = tb
COCOTB_TEST_MODULES = test_dense
HARNESS = baseline/tb.v
RTL_SOURCES = $(PROJECT_SOURCES)
# Disable the harness's automatic dump. Cocotb can still enable waves on replay.
COMPILE_ARGS += -DPHASE5_DENSE
WAVES ?= 0
else ifeq ($(SUITE),mac)
TOPLEVEL = mac_array
COCOTB_TEST_MODULES = test_mac
RTL_SOURCES = baseline/mac_pe.v baseline/mac_array.v
else ifeq ($(SUITE),operands)
TOPLEVEL = tb_operands
COCOTB_TEST_MODULES = test_operands
HARNESS = baseline/tb_operands.v
RTL_SOURCES = $(addprefix baseline/,controller.v activation_buffer.v weight_buffer.v)
else ifeq ($(SUITE),controller)
TOPLEVEL = tb_controller
COCOTB_TEST_MODULES = test_controller
HARNESS = baseline/tb_controller.v
RTL_SOURCES = $(addprefix baseline/,$(BASELINE_RTL))
else ifeq ($(SUITE),option-a)
TOPLEVEL = tb_option_a
COCOTB_TEST_MODULES = test_option_a
TEST_PYTHON_DIR = $(CURDIR)/option_a
HARNESS = option_a/tb_option_a.v
ifeq ($(GATES),yes)
COCOTB_TEST_MODULES = test_gate_a
COMPILE_ARGS += -DGL_TEST -DFUNCTIONAL -DUSE_POWER_PINS -DSIM -DUNIT_DELAY=\#1
GF180_MODELS = $(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/verilog
VERILOG_SOURCES += $(GF180_MODELS)/primitives.v $(GF180_MODELS)/gf180mcu_fd_sc_mcu7t5v0.v
VERILOG_SOURCES += $(CURDIR)/gate_level_netlist.v
BUILD_DIR = option_a_gl
else
RTL_SOURCES = $(addprefix option_a/,project_a.v controller_a.v activation_buffer_a.v mac_pe_a.v mac_array_a.v)
RTL_SOURCES += baseline/weight_buffer.v
BUILD_DIR = option_a
endif
else
$(error Unknown simulation suite '$(SUITE)')
endif

# Cocotb exports SIM_BUILD to sub-makes. Select it again for the child suite.
SIM_BUILD = sim_build/$(BUILD_DIR)
ifneq ($(SUITE),smoke)
COCOTB_RESULTS_FILE ?= $(SIM_BUILD)/results.xml
endif

VERILOG_SOURCES += $(addprefix $(SRC_DIR)/,$(RTL_SOURCES)) $(addprefix $(CURDIR)/,$(HARNESS))
export PYTHONPATH := $(TEST_PYTHON_DIR):$(CURDIR):$(PYTHONPATH)
include $(shell cocotb-config --makefiles)/Makefile.sim

RTL_SUITES = smoke mac operands controller dense option-a
.PHONY: test-all $(RTL_SUITES)
test-all: $(RTL_SUITES)

$(RTL_SUITES):
	$(MAKE) sim SUITE=$@ GATES=no

# Keep the old target names for commands recorded in the verification reports.
.PHONY: phase1-mac phase2-operands phase3-controller phase5-dense phase7-option-a
phase1-mac: mac
phase2-operands: operands
phase3-controller: controller
phase5-dense: dense
phase7-option-a: option-a
