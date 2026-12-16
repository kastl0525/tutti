# Tutti PocketBook app (C99)
#
#   make            cross-build build/tutti.app with PocketBook SDK_481
#   make test       build and run all host unit tests (host gcc + Unity)
#   make sdk        fetch SDK_481 into app/.sdk (sparse clone, pinned commit)
#   make clean
#
# SDK=<path to SDK_481> overrides the toolchain location. Default: app/.sdk/SDK_481
# if present, else ~/pocketbook-sdk/SDK_481. The SDK compilers are static i386
# binaries and run on any x86_64 Linux (incl. WSL and GitHub runners).
#
# Only sources in CORE_SRC are host-tested; they must not include inkview.h,
# socket or libcurl headers. DEVICE_SRC is everything that touches the device.

APP_DIR := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))

SDK     ?= $(firstword $(wildcard $(APP_DIR)/.sdk/SDK_481) $(HOME)/pocketbook-sdk/SDK_481)
ifeq ($(origin CC),default)
CC      := $(SDK)/bin/arm-obreey-linux-gnueabi-gcc
endif
SYSROOT := $(SDK)/arm-obreey-linux-gnueabi/sysroot
HOST_CC ?= gcc

VERSION := $(shell cat $(APP_DIR)/../VERSION 2>/dev/null || echo 0.0.0-unknown)

WARN    := -Wall -Wextra -Werror
COMMON  := -std=c99 -D_GNU_SOURCE -DTUTTI_VERSION=\"$(VERSION)\" \
           -I$(APP_DIR)/include -I$(APP_DIR)/vendor/cjson -MMD -MP
# Vendored code is compiled without -Werror so a newer compiler cannot break it.
VENDOR_FLAGS := -std=c99 -D_GNU_SOURCE -Wall

# Host tests run with sanitizers when the compiler supports them (SAN= to disable).
SAN     ?= -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer

CORE_SRC := layout.c device.c config.c catalog.c manifest.c sha256.c \
            sync_plan.c sync.c api_status.c discovery_proto.c flow.c nav.c \
            image_cache.c util.c
DEVICE_SRC := main.c ui.c device_detect.c api_client.c discovery_net.c \
              views/books.c views/marches.c views/score.c views/settings.c \
              views/numpad.c views/instrument.c views/sync.c
CORE_SRC   := $(filter $(patsubst $(APP_DIR)/src/%,%,$(wildcard $(APP_DIR)/src/*.c)),$(CORE_SRC))
DEVICE_SRC := $(filter $(patsubst $(APP_DIR)/src/%,%,$(wildcard $(APP_DIR)/src/*.c $(APP_DIR)/src/views/*.c)),$(DEVICE_SRC))

BUILD    := $(APP_DIR)/build
HOST_OBJ := $(CORE_SRC:%.c=$(BUILD)/host/%.o)
ARM_OBJ  := $(CORE_SRC:%.c=$(BUILD)/arm/%.o) $(DEVICE_SRC:%.c=$(BUILD)/arm/%.o)

TESTS    := $(patsubst $(APP_DIR)/tests/%.c,%,$(wildcard $(APP_DIR)/tests/test_*.c))
TEST_BIN := $(TESTS:%=$(BUILD)/host/tests/%)

APP      := $(BUILD)/tutti.app

# V=1 shows full command lines
Q := $(if $(V),,@)

.PHONY: all test sdk clean
.SECONDARY:
all: $(APP)

# ---- cross build ---------------------------------------------------------
ARM_FLAGS := $(WARN) $(COMMON) -O2 -I$(SYSROOT)/usr/local/include
ARM_LIBS  := -L$(SYSROOT)/usr/local/lib -L$(SYSROOT)/usr/lib -linkview -lcurl -lm

$(APP): $(ARM_OBJ) $(BUILD)/arm/vendor/cJSON.o
	@echo "LD    $(notdir $@)"
	$(Q)$(CC) -o $@ $^ $(ARM_LIBS)
	$(Q)$(SDK)/bin/arm-obreey-linux-gnueabi-strip $@
	@ls -l $@

$(BUILD)/arm/%.o: $(APP_DIR)/src/%.c
	@mkdir -p $(dir $@)
	@echo "CC    arm/$*.c"
	$(Q)$(CC) $(ARM_FLAGS) -c $< -o $@

$(BUILD)/arm/vendor/cJSON.o: $(APP_DIR)/vendor/cjson/cJSON.c
	@mkdir -p $(dir $@)
	@echo "CC    arm/cJSON.c"
	$(Q)$(CC) $(VENDOR_FLAGS) -O2 -c $< -o $@

# ---- host tests ----------------------------------------------------------
HOST_FLAGS := $(WARN) $(COMMON) -g -O1 $(SAN) -I$(APP_DIR)/vendor/unity \
              -DFIXTURE_DIR=\"$(APP_DIR)/tests/fixtures\"
HOST_VENDOR := $(BUILD)/host/vendor/cJSON.o $(BUILD)/host/vendor/unity.o

test: $(TEST_BIN)
	@fail=0; for t in $(TEST_BIN); do $$t > $$t.log 2>&1 && grep -E "^[0-9]+ Tests" $$t.log | sed "s|^|$$(basename $$t): |" || { cat $$t.log; fail=1; }; done; \
	if [ $$fail -ne 0 ]; then echo "HOST TESTS FAILED"; exit 1; fi; echo "ALL HOST TESTS PASSED"

$(BUILD)/host/tests/%: $(APP_DIR)/tests/%.c $(HOST_OBJ) $(HOST_VENDOR)
	@mkdir -p $(dir $@)
	@echo "LD    host/$*"
	$(Q)$(HOST_CC) $(HOST_FLAGS) $< $(HOST_OBJ) $(HOST_VENDOR) -o $@ -lm

$(BUILD)/host/%.o: $(APP_DIR)/src/%.c
	@mkdir -p $(dir $@)
	@echo "CC    host/$*.c"
	$(Q)$(HOST_CC) $(HOST_FLAGS) -c $< -o $@

$(BUILD)/host/vendor/cJSON.o: $(APP_DIR)/vendor/cjson/cJSON.c
	@mkdir -p $(dir $@)
	$(Q)$(HOST_CC) $(VENDOR_FLAGS) -g $(SAN) -c $< -o $@

$(BUILD)/host/vendor/unity.o: $(APP_DIR)/vendor/unity/unity.c
	@mkdir -p $(dir $@)
	$(Q)$(HOST_CC) $(VENDOR_FLAGS) -g $(SAN) -c $< -o $@

# ---- misc ----------------------------------------------------------------
sdk:
	$(APP_DIR)/scripts/fetch_sdk.sh

clean:
	rm -rf $(BUILD)

-include $(shell find $(BUILD) -name '*.d' 2>/dev/null)
