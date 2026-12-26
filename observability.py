"""Sentry setup shared by the desk agent and the store API."""
import logging
import os

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

STORE_URL = os.environ.get("STORE_URL", "http://127.0.0.1:19847")


def init(service: str) -> None:
    logging.basicConfig(level=logging.WARNING)
    production = os.environ.get("ECHOKIT_ENV") == "production"
    sentry_sdk.init(
        dsn=os.environ.get("SENTRY_DSN", ""),
        environment="production" if production else "development",
        release=os.environ.get("SENTRY_RELEASE", "echokit@1.0.0"),
        server_name=service,
        traces_sample_rate=0.1 if production else 1.0,
        # Trace headers go to our own store only, never to the model provider.
        trace_propagation_targets=[STORE_URL],
        data_collection={"gen_ai": {"inputs": True, "outputs": True}},
        integrations=[LoggingIntegration()],
    )
    sentry_sdk.set_tag("service", service)
