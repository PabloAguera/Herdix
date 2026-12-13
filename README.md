# Herdix

Aplicación web de gestión ganadera para explotaciones bovinas y equinas. Permite llevar el censo de animales, registrar nacimientos, reproducción, compras, ventas y gastos de la explotación, con un asistente IA integrado que responde preguntas en lenguaje natural sobre los datos de la explotación.

---

## Tecnologías

### Backend
- **FastAPI** — Framework REST API
- **SQLAlchemy 2** — ORM
- **Alembic** — Migraciones de base de datos
- **PostgreSQL 16** — Base de datos
- **Pydantic 2** — Validación de esquemas
- **python-jose** — JWT (autenticación)
- **passlib + bcrypt** — Hashing de contraseñas
- **OpenAI SDK** — Cliente para Groq API (compatible con OpenAI)
- **httpx** — Envío de correos con la API de Brevo
- **Uvicorn** — Servidor ASGI

### Frontend
- **React 18** + **TypeScript**
- **Vite** — Build tool
- **React Router 6** — Enrutado
- **Zustand** — Gestión de estado (con persistencia en localStorage)
- **Tailwind CSS** — Estilos
- **Radix UI** — Componentes accesibles (Dialog, Select, Toast, Dropdown, etc.)
- **Lucide React** — Iconos
- **Axios** — Cliente HTTP

### Infraestructura
- **Docker Compose** — Orquestación de servicios en local (PostgreSQL + Backend)
- **Groq API** — Inferencia LLM gratuita (modelo `openai/gpt-oss-120b`)
- **Vercel** — Hosting del frontend (build estático + PWA instalable)
- **Render** — Hosting del backend (contenedor Docker, plan Starter)
- **Neon** — PostgreSQL gestionado en la nube (capa gratuita)
- **Brevo** — Envío de correos transaccionales (capa gratuita, 300 correos/día)

---

## Funcionalidades implementadas

### Autenticación y usuarios
- **Registro abierto con verificación de email**: cualquiera puede crear su cuenta, pero no puede entrar hasta pulsar el enlace que recibe por correo (caduca en 48 h, se puede reenviar desde el login)
- Login con email y contraseña, token JWT (el email no distingue mayúsculas)
- **Recuperar contraseña**: "¿La has olvidado?" envía un enlace de un solo uso que caduca en 30 minutos
- **Cambiar contraseña** desde Ajustes → Tu cuenta
- Al cambiar o restablecer la contraseña **se cierran las sesiones abiertas en el resto de dispositivos** (`token_version` dentro del JWT)
- **Límite de intentos** en login (5 por email cada 5 min), registro y envío de correos, contra fuerza bruta y spam
- Los enlaces de los correos se guardan solo como hash SHA-256 en la BD, y las respuestas de "olvidé mi contraseña" son idénticas exista o no la cuenta
- Roles por ganadería: **admin**, **colaborador** y **solo lectura** (`lector`)
- Sistema de invitaciones mediante enlace: el admin genera un enlace `/invitacion/<token>`; quien lo abre se une a la ganadería con acceso de **solo lectura**, y el admin puede ascenderlo después a colaborador. Si aún no tiene cuenta, se le lleva al registro y la invitación se aplica sola al confirmar el correo
- Un usuario puede pertenecer a varias ganaderías con roles distintos en cada una

### Gestión de ganaderías
- Crear ganaderías de tipo **bovino** o **equino**
- Renombrar (solo admin)
- Listar miembros, cambiarles el rol entre solo lectura y colaborador, y expulsarlos (solo admin)
- Generar y revocar enlaces de invitación (solo admin)

### Censo de animales
- Alta, edición y baja de animales en el censo activo
- Campos: crotal, nombre, sexo, rol (madre / padre / recría), fecha de nacimiento, composición racial
- **Crotal provisional**: si al nacer aún no se tiene el crotal de la Consejería, se asigna un identificador `PROV-XXXXXXXX` y el animal aparece como pendiente hasta que se ponga el oficial
- **Cambio de crotal**: cada animal admite **un cambio de crotal, sin plazo** (normalmente provisional → oficial). Después queda fijo para los colaboradores; el **admin** de la ganadería puede corregirlo siempre (p. ej. una errata), confirmándolo antes de guardar. Al cambiarlo se actualizan genealogía, nacimientos, preñeces, compras y ventas
- **Composición racial automática**: al registrar un nacimiento, la genética de la cría se calcula automáticamente promediando la composición de ambos progenitores. Si solo se conoce la madre, hereda su composición. Razas con menos del 10% se agrupan como "otro"
- Genealogía: cada animal guarda referencia a madre y padre
- **Ordenación del censo**: por edad de mayor a menor (por defecto), de menor a mayor, o por sexo (machos primero y, dentro de cada sexo, de mayor a menor edad)
- **Observaciones**: nota libre por animal (vacunas, tratamientos…) que se ve y se edita en su ficha. Se conserva en el historial cuando el animal sale, y el asistente la lee al consultar un animal

### Salidas del censo
- Al registrar la salida de un animal (venta, muerte natural, sacrificio, depredador, cesión), el animal pasa al historial de salidas, que se consulta en la página Bajas
- El historial conserva todos los datos del animal más fecha de salida y motivo
- Si la salida es por venta con precio, se crea automáticamente un registro en ventas
- **Deshacer una salida**: al eliminar una venta o una baja desde la página Bajas, el animal vuelve al censo activo con sus datos y la venta deja de contar en los totales

### Nacimientos
- Registro de nacimientos con fecha, sexo de la cría, madre y padre
- La cría se crea automáticamente en el censo activo si no existe
- Filtros por año

