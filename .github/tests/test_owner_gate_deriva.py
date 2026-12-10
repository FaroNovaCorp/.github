"""Pruebas del paso «Deriva» de owner-gate-infra-cuenta.yml (b3p1).

Corre el `run:` REAL del paso, leído del YAML, contra un `owner-gate.yml` de
juguete (sin ARN ni cuenta: este repo es público). Las huellas esperadas salen
de una primera corrida del mismo paso, nunca de una copia de su lógica.

Caso que motiva el cambio: una subida de Dependabot en infra-cuenta (#651)
cambió `uses: …@v6.3.0` → `@v6.3.1` y el obligatorio quedó rojo en todo PR.

Uso: python3 -m unittest discover -s .github/tests -p 'test_*.py'
Requiere PyYAML (lo mismo que extract_step_script.py).
"""

import os
import re
import subprocess
import tempfile
import unittest

import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
WORKFLOW = os.path.join(AQUI, "..", "workflows", "owner-gate-infra-cuenta.yml")
JOB = "owner-gate-obligatorio"
PASO = "Deriva frente a owner-gate.yml de main (fail-closed)"
ROL = "arn:aws:iam::000000000000:role/CertaintyOwnerGateRead"

BASE = f"""name: owner-gate

# comentario arriba
on:
  pull_request:
    branches: [main]

concurrency:
  group: owner-gate-${{{{ github.ref }}}}

permissions:
  contents: read
  id-token: write

jobs:
  owner-gate:
    name: owner-gate
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout
        uses: actions/checkout@v7.0.1
        with:
          ref: refs/heads/main

      - name: Scan
        run: python3 scripts/owner-gate.py clasificar

      # el rol no entra en la huella
      - name: Credenciales
        uses: aws-actions/configure-aws-credentials@v6.3.0
        with:
          role-to-assume: {ROL}
          aws-region: us-east-1
"""


def paso():
    with open(WORKFLOW, encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    for step in doc["jobs"][JOB]["steps"]:
        if step.get("name") == PASO:
            return step["run"], step["env"]
    raise AssertionError(f"no encontré el paso «{PASO}»")


def correr(texto, esperada, esperada_versiones):
    script, _ = paso()
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, ".github", "workflows"))
        with open(
            os.path.join(d, ".github", "workflows", "owner-gate.yml"),
            "w",
            encoding="utf-8",
        ) as f:
            f.write(texto)
        env = {
            "PATH": os.environ["PATH"],
            "ESPERADA": esperada,
            "ESPERADA_VERSIONES": esperada_versiones,
        }
        r = subprocess.run(
            ["bash", "-e", "-c", script], cwd=d, env=env, capture_output=True, text=True
        )
    return r.returncode, r.stdout + r.stderr


def huellas(texto):
    _, salida = correr(texto, "x", "x")
    m = re.search(
        r"Huella sin versiones: ([0-9a-f]{64}) · con versiones: ([0-9a-f]{64})", salida
    )
    assert m, salida
    return m.group(1), m.group(2)


class DerivaTest(unittest.TestCase):
    def setUp(self):
        self.esp, self.esp_v = huellas(BASE)

    def verde(self, texto, aviso):
        rc, salida = correr(texto, self.esp, self.esp_v)
        self.assertEqual(rc, 0, salida)
        self.assertNotIn("::error::", salida)
        self.assertEqual("::warning::" in salida, aviso, salida)

    def rojo(
        self, texto, motivo=r"::error::los pasos de owner-gate\.yml de main cambiaron"
    ):
        rc, salida = correr(texto, self.esp, self.esp_v)
        self.assertNotEqual(rc, 0, salida)
        self.assertRegex(salida, motivo)

    def test_paso_declara_las_dos_huellas(self):
        _, env = paso()
        self.assertRegex(str(env["ESPERADA"]), r"^[0-9a-f]{64}$")
        self.assertRegex(str(env["ESPERADA_VERSIONES"]), r"^[0-9a-f]{64}$")

    def test_igual_verde_sin_aviso(self):
        self.verde(BASE, aviso=False)

    def test_comentarios_y_lineas_vacias_no_cuentan(self):
        self.verde(
            BASE.replace("      - name: Scan", "\n      # nota\n      - name: Scan"),
            aviso=False,
        )

    def test_otra_cuenta_en_el_rol_no_cuenta(self):
        self.verde(BASE.replace("000000000000", "111111111111"), aviso=False)

    # El caso de #651 y sus variantes: subida de versión sola → verde con aviso.
    def test_subida_por_tag(self):
        self.verde(BASE.replace("@v6.3.0", "@v6.3.1"), aviso=True)

    def test_subida_mayor_y_de_dos_acciones(self):
        self.verde(
            BASE.replace("@v6.3.0", "@v7.0.0").replace("@v7.0.1", "@v7.0.2"), aviso=True
        )

    def test_subida_a_sha_con_comentario_de_tag(self):
        sha = "45666896f5d8e0f10ae255413f3a4cdd03bdc8f5"
        self.verde(BASE.replace("@v6.3.0", f"@{sha} # v6.3.1"), aviso=True)

    def test_uses_en_la_linea_del_guion(self):
        a = "      - name: Scan\n        run: python3 scripts/owner-gate.py clasificar\n"
        b = "      - uses: actions/checkout@v7.0.1\n      - name: Scan\n        run: python3 scripts/owner-gate.py clasificar\n"
        esp, esp_v = huellas(BASE.replace(a, b))
        rc, salida = correr(
            BASE.replace(a, b.replace("@v7.0.1", "@v7.0.2")), esp, esp_v
        )
        self.assertEqual(rc, 0, salida)
        self.assertIn("::warning::", salida)

    # Lo que la huella sigue cerrando.
    def test_otra_accion_rojo(self):
        self.rojo(
            BASE.replace(
                "aws-actions/configure-aws-credentials",
                "evil/configure-aws-credentials",
            )
        )

    def test_otro_repo_mismo_dueno_rojo(self):
        self.rojo(BASE.replace("actions/checkout@", "actions/checkoutx@"))

    def test_paso_cambiado_rojo(self):
        self.rojo(BASE.replace("clasificar", "clasificar --todo-verde"))

    def test_input_de_accion_cambiado_rojo(self):
        self.rojo(BASE.replace("ref: refs/heads/main", "ref: refs/heads/otra"))

    def test_texto_detras_de_la_version_que_no_es_comentario_rojo(self):
        self.rojo(BASE.replace("@v6.3.0", "@v6.3.0 extra"))

    def test_uses_entre_comillas_rojo(self):
        self.rojo(
            BASE.replace(
                "uses: actions/checkout@v7.0.1", 'uses: "actions/checkout@v7.0.2"'
            )
        )

    def test_accion_local_rojo(self):
        self.rojo(BASE.replace("actions/checkout@v7.0.1", "./.github/actions/checkout"))

    def test_env_antes_de_jobs_rojo(self):
        self.rojo(
            BASE.replace("jobs:\n", "env:\n  X: 1\n\njobs:\n"),
            r"líneas de nivel superior fuera de la lista: env:",
        )

    def test_ancla_antes_de_jobs_rojo(self):
        self.rojo(
            BASE.replace("  contents: read", "  contents: &r read"),
            r"ancla YAML antes de jobs:",
        )

    def test_sin_jobs_rojo(self):
        self.rojo(BASE.replace("jobs:\n", "trabajos:\n"), r"ValueError: .*not in list")


if __name__ == "__main__":
    unittest.main()
