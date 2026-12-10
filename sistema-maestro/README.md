# Academia Play — Sistema Maestro v4.3

**Fuente normativa vigente de Academia Play.** Verificar el HEAD de `curriculum/mm110` para UNI y el HEAD de la rama coordinadora para las dependencias STEM de `c2melendez/Academia_Play`.

## Lectura obligatoria para un agente

1. [CONSTITUCION.md](CONSTITUCION.md): orden canónico de lectura y principios.
2. [RUNBOOK.md](RUNBOOK.md): procedimientos de ejecución.
3. [GATES.md](GATES.md): catálogo de validación.
4. [schemas/](schemas/): contratos estructurales.
5. [PROMPT_MAESTRO.md](PROMPT_MAESTRO.md): activación del ejecutor.
6. [AGENTS.md](AGENTS.md): instrucciones de reanudación.
7. [../continuity.json](../continuity.json): estado observado (checkpoint).
8. [../infra/](../infra/): infraestructura y manifiesto activo.

## Estructura

- `schemas/`: JSON Schema Draft 2020-12 de manifiestos, progreso, gates, continuidad y eventos.
- `scripts/build_contracts.py`: genera los esquemas canónicos (verificar diferencias antes de publicar).
- `scripts/validate_academia_play.py`: validación estructural e integridad referencial.
- `tests/test_contracts.py`: pruebas positivas y negativas.
- `examples/`: datos sintéticos; NO representan sílabos reales de la UNAH.
- `docs/`: contexto y estrategia; `archive/` conserva solo antecedentes históricos.

## Pruebas

```sh
python -m pip install -r sistema-maestro/requirements-dev.txt
python -m unittest discover -s sistema-maestro/tests -v
python sistema-maestro/scripts/validate_academia_play.py sistema-maestro/examples/manifest.json
python sistema-maestro/scripts/validate_academia_play.py sistema-maestro/examples/progress.json --kind progress
python sistema-maestro/scripts/validate_academia_play.py sistema-maestro/examples/gate.json --kind gate
```

La aprobación estructural no demuestra exactitud de un motor científico, resultados de aprendizaje, validez académica ni despliegue.

## Prioridad pedagógica UNI
Consultar [arquitectura de fundamentos](docs/ARQUITECTURA_PEDAGOGICA_FUNDACIONAL_v4_2.md) y [registro de evidencia](docs/EVIDENCE_REGISTER.md). Primero sílabo y fundamentos, luego experiencia interactiva vertical; los controles técnicos se mantienen proporcionales y no sustituyen el producto.

## Currículo reconstruido v4.3
Consultar [protocolo de reconstrucción](docs/RECONSTRUCCION_CURRICULAR_v4_3.md), [schema del expediente](schemas/reconstructed_curriculum.schema.json) y [validador](scripts/validate_reconstructed_curriculum.py). Mantener los manifiestos v4.1 existentes sin convertir fuentes inferidas en oficiales.
