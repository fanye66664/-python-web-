from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_DIR = PROJECT_ROOT / "archive"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"

OUTPUT_SUBDIRS = {
    "cleaned": "cleaned",
    "charts": "charts",
    "reports": "reports",
    "logs": "logs",
}

DATASET_SPECS = {
    "zscaler_proxy.csv": {
        "logical_name": "web_access_proxy_log",
        "description": "Core web access proxy log",
        "time_columns": ["timestamp"],
    },
    "cisco_umbrella_dns.csv": {
        "logical_name": "web_dns_query_log",
        "description": "Web DNS query log",
        "time_columns": ["timestamp"],
    },
    "aws_cloudtrail.csv": {
        "logical_name": "web_cloud_api_audit_log",
        "description": "Cloud API audit log",
        "time_columns": ["event_time"],
    },
    "okta_system_log.csv": {
        "logical_name": "web_identity_auth_log",
        "description": "Web identity authentication log",
        "time_columns": ["published"],
    },
    "proofpoint_email.csv": {
        "logical_name": "web_email_url_security_log",
        "description": "Email URL security log",
        "time_columns": ["time"],
    },
    "crowdstrike_network.csv": {
        "logical_name": "web_endpoint_network_log",
        "description": "Endpoint network connection log",
        "time_columns": ["timestamp"],
    },
    "crowdstrike_process.csv": {
        "logical_name": "web_endpoint_process_log",
        "description": "Endpoint process behavior log",
        "time_columns": ["process_start_time", "process_end_time"],
    },
    "crowdstrike_registry.csv": {
        "logical_name": "web_endpoint_registry_log",
        "description": "Endpoint registry change log",
        "time_columns": ["timestamp"],
    },
}

CORE_DATASET = "web_access_proxy_log"

CORE_NUMERIC_COLUMNS = [
    "requestsize",
    "responsesize",
    "bytesin",
    "bytesout",
    "duration",
    "responsecode",
]

MODEL_FEATURE_COLUMNS = [
    "requestsize",
    "responsesize",
    "duration",
    "total_bytes",
    "event_hour",
    "user_freq",
    "clientip_freq",
    "hostname_freq",
]

TOP_N = 12
RANDOM_STATE = 42

