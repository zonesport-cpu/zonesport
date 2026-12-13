# Registro de prueba E2E en producción — Zonesport

**Fecha:** 13-12-2026 (America/Santiago)  
**Entorno:** Render, `https://zonesport-5fku.onrender.com`  
**Tipo:** ejecución manual de extremo a extremo con información sintética.  
**Límite:** la verificación fue de interfaz y flujo funcional; no se inspeccionó directamente Atlas, no es una prueba de carga ni una auditoría de seguridad.

## Datos sintéticos

- Usuario: `QA_Zonesport_20261213`
- Correo de prueba: `qa.zonesport.20261213.2291@example.com`
- Instalación: Cancha Techada de Tenis
- Fecha/hora: 14-12-2026, 10:00–11:00
- Código visible de comprobante: `ZS-000001`

No se incluye la contraseña. La cuenta de prueba quedó creada y activa; la reserva fue cancelada al finalizar. No se modificaron reservas de otros usuarios.

## Casos y resultado observado

| Paso | Resultado esperado | Resultado observado | Estado |
|---|---|---|---|
| Registro de cuenta sintética | Inicia sesión y llega al panel | La aplicación mostró el saludo de la cuenta de prueba y el panel vacío | Aprobado |
| Consultar recinto y fecha | Mostrar horarios disponibles | Para el lunes 14-12 se mostraron bloques disponibles | Aprobado |
| Reservar bloque | Confirmar una reserva y emitir comprobante | Se confirmó el bloque 10:00–11:00 y se abrió el comprobante ZS-000001 | Aprobado |
| Ver “Mis reservas” | Mostrar instalación, fecha, horario y estado | Apareció Cancha Techada de Tenis con estado “Confirmada” | Aprobado |
| Cancelar reserva | Confirmar cancelación y actualizar estado | Se aceptó el diálogo; la interfaz mostró “Reserva cancelada” y estado “Cancelada” | Aprobado |

## Conclusión y límites

El flujo cliente de registro → disponibilidad → reserva → comprobante → consulta → cancelación funcionó en la aplicación publicada. Esto demuestra el recorrido funcional desde el navegador; por sí solo no acredita una lectura directa del documento en MongoDB Atlas, bloqueo ante concurrencia, comportamiento móvil, correo de recuperación, panel administrativo ni disponibilidad sostenida del plan gratuito.

## Evidencia que debe agregarse al informe

Tomar y guardar capturas sin mostrar credenciales ni datos personales:

1. Comprobante de reserva confirmada (`04-reserva-confirmada.png`).
2. “Mis reservas” con estado Confirmada (`05-mis-reservas-confirmada.png`).
3. “Mis reservas” después de cancelar y con estado Cancelada (`06-mis-reservas-cancelada.png`).
4. Atlas `zonesport.reservations` con los datos sintéticos y estado cancelado; ocultar identificadores internos y cualquier dato sensible (`07-atlas-reserva-prueba.png`).

Las capturas son pendientes: el registro anterior se basa en los estados observados durante la sesión de prueba y no adjunta imágenes exportadas.
