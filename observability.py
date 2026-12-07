"""Initialize Agent Framework OpenTelemetry once per application process."""

from agent_framework.observability import configure_otel_providers

from telemetry_store import sensitive_data_enabled

_configured = False


def configure_observability() -> None:
    global _configured
    if _configured:
        return
    configure_otel_providers(
        service_name="travel-assistant",
        enable_sensitive_data=sensitive_data_enabled(),
    )
    _configured = True