### Reproducción (preñeces)
- Registro de preñeces activas con fecha de cubrición, padre y notas
- **Una sola preñez activa por madre**: las que ya tienen una aparecen como "ya registrada" y no se pueden elegir hasta confirmar el parto o eliminarla
- Fecha esperada de parto calculada automáticamente (bovino: 9 meses, equino: 11 meses)
- Visualización de días restantes para el parto
- Confirmación del parto para archivar la preñez
- Alertas en el dashboard para partos esperados en menos de 10 días

### Bajas (ventas y otras salidas)
- Página **Bajas** (antes "Ventas"): reúne las ventas y el resto de salidas del censo (muerte natural, depredador, sacrificio, cesión)
- "Registrar baja" con selector de motivo. En una venta se indican fecha, comprador, precio y destino (**carne** o **vida**); en el resto de motivos, fecha e indemnización opcional
- **Varios animales a la vez**: se pueden elegir uno o varios animales del censo (con buscador), con los mismos datos y precio por animal. Cada animal queda como una baja individual y es todo o nada: si uno falla, no se registra ninguno
- Listado de salidas filtrable por año y por motivo (venta, muerte natural, depredador, sacrificio, cesión)
- Se crea automáticamente al registrar una salida por venta con precio

### Compras
- Registro de compras de animales con fecha, vendedor y precio
- Historial de compras filtrable por año
- **Deshacer una compra**: al eliminarla desde Compras, el animal sale también del censo

### Vacunación
- Registro de vacunas y tratamientos: animal, vacuna / tratamiento y fecha, por años como Ventas
- Se pueden elegir **varios animales a la vez** (cada uno queda como una fila); un mismo animal puede aparecer varias veces en el año
- Buscador por animal o vacuna y sugerencias con las vacunas ya usadas
- Los registros siguen al animal si cambia de crotal o sale del censo

### Gastos
- Página **Gastos** en el menú, con pestañas: **Resumen**, **Alimentación**, **Veterinario**, **Fincas** y **Otros**
- Cada gasto tiene fecha, tipo, vendedor (o veterinario), precio y notas
  - Alimentación: Pienso, Tacos, Forraje, Paja, Rollos, Otros
  - Veterinario: Medicamentos, Inseminación, Partos, Herraje, Otros
  - Fincas: Abonos, Herbicidas, Semillas, Cal, Otros
  - Otros: tipo libre (gasóleo, seguros, reparaciones…), con sugerencias de los ya usados
- En cada categoría: total del año, desglose por tipo y lista de gastos (editar y borrar)
- **Resumen**: gasto de cada año por categoría y total, con gráfico de barras; pulsando una cifra se abre esa categoría y año
- Vendedores con autocompletado a partir de los ya usados
- Los tipos fijos están en `backend/app/models/gasto.py` y `frontend/src/lib/gastos.ts` (añadir uno no necesita migración)

### Dashboard
- Total de animales en censo activo
- Nacimientos y ventas del año en curso
- Preñeces activas
- Banner de alertas para partos próximos (rojo ≤ 3 días, ámbar 4-10 días)
- Accesos rápidos a todas las secciones

### Búsqueda global
- Buscador en la barra superior que filtra animales del censo por nombre o crotal en tiempo real
- Navega directamente al detalle del animal seleccionado

### PWA (app instalable)
- El frontend es una **Progressive Web App**: se puede instalar en el móvil (Android/iOS) o en el escritorio directamente desde el navegador, sin pasar por una tienda de aplicaciones
- Una vez instalada, se abre a pantalla completa como una app nativa, sin barra de navegador
- Funciona offline para la carga inicial de la interfaz (los datos siempre requieren conexión, no se cachean)

### Asistente IA
- Chat en lenguaje natural para consultar datos de la ganadería
- Basado en Groq (plan gratuito con cuota diaria por cuenta; si se agota, el asistente lo avisa con un mensaje claro en vez de fallar)
- El agente dispone de **12 herramientas** para consultar la base de datos en tiempo real; entre todas cubren los datos de todas las páginas:
  - `estadisticas_ganaderia` — Resumen como el de inicio: censo, crotales pendientes, nacimientos, ventas y salidas del año, preñeces, partos próximos e ingresos y gastos del año
  - `listar_animales` — Censo con edad, madre, padre y observaciones; filtros por sexo, rol, raza, nombre, año de nacimiento, observaciones o crotal provisional
  - `detalle_animal` — Ficha completa de un animal por crotal
  - `listar_nacimientos` — Nacimientos con filtros por año, sexo o madre
  - `hijos_de_animal` — Crías de un animal con datos de venta si aplica
  - `listar_salidas` — Salidas por año, motivo, rol o sexo, con recuentos por motivo, rol y sexo
  - `listar_compras` — Compras por año o vendedor, con rol y sexo del animal y si sigue en el censo
  - `balance_economico` — Ingresos por ventas, indemnizaciones, compras, gastos y balance por año
  - `listar_ventas` — Ventas con rol, sexo, raza, comprador, precio y destino, con recuentos por rol y sexo (p. ej. "¿cuántas madres vendí este año?")
  - `listar_prenyeces` — Preñeces activas con días para el parto (y, si se pide, los partos ya confirmados)
  - `listar_vacunaciones` — Vacunas y tratamientos por año, animal o vacuna (p. ej. "¿cuándo vacuné a Mora?")
  - `resumen_gastos` — Gastos por año, categoría, tipo o vendedor (p. ej. "¿cuánto gasté en pienso este año?")
