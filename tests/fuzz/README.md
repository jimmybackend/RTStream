# Fuzzing

La prioridad de fuzzing en RTStream debe estar en el parser del header y en la lógica de reensamblado.

Objetivos:

- rechazar `magic` inválido;
- rechazar tamaños incorrectos;
- rechazar fragmentación inconsistente;
- evitar crashes por enteros inválidos;
- evitar consumo excesivo de memoria;
- evitar estados imposibles por headers malformados.

Recomendación:
- comenzar con fuzzing del core en Rust;
- usar corpus inicial derivado de `tests/fixtures/`.
