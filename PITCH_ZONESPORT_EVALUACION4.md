# Pitch Zonesport — Evaluación 4

**Estado:** guion y estructura preparados. Debe actualizarse con evidencia E2E, capturas finales y nombres reales del equipo antes de exponer.

**Duración objetivo:** 3 minutos más demostración breve.

**Idea central:** Zonesport reúne la consulta de espacios deportivos de Valdivia y la gestión de reservas en una aplicación web.

## Diapositivas y notas de exposición

### 1. Zonesport

**En pantalla:** Plataforma web para consultar y reservar espacios deportivos en Valdivia. Integrantes: [nombres reales]. Asignatura: [nombre/sección].

**Exposición:** “Presentamos Zonesport, un prototipo web para facilitar la búsqueda de espacios deportivos y organizar sus reservas en Valdivia.”

**Visual:** Captura propia de la página de inicio, sin datos personales.

### 2. Necesidad que aborda

**En pantalla:** La persona necesita encontrar un lugar, conocer sus características y revisar si puede reservarlo.

**Exposición:** “El proyecto organiza esa información en un catálogo y conecta la consulta con la disponibilidad. La validación formal de esta necesidad con usuarios todavía debe documentarse.”

**Visual:** Diagrama simple: búsqueda del espacio → consulta de disponibilidad → reserva.

**Pendiente para cerrar:** Reemplazar o complementar con el hallazgo real de entrevistas/encuestas y citar fecha y método.

### 3. Experiencia de cliente

**En pantalla:** Canchas, gimnasios y actividades al aire libre tienen secciones separadas. El cliente consulta los espacios y puede iniciar una reserva.

**Exposición:** “La navegación separa las categorías para que cada persona explore el tipo de actividad que busca. Para las canchas, la selección conduce a la disponibilidad y al proceso de reserva.”

**Visual:** Capturas actuales de cada sección y de una ficha con ubicación/horario.

### 4. Reserva y seguimiento

**En pantalla:** Disponibilidad por horario; reserva asociada a una cuenta; consulta y cancelación desde “Mis reservas”.

**Exposición:** “El servidor valida fecha, horario, bloqueos y conflictos antes de confirmar. El cliente consulta después sus propias reservas.”

**Visual:** Capturas reales: horario disponible, confirmación y reserva visible en el panel.

**Estado:** El 13-12-2026 se recorrió el flujo de producción con una cuenta sintética: registro, disponibilidad, reserva confirmada y consulta en “Mis reservas”; luego se canceló y el panel mostró el estado “Cancelada”. Falta guardar capturas propias para anexarlas al informe.

### 5. Operación administrativa

**En pantalla:** Gestión de instalaciones, cuentas, calendario, reservas, fechas bloqueadas, mantenciones y actividad.

**Exposición:** “El administrador mantiene el catálogo y organiza cierres y reservas desde un panel por secciones. El acceso depende del rol de la cuenta.”

**Visual:** Captura del resumen y una acción administrativa de prueba con resultado visible. Ocultar datos personales.

### 6. Arquitectura y datos

**En pantalla:** Navegador → Flask/Python en Render → MongoDB Atlas (`zonesport`).

**Exposición:** “Flask procesa las rutas y reglas; Atlas guarda cuentas, recintos, reservas, bloqueos y actividad. El diseño desplegado que estamos evaluando usa MongoDB como base única. La rúbrica de Evaluación 2 menciona datos estructurados y no estructurados; debemos confirmar con el docente si la comparación justificada satisface el criterio o requiere otra implementación.”

**Visual:** Diagrama de topología actualizado; no incluir URI, llaves ni valores secretos.

### 7. Seguridad y calidad

**En pantalla:** Contraseñas con hash; roles en servidor; protección CSRF; filtros y límites de solicitudes; índice único de slots.

**Exposición:** “El código incorpora controles para proteger formularios y limitar accesos. Ejecutamos 12 comprobaciones automatizadas aisladas y las 12 pasaron. Además, el 13 de diciembre recorrimos en producción el registro y ciclo de reserva/cancelación. Esta comprobación visual del flujo no sustituye pruebas de carga, seguridad ni una verificación directa de los documentos en Atlas.”

**Visual:** Resultado fechado de las 12 pruebas y evidencia saneada de índices. Adjuntar solo si se conservan los registros correspondientes.

### 8. Despliegue y estado actual

**En pantalla:** Aplicación pública en Render; base en Atlas; pasos de cierre: E2E, pruebas móviles, rendimiento y respaldo/restauración.

