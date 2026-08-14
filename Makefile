SHELL := /bin/bash

PROJECT_DIR := pitft-fallback-console
RUN_USER ?= $(shell id -un)
TARGETS := help preflight bootstrap venv install deploy update usb-gadget start stop restart \
	status logs test lint diagnose release clean uninstall

.DEFAULT_GOAL := help
.PHONY: $(TARGETS)

$(TARGETS):
	@$(MAKE) -C $(PROJECT_DIR) $@ RUN_USER="$(RUN_USER)"
