# Architecture

Pipeline: validation -> features -> rules + ML + graph/device/velocity -> score fusion -> decision -> alert -> case -> persistence/reporting.

Each subsystem is an independent module with a small interface, so rules, models, or stores can be swapped without touching the pipeline. State (history, graph, velocity, devices) updates only after scoring, so a transaction never matches itself.
