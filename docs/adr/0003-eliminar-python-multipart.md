# ADR-0003: Eliminar la dependencia python-multipart (sin uso y con CVE altas)

- **Estado:** aceptada
- **Fecha:** 2026-12-13
- **Decisores:** responsable de calidad de citas-api (autor), revisor asignado (code owner)

## Contexto
Al activar G1 (Paso I.3), el job «G1 · SCA (Trivy)» bloqueó el PR de los gates (#27): Trivy 0.76.2
encontró cuatro vulnerabilidades altas con corrección disponible en `python-multipart==0.0.17`,
la más antigua de 2024 (CVE-2024-53981, denegación de servicio al procesar cuerpos multipart).
La lista completa sale en la evidencia E13a. Dependabot (activado en el Paso A.6) detectó lo
mismo y abrió el PR #5, que sube la versión a 0.0.31.

Antes de decidir comprobamos si el código la usa:

- `grep -rn "multipart\|Form(\|UploadFile" src/`: ningún resultado. citas-api solo recibe JSON.
- `git log -- requirements.in`: entró en el commit `af6ec61` «wip justificantes» (febrero de
  2026), para una subida de justificantes médicos que se aplazó y nunca se escribió.
- `pip show python-multipart`: `Required-by:` vacío. Ningún otro paquete depende de ella.
  FastAPI solo la importa si una ruta declara `Form` o `UploadFile`.

## Opciones consideradas
1. **Actualizarla** a 0.0.31 (fusionar el PR #5 de Dependabot).
2. **Eliminarla** de `requirements.in` y regenerar el lockfile con `pip-compile`.
3. **Aceptar el riesgo** y documentarlo (VEX «not affected: vulnerable code not in execute path»),
   con una excepción en Trivy (`.trivyignore`).

## Decisión
Elegimos la opción 2. Una dependencia que no se usa solo aporta superficie de ataque y trabajo
de mantenimiento: con la opción 1 seguiríamos recibiendo sus CVE futuras y actualizándola sin
ningún beneficio. La opción 3 deja una excepción permanente en G1 para un paquete que no
necesitamos, y una excepción en un gate es justo lo que el plan de ACS (§7) quiere evitar.

El PR #5 de Dependabot se cierra sin fusionar, con un comentario que enlaza esta ADR.

## Consecuencias
- Positivas: G1 vuelve a verde sin excepciones; el lockfile tiene un paquete menos; las alertas
  de Dependabot se cierran solas porque la dependencia ya no está en `requirements.txt`.
- Negativas (lo que aceptamos pagar): si algún día se retoma la subida de justificantes, habrá que
  volver a añadir la dependencia (en una versión corregida) en el PR de esa funcionalidad, con su
  justificación en la plantilla del PR.
- Cómo sabremos si nos equivocamos: si una ruta nueva usa `Form` o `UploadFile` y falla al
  arrancar («Form data requires python-multipart»), las pruebas de caracterización o unitarias
  de G1 lo detectarán antes de fusionar. Indicador: ningún fallo de este tipo en G1 hasta el Lab 5.
