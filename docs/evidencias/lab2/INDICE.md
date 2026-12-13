# Índice de evidencias · Lab 2 · E049

| ID | Qué demuestra | Archivo | Commit | Enlace (PR, ejecución del pipeline o Release) |
|---|---|---|---|---|
| E1 | Versiones del equipo | [E1_20261203T154125Z.txt](E1_20261203T154125Z.txt) | `9989373` | PR [#10](https://github.com/PabloVip/reservasalud/pull/10) |
| E2 | Push directo a main rechazado por el ruleset | [E2_20261203T154130Z.txt](E2_20261203T154130Z.txt) | `e0157b1` | PR [#10](https://github.com/PabloVip/reservasalud/pull/10) |
| E2b | Ruleset activo en el repositorio | [E2b_20261203T154132Z.txt](E2b_20261203T154132Z.txt) | `9989373` | PR [#10](https://github.com/PabloVip/reservasalud/pull/10) |
| E3 | Reserva creada, historial y SMS en Mailpit | [E3_20261203T154226Z.txt](E3_20261203T154226Z.txt) | `1224923` | PR [#13](https://github.com/PabloVip/reservasalud/pull/13) |
| E5 | Hotspots y bus factor del historial; V(G) con Ruff | [E5_20261203T154229Z.txt](E5_20261203T154229Z.txt) | `1224923` | PR [#13](https://github.com/PabloVip/reservasalud/pull/13) |
| E4 | Línea base de SonarQube Cloud en main | [E4_20261203T164834Z.txt](E4_20261203T164834Z.txt) | `48fc520` | PR [#13](https://github.com/PabloVip/reservasalud/pull/13) · [SonarQube Cloud](https://sonarcloud.io/project/overview?id=PabloVip_reservasalud) |
| E7a | Prueba de inyección SQL en rojo antes de corregir | [E7a_20261203T165042Z.txt](E7a_20261203T165042Z.txt) | `a5e9c37` | PR [#17](https://github.com/PabloVip/reservasalud/pull/17) · aviso privado `GHSA-2976-m4p6-vmmw` (cerrado) |
| E7b | Prueba de inyección SQL en verde tras la consulta parametrizada | [E7b_20261203T165049Z.txt](E7b_20261203T165049Z.txt) | `dfece80` | PR [#17](https://github.com/PabloVip/reservasalud/pull/17) |
| E6 | Suite de caracterización completa en verde | [E6_20261203T165050Z.txt](E6_20261203T165050Z.txt) | `dfece80` | PR [#17](https://github.com/PabloVip/reservasalud/pull/17) |
| E9 | Refactorización por pasos y caracterización en verde sin el servicio heredado | [E9_20261203T165220Z.txt](E9_20261203T165220Z.txt) | `cb80538` | PR [#19](https://github.com/PabloVip/reservasalud/pull/19) |
| E10a | Medición: cinco ejecuciones de cada suite | [E10a_20261203T165307Z.txt](E10a_20261203T165307Z.txt) | `d608987` | PR [#21](https://github.com/PabloVip/reservasalud/pull/21) |
| E10b | Pruebas unitarias en verde con Docker parado | [E10b_20261203T165345Z.txt](E10b_20261203T165345Z.txt) | `d608987` | PR [#21](https://github.com/PabloVip/reservasalud/pull/21) |
| E11a | Prueba de fuego: dos contratos rotos | [E11a_20261203T165427Z.txt](E11a_20261203T165427Z.txt) | `e2827a6` | PR [#23](https://github.com/PabloVip/reservasalud/pull/23) |
| E11b | Tres contratos de arquitectura cumplidos | [E11b_20261203T165431Z.txt](E11b_20261203T165431Z.txt) | `e2827a6` | PR [#23](https://github.com/PabloVip/reservasalud/pull/23) |
| E8 | Revisión de la IA tal cual (respuesta íntegra, instrucción del Paso F.2) | [E8_revision-ia.md](E8_revision-ia.md) | `1dd0b83` | Chat, no PR. Auditoría en [revision-estructural.md](../../revision-estructural.md) · PR [#12](https://github.com/PabloVip/reservasalud/pull/12) |
| R5 | Condición de carrera: 10 reservas simultáneas al mismo hueco de dermatología (2 profesionales) | [R5_20261207T092206Z.txt](R5_20261207T092206Z.txt) | `33cfdf1` | PR [#15](https://github.com/PabloVip/reservasalud/pull/15) |
| E13a | G1 en rojo: Trivy bloquea la CVE de python-multipart | [E13a_20261213T175949Z.txt](E13a_20261213T175949Z.txt) | `b019cef` | [Ejecución 49143415811 (intento 2)](https://github.com/PabloVip/reservasalud/actions/runs/49143415811) · PR [#27](https://github.com/PabloVip/reservasalud/pull/27) |
| E13b | G1 y G2 en verde: cuatro checks superados | [E13b_20261213T180225Z.txt](E13b_20261213T180225Z.txt) | `1fb9882` | [Ejecución 49144047160](https://github.com/PabloVip/reservasalud/actions/runs/49144047160) · PR [#27](https://github.com/PabloVip/reservasalud/pull/27) |
| E12a | G0: Gitleaks bloquea un secreto | [E12a_20261213T180315Z.txt](E12a_20261213T180315Z.txt) | `1457ddf` | Local (hook pre-commit). Rama de la Parte I, PR [#27](https://github.com/PabloVip/reservasalud/pull/27) |
| E12b | G0: import-linter bloquea un import prohibido | [E12b_20261213T180337Z.txt](E12b_20261213T180337Z.txt) | `381bb95` | Local (hook pre-commit). Rama de la Parte I, PR [#27](https://github.com/PabloVip/reservasalud/pull/27) |
| E14a | G1: Semgrep bloquea SQL construido con cadenas | [E14a_20261213T180627Z.txt](E14a_20261213T180627Z.txt) | `4544277` | [Ejecución 49144445893](https://github.com/PabloVip/reservasalud/actions/runs/49144445893) · PR de prueba [#28](https://github.com/PabloVip/reservasalud/pull/28) (cerrado sin fusionar) |
| E14b | G3: la fusión sin aprobación se rechaza | [E14b_20261213T180652Z.txt](E14b_20261213T180652Z.txt) | `137c85a` | PR de prueba [#29](https://github.com/PabloVip/reservasalud/pull/29) (cerrado sin fusionar) |
| E14c | G3: estado del PR sin aprobación | [E14c_20261213T180653Z.txt](E14c_20261213T180653Z.txt) | `137c85a` | PR de prueba [#29](https://github.com/PabloVip/reservasalud/pull/29) (cerrado sin fusionar) |
| E14d | G2: Sonar way falla por cobertura del código nuevo por debajo del 80 % | [E14d_20261213T180956Z.txt](E14d_20261213T180956Z.txt) | `58c5cd9` | [Ejecución 49144817767](https://github.com/PabloVip/reservasalud/actions/runs/49144817767) · PR de prueba [#30](https://github.com/PabloVip/reservasalud/pull/30) (cerrado sin fusionar) |
| E15 | Release v1.0.0 con notas y paquete de evidencias | [E15_20261213T185253Z.txt](E15_20261213T185253Z.txt) | `0fca6a6` | [Release v1.0.0](https://github.com/PabloVip/reservasalud/releases/tag/v1.0.0) (paquete `evidencias-lab2-E049.tar.gz` y su `.sha256`) |