**Exposición:** “El servicio está publicado en Render. En producción verificamos registro, consulta de horarios, comprobante, consulta de reserva y cancelación. También encontramos un HTTP 400 del panel ante filtros inválidos; el manejo corregido y la mejora visual de Reservas están en el código local, pero falta subirlos y confirmar el nuevo despliegue. No declaramos corregida esa incidencia en producción hasta verificarlo.”

**Visual:** Captura de Render con estado desplegado, `/health` y panel final sin error; valores secretos ocultos.

### 9. Próximos pasos y cierre

**En pantalla:** Validar con usuarios; completar pruebas integrales; registrar mantenimiento y respaldo; entregar informe y evidencias.

**Exposición:** “El siguiente paso es cerrar la validación con personas, comprobar cada flujo en el entorno publicado y dejar trazabilidad entre requisitos, pruebas y resultados. Zonesport ya tiene una base funcional; la entrega final debe mostrar qué está implementado y qué evidencia lo respalda.”

**Visual:** Una imagen final de la aplicación en teléfono y escritorio, con el enlace público.

## Guion oral continuo

“Hola, somos [integrantes] y presentamos Zonesport, un prototipo web para organizar la consulta y reserva de espacios deportivos en Valdivia. La necesidad que aborda es ayudar a la persona a encontrar un espacio, conocer sus características y revisar disponibilidad. Esa necesidad debe quedar respaldada en el informe con la validación real de usuarios.

La aplicación separa canchas, gimnasios y actividades al aire libre. Para las canchas, el cliente consulta horarios y puede crear una reserva; luego la revisa desde ‘Mis reservas’. El servidor valida fecha, horario, bloqueos y conflictos. El panel administrativo organiza instalaciones, cuentas, reservas, fechas bloqueadas, mantenciones y actividad, con permisos por rol.

La aplicación usa Flask y Python. Render ejecuta el servidor y MongoDB Atlas guarda los datos operativos bajo la base Zonesport. El proyecto usa Atlas como base única, por lo que debemos explicar esa decisión y confirmar el alcance que espera la rúbrica sobre datos estructurados y no estructurados.

En calidad, las 12 comprobaciones automatizadas aisladas registradas aprobaron. Como utilizaron una base simulada, todavía necesitamos evidencias de reserva y persistencia de extremo a extremo en el entorno publicado. También debemos terminar las pruebas de seguridad, concurrencia, experiencia móvil y rendimiento.

El servicio está publicado en Render. El 13 de diciembre ejecutamos en producción un recorrido con una cuenta sintética: registro, consulta de horarios, reserva confirmada, comprobante, consulta y cancelación; el estado final quedó como cancelado. Falta guardar las capturas de esta prueba. También encontramos un error 400 cuando el panel recibe un filtro inválido; el ajuste está en el código local y falta desplegarlo y comprobarlo en producción. Cerramos el proyecto con resultados documentados, validación con usuarios y un plan de mantenimiento acordado. Gracias.”

## Antes de presentar

- [ ] Sustituir `[integrantes]`, asignatura y sección con datos reales.
- [ ] Desplegar los cambios locales de `/admin/` y la vista de Reservas; guardar commit/versión.
- [x] Recorrer registro, disponibilidad, reserva, comprobante, consulta y cancelación con una cuenta sintética en producción (13-12-2026). Capturar las pantallas para anexarlas al informe.
- [ ] Verificar directamente en Atlas los registros de prueba con campos sensibles ocultos y documentar la consistencia con el estado mostrado en la aplicación.
- [ ] Sustituir la frase de estado del 400 solo después de que Render muestre el cambio y la URL limpia/filtros funcionen.
- [ ] Reemplazar cada indicación “Visual” por capturas auténticas, recientes y sin secretos ni datos personales.
- [ ] Añadir resultados medidos de pruebas E2E, concurrencia y móvil cuando se ejecuten; no completar cifras de ejemplo.
- [ ] Acordar la respuesta de equipo sobre la arquitectura de datos y el plan de mantención.
- [ ] Ensayar el guion con cronómetro y un plan para hacer la demostración si el servicio gratuito despierta lentamente.

## Fuentes internas del guion

- Código actual del proyecto: `app/views.py`, `app/auth.py`, `app/mongo_db.py`, `app/__init__.py` y plantillas de `app/templates/`.
- Informe actualizado de Zonesport y aclaraciones de las Evaluaciones 1–4 compartidas por el estudiante.
- Registro de 12 pruebas automatizadas aisladas del 12-12-2026, con la limitación de base simulada descrita arriba.
