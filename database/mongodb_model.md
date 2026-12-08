# Modelo de datos Zonesport (MongoDB)

La aplicación mantiene una base independiente llamada `zonesport`. Cada documento conserva un identificador entero `id` para las rutas y comprobantes actuales. Los identificadores se asignan con la colección `counters`.

## Colecciones

- **users**: `id`, `username`, `username_key`, `email`, `password_hash`, `roles`, `is_active`, `created_at`.
- **facilities**: `id`, `name`, `name_key`, `sport`, `description`, `location`, `image_url`, `opens_at`, `closes_at`, `slot_minutes`, `is_active`, `created_at`.
- **reservations**: `id`, `user_id`, `facility_id`, `starts_at`, `ends_at`, `status`, `created_at`, `cancelled_at`.
- **reservation_slots**: bloqueos de concurrencia por instalación e intervalo de 15 minutos; se escriben en la misma transacción que la reserva.
- **blocked_dates**: fecha ISO, motivo, administrador que la creó y fecha de creación.
- **maintenance_blocks**: instalación e intervalo de mantención.
- **password_reset_tokens**: hash del token, cuenta, creación y vencimiento. Tiene expiración automática y la aplicación además valida la hora antes de utilizarlo.
- **counters**: secuencias atómicas para identificadores enteros.
- **audit_events**: acción, actor, detalles y fecha UTC.

## Índices principales

- Correo, nombre normalizado e identificadores de usuario únicos.
- Nombre normalizado e identificador de instalación únicos.
- Identificador de reserva único y búsquedas por usuario, instalación y fecha.
- Fecha bloqueada única.
- Par instalación + hora de inicio de cada bloque único en `reservation_slots`; constituye la protección final ante solicitudes simultáneas.
- Hash de token único y eliminación TTL para tokens vencidos.

Los registros públicos asignan solo `customer`. La promoción a `admin` es una operación manual de configuración mediante `bootstrap-admin`; el comando rechaza crear un segundo administrador.

Las reservas usan transacciones multidocumento, por lo que el URI debe apuntar a MongoDB Atlas o a un despliegue MongoDB con replica set. Las credenciales de la aplicación deben tener permisos de lectura y escritura solo en la base `zonesport`.
