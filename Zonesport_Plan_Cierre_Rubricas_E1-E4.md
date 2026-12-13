# Plan para cerrar las rúbricas de Zonesport (Evaluaciones 1–4)

Base de revisión: matriz del informe actualizado al 12-12-2026, aclaraciones de entregables compartidas por el estudiante y prueba E2E de producción ejecutada el 13-12-2026. Los estados “parcial” y “propuesto” no equivalen a criterio cerrado. Las actividades deben ejecutarse y respaldarse con evidencia real; no se deben inventar encuestas, resultados, métricas ni acuerdos.

## Evaluación 1 — análisis y requisitos

Pendiente para cerrar los criterios marcados parcial/propuesto en la matriz:

- [ ] Validar el problema, necesidades TI y buenas prácticas con fuentes y usuarios/operadores reales de Valdivia; registrar fecha, método y hallazgos.
- [ ] Sustentar tendencias tecnológicas e impacto en el negocio con fuentes pertinentes.
- [ ] Confirmar prioridad de necesidades y alcance con el usuario/profesor; conservar el backlog priorizado.
- [ ] Revisar historias de usuario, roles y criterios de aceptación contra los flujos actuales: registro/login, catálogo, disponibilidad, reserva, cancelación y administración.
- [ ] Completar clasificación RF/RNF, ejemplos, relevancia y trazabilidad desde necesidad → historia → requisito → prueba → evidencia.
- [ ] Justificar la metodología seleccionada y comparar alternativas con argumentos vinculados al equipo y al proyecto.
- [ ] Validar necesidades de seguridad y riesgos éticos/profesionales con medidas y fuentes.
- [ ] Preparar respuestas de defensa para esta evaluación basadas en el trabajo real.

**Evidencia de cierre:** informe actualizado, fuentes citadas, backlog aceptado y entrevistas/encuestas/notas reales anonimizadas; tabla de trazabilidad completa.

## Evaluación 2 — planificación y diseño

- [ ] Completar cronograma/Gantt con actividades, dependencias, prioridades, responsables, fechas, recursos y entregables reales.
- [ ] Entregar los diagramas solicitados por el docente y contrastarlos con la versión actual: 4+1 (lógica/clases y secuencia/comunicación; desarrollo/componentes y paquetes; procesos/actividad y BPMN; física/topología; escenarios/casos de uso).
- [ ] Adjuntar prototipos/interfaz funcional y capturas desktop/móvil; revisar consistencia, accesibilidad básica y navegación.
- [ ] Registrar retroalimentación real de usuarios y cambios hechos a partir de ella.
- [ ] Completar modelo de datos, entidades/relaciones, diccionario y reglas de integridad.
- [ ] Resolver la brecha de datos estructurados/no estructurados: la versión actual usa MongoDB Atlas como base única. Confirmar con el profesor si basta comparar y justificar esta decisión o si exige implementar una base relacional además de MongoDB.
- [ ] Evidenciar autenticación/autorización, amenazas y mitigaciones, y revisión de codificación segura.
- [ ] Ejecutar pruebas unitarias, integración y rendimiento; definir umbrales con el equipo antes de medir.
- [ ] Preparar respuestas sustentadas para la presentación.

**Evidencia de cierre:** diagramas legibles, planificación acordada, prototipo, acta de feedback, modelo, matriz de seguridad y protocolo de pruebas relacionado con requisitos.

## Evaluación 3 — implementación, entorno y pruebas

- [x] Demostrar flujo real de extremo a extremo en producción: registro → catálogo → disponibilidad → reserva → comprobante → “Mis reservas” → cancelación. Ejecutado el 13-12-2026 con cuenta sintética. Falta adjuntar capturas y comprobar el registro directamente en Atlas.
- [ ] Repetir pruebas desde escritorio y teléfono/red externa; documentar experiencia y accesibilidad básica.
- [ ] Mostrar colecciones e índices de Atlas y explicar referencias por ID, protegiendo datos personales y secretos.
- [ ] Medir consultas/rendimiento y documentar el modelo e índices con resultados reproducibles.
- [ ] Ejecutar pruebas de seguridad: rol administrador/cliente, titularidad, CSRF, validación, sesión y manejo de errores.
- [ ] Acreditar trabajo colaborativo con tablero, tareas asignadas, revisiones, commits o acuerdos reales del equipo.
- [ ] Capturar despliegue en Render, versión/commit, `/health` y configuración saneada. Subir el arreglo local del HTTP 400 y la mejora visual de Reservas; confirmar el nuevo despliegue.
- [ ] Completar manual de instalación/configuración/operación, recuperación, respaldo y restauración.
- [ ] Trazar cada prueba a caso de uso, historia, RF/RNF y aceptación; adjuntar el resultado E2E ejecutado el 13-12-2026 y completar concurrencia y fallos controlados.
- [ ] Registrar esperado vs. obtenido, fallos, correcciones y repetición de casos.
- [ ] Reescribir recomendaciones a partir de resultados reales y ensayar las preguntas de defensa.

