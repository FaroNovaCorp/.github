---
title: Revisión /revisar-cambio — huella del obligatorio sin versiones de acciones
repo: .github
seccion: revisiones
generado: false
---

# Revisión /revisar-cambio — 2026-12-10

**Repo:** FaroNovaCorp/.github
**Branch:** feat/tarea-b3p1 (commit 71dea3c sobre main 51f9d12)
**Tarea:** TSK-20261208T191632-b3p1
**Nivel propuesto por el router:** 3 (CI/CD: `.github/workflows/**`)
**Nivel aplicado:** 2 con Seguridad forzada (`s`), fijado por el encargo de la maestra
**Acción tomada:** inline N2
**Revisores:** Seguridad gpt-6.1-sol · xhigh · nivel alto; Calidad gpt-6.1-sol · high · nivel medio (Codex, sin fallback)

## Contexto detectado

- Archivos: 2 (`.github/workflows/owner-gate-infra-cuenta.yml`, `.github/tests/test_owner_gate_deriva.py`)
- LOC: 196
- Cambio: el paso «Deriva» del obligatorio de infra-cuenta reduce cada `uses: owner/repo@<ref>` a `owner/repo@` en la huella que manda; la huella con versiones solo avisa.

## Scoring

- score_tamaño = 2 (196 LOC)
- score_dominio = 3 (CI/CD)
- score_scope = 1 (2 archivos)
- cap por dominio = — (sin cap)
- Regex de contenido: sin match

## Hallazgos

| Revisor | Dominio | Veredicto | Críticos | Altos | Medios |
|---|---|---|---|---|---|
| Externo-1 | Seguridad | APROBADO | 0 | 0 | 0 |
| Externo-2 | Calidad | CAMBIOS NECESARIOS | 0 | 0 | 1 |

- MEDIO (Calidad), `test_owner_gate_deriva.py`: no pasaba `ruff format --check`. F×G = 10 × 1 = 10. Corregido (`ruff format`).

Seguridad, preguntas contestadas con evidencia:
- Ningún camino altera el gate o lo copiado sin cambiar la huella que manda: inputs, condiciones, scripts y `continue-on-error` siguen dando rojo.
- La reducción solo toca las dos líneas `uses:` reales del `owner-gate.yml` de main.
- El ref descartado elige la implementación de la acción en infra-cuenta, no en el obligatorio, que corre sus propios refs.
- Sin fail-open: archivo ausente, UTF-8 inválido, Python ausente, constantes ausentes y entrada truncada salen con código distinto de cero.
- Perder el seguimiento de versiones es aceptable: cada cambio de ref deja un aviso.

Para tarea: ninguno.

## Verificación de la sesión

- `python3 -m unittest discover -s .github/tests -p 'test_*.py'`: 131 OK (18 nuevos).
- Paso real contra el `owner-gate.yml` de main de infra-cuenta (API, 10-dic): verde, sin aviso; huellas `b2260846…` (sin versiones) y `7f07a177…` (con versiones, la de .github#33).
- Caso #651: el archivo de antes (`configure-aws-credentials@v6.3.0`, padre del merge `8c3b354c`) da la misma huella sin versiones: verde con aviso.
- `actionlint`: sin hallazgos.

## Siguiente paso

Ninguno: revisión cerrada inline.
