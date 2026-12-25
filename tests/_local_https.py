"""Run an adapter in a child process with all HTTPS traffic served locally."""

import os
import ssl
import subprocess
import sys

from tests._scripted_http import scripted_server


def run_local(tmp_path, host, replies, code):
    """Trust the temporary server certificate only in the child process."""
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", key, "-out", cert, "-days", "1", "-subj", f"/CN={host}",
            "-addext", f"subjectAltName=DNS:{host}",
        ],
        check=True,
        capture_output=True,
    )
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    with scripted_server(replies, tls=context) as server:
        env = dict(os.environ, SSL_CERT_FILE=str(cert), NO_PROXY="", no_proxy="")
        env["https_proxy"] = env["HTTPS_PROXY"] = server["url"]
        result = subprocess.run(
            [sys.executable, "-c", code, str(tmp_path)],
            env=env, text=True, stdout=subprocess.PIPE, timeout=30, check=True,
        )
    return result.stdout.strip(), server["hits"]
