# Guía para abrir Zonesport en otro computador

## Qué incluye

Este paquete trae el código actual, las plantillas, estilos, imágenes, dependencias y archivos de configuración de ejemplo. No incluye el entorno virtual, `.env`, credenciales ni copias de bases de datos.

## 1. Abrir el proyecto

1. Extrae `Zonesport_para_compartir.zip`.
2. Abre Visual Studio Code y selecciona **Archivo > Abrir carpeta**.
3. Elige la carpeta `Zonesport` extraída.
4. Abre **Terminal > Nueva terminal**. Debes estar en la carpeta donde aparecen `run.py` y `requirements.txt`.

## 2. Preparar Python (Windows)

Se recomienda Python 3.11 o posterior. Ejecuta en la terminal de VS Code:

```powershell
py --version
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

La terminal mostrará `(.venv)` al comienzo cuando el entorno esté activo.

## 3. Configurar MongoDB Atlas

1. Copia el ejemplo de configuración:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Abre `.env` en VS Code. Completa `MONGO_URI` con una URI de base de datos autorizada para el compañero y conserva `MONGO_DB=zonesport`.
3. Genera una clave de sesión nueva:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Copia el resultado en `SECRET_KEY` dentro de `.env`.
4. Para uso local, deja `COOKIE_SECURE=false`.
5. El propietario de Atlas debe autorizar al compañero y su IP. Lo recomendable es crear un usuario de base de datos con acceso solo a `zonesport`.

**No compartas `.env`, URI ni contraseñas dentro del ZIP, GitHub, correo o chat.** Si el propietario comparte acceso a Atlas, que lo haga mediante las invitaciones y permisos de Atlas.

## 4. Iniciar la página y entrar a una cuenta

Con `(.venv)` visible, ejecuta:

```powershell
python run.py
```

Deja la terminal abierta. En el navegador del mismo computador abre:

```text
http://127.0.0.1:5000
```

En la página, selecciona **Crear cuenta**, registra una cuenta de cliente e inicia sesión. Si el compañero ya tiene una cuenta, puede elegir **Iniciar sesión**.

Las cuentas que usan la misma base Atlas comparten sus datos de Zonesport. Eviten probar con reservas reales o modificar información compartida sin coordinarse.

Para detener el servidor, vuelve a la terminal y pulsa `Ctrl+C`.

## Importante: entrar desde otra red

`127.0.0.1` solo abre la página en el computador que ejecuta el servidor. Para que el compañero entre desde su casa o con datos móviles, Zonesport debe publicarse en un hosting y tener una URL pública HTTPS. Este ZIP no publica el sitio.

## Estado de las bases de datos

El código incluido actualmente usa MongoDB Atlas para la aplicación. Las tablas de MySQL `zonesport` fueron inspeccionadas, pero la integración híbrida propuesta —MySQL para cuentas y roles, MongoDB para instalaciones y reservas— aún debe desarrollarse. No eliminen tablas ni colecciones hasta completar y verificar esa migración.

## Solución de problemas

- **`No module named 'flask'`:** confirma que aparece `(.venv)` y ejecuta `pip install -r requirements.txt`.
- **Error de conexión con Atlas:** revisa `MONGO_URI`, que el cluster esté activo y que la IP del computador esté permitida.
- **La página no abre:** confirma que `python run.py` sigue ejecutándose y que abriste `http://127.0.0.1:5000`.
- **No aparece `(.venv)`:** vuelve a ejecutar el comando de `Set-ExecutionPolicy` y activa `.venv` de nuevo.
