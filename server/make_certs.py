"""
make_certs.py - creates our own tiny certificate authority (CA) and one server
certificate for the fake LLM server.  Runs on the LAPTOP (needs the
`cryptography` package, which Anaconda already has).

Why do we need this?
  The samples talk HTTPS to e.g. api.openai.com.  Inside the VM we redirect
  that name to 127.0.0.1 (hosts file), where fake_llm.py listens.  The
  sample's TLS library (WinINet / WinHTTP) will only accept our server if
    1. the server certificate names the host it asked for (SAN list), and
    2. the certificate was signed by a CA that Windows trusts.
  So we make our own CA, sign the server certificate with it, and install
  ONLY the CA certificate (ca.crt) into the VM's trusted Root store
  (setup_vm.bat).  Nothing is installed on the laptop.

Output (in the same folder as this script):
  ca.crt      our CA certificate          -> copied into the VM and trusted there
  ca.key      our CA private key          -> stays on the laptop, never in git
  server.crt  certificate for all provider host names, signed by our CA
  server.key  its private key             -> copied into the VM (fake server needs it)

Deliberately NO CRL / OCSP (revocation) extensions: the VM is offline, and a
revocation URL that cannot be reached would make WinINet reject the cert.

Usage:  python server/make_certs.py
"""
import datetime
import ipaddress
import os

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

HERE = os.path.dirname(os.path.abspath(__file__))

# Every LLM provider host name a sample might contact.
HOSTNAMES = [
    "api.openai.com",
    "generativelanguage.googleapis.com",
    "router.huggingface.co",
    "api-inference.huggingface.co",
    "api.anthropic.com",
    "localhost",
]


def new_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def save(path, data):
    with open(path, "wb") as f:
        f.write(data)
    print("wrote", os.path.relpath(path))


def pem_key(key):
    return key.private_bytes(serialization.Encoding.PEM,
                             serialization.PrivateFormat.TraditionalOpenSSL,
                             serialization.NoEncryption())


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    start = now - datetime.timedelta(days=1)          # tolerate small clock differences in the VM

    # ---- 1. the CA ----
    ca_key = new_key()
    ca_name = x509.Name([
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PromptProbe Test CA (CS6747, VM only)"),
        x509.NameAttribute(NameOID.COMMON_NAME, "PromptProbe Test Root CA"),
    ])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)                          # self-signed
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start)
        .not_valid_after(now + datetime.timedelta(days=3 * 365))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=True, crl_sign=True,
                                     content_commitment=False, key_encipherment=False,
                                     data_encipherment=False, key_agreement=False,
                                     encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    # ---- 2. the server certificate (one cert for all host names) ----
    srv_key = new_key()
    sans = [x509.DNSName(h) for h in HOSTNAMES] + [x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
    srv_cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "api.openai.com")]))
        .issuer_name(ca_name)
        .public_key(srv_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start)
        .not_valid_after(now + datetime.timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName(sans), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=True,
                                     content_commitment=False, data_encipherment=False,
                                     key_agreement=False, key_cert_sign=False, crl_sign=False,
                                     encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(srv_key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    save(os.path.join(HERE, "ca.key"), pem_key(ca_key))
    save(os.path.join(HERE, "ca.crt"), ca_cert.public_bytes(serialization.Encoding.PEM))
    save(os.path.join(HERE, "server.key"), pem_key(srv_key))
    save(os.path.join(HERE, "server.crt"), srv_cert.public_bytes(serialization.Encoding.PEM))
    print("server certificate covers:", ", ".join(HOSTNAMES), "+ 127.0.0.1")


if __name__ == "__main__":
    main()
