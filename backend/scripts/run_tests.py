"""Ejecuta las pruebas de cada microservicio por separado.

Cada servicio tiene su propia configuración y base de datos, por lo que sus
pruebas se ejecutan en procesos independientes:

    python scripts/run_tests.py
"""
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]

SUITES = [
    BACKEND / "gateway",
    BACKEND / "services" / "auth",
    BACKEND / "services" / "clients",
    BACKEND / "services" / "inventory",
    BACKEND / "services" / "orders",
    BACKEND / "services" / "payments",
    BACKEND / "services" / "graphql",
]

failed = []

for suite in SUITES:
    print(f"\n===== {suite.name} =====", flush=True)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"],
        cwd=suite,
    )
    if result.returncode != 0:
        failed.append(suite.name)

print("\n" + "=" * 40)
if failed:
    print("FALLARON:", ", ".join(failed))
    sys.exit(1)
print("Todas las suites aprobadas.")
