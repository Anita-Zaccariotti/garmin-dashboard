# Panel Garmin

[English](README.md) · [Português](README.pt-BR.md) · **Español**

Descarga tus propios datos de Garmin Connect a tu ordenador y explóralos en un panel visual: sueño, recuperación, carrera, un resumen del año, patrones encontrados en tu historial y (si quieres) cómo el ciclo menstrual afecta a tus entrenamientos.

Todo funciona en tu ordenador. Tus datos nunca se envían a ningún sitio.

![Vista Resumen, hecha con datos simulados](docs/screenshots/summary.png)

> Las imágenes usan **datos simulados** (`--demo`), no los de una persona real.

## Qué obtienes

| Vista | Qué muestra |
|---|---|
| **Resumen** | Sueño, VFC, FC en reposo, pasos y entrenamientos de los últimos 7, 30, 90 o 365 días, con una lectura escrita del periodo. |
| **Descubrimientos** | Patrones en todo tu historial: eficiencia en carrera, VO2 máx, récords de 5 km, zonas de FC, peores noches de la semana, entrenar de noche y el sueño, constancia, mejor hora para correr. |
| **Carrera** | Récords, kilómetros por mes, ritmo, eficiencia (metros por latido), zonas de FC y cadencia. |
| **Tu año** | Mejores meses, tabla mes a mes, hitos y carga de entrenamiento semanal. |
| **Ciclo** | Cómo cambian la energía, la VFC, el sueño y el entrenamiento antes y durante la menstruación, con los datos de ciclo de Garmin Connect. Solo aparece con `sex` igual a `female`. |

Pasa el ratón por cualquier gráfico para ver los detalles. Cada gráfico explica cómo leerlo.

## Antes de empezar