**Evidencia de cierre:** acta de pruebas fechada, resultados y capturas/logs saneados, cambios desplegados, respaldo/restauración probados y evidencia del trabajo en equipo.

## Evaluación 4 — dejar lista la entrega final

La matriz del informe la marca mayoritariamente parcial; para cerrarla faltan estos productos y verificaciones:

- [ ] **4.1.1.1 Documentación final:** integrar resultados reales de E1–E3, diagramas vigentes, decisiones, limitaciones, evidencias y recomendaciones; quitar afirmaciones desactualizadas/contradictorias y comprobar formato solicitado por el docente.
- [ ] **4.1.2.2 Funcionalidad:** mostrar el producto desplegado y demostrar el flujo cliente/admin completo. Adjuntar evidencia de `/health`, reserva persistida y operación desde otro dispositivo/red. No declarar recuperación por correo como funcional sin probarla.
- [ ] **4.1.2.3 Normativas, estándares y claridad:** nombrar las prácticas/estándares realmente aplicados, citar fuentes y mostrar verificación. No decir “certificado” sin certificación.
- [ ] **4.1.4.4 Plan de mantención:** convertir el borrador en calendario acordado con responsables, frecuencia, tareas, respaldo/restauración, revisión de logs/seguridad e incidentes. El equipo debe validar los responsables.
- [ ] **4.1.3.5 Presentación:** crear diapositivas con problema, usuarios, propuesta de valor, solución, arquitectura, demo, resultados medidos, limitaciones y próximos pasos.
- [ ] **4.1.3.6 Resultados:** presentar tabla con casos, esperado/obtenido, aprobación/fallo, métricas medidas, incidencias y correcciones. Los 12 tests aislados aprobados se reportan con sus límites; no sustituyen pruebas E2E.
- [ ] **4.1.3.7 Exposición oral:** ensayar pitch cronometrado y demostración con respaldo por si falla Internet; registrar ensayo y corregir tiempos/transiciones.
- [ ] **4.1.3.8 Defensa:** preparar respuestas sobre arquitectura, MongoDB, seguridad, doble reserva, despliegue, pruebas, restricciones y decisiones, citando evidencia y límites reales.

### Paquete final para entregar

- [ ] Informe final revisado y exportado al formato pedido.
- [ ] Diapositivas y pitch ensayado.
- [ ] Video o demostración presencial del producto funcionando.
- [ ] Evidencias numeradas y vinculadas a cada criterio.
- [ ] Matriz de rúbrica con estado y enlace/nombre de evidencia para cada criterio.
- [ ] Copia del código/URL de GitHub y URL pública de Render, sin secretos.
- [ ] Confirmación de carga de informe, presentación y evidencias en DreamShaper/plataforma del curso.

## Orden recomendado para completar sin rehacer trabajo

1. Desplegar la corrección del 400 y el rediseño de Reservas; confirmar producción.
2. Guardar capturas del recorrido E2E ya ejecutado y anexarlas según `EVIDENCIAS_FOTOGRAFICAS_Y_400.md`.
3. Completar feedback real, colaboración, seguridad, accesibilidad, concurrencia y rendimiento.
4. Actualizar trazabilidad y matriz de todas las evaluaciones con resultados y evidencias.
5. Cerrar informe, plan de mantención, diapositivas, pitch y ensayo de defensa.
6. Verificar que cada criterio exigido tenga evidencia cargada; no asumir que un documento escrito equivale a ejecución.

**Nota:** “100% de cobertura de entregables” significa que todos los criterios tienen producto/evidencia verificable. No garantiza una nota de 100, que depende de la pauta de corrección y evaluación del profesor.

Guion de pitch redactado y listo para completar con datos reales: PITCH_ZONESPORT_EVALUACION4.md. Aún falta montar las diapositivas finales, insertar capturas auténticas y ensayar la exposición.
