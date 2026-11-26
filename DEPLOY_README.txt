=====================================================================
 DESPLIEGUE DE FEEDBACK SENA EN RENDER  (FastAPI + React + PostgreSQL)
=====================================================================

ARQUITECTURA
  Un solo Web Service de Render ejecuta FastAPI, que sirve tanto la API (/api/...)
  como el frontend de React ya compilado (frontend/dist). La base de datos es un
  PostgreSQL de Render. Es el mismo enfoque "backend-driven" del notebook de Django:
  build.sh + variables de entorno + DATABASE_URL.

  Cada despliegue ejecuta ./build.sh, que:
    1) compila el frontend (npm install + npm run build)
    2) instala las dependencias de Python (backend/requirements.txt)
    3) ejecuta backend/init_db.py: crea las tablas si la BD esta vacia y crea el
       administrador inicial (equivale a migrate + createsuperuser de Django).
       Si la BD ya tiene tablas NO las toca, asi que es seguro en cada despliegue.

---------------------------------------------------------------------
1. REQUISITOS PREVIOS
---------------------------------------------------------------------
  - Cuenta en https://render.com (recomendado: iniciar sesion con GitHub).
  - Cuenta en GitHub y este proyecto subido a un repositorio.
  - (Opcional, para correos) cuenta gratuita en https://www.brevo.com con un
    remitente verificado y una API key.

---------------------------------------------------------------------
2. SUBIR EL PROYECTO A GITHUB
---------------------------------------------------------------------
  Desde la carpeta raiz del proyecto (la que contiene backend/, frontend/, build.sh):

    git init
    git add .
    git commit -m "Feedback SENA listo para Render"
    git branch -M main
    git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
    git push -u origin main

  El .gitignore ya excluye backend/.env, venv, node_modules y frontend/dist.
  Comprueba en GitHub que NO se haya subido ningun .env.

  build.sh debe ser ejecutable. Si estas en Windows, en Git Bash antes del commit:
    chmod a+x build.sh
    git update-index --chmod=+x build.sh

---------------------------------------------------------------------
3. OPCION A (RAPIDA): BLUEPRINT CON render.yaml
---------------------------------------------------------------------
  1) En Render: New > Blueprint > elige tu repositorio.
  2) Render lee render.yaml y te propone crear la base "feedback-db" y el
     servicio web "feedback-sena" (region Ohio).
  3) Te pedira los valores marcados como secretos: ADMIN_USERNAME, ADMIN_PASSWORD,
     BREVO_API_KEY y MAIL_DEFAULT_SENDER (los dos ultimos puedes dejarlos vacios
     por ahora; ver seccion 6).
  4) Pulsa Apply y espera el primer despliegue (varios minutos).

  Nota: no pude ejecutar un Blueprint real al preparar este proyecto. Si Render
  rechaza algun campo del render.yaml, usa la Opcion B, que sigue los mismos valores.

---------------------------------------------------------------------
4. OPCION B (MANUAL)
---------------------------------------------------------------------
  4.1 Crear la base de datos
      New > PostgreSQL. Nombre: feedback-db. Region: Ohio (US East).
      Plan: Free. Al crearse, copia el "Internal Database URL".

  4.2 Crear el servicio web
      New > Web Service > conecta el repositorio.
        Name ............ feedback-sena  (aparecera en la URL publica)
        Region .......... Ohio (la MISMA que la base de datos)
        Branch .......... main
        Runtime ......... Python 3
        Root Directory .. (vacio: la raiz del repositorio)
        Build Command ... bash build.sh
        Start Command ... cd backend && uvicorn app:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"
        Instance Type ... Free
        Health Check .... /api/health   (en Advanced)

  4.3 Variables de entorno (Environment)
      DATABASE_URL ....... pega el Internal Database URL de la base
      SESSION_SECRET ..... pulsa "Generate" (clave larga y aleatoria)
      PYTHON_VERSION ..... 3.12.7
      NODE_VERSION ....... 20.18.0
      ADMIN_USERNAME ..... usuario del administrador inicial (ej: admin)
      ADMIN_PASSWORD ..... contrasena SEGURA del administrador
      LOAD_DEMO_DATA ..... false   (true = carga aprendices/instructores de ejemplo)
      MAIL_PROVIDER ...... brevo
      BREVO_API_KEY ...... tu API key de Brevo
      MAIL_DEFAULT_SENDER  correo remitente verificado en Brevo

      NO definas RENDER ni RENDER_EXTERNAL_URL: Render las crea solas.
      FRONTEND_URL es opcional; por defecto usa la URL publica del servicio y es la
      que se pone en los enlaces de "recuperar contrasena".

  4.4 Pulsa "Create Web Service" y espera a que el log muestre el servicio en vivo.

