# ADR-0001: Refactorizar citas-api a puertos y adaptadores (arquitectura hexagonal)

- **Estado:** aceptada
- **Fecha:** 2026-12-03
- **Decisores:** responsable de calidad de citas-api (autor), revisor asignado (code owner)

## Contexto
El diagnóstico de la Parte C (evidencias E4 y E5) muestra que el problema de `citas-api` no es su
tamaño, sino cómo está construido:

- **Una sola clase lo hace todo.** `ServicioCitas` valida, persiste en PostgreSQL, elige
  profesional, envía el SMS y decide los códigos HTTP. `reservar` tiene una complejidad
  ciclomática V(G) = 13 (Ruff C901), y hacen falta al menos 13 casos para recorrer sus caminos.
- **Es el hotspot del repositorio.** `servicio_citas.py` cambió en 10 de los 15 commits. Con una
  V(G) total de 24, su puntuación de hotspot (cambios × V(G)) es 240, 16 veces la de `main.py` (15).
- **Bus factor 1.** El 80 % de sus cambios (8 de 10) son de la misma persona, que deja la empresa.
- **No se puede probar sin todo el mundo real alrededor.** La clase crea su propio motor de
  base de datos (`create_engine`), su cliente SMTP (`smtplib.SMTP`) y lee `datetime.now()`. El
  mapa de componentes de la Parte B tiene tres flechas hacia fuera de Python. Consecuencia
  medida: la regla de cancelación con 24 h de antelación no se pudo caracterizar de forma
  determinista (Paso E.4).
- La deuda que mide SonarQube (89 min, ratio 0,7 %, calificación A; `servicio_citas.py` solo
  8 min, 0,1 %) **no refleja** este miedo a tocar el código: el modelo SQALE cuenta code smells
  locales, no dependencias, capacidad para ser probado ni historial (bitácora, C.4). SonarQube sí
  marca la seguridad con una E por la inyección SQL (`S3649`, blocker).

Contamos con una red de seguridad: 40 pruebas de caracterización que fijan el comportamiento
observable (respuestas HTTP y SMS) contra PostgreSQL y Mailpit reales (E6).

## Opciones consideradas
1. **Puertos y adaptadores** (hexagonal): dominio puro con reglas y errores de negocio; casos de
   uso que reciben `RepositorioCitas`, `Notificador` y `Reloj` (Protocol) por el constructor;
   adaptadores de PostgreSQL, SMTP y reloj; una raíz de composición en la capa `api`.
2. **Capas clásicas sin inversión de dependencias:** `api → servicio → repositorio`, donde el
   servicio importa e instancia el repositorio SQL y el cliente SMTP concretos.
3. **No refactorizar y probar solo de extremo a extremo:** mantener `ServicioCitas` y ampliar las
   pruebas de caracterización con Docker.
4. **Reescribir desde cero.**

## Decisión
Elegimos la opción 1, por pasos pequeños y con la caracterización en verde después de cada uno
(Feathers, Tema 4, §4.8.5): dominio → casos de uso → adaptadores → raíz de composición → retirar
el heredado.

- La **opción 2** ordena el código pero no resuelve lo que medimos: el servicio seguiría creando
  sus dependencias, así que la regla de las 24 h seguiría sin poder probarse sin controlar el reloj
  real, y cada prueba de negocio seguiría necesitando PostgreSQL.
- La **opción 3** no cuesta código, pero cada prueba tarda decenas de milisegundos, necesita Docker
  y sigue sin poder fijar la hora: deja fuera justo las reglas que más fallan. Y no reduce el
  hotspot ni el bus factor.
- La **opción 4** tira el único conocimiento fiable del sistema (su comportamiento en producción),
  con el bus factor en 1 y sin especificación escrita. Es el mayor riesgo de regresión.

## Consecuencias
- Positivas: las reglas de negocio (`dominio/modelos.py`) y los casos de uso se prueban con dobles
  sin Docker; la regla de las 24 h se prueba con valores límite y un reloj fijo; una sola fuente de
  verdad para las duraciones (`DURACIONES`); el dominio no conoce HTTP ni SQL; cada adaptador se
  puede sustituir (otra pasarela de SMS, otra base de datos) sin tocar las reglas.
- Negativas (lo que aceptamos pagar): más archivos y una indirección (un módulo de 200 líneas
  pasa a unos diez); el equipo tiene que aprender el patrón; la refactorización conserva a
  propósito comportamientos dudosos (Issues #6 y #7) y el N+1 del historial, que se tratarán
  después en cambios separados.
- Cómo sabremos si nos equivocamos (indicadores y umbrales):
  - Si alguna prueba de caracterización tiene que cambiar para que pase la refactorización, no
    hemos conservado el comportamiento: hay que deshacer el paso (umbral: 0 pruebas cambiadas).
  - Si las pruebas unitarias no bajan de 10 ms por prueba de media (RC-3), los dobles no están
    aislando de verdad.
  - Si en los Labs 3 a 5 un cambio de reglas de negocio obliga a tocar un adaptador (o al revés)
    en más de 1 de cada 5 PR, las fronteras de los puertos están mal trazadas.
  - Los contratos de import-linter (ADR-0002) tienen que seguir en `3 kept, 0 broken`.
