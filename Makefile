PROFILE ?= auto
SERVICE ?= app
START ?= false

.PHONY: doctor demo-up demo-verify demo-access demo-down
doctor demo-up demo-verify demo-access demo-down:
	uv run --locked python scripts/demo.py $(@:demo-%=%) --profile "$(PROFILE)" $(if $(filter demo-access,$@),--service "$(SERVICE)" $(if $(filter true,$(START)),--start,),)

# Select one environment explicitly; never change the operator's global az/kube defaults.
AZURE_ENV ?= prod
.PHONY: azure-doctor azure-validate azure-check azure-plan azure-plan-down azure-provision azure-deploy azure-verify azure-access azure-down
azure-doctor azure-validate azure-check azure-plan azure-plan-down azure-provision azure-deploy azure-verify azure-access azure-down:
	uv run --locked python scripts/azure.py $(@:azure-%=%) --environment "$(AZURE_ENV)"

# Format deliberately: changing implementation bytes also changes agent release pins.
.PHONY: format format-check lint
format:
	uv run --locked black .

format-check:
	uv run --locked black --check .

# YAML linting validates ordinary YAML. Rendered Helm has a separate platform gate.
lint:
	uv run --locked ruff check .
	uv run --locked yamllint --strict .yamllint .github infra azure.yaml