---------------------------------------------------------------------
5. VERIFICACIONES POST-DESPLIEGUE
---------------------------------------------------------------------
  [ ] En los Logs del build aparece: "[init_db] Esquema creado." (primera vez) y
      "[init_db] Administrador '...' creado."
  [ ] https://TU-SERVICIO.onrender.com/api/health responde {"status":"ok"}
  [ ] https://TU-SERVICIO.onrender.com/ muestra el login.
  [ ] Inicia sesion como Admin con ADMIN_USERNAME / ADMIN_PASSWORD.
  [ ] Admin > Crear y gestionar trimestres: crea uno activo.
  [ ] Prueba cargar aprendices/instructores o, para una demostracion rapida,
      despliega con LOAD_DEMO_DATA=true (ver usuarios de ejemplo en README.md).
  [ ] La recarga de pagina en /admin, /aprendiz o /instructor sigue funcionando.

  Usuarios de ejemplo (solo con LOAD_DEMO_DATA=true): ver README.md. Son credenciales
  conocidas: NO uses datos de ejemplo en un sistema real.

---------------------------------------------------------------------
6. LIMITACIONES DEL PLAN GRATUITO (importante)
---------------------------------------------------------------------
  - CORREO: los web services gratuitos de Render bloquean el trafico saliente a los
    puertos SMTP 25, 465 y 587. Por eso el proyecto envia por API HTTPS de Brevo
    (MAIL_PROVIDER=brevo). Sin BREVO_API_KEY el sistema funciona, pero NO enviara
    correos de recuperacion de contrasena ni las credenciales de las cargas masivas.
    Con Brevo la imagen de datos de registro llega como ARCHIVO ADJUNTO (no incrustada).
  - FOTOS DE INSTRUCTORES: el disco del plan gratuito es efimero; las fotos subidas
    desde la app se pierden en cada reinicio o nuevo despliegue (queda el avatar por
    defecto). Para conservarlas hace falta un disco persistente (plan de pago) o
    almacenamiento externo (por ejemplo Cloudinary o S3).
  - SUSPENSION: el servicio gratuito se duerme tras ~15 minutos sin trafico y la
    primera visita despues tarda cerca de un minuto en responder.
  - BASE DE DATOS GRATUITA: tiene limites propios (revisa https://render.com/free).

---------------------------------------------------------------------
7. SOLUCION DE PROBLEMAS
---------------------------------------------------------------------
  "Permission denied: ./build.sh"
      -> chmod a+x build.sh y git update-index --chmod=+x build.sh; commit y push.
  "npm: command not found" / error de Vite
      -> define NODE_VERSION=20.18.0 y vuelve a desplegar.
  "[init_db] ERROR: could not connect / connection refused"
      -> DATABASE_URL incorrecta o base en otra region. Usa el Internal Database URL
         y crea la base y el servicio en la MISMA region.
  Pagina en blanco o "Frontend no compilado"
      -> el build del frontend fallo; revisa el log del paso 1/3 de build.sh.
  No puedo iniciar sesion como admin
      -> el administrador solo se crea si ADMIN_USERNAME y ADMIN_PASSWORD estaban
         definidos en el despliegue. Definelos y haz "Manual Deploy > Deploy latest commit".
         Si cambias ADMIN_PASSWORD despues, el admin existente NO se actualiza
         (cambia la contrasena desde la app o directamente en la tabla administracion).
  Se cierra la sesion al reiniciar
      -> SESSION_SECRET no esta definida (cambia en cada arranque). Defínela.
  La app tarda ~1 minuto en abrir
      -> es el arranque en frio del plan gratuito.
  Error "relation ... does not exist"
      -> la BD se creo vacia sin pasar por init_db. Revisa el log de build.sh. Si
         borras las tablas, vuelve a desplegar para que init_db las cree.
  Los correos no llegan
      -> revisa MAIL_PROVIDER=brevo, BREVO_API_KEY y que MAIL_DEFAULT_SENDER este
         verificado en Brevo; mira los logs del servicio.

---------------------------------------------------------------------
8. PROBLEMAS CRITICOS DETECTADOS EN EL PROYECTO (leer antes de publicar)
---------------------------------------------------------------------
  - Las contrasenas se guardan EN TEXTO PLANO en la base de datos (asi funciona el
    proyecto original). Antes de usarlo con usuarios reales deben guardarse con hash
    (por ejemplo bcrypt/argon2). Esto exige cambiar el login y las migraciones.
  - La contrasena de aplicacion de Gmail que estaba escrita en el codigo del proyecto
    original debe REVOCARSE; ya no se usa aqui, todo sale de variables de entorno.
  - Los datos de ejemplo (LOAD_DEMO_DATA=true) tienen credenciales publicas conocidas.