- Responde en español usando nombres de animales como identificador principal
- Historial de conversaciones persistente por ganadería (localStorage)
- **Límites de uso** para que nadie lo use para otros fines y dispare el gasto: 10 preguntas por minuto y 100 al día por persona, 1.500 al día entre todos, mensajes de hasta 2.000 caracteres y solo los últimos 20 mensajes del historial. Solo responde sobre la ganadería. Se ajustan con `AGENTE_PREGUNTAS_USUARIO_MINUTO`, `AGENTE_PREGUNTAS_USUARIO_DIA` y `AGENTE_PREGUNTAS_TOTAL_DIA` (con 0 se apaga el asistente). Los contadores están en memoria: se reinician si el backend se reinicia
- **Dictado por voz**: se puede preguntar hablando en vez de escribir (reconocimiento de voz nativo del navegador, sin backend ni claves adicionales; funciona en Chrome/Edge y navegadores basados en Chromium, incluido Android)

---

## Estructura del proyecto

```
herdix/
├── backend/
│   ├── app/
│   │   ├── core/          # Configuración, seguridad, dependencias
│   │   ├── db/            # Conexión a base de datos
│   │   ├── models/        # Modelos SQLAlchemy
│   │   ├── routers/       # Endpoints API
│   │   ├── schemas/       # Esquemas Pydantic
│   │   ├── services/      # Envío de correos (Brevo)
│   │   └── tests/         # Tests (pytest)
│   ├── alembic/           # Migraciones de base de datos
│   ├── entrypoint.sh      # Arranque en producción (migra + levanta uvicorn en $PORT)
│   └── requirements.txt
├── frontend/
│   ├── public/             # Iconos PWA, manifest, assets estáticos
│   ├── src/
│   │   ├── api/           # Clientes Axios por recurso
│   │   ├── components/    # Componentes reutilizables (auth, layout, ui)
│   │   ├── lib/           # Utilidades (crotal, gastos, errores, invitaciones)
│   │   ├── pages/         # Páginas de la aplicación
│   │   ├── router/        # Definición de rutas
│   │   ├── stores/        # Stores Zustand
│   │   └── types/         # Tipos TypeScript
│   ├── vercel.json         # Fallback SPA para Vercel
│   └── package.json
├── docker-compose.yml
├── render.yaml             # Blueprint de despliegue del backend en Render
└── .env
```

---

## Variables de entorno

Crear un archivo `.env` en la raíz del proyecto (el mismo directorio que `docker-compose.yml`). **Importante:** `docker-compose.yml` interpola sus valores desde este `.env` de la raíz, no desde `backend/.env` — ambos deben mantenerse sincronizados si se usan los dos.

```env
# Base de datos
POSTGRES_USER=herdly
POSTGRES_PASSWORD=herdly_secret
POSTGRES_DB=herdly_db

# Seguridad JWT
SECRET_KEY=xxxxxxxxxxxxxxxxxxxx  # generar con: openssl rand -hex 32
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Groq API (gratuito en console.groq.com)
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx

# URL del frontend (para los enlaces de los correos)
FRONTEND_URL=http://localhost:5173

# Correo (Brevo). Vacío en local: los correos salen en el log del backend
BREVO_API_KEY=
EMAIL_REMITENTE=tu@email.com
```

En local no hace falta configurar Brevo: el contenido de cada correo (con su enlace de verificación o de restablecer contraseña) se escribe en el log del backend (`docker logs herdix_backend`).

Variables internas del backend (configuradas en `docker-compose.yml`, con valor por defecto si no están en el `.env`):

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `DATABASE_URL` | postgresql://herdly:herdly_secret@db/herdly_db | Conexión a PostgreSQL (compuesta a partir de `POSTGRES_USER/PASSWORD/DB`) |
| `SECRET_KEY` | (cambiar en producción) | Clave para firmar JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 60 | Expiración del token |
| `AGENTE_MODEL` | `openai/gpt-oss-120b` | Modelo LLM del agente (Groq retiró `llama-3.3-70b-versatile` el 17/06/2026) |
| `FRONTEND_URL` | `http://localhost:5173` | URL pública del frontend, para construir los enlaces de los correos |
| `BREVO_API_KEY` | (vacía) | Clave de la API de Brevo. Si está vacía, los correos no se envían y se escriben en el log |
| `EMAIL_REMITENTE` / `EMAIL_REMITENTE_NOMBRE` | — / `Herdix` | Remitente de los correos (debe estar verificado en Brevo) |
| `CORS_ORIGINS` | `https://herdix.vercel.app,http://localhost:5173` | Dominios permitidos para llamar a la API (separados por comas). Solo aplica en producción; en local se permite cualquier origen |

Variable del **frontend** (Vite, solo necesaria en producción):

| Variable | Descripción |
|---|---|
| `VITE_API_URL` | URL completa del backend desplegado, ej. `https://herdix-backend.onrender.com`. En local no hace falta: se usa el proxy de Vite hacia `/api` |

---

## Puesta en marcha

### Requisitos
- Docker y Docker Compose

### Arrancar
```bash
docker compose up --build -d
```

El backend estará disponible en `http://localhost:8000`.

Para el frontend en desarrollo:
```bash
cd frontend
npm install
npm run dev
```

### Migraciones
Las migraciones se aplican automáticamente al arrancar el contenedor del backend.

Para crear una nueva migración tras cambios en los modelos:
```bash
docker exec herdix_backend alembic revision --autogenerate -m "descripcion"
docker exec herdix_backend alembic upgrade head
```

### Tests
Los tests usan una base de datos aparte (`herdly_test_db`), que se crea sola al levantar PostgreSQL con Docker Compose:
```bash
docker exec herdix_backend pytest
```
No llaman a servicios externos: los correos se guardan en memoria y Groq y Brevo se simulan.

---

## Despliegue en producción

Stack dimensionado para ~70-100 usuarios totales y ~20 concurrentes en pico (todo gratis salvo el backend en Render, 7 $/mes):

