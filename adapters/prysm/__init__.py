__all__ = ["PrysmAnalysisAdapter"]


def __getattr__(name: str):
    if name == "PrysmAnalysisAdapter":
        from adapters.prysm.adapter import PrysmAnalysisAdapter

        return PrysmAnalysisAdapter
    raise AttributeError(name)
