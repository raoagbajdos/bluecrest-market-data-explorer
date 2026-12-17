# Structured data release boundary

`data_release.py` loads the bundled versioned policy and computes its canonical
SHA-256 digest. The caller must apply it before SDK dispatch, persistence or export.
Only explicitly recognised structured fields and finite string domains survive.
Unknown labels, annotations, images, error messages, event messages and log prose
are omitted. Raw questions become finite intents. This deliberately sacrifices
unapproved diagnostic detail rather than asking a model to classify its own input.

Worked example: `{ready: 1, message: 'private order'}` becomes `{ready: 1}`.
A transformed envelope preserves a validated source evidence hash separately and
computes a new identity over transformed content. It never represents edited bytes
as the original observation. Unknown/nonfinite/oversized structures fail with fixed
reason codes. Secret-pattern detection is supplemental; finite domains provide the
primary protection. This is distinct from permission checking and does not prove
prompt-injection immunity or enterprise data classification.

Synthetic fixtures may test rejection, but arbitrary synthetic log prose is not
implicitly approved. No free-text log extraction rule is currently enabled.