- **Neon** (PostgreSQL gestionado, capa gratuita permanente)
- **Render** (backend en Docker, instancia **Starter**, 7 $/mes — siempre encendida; con la capa gratuita se "dormía" tras 15 min sin uso y tardaba ~1 min en despertar)
- **Vercel** (frontend estático + PWA, capa gratuita)

### 1. Base de datos (Neon)
1. Crear cuenta en [neon.tech](https://neon.tech) y un proyecto nuevo.
2. Copiar la **connection string "pooled"** (no la directa) — Neon la muestra en el dashboard del proyecto.
3. Guardarla, se usará como `DATABASE_URL` en Render.

### 2. Backend (Render)
1. Crear cuenta en [render.com](https://render.com) y conectar el repositorio `PabloAguera/Herdix`.
2. Render detectará el `render.yaml` de la raíz del repo (Blueprint) y propondrá crear el servicio `herdix-backend` automáticamente. Si prefieres crearlo a mano: **New → Web Service**, runtime **Docker**, `dockerfilePath: backend/Dockerfile`, `dockerContext: backend`.
3. Rellenar las variables de entorno marcadas como manuales en el Blueprint (o en Settings → Environment si se crea a mano):
   - `DATABASE_URL` → la connection string pooled de Neon
   - `GROQ_API_KEY` → tu clave de [console.groq.com](https://console.groq.com)
   - `BREVO_API_KEY` y `EMAIL_REMITENTE` → ver paso 2b
   - `FRONTEND_URL` → la URL de Vercel (paso 3), p. ej. `https://herdix.vercel.app`
   - `CORS_ORIGINS` → se rellena en el paso 4, una vez se conozca la URL de Vercel
   - `SECRET_KEY` se genera sola (`generateValue: true` en el Blueprint); si se crea a mano, generarla con `openssl rand -hex 32`
4. Al desplegar, Render asigna una URL tipo `https://herdix-backend.onrender.com`. Anotarla, se usará como `VITE_API_URL` en Vercel.

### 2b. Correo (Brevo)
Se usa la API HTTP de Brevo y no SMTP porque el plan gratuito de Render bloquea los puertos SMTP salientes.
1. Crear cuenta gratuita en [brevo.com](https://www.brevo.com).
2. **Senders, Domains & Dedicated IPs → Senders → Add a sender**: añadir el email remitente (p. ej. tu Gmail) y confirmarlo desde el correo que envía Brevo.
3. **SMTP & API → API Keys → Generate a new API key**.
4. En Render: `BREVO_API_KEY` = la clave, `EMAIL_REMITENTE` = el email verificado.

**Si Brevo bloquea la IP del servidor.** Pasados 30 días sin ver IP nuevas, Brevo activa el bloqueo de IP desconocidas y rechaza los envíos con `401 unrecognised IP address` aunque la clave sea válida. Para evitarlo, autorizar en Brevo (**Settings → Security → Authorized IPs**) todas las IP de salida de Render (servicio → **Connect → Outbound**). El log de Render lo indica con el mensaje `Brevo está bloqueando la IP de este servidor`.

Brevo caduca las claves tras **90 días sin uso**. Para evitarlo, el backend hace una llamada de comprobación a Brevo al arrancar y después **una vez al día**, así que la clave se mantiene activa aunque nadie se registre ni recupere la contraseña. En los logs de Render aparece al arrancar `Clave de Brevo válida` o, si algo falla, `La clave de Brevo no es válida o ha caducado` con instrucciones.

Con un remitente `@gmail.com` algunos correos pueden acabar en spam. Si en el futuro se compra un dominio propio, verificarlo en Brevo (registros DKIM/DMARC) y usar un remitente tipo `no-responder@tudominio.es` lo soluciona.

### 3. Frontend (Vercel)
1. Crear cuenta en [vercel.com](https://vercel.com) e importar el mismo repositorio.
2. En la configuración del proyecto, **Root Directory** → `frontend` (importante, si no Vercel intentará compilar el repo entero).
3. Añadir la variable de entorno `VITE_API_URL` con la URL de Render del paso anterior (ej. `https://herdix-backend.onrender.com`).
4. Desplegar. Vercel asigna una URL tipo `https://herdix.vercel.app`.

### 4. Cerrar el círculo (CORS)
Volver a Render y actualizar `CORS_ORIGINS` con la URL final de Vercel (ej. `https://herdix.vercel.app`), separando por comas si hay más de un dominio. Redesplegar el backend para que aplique el cambio.

### 5. Instalar como app en el móvil
Con el frontend desplegado en Vercel (HTTPS, requisito de las PWA):
- **Android (Chrome)**: menú ⋮ → "Instalar aplicación" o "Añadir a pantalla de inicio".
- **iOS (Safari)**: botón compartir → "Añadir a pantalla de inicio".

La app queda con su propio icono, se abre a pantalla completa y no requiere abrir el navegador manualmente.

### 6. Copias de seguridad
Neon (plan gratuito) solo permite volver atrás 6 horas y guarda 1 snapshot manual. Por eso hay una copia diaria propia: el workflow `.github/workflows/copia-seguridad.yml` se ejecuta cada noche a las 03:00 UTC, hace un `pg_dump` completo de producción, comprueba que se puede leer, lo cifra con AES-256 (GPG) y lo guarda como artefacto durante **30 días**. Si falla, GitHub avisa por correo. Coste: dentro de lo gratuito de GitHub Actions y de Neon.

**Configuración (una vez).** En GitHub → repositorio → *Settings → Secrets and variables → Actions → New repository secret*:
- `BACKUP_DATABASE_URL`: la connection string **directa** de Neon (en el panel de Neon, *Connect* con *Connection pooling* desactivado: el host no lleva `-pooler`). `pg_dump` no funciona bien a través del pooler.
- `BACKUP_PASSPHRASE`: una contraseña larga para cifrar las copias. **Guárdala fuera de GitHub** (gestor de contraseñas): sin ella las copias no se pueden abrir.

Para probarla: pestaña *Actions → Copia de seguridad → Run workflow*. Al terminar, la copia aparece en la ejecución, en *Artifacts*.

**Restaurar una copia.** Mejor primero en una base de datos nueva (p. ej. una rama de Neon), comprobar y después apuntar el backend a ella:
1. Descargar el artefacto desde *Actions → Copia de seguridad → (ejecución del día) → Artifacts* y descomprimir el zip.
2. Descifrar (pide la contraseña): `gpg --output herdix.dump --decrypt herdix-AAAA-MM-DD.dump.gpg`
3. Restaurar con un `pg_restore` de versión 18 o superior (o con Docker: `docker run --rm -v "$PWD:/c" postgres:18 pg_restore ...`):
   `pg_restore --no-owner --no-privileges --clean --if-exists -d "<connection string directa>" herdix.dump`
4. Si se ha restaurado en una base nueva, cambiar `DATABASE_URL` en Render y redesplegar.

Antes de desplegar migraciones que cambien la estructura de tablas existentes, conviene además hacer el snapshot manual en Neon (*Backup & restore*).

---

## Roles y permisos

| Acción | Admin | Colaborador | Solo lectura |
|---|---|---|---|
| Ver todas las páginas (animales, nacimientos, reproducción, ventas, compras, gastos, vacunación) | ✓ | ✓ | ✓ |
| Usar el asistente IA (solo consulta datos) | ✓ | ✓ | ✓ |
| Dar de alta, editar y eliminar animales | ✓ | ✓ | — |
| Registrar nacimientos, ventas, compras, gastos y vacunaciones | ✓ | ✓ | — |
| Gestionar preñeces | ✓ | ✓ | — |
| Cambiar el crotal de un animal (una vez) | ✓ | ✓ | — |
| Corregir un crotal ya cambiado | ✓ | — | — |
| Renombrar la ganadería | ✓ | — | — |
| Crear y revocar invitaciones | ✓ | — | — |
| Ver miembros, cambiarles el rol y expulsarlos | ✓ | — | — |

Quien se une con una invitación entra siempre como **solo lectura**. El rol se comprueba en el backend en cada petición (`require_editor` y `require_admin` en `core/deps.py`), así que un cambio de rol se aplica al momento; el frontend (`usePermisos`) solo oculta los botones. **Todo endpoint nuevo que escriba datos debe usar `require_editor`**: `test_roles.py` recorre todas las rutas y falla si alguno se queda sin proteger.

---

## Privacidad y seguridad

- Registro abierto, pero solo se puede entrar tras verificar el email
- Las contraseñas se almacenan con bcrypt; los tokens de los enlaces por correo, como hash SHA-256
- Límite de intentos en login, registro y recuperación de contraseña
- Límites de uso del asistente IA por persona y en total, para acotar el gasto
- Cambiar o restablecer la contraseña invalida todas las sesiones abiertas
- Todos los endpoints verifican que el usuario pertenece a la ganadería que consulta
- PostgreSQL no debe exponerse al exterior (sin mapeo de puerto `5432` en producción)
- En producción usar HTTPS (recomendado: Caddy como proxy inverso)

---

## Pendiente

Ideas ya habladas que aún no están implementadas:

- **Registro de actividad**: ver qué acciones se hacen en cada ganadería y quién las hace (página Actividad e historial en la ficha de cada animal)
- **Roles**: poder ascender a un colaborador a admin (varios admins por ganadería)
- **Invitaciones entre dispositivos**: ahora la invitación pendiente se guarda en el navegador donde se abrió el enlace; si se confirma el correo en otro dispositivo hay que volver a abrir el enlace. La idea es enviarla con el registro y aplicarla en el servidor
- **Ingresos en el dashboard**: volver a mostrar el importe del año y, con él, un balance ingresos − gastos. Las ventas sueltas que lo falseaban ya no cuentan (ver changelog del 2026-12-10)
- **Eliminar mi cuenta** (RGPD)

---

## Changelog

Los cambios relevantes se registran aquí al modificar funcionalidades existentes o añadir nuevas.

| Fecha | Cambio |
|---|---|
| 2026-12-13 | **Eliminar ganaderías con papelera.** Solo el admin, desde Ajustes, y hay que escribir el nombre de la ganadería para confirmar. La ganadería no se borra: se marca (`eliminada_en`, migración `e7f8a9b0c1d2`) y deja de verse para todos sus miembros (`get_ganaderia_usuario`, la lista de ganaderías, invitaciones y avisos la ignoran). Durante 30 días el admin la ve en "Papelera" y puede restaurarla con todos sus datos y miembros (salvo que ya administre otra de la misma especie); después la tarea diaria del backend la borra definitivamente (`services/papelera.py`). Endpoints `POST /ganaderias/{id}/eliminar`, `GET /ganaderias/papelera`, `POST /ganaderias/{id}/restaurar`. Tests: `test_papelera.py`. |
| 2026-12-13 | **Rediseño visual.** Paleta sacada del logo (verde bosque `#2F5038`, arena y fondo crema `#F9F7EF`) en las variables de `index.css`; tipografías Inter (texto) y Fraunces (títulos y cifras) incluidas en `src/assets/fuentes` (licencia OFL) y guardadas para uso sin conexión; iconos de vaca (Phosphor Icons, MIT) y caballo (Tabler Icons, MIT) en `components/icons/IconosEspecies.tsx` en lugar del filete y los emojis, y para Nacimientos el animal de la especie con un «+» en lugar del bebé; Reproducción con el icono de ADN en lugar del corazón; Inicio con un único bloque "Hoy en tu ganadería" (partos y avisos ordenados por urgencia) y tarjetas de cifras uniformes; logo con fondo transparente (de 4,9 MB a 190 KB), emblema para el menú plegado, favicon "H" e iconos de la PWA nuevos; colores del calendario más apagados. |
| 2026-12-13 | **Copia de seguridad diaria.** Workflow de GitHub Actions (`.github/workflows/copia-seguridad.yml`) que cada noche vuelca la base de datos de producción con `pg_dump`, comprueba la copia, la cifra (AES-256) y la guarda 30 días como artefacto. Secretos `BACKUP_DATABASE_URL` y `BACKUP_PASSPHRASE`. Instrucciones de configuración y restauración en "Despliegue → 6. Copias de seguridad". |
| 2026-12-11 | **"Ventas" pasa a llamarse "Bajas".** Nuevo nombre en el menú, el título, la ruta (`/bajas`; `/ventas` redirige), el acceso rápido y la tarjeta del inicio, que ahora cuenta todas las bajas del año con el desglose "N ventas · M por otros motivos". El botón "Registrar baja" tiene selector de motivo: con venta pide precio, comprador y destino; con el resto, indemnización opcional. `POST /animales/ventas-lote` acepta `motivo_salida` y `precio` opcional. La página se renombra a `BajasPage.tsx`. |
| 2026-12-11 | **Confirmación al quitar un miembro.** En Ajustes → Miembros, el botón de eliminar abre un diálogo con el nombre, el correo y el rol antes de quitar a nadie de la ganadería (antes se eliminaba al momento). Si falla, ahora se muestra el error. |
| 2026-12-11 | **Límites del asistente IA.** 10 preguntas por minuto y 100 al día por persona y 1.500 al día en total (configurables por variable de entorno; con 0 se apaga). Mensajes de hasta 2.000 caracteres; del historial solo se envían los 20 últimos mensajes, recortados a 4.000 caracteres, y solo con los roles `user` y `assistant` (antes se podía colar uno `system`). El prompt limita las respuestas a la ganadería. La página del asistente muestra el motivo real del error (antes decía que faltaba `ANTHROPIC_API_KEY`). Corregido además un fallo del límite de intentos si se configuraba a 0. Tests nuevos: `test_agente_limites.py`. |
| 2026-12-11 | **El asistente ve todas las páginas.** `estadisticas_ganaderia` devuelve lo mismo que el inicio (año en curso, partos próximos, economía). `listar_animales` añade edad, madre, padre, observaciones, recuentos y filtros por nombre, año de nacimiento, observaciones y crotal provisional. `listar_compras` incluye rol, sexo y raza del animal aunque ya haya salido. `listar_prenyeces` puede incluir los partos confirmados. `listar_nacimientos` devuelve recuentos por sexo, madre y padre; `resumen_gastos` lista hasta 100 gastos; `listar_vacunaciones` indica los animales a los que les falta una vacuna. Nueva herramienta `balance_economico`. Tests nuevos: `test_agente_completo.py` (incluye una prueba que ejecuta todas las herramientas). |
| 2026-12-11 | **Asistente: ventas por rol y sexo.** `listar_ventas` no devolvía el rol ni el sexo de los animales vendidos (no podía responder "¿cuántas madres vendí?") y solo veía las ventas con precio. Ahora sale del historial como la página Ventas, devuelve rol, sexo, raza, edad al venderse, comprador, precio y destino, admite filtros de rol, sexo y destino, e incluye recuentos (`por_rol`, `por_sexo`, `por_destino`) y el importe total. `listar_salidas` gana filtros de rol y sexo y recuentos; la lista de motivos de su descripción era incorrecta (`muerte_natural`, `otro`) y hacía fallar la consulta. Los filtros toleran mayúsculas, acentos y guiones bajos, y un error en una herramienta ya no tumba la conversación. El prompt explica el vocabulario ganadero (madre, recría, "vacas"). Tests nuevos: `test_agente_ventas.py`. |
| 2026-12-11 | **Menú lateral en el móvil.** En pantallas medianas y grandes (móvil en horizontal, tablet, ordenador) el menú se puede plegar para dejar solo los iconos; la preferencia se guarda en el navegador y la primera vez sale plegado si la pantalla es muy baja. Ajustes pasa a ser la última entrada de la lista (antes estaba al fondo del panel y en el móvil en vertical quedaba fuera de la pantalla), el panel usa la altura visible real (`h-dvh`) y es más compacto en el móvil. |
| 2026-12-11 | **Paginación.** Las tablas de Animales, Nacimientos, Reproducción, Ventas, Compras, Gastos y Vacunación muestran 25 filas por página (componente `Paginacion`, constante `FILAS_POR_PAGINA`). Los controles solo aparecen si hay más de 25 filas; se vuelve a la primera página al cambiar de año, filtro, búsqueda u orden. Los totales, el buscador y los filtros siguen trabajando sobre la lista completa. |
| 2026-12-11 | **Nueva página Vacunación.** Tabla `vacunaciones` (migración `f2a3b4c5d6e7`) con animal, vacuna / tratamiento y fecha. Endpoints `/ganaderias/{id}/vacunaciones` (listar por año, registrar para uno o varios animales en una sola transacción, borrar) y `/vacunaciones/sugerencias`. La vacuna se guarda con la misma escritura que la primera vez que se usó, para que agrupe bien. El cambio de crotal actualiza también sus vacunaciones. Nueva herramienta del asistente `listar_vacunaciones`. Tests nuevos: `test_vacunaciones.py`. |
| 2026-12-11 | **Eliminada la página Historial.** Duplicaba Ventas (salidas) y Compras (entradas). Se quitan la página, su ruta `/historial`, la entrada del menú y el acceso rápido del inicio, que pasa a ser "Registrar gasto". La página Ventas gana un filtro por motivo de salida. El historial de salidas sigue en la base de datos y en la API (lo usan Ventas, el inicio, la ficha de los animales que ya salieron y el asistente). |
| 2026-12-11 | **Deshacer compras.** Eliminar una compra borra también el animal del censo, sin casilla (antes era opcional y venía sin marcar); el diálogo indica qué animal se elimina. `DELETE /compras/{id}` usa ahora `eliminar_animal=true` por defecto. En Nacimientos se mantiene la casilla opcional. |
| 2026-12-11 | **Deshacer ventas y bajas.** Eliminar una salida (desde Ventas o Historial) devuelve el animal al censo con los datos que tenía (incluidas las observaciones) y borra su venta, así que deja de contar en el inicio y en los totales. No se devuelve si se vendió con "¿No está en el censo?" (crotal `HIST-`) ni si ya se había vuelto a dar de alta. `DELETE /animales/historial/{crotal}` responde ahora 200 con `{"devuelto_al_censo": bool}`. Tests nuevos: `test_deshacer_salida.py`. |
| 2026-12-11 | **Aviso en pantalla si el correo no sale.** Los correos se envían durante la petición en vez de en segundo plano, para saber si Brevo los acepta. Si falla el de verificación, la cuenta se crea igual y la pantalla lo dice (`correo_enviado: false` en la respuesta de `/auth/register`) con un botón para reenviarlo; `/auth/reenviar-verificacion` y `/auth/olvide-password` responden 503 con un mensaje claro (con un email desconocido siguen respondiendo lo mismo que siempre). El log de Render distingue el bloqueo de IP de Brevo de una clave caducada. Tests nuevos: `test_correo_fallido.py`. |
| 2026-12-10 | **Una sola preñez activa por madre.** El backend responde 409 si la madre ya tiene una preñez sin confirmar, y en el formulario aparece al final de la lista como "ya registrada", sin poder elegirse. Corregido además un fallo de permisos: al registrar preñeces y compras no se comprobaba que el `ganaderia_id` del cuerpo fuera el de la URL, así que un usuario podía escribir en una ganadería ajena llamando directamente a la API. Tests nuevos: `test_reproduccion.py`. |
| 2026-12-10 | **Ordenación del censo.** Selector en la página Animales: edad de mayor a menor (por defecto), de menor a mayor, o sexo (machos primero, de mayor a menor edad). Antes no había un orden definido. Se ordena en el navegador y se combina con el buscador y los filtros. |
| 2026-12-10 | **Observaciones en cada animal.** Texto libre (máx. 2000 caracteres) en la ficha del animal, editable por admin y colaboradores. Nueva columna `observaciones` en `animales` y `animales_historial` (migración `e1f2a3b4c5d6`): al salir del censo se copia al historial, aparte de las notas de la salida. Se guarda con el `PATCH` de animales y la herramienta `detalle_animal` del asistente la incluye. Tests nuevos: `test_observaciones.py`. |
| 2026-12-10 | **Borrar un registro y su animal a la vez.** Al eliminar un nacimiento o una compra (en Nacimientos, Compras e Historial → Entradas) se puede marcar "Eliminar también el animal del censo", sin marcar por defecto; solo aparece si el animal sigue en el censo. Nuevo parámetro `?eliminar_animal=true` en los dos `DELETE` y componente `DialogEliminarRegistro`. El buscador de la barra superior recarga el censo al entrar en él (antes solo al cambiar de ganadería, y no veía las altas y bajas recientes). Tests nuevos: `test_eliminar_con_animal.py`. |
| 2026-12-10 | **El inicio coincide siempre con las páginas.** Al borrar una salida se borra también su venta en `ventas_anio` (antes quedaba suelta y el inicio y el asistente la seguían contando). Las ventas sueltas antiguas siguen en la tabla pero se ignoran: las ventas se leen siempre con `ventas_vigentes()` (`services/ventas.py`). La tarjeta Ventas del inicio sale ahora del historial, como la página: incluye las ventas sin precio y no cuenta como venta una baja con indemnización (las bajas por otros motivos se indican debajo). El inicio se actualiza al volver a la app. Tests nuevos: `test_ventas_borradas.py`. |
| 2026-12-10 | **Ventas por lotes.** "Registrar venta" permite elegir varios animales (nuevo componente `SelectorAnimales`, con buscador) con los mismos datos y precio por animal. Nuevo endpoint `POST /ganaderias/{id}/animales/ventas-lote`, en una sola transacción; crea una salida y una venta por animal, sin guardar el lote ni cambiar la base de datos. La venta de un animal que no está en el censo sigue siendo individual. Tests nuevos: `test_ventas_lote.py`. |
| 2026-12-10 | **Rol de solo lectura.** Nuevo valor `lector` en `rol_usuario` (migración `d0e1f2a3b4c5`): ve todas las páginas y usa el asistente, pero no puede registrar, editar ni eliminar nada. Quien usa una invitación entra ahora como `lector` (antes, `colaborador`), también con los enlaces ya creados; los miembros existentes conservan su rol. El admin cambia el rol desde Ajustes → Miembros (`PATCH /ganaderias/{id}/usuarios/{usuario_id}`). Todos los endpoints de escritura pasan a usar `require_editor`. En el frontend se ocultan los controles de edición y aparece la etiqueta "Solo lectura" en la barra superior; el rol se refresca al volver a la app. La sección Administrar de Ajustes solo se muestra al admin. Tests nuevos: `test_roles.py`. |
| 2026-11-03 | Backend en el plan **Starter** de Render (`render.yaml`: `plan: starter`) para que no se duerma. Como el backend ya casi no se reinicia, la comprobación de la clave de Brevo pasa a hacerse también una vez al día (no solo al arrancar). |
| 2026-11-03 | **Nueva página Gastos.** Tabla `gastos` (migración `c9d0e1f2a3b4`) con categoría (alimentación, veterinario, fincas, otros), tipo, vendedor, precio, fecha y notas. Endpoints `/ganaderias/{id}/gastos` (listar con filtros de año y categoría, crear, editar, borrar), `/gastos/resumen` (totales por año y categoría) y `/gastos/sugerencias` (vendedores y tipos más usados). Página con pestañas Resumen + 4 categorías, desglose por tipo, gráfico anual apilado sin librerías nuevas y vista de tarjetas en móvil. Nueva herramienta del asistente `resumen_gastos`. Visible para todos los miembros de la ganadería. |
| 2026-11-03 | **Crotal: un cambio por animal, sin plazo.** Sustituye el plazo de 60 días desde el alta (`CROTAL_PLAZO_EDICION_DIAS`, eliminada), que no encajaba con todas las especies (en equino la identificación oficial puede tardar meses). Nueva columna `crotal_cambiado` (migración `b8c9d0e1f2a3`); todos los animales existentes empiezan con su cambio disponible, incluidos los anteriores a la función de crotal provisional. El admin puede corregir siempre, con casilla de confirmación. `GanaderiaRead` incluye ahora `mi_rol` (rol del usuario actual) para que el frontend sepa si es admin. |
| 2026-11-03 | **Cuentas y acceso.** Eliminada la lista blanca `ALLOWED_EMAILS`: registro abierto con verificación de email obligatoria (los usuarios existentes quedan verificados en la migración `a7b8c9d0e1f2`). Nuevas pantallas: recuperar contraseña, restablecer contraseña, confirmar correo y cambiar contraseña en Ajustes; botón para ver la contraseña al escribirla. `token_version` en el JWT para cerrar sesiones al cambiar la contraseña. Límite de intentos en memoria (`core/rate_limit.py`) y `--proxy-headers` en `entrypoint.sh` para ver la IP real tras el proxy de Render. Envío de correos con la API de Brevo (`services/email.py`; en local se escriben en el log). Corregido: los enlaces de invitación `/invitacion/<token>` no funcionaban (el router los redirigía al inicio y se perdía el token); ahora llevan al registro/login y la invitación se aplica sola. Corregido: con contraseña incorrecta la página de login se recargaba y no se veía el error (el interceptor de 401 actuaba también sobre `/auth/login`). El asistente IA muestra un mensaje claro cuando se agota la cuota de Groq en vez de un error genérico. Añadido `CompraAnio` a `models/__init__.py` (sin él, `alembic --autogenerate` proponía borrar la tabla de compras). Comprobación de la clave de Brevo al arrancar (evita que caduque por inactividad y avisa en el log si no es válida). Tests nuevos: `test_auth_cuenta.py`, `test_agente.py`, `test_email.py`. |
| 2026-09-21 | Quitada la tarjeta "Ingresos" del dashboard de inicio: mostraba la suma de ventas de todos los años en vez de solo el año en curso, pese a que tanto la query del backend como la petición del frontend ya filtraban por `anio`. Se probaron varios ajustes en el filtrado sin que el problema se reprodujera de forma consistente; sospecha sin confirmar: registros huérfanos en `ventas_anio` que quedan al borrar una venta desde el historial (`eliminar_historial` no limpia su `VentaAnio` asociada). La tarjeta "Ventas {año}" (contador) se mantiene, ya que esa sí mostraba el número correcto. Pendiente: revisar los datos de `ventas_anio` en producción y, si procede, limpiar los huérfanos al borrar del historial antes de reintroducir el importe. |
| 2026-09-18 | Añadido dictado por voz al asistente IA: botón de micrófono en el chat que transcribe la voz a texto usando la Web Speech API nativa del navegador (`use-speech-recognition.ts`), sin necesidad de backend ni servicios externos. Disponible en Chrome, Edge y navegadores basados en Chromium (incluido Chrome para Android); se avisa cuando el navegador no lo soporta o se deniega el permiso del micrófono. |
| 2026-08-23 | Preparado el despliegue en producción (Vercel + Render + Neon): `entrypoint.sh` para aplicar migraciones y respetar el puerto dinámico de Render; `CORS_ORIGINS` configurable por variable de entorno en `main.py`; pool de conexiones a BD dimensionado para ~20 usuarios concurrentes (`pool_size=10, max_overflow=10`); `VITE_API_URL` para apuntar el frontend al backend desplegado; `vercel.json` con fallback SPA; `render.yaml` como Blueprint del backend. Añadido soporte **PWA** instalable (manifest, iconos, service worker vía `vite-plugin-pwa`) para poder instalar la app en el móvil sin pasar por el navegador. |
| 2026-08-23 | Cambiado el modelo por defecto del agente a `openai/gpt-oss-120b` (Groq retiró `llama-3.3-70b-versatile` el 17/06/2026, provocaba error 404 al chatear con el asistente). Añadida `AGENTE_MODEL` a `docker-compose.yml`. Corregido el `.env` de la raíz, que le faltaban `POSTGRES_USER/PASSWORD/DB`, `DATABASE_URL` y `SECRET_KEY` (causaba fallo de login al recrear los contenedores). Corregido el esquema de las herramientas del agente (`agente.py`) para aceptar `null` en parámetros opcionales — el nuevo modelo los envía explícitamente y Groq rechazaba la llamada con error 400 (`tool_use_failed`). Corregido también un fallo en `_hijos_de_animal` que rompía con `AttributeError` al recibir `null` en `crotal`/`nombre`. |
| 2026-06-12 | Versión inicial documentada. Migración del agente de Anthropic a Groq (OpenAI SDK). Lista blanca de emails para registro. |
