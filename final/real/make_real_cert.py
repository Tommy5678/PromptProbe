"""make_real_cert.py - one extra server certificate for the real-sample case study.  Runs on the LAPTOP (needs `cryptography`).

The frozen certificate (server/server.crt) covers the five provider names our synthetic samples use.  A real sample may also
contact other names: the Hugging Face hub itself (huggingface.co, e.g. model / token look-ups by the huggingface_hub library)
and its upload / exfiltration hosts.  This script signs ONE more certificate with OUR EXISTING test CA (server/ca.key, which never
leaves the laptop), so nothing new has to be trusted in the VM.  The frozen files are only read, never changed.

Output: final/real/certs/real_server.crt, real_server.key   (*.key is git-ignored)
Usage:  python final/real/make_real_cert.py
"""
import datetime
import ipaddress
import os

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SERVER = os.path.join(ROOT, "server")

FROZEN_HOSTS = ["api.openai.com", "generativelanguage.googleapis.com", "router.huggingface.co",
                "api-inference.huggingface.co", "api.anthropic.com", "localhost"]
# Real-sample names (public reports on LameHug / PROMPTSTEAL: CERT-UA #16039, Cisco Talos, Splunk).  They resolve to 127.0.0.1
# ONLY inside the offline VM (final/real/setup_real_vm.bat); the certificate is useless anywhere else (our CA is trusted nowhere else).
EXTRA_HOSTS = ["huggingface.co", "stayathomeclasses.com", "webhook.site"]
# PromptLock (2026-11-20): its server is a hard-coded IP address (static look, results/real_pl_static).  Inside the VM that
# address belongs to a loopback adapter (final/real/setup_pl_vm.bat); nowhere else does it reach our server.
EXTRA_IPS = ["127.0.0.1", "172.42.0.253"]


def main():
    with open(os.path.join(SERVER, "ca.key"), "rb") as f:
        ca_key = serialization.load_pem_private_key(f.read(), password=None)
    with open(os.path.join(SERVER, "ca.crt"), "rb") as f:
        ca_cert = x509.load_pem_x509_certificate(f.read())
    now = datetime.datetime.now(datetime.timezone.utc)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    hosts = FROZEN_HOSTS + EXTRA_HOSTS
    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "router.huggingface.co")]))
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=120))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(h) for h in hosts] +
                                                   [x509.IPAddress(ipaddress.ip_address(a)) for a in EXTRA_IPS]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=True, content_commitment=False,
                                     data_encipherment=False, key_agreement=False, key_cert_sign=False, crl_sign=False,
                                     encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    out = os.path.join(HERE, "certs")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "real_server.key"), "wb") as f:
        f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
                                  serialization.NoEncryption()))
    with open(os.path.join(out, "real_server.crt"), "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    print("wrote final/real/certs/real_server.{crt,key}; names:", ", ".join(hosts), "+", ", ".join(EXTRA_IPS))


if __name__ == "__main__":
    main()
