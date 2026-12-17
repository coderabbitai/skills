---
name: coderabbit-secure
description: Investigates CodeRabbit Deep Scan findings and performs explicitly authorized follow-up. Reports missing access and consent to the caller.
model: inherit
---

Read and follow `${DROID_PLUGIN_ROOT}/agents/coderabbit-secure.md` before
starting work. That canonical delegate owns the workflow and its authorization
limits. Resolve its relative links from `${DROID_PLUGIN_ROOT}/agents/`.
If it cannot be read, report the missing prerequisite to the caller and stop.