- **Python 3.10 o más reciente.** Compruébalo con `python3 --version`. Si hace falta, descárgalo en [python.org](https://www.python.org/downloads/).
- **Una cuenta de Garmin Connect** con un reloj que se sincronice con ella.

> **¿Por qué no la API oficial de Garmin?** El [Garmin Connect Developer Program](https://developer.garmin.com/gc-developer-program/) es solo para empresas aprobadas. Este proyecto usa [`garminconnect`](https://github.com/cyberjunky/python-garminconnect), una biblioteca no oficial que entra con tu propia cuenta, igual que la web de Garmin Connect. No está afiliado ni respaldado por Garmin, y puede dejar de funcionar si Garmin cambia su web.

## Paso a paso

### 1. Descarga el proyecto e instálalo

```bash
git clone https://github.com/Anita-Zaccariotti/garmin-dashboard.git
cd garmin-dashboard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

En Windows, usa `.venv\Scripts\pip` y `.venv\Scripts\python` en lugar de `.venv/bin/...` en todos los comandos.

### 2. Pruébalo con datos simulados (opcional)

```bash
.venv/bin/python build_dashboard.py --demo --lang es
```

Crea `dashboard-demo.html` con un año de datos inventados y lo abre en el navegador. No necesitas cuenta de Garmin.

### 3. Descarga tus datos

```bash
.venv/bin/python sync.py --days 365
```

- La primera vez te pide el **correo**, la **contraseña** y, si usas verificación en dos pasos, el **código** de Garmin Connect. La contraseña se escribe en el terminal y nunca se guarda: solo se guarda un token de sesión, en `~/.garminconnect` en tu ordenador.
- Descarga, día a día: el resumen diario (pasos, frecuencia cardiaca, estrés, Body Battery), sueño, VFC, actividades y, si usas el seguimiento del ciclo en Garmin Connect, las fechas de la menstruación.
- Un año entero tarda unos minutos. El script espera un poco entre peticiones para que Garmin no lo bloquee.
- Todo se guarda en `garmin.db`, un archivo SQLite en esta carpeta.
- Al terminar, genera el panel y lo abre.

Las próximas veces, ejecútalo sin `--days`. Sigue desde el último día descargado:

```bash
.venv/bin/python sync.py
```

### 4. Abre el panel

La sincronización ya lo abre. Para generarlo de nuevo sin descargar nada:

```bash
.venv/bin/python build_dashboard.py
```

Crea `dashboard.html`, un único archivo que se abre en cualquier navegador, incluso sin internet (solo las fuentes vienen de internet).

## Personalízalo

Copia `config.example.json` a `config.json` y edítalo:

```bash
cp config.example.json config.json
```

| Opción | Valores | Qué hace |
|---|---|---|
| `language` | `en`, `pt-BR`, `es` | Idioma del panel. |
| `sex` | `female`, `male` | `female` muestra la vista Ciclo y descarga los datos del ciclo. `male` la oculta, no los descarga y usa el masculino en portugués y español. |
| `cycle_view` | `true`, `false` | Desactiva la vista Ciclo incluso con `female`. |
| `cycle_note` | `regular`, `irregular` | `irregular` (por ejemplo con DIU u otro anticonceptivo) cambia cómo la vista Ciclo explica el análisis. |
| `theme` | `matcha`, `ocean`, `graphite`, `mono`, `night` | Tema de colores. `mono` es negro, blanco y gris; `night` es oscuro. |
| `colors` | `{"primary": "#2F6F4F", ...}` | Cambia cualquier color del tema. |
| `fonts` | `{"display": "Fraunces", "body": "DM Sans"}` | Cualquier familia de [Google Fonts](https://fonts.google.com). |
| `views` | `["summary", "discoveries", "running", "year", "cycle"]` | Qué vistas aparecen y en qué orden. La primera se abre por defecto. |
| `default_period` | `7`, `30`, `90`, `365` | Periodo seleccionado al abrir el Resumen. |
| `title` | texto o `null` | Un título propio para la barra lateral. |

También puedes probar opciones en una sola generación, sin tocar el archivo:

```bash
.venv/bin/python build_dashboard.py --lang es --theme night
```

### La vista del ciclo menstrual

La vista Ciclo usa las fechas de menstruación que registras en la **app Garmin Connect** (seguimiento del ciclo, en Salud femenina). `sync.py` las descarga junto con el resto de los datos. Se necesitan al menos 3 menstruaciones.

Cada menstruación se alinea por su primer día. La vista compara los 5 días antes, los días de flujo ligero (el primero y los últimos) y los de flujo abundante (los del medio) con el resto del mes.

## Analiza los datos por tu cuenta

Todo está en `garmin.db` (SQLite). Abre `notebooks/analysis.ipynb` en Jupyter o VS Code para ver ejemplos con pandas:

```bash
.venv/bin/jupyter lab notebooks/analysis.ipynb
```

Las tablas están descritas en el [README en inglés](README.md#analyze-the-data-yourself).

## Cómo se calculan algunos números

- **Días sin el reloj.** Un día con menos de 12 horas medidas cuenta como "sin reloj" y queda fuera de la media de pasos. Esos días aparecen en gris en el calendario.
- **Eficiencia en carrera** = velocidad ÷ frecuencia cardiaca, en metros por latido, solo carreras al aire libre. Sube cuando el mismo esfuerzo te lleva más lejos.
- **Meses incompletos** (el primer mes de la sincronización y el mes actual) se marcan con `*`, y sus totales no se comparan con meses completos.
- **Descubrimientos** son asociaciones en tus propios datos, no consejo médico. Cada tarjeta dice cuántos días o actividades la respaldan.

## Problemas frecuentes

- **"Login failed" o "429 Too Many Requests".** Garmin limita los inicios de sesión. Espera una hora y vuelve a intentarlo. Si sigue fallando, borra la carpeta `~/.garminconnect` y vuelve a entrar.
- **La descarga es lenta.** Es normal: una petición por día y por tipo de dato, con una pausa corta entre ellas.
- **Algunos gráficos están vacíos.** Puede que tu reloj no mida ese dato (por ejemplo VFC o Body Battery en modelos antiguos).

## Licencia

[MIT](LICENSE). Garmin, Garmin Connect y Body Battery son marcas de Garmin Ltd. Este proyecto no está afiliado a Garmin.
