# Zonesport

## Material de cierre de evaluaciones

- [Plan de cierre de rúbricas E1–E4](Zonesport_Plan_Cierre_Rubricas_E1-E4.md)
- [Guion del pitch de Evaluación 4](PITCH_ZONESPORT_EVALUACION4.md)
- [Registro E2E de producción del 13-12-2026](E2E_PRODUCCION_2026-12-13.md)
- [Lista de evidencias fotográficas y seguimiento del HTTP 400](EVIDENCIAS_FOTOGRAFICAS_Y_400.md)

Zonesport es una aplicación web para descubrir espacios deportivos de Valdivia, consultar horarios y reservar o cancelar bloques. Usa Flask y MongoDB Atlas como única base de datos de la aplicación.

## Tecnologías

- Python y Flask para rutas, sesiones y lógica de negocio.
- HTML, CSS y JavaScript para la interfaz adaptable.
- MongoDB Atlas y PyMongo para cuentas, roles, instalaciones, reservas, bloqueos, recuperación y auditoría.
- Flask-WTF para CSRF, Flask-Limiter para límites de intentos y Waitress para servir la aplicación detrás de un hosting.

## Funciones

- Registro, inicio y cierre de sesión; perfiles y panel de reservas.
- Contraseñas almacenadas como hashes, nunca en texto directo.
- Recuperación mediante enlace de un solo uso, con vencimiento de 30 minutos.
- Catálogo de instalaciones; cada instalación tiene ubicación, horario y duración de bloque.
- Disponibilidad por fecha, feriados de Chile y Los Ríos, cierres manuales y mantenciones.
- Reservas, comprobante y cancelación hasta dos horas antes del inicio.
- Pausa operativa interna de 15 minutos entre reservas.
- Panel administrador para cuentas, instalaciones, calendario y reservas.
- Directorio informativo de gimnasios y lugares para caminar en Valdivia.
- Ruta `/health` para comprobar Atlas.

## Seguridad

- Protección CSRF en formularios.
- Límite de intentos para registro, acceso y recuperación.
- Cookies `HttpOnly` y `SameSite=Lax`; `COOKIE_SECURE=true` cuando el hosting use HTTPS.
- Roles de cliente y administración consultados desde la base en cada solicitud protegida.
- Los registros nuevos reciben únicamente el rol de cliente. El comando `bootstrap-admin` permite configurar una sola cuenta administradora y rechaza promover otra cuenta cuando ya existe una.
- Cadenas de consultas construidas con filtros PyMongo; validación de entradas en servidor.
- Índices únicos para correo, usuario, instalaciones, identificadores y bloques horarios.
- Las reservas se crean mediante una transacción de MongoDB Atlas y bloqueos únicos por cada intervalo de 15 minutos, para evitar dobles reservas concurrentes.
- Tokens de recuperación guardados como hash; nunca se guarda el enlace en claro.
- Cabeceras HTTP con CSP, protección contra MIME sniffing y framing, política de referencias y permisos de navegador; HSTS se activa cuando `COOKIE_SECURE=true`.
- URI, clave de sesión y credenciales del proveedor de correo se mantienen en `.env` local o en variables privadas del hosting. No se sube `.env` al repositorio.
- La auditoría de acciones se almacena en `audit_events` y su fallo no revierte una acción ya confirmada.

El limitador usa memoria local por defecto. Para publicar varias instancias, configura un Redis compartido mediante `RATELIMIT_STORAGE_URI`.

## Configuración local

1. Instala Python 3.11 o posterior y crea/activa un entorno virtual.
2. Instala dependencias: `pip install -r requirements.txt`.
3. Copia `.env.example` como `.env`, configura `MONGO_URI` y `MONGO_DB`, y genera una `SECRET_KEY` privada con el comando indicado en el archivo de ejemplo.
4. En MongoDB Atlas, crea un usuario de base de datos con permisos de lectura y escritura solo en `zonesport`, y agrega la IP de salida del equipo a la lista de acceso.
5. Inicializa índices y el catálogo inicial con `python init_db.py`. Se agregan las instalaciones predeterminadas que falten; las instalaciones existentes, sus horarios y sus reservas no se sobrescriben ni eliminan.
6. Inicia la aplicación local con `python run.py` y abre `http://127.0.0.1:5000`.
7. Registra una cuenta. Para convertirla en administradora, desde esta carpeta ejecuta `python -m flask --app run.py bootstrap-admin TU_CORREO`. El comando pedirá la contraseña actual de esa cuenta antes de asignarle el rol.

La aplicación utiliza exclusivamente Atlas para guardar sus datos. `127.0.0.1` en el paso 6 es solo la dirección local del sitio durante el desarrollo; no es la conexión a la base de datos.

## Publicación en internet

El proyecto incluye `render.yaml` para preparar un despliegue inicial gratuito en Render. Conecta el repositorio desde el panel de Render y crea el servicio como Blueprint. Añade `MONGO_URI` usando el URI privado de Atlas. Render generará `SECRET_KEY` y proporcionará una URL HTTPS pública; para un dominio personalizado configura `PUBLIC_BASE_URL`.

La recuperación de contraseña admite el envío por la API HTTPS de Resend y, como alternativa local, SMTP. Render Free bloquea el tráfico SMTP saliente en los puertos 25, 465 y 587, por lo que en Render configura `RESEND_API_KEY` y `MAIL_FROM` (remitente autorizado/verificado por el proveedor) en **Environment**. Para desarrollo local puedes dejar `RESEND_API_KEY` vacío y configurar SMTP. La clave de API nunca se escribe en el repositorio. No expongas Atlas a `0.0.0.0/0` como solución permanente y no publiques claves en el código. Para Atlas, permite las IP de salida que Render muestra para la región elegida.

La aplicación está publicada en [zonesport-5fku.onrender.com](https://zonesport-5fku.onrender.com). En el plan gratuito de Render el servicio puede suspenderse cuando queda inactivo, por lo que la primera visita después de una pausa puede tardar en cargar. La aplicación utiliza MongoDB Atlas como única base de datos; no requiere MySQL.

El servidor integrado de `python run.py` es solo para desarrollo. En hosting utiliza un servicio WSGI como Waitress (`python wsgi.py`) o el comando indicado por el proveedor.

## Modelo de datos MongoDB

La estructura y los índices se describen en [`database/mongodb_model.md`](database/mongodb_model.md). El catálogo inicial incluye once espacios de Valdivia. Gimnasios y senderos son directorios informativos: no se reservan desde Zonesport.
