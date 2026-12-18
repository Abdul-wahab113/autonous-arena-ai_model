"""Conversion used only by the local simulated provider."""

def provider_seconds(milliseconds: int) -> float:
    """Convert a provider's millisecond delay to seconds."""
    return milliseconds / 1000
