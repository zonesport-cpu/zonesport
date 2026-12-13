# Zonesport — evidencias pendientes para cerrar el proyecto

Actualizado: 13-12-2026. Este documento guía las capturas que faltan para respaldar el informe y las evaluaciones. Una captura demuestra solo lo que aparece en pantalla; no reemplaza una prueba escrita ni acredita operaciones que no se hayan ejecutado.

## Prueba E2E de producción ejecutada el 13-12-2026

- [x] Registro e inicio de sesión con cuenta sintética `QA_Zonesport_20261213`.
- [x] Consulta de disponibilidad para Cancha Techada de Tenis, lunes 14-12-2026.
- [x] Reserva real de prueba creada: 10:00–11:00, comprobante `ZS-000001`.
- [x] Confirmación visible y reserva listada en “Mis reservas”.
- [x] Cancelación confirmada en la aplicación; el estado quedó como “Cancelada” en “Mis reservas”.
- [ ] Capturar y guardar las pantallas de comprobante, reserva confirmada y estado cancelado para anexarlas al informe.

La cuenta sintética permanece creada en producción. La reserva de prueba fue cancelada. No se borró ni suspendió la cuenta.

## Incidencia actual: HTTP 400 en `/admin/`

- [ ] Abrir `https://zonesport-5fku.onrender.com/health` y guardar captura donde se vea HTTP 200, estado correcto y MongoDB conectado. Si responde 503, guardar esa evidencia para diagnosticar Atlas.
- [ ] Iniciar sesión como administrador y navegar desde el menú a Administración; capturar la página cargada y la URL limpia `/admin/`.
- [ ] Repetir desde ventana privada o borrar solo los datos del sitio de `zonesport-5fku.onrender.com`, iniciar sesión y abrir Administración.
- [ ] Si persiste el 400, capturar URL completa (sin datos sensibles), fecha/hora y pantalla de Render > Logs del mismo minuto. No capturar ni compartir cookies, tokens ni variables secretas.
- [ ] Después del próximo despliegue de la corrección local, repetir los pasos y guardar la evidencia del resultado. La captura actual del 400 sirve como registro de incidencia, no como evidencia de funcionamiento.

## Evidencias del producto que debes tomar

### Cliente

- [ ] Inicio público con marca y navegación principal.
- [ ] Catálogo de canchas y una ficha con ubicación, horario e imagen.
- [ ] Catálogo de gimnasios y catálogo de actividades al aire libre, cada uno en su propia sección.
- [ ] Disponibilidad de una instalación para una fecha real de prueba, mostrando horarios disponibles y ocupados.
- [ ] Reserva de prueba confirmada; luego “Mis reservas” con esa reserva visible.
- [ ] Cancelación de una reserva de prueba y estado actualizado en “Mis reservas”.
- [ ] Perfil del usuario de prueba, sin exponer correo completo si no es necesario.
- [ ] Registro e inicio de sesión usando cuentas de prueba. Nunca mostrar campos de contraseña ni gestores de credenciales.

### Administración

- [ ] Panel de resumen cargado sin error 400.
- [ ] Instalaciones: catálogo, edición de horario/ubicación y estado activo. Si se prueba guardar, usar una instalación de prueba y capturar antes/después.
- [ ] Cuentas: estado y roles visibles; ocultar nombres/correos de personas reales.
- [ ] Calendario y reservas: filtro por fecha/recinto y resultado.
- [ ] Fechas bloqueadas: crear un bloqueo de prueba y mostrarlo en calendario; luego retirarlo si corresponde.
- [ ] Mantenciones: crear una mantención de prueba y mostrar que el bloque ya no está disponible; luego eliminarla si corresponde.
- [ ] Actividad reciente mostrando el evento de prueba relacionado.
- [ ] Control de acceso: cliente intentando abrir administración (acceso denegado) y administrador autorizado.

### Despliegue, persistencia y diseño adaptable

- [ ] Render > Deploys con el servicio `zonesport` en estado Deployed y URL visible.
- [ ] Render > Logs del último despliegue mostrando inicio correcto, sin secretos.
- [ ] Render > Environment mostrando solo nombres de variables; valores siempre ocultos. No exportar el archivo de variables.
- [ ] Atlas `zonesport`: nombres de colecciones e índices relevantes; usar datos ficticios o anonimizados y no mostrar `password_hash`, correos ni URI.
- [ ] Evidencia de persistencia: reservar con cuenta de prueba, y comprobar el documento correspondiente en Atlas ocultando IDs/campos sensibles; eliminar luego los datos de prueba si procede.
- [ ] Captura de escritorio y captura desde teléfono/red móvil para inicio, catálogo y reserva; que se vea la URL pública y la navegación usable.
- [ ] Resultado del protocolo de pruebas con caso, resultado esperado, resultado obtenido, fecha, evidencia e incidencia. Registrar solo lo realmente ejecutado.

## Evidencias ya visibles en esta conversación

- Capturas de administración: lista de cuentas, formulario de mantenciones vacío y actividad reciente. Sirven como evidencia parcial de interfaz; la lista de cuentas requiere ocultar datos personales. La mantención vacía no demuestra creación ni efecto sobre disponibilidad.
- Capturas anteriores de Render: servicio desplegado y nombres de variables con valores ocultos. Sirven para configuración/despliegue, pero no para demostrar flujos de usuario o conexión correcta por sí solas.
- La pantalla HTTP 400 actual se conserva como incidencia a corregir; no debe adjuntarse como prueba positiva.

## Reglas para tomar y nombrar archivos

- Oculta claves, URI de MongoDB, contraseñas, tokens de recuperación, cookies, correos/nombres reales e identificadores privados.
- Usa una cuenta y datos de prueba; evita cambios sobre reservas de otras personas.
- Guarda PNG con nombres ordenados, por ejemplo `01-inicio-desktop.png`, `02-canchas.png`, `03-disponibilidad.png`, `04-reserva-confirmada.png`, `05-mis-reservas.png`, `06-admin-resumen.png`, `07-mantencion-prueba.png`, `08-health-render.png` y `09-movil.png`.
- En el informe, indica fecha, objetivo y qué criterio respalda cada imagen. No afirmes que una captura demuestra aquello que no se ve.
