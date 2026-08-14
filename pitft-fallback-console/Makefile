SHELL := /bin/bash

PROJECT := pitft-fallback-console
VERSION := 0.2.0
REPO_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
VENV := $(REPO_ROOT)/.venv
PYTHON := $(VENV)/bin/python
RUN_USER ?= $(shell id -un)

.DEFAULT_GOAL := help
.NOTPARALLEL: install deploy update

.PHONY: help preflight bootstrap venv install deploy update usb-gadget start stop restart status logs \
	test lint diagnose release clean uninstall

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*## "; printf "\n%s %s\n\n", "$(PROJECT)", "$(VERSION)"} /^[a-zA-Z_-]+:.*## / {printf "  %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

preflight: ## Validate the base OS and selected service user
	@$(REPO_ROOT)/scripts/preflight.sh $(RUN_USER)

bootstrap: ## Install Raspberry Pi OS packages (uses sudo)
	@$(REPO_ROOT)/scripts/bootstrap.sh

venv: ## Create/update the local Python virtual environment
	@test -d $(VENV) || python3 -m venv --system-site-packages $(VENV)
	@$(PYTHON) -m pip install --upgrade pip setuptools wheel
	@$(PYTHON) -m pip install --editable $(REPO_ROOT)

install: preflight bootstrap venv test ## Provision all runtime dependencies and start at boot
	@sudo $(REPO_ROOT)/scripts/install.sh --repo $(REPO_ROOT) --user $(RUN_USER)

deploy: venv test ## Reinstall units from the current checkout and restart
	@sudo $(REPO_ROOT)/scripts/install.sh --repo $(REPO_ROOT) --user $(RUN_USER) --preserve-config

update: ## Fast-forward from Git, update dependencies, deploy, and restart
	@$(REPO_ROOT)/scripts/update.sh $(RUN_USER)

usb-gadget: ## Configure USB Ethernet/SSH on the Pi Zero OTG data port
	@sudo $(REPO_ROOT)/scripts/configure-usb-gadget.sh

start: ## Start the network and display services
	@sudo systemctl start pitft-network.service pitft-display.service

stop: ## Stop the display and network services
	@sudo systemctl stop pitft-display.service pitft-network.service

restart: ## Restart both services
	@sudo systemctl restart pitft-network.service pitft-display.service

status: ## Show service status
	@systemctl status pitft-network.service pitft-display.service --no-pager

logs: ## Follow both service journals
	@journalctl -u pitft-network.service -u pitft-display.service -f

test: ## Run unit tests without display hardware
	@PYTHONPATH=$(REPO_ROOT)/src python3 -m unittest discover -s $(REPO_ROOT)/tests -v

lint: ## Compile every Python module to catch syntax errors
	@PYTHONPATH=$(REPO_ROOT)/src python3 -m compileall -q $(REPO_ROOT)/src $(REPO_ROOT)/tests $(REPO_ROOT)/host

diagnose: ## Print hardware, NetworkManager, service, and config diagnostics
	@$(PYTHON) -m pitft_console.diagnostics

release: clean ## Build a source ZIP containing one project-root directory
	@mkdir -p $(REPO_ROOT)/dist
	@cd $(REPO_ROOT)/.. && zip -qr $(REPO_ROOT)/dist/$(PROJECT)-$(VERSION).zip $(PROJECT) \
		-x '$(PROJECT)/.git/*' '$(PROJECT)/.venv/*' '$(PROJECT)/dist/*' \
		'$(PROJECT)/**/__pycache__/*' '$(PROJECT)/**/*.pyc'
	@echo "Created $(REPO_ROOT)/dist/$(PROJECT)-$(VERSION).zip"

clean: ## Remove generated caches and release archives
	@find $(REPO_ROOT) -type d -name __pycache__ -prune -exec rm -r {} + 2>/dev/null || true
	@find $(REPO_ROOT) -type f -name '*.pyc' -delete
	@rm -f $(REPO_ROOT)/dist/*.zip

uninstall: ## Disable services and remove installed units/configuration
	@sudo $(REPO_ROOT)/scripts/uninstall.sh
