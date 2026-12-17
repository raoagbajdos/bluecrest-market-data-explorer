PROFILE ?= auto
SERVICE ?= app
START ?= false

.PHONY: doctor demo-up demo-verify demo-access demo-down
doctor demo-up demo-verify demo-access demo-down:
	uv run --locked python scripts/demo.py $(@:demo-%=%) --profile "$(PROFILE)" $(if $(filter demo-access,$@),--service "$(SERVICE)" $(if $(filter true,$(START)),--start,),)

.PHONY: azure-doctor azure-validate azure-check azure-deploy azure-verify azure-down
azure-doctor azure-validate azure-check azure-deploy azure-verify azure-down:
	uv run --locked python scripts/azure.py $(@:azure-%=%)
