# Precios de combustibles líquidos en el Perú (2026)

Análisis de la evolución de los precios del gasohol regular, el gasohol premium y el diésel B5 S-50 en la venta al público durante 2026, con un dashboard en Power BI. Los datos de precios provienen del sistema PRICE de Osinergmin y se comparan con el precio del petróleo WTI (BCRP).

## Pregunta de negocio

> **¿Cuánto subieron en 2026 los precios de los combustibles líquidos en el Perú, en qué departamentos subieron más y se movieron junto con el petróleo internacional?**

## Hallazgos principales

Cifras al 28/11/2026, calculadas con la mediana nacional de venta al público.

| Producto | Enero (S/ por galón) | Noviembre (S/ por galón) | Variación | Máximo del año |
|---|---|---|---|---|
| Gasohol regular | 13.99 | 21.00 | **+50.1 %** | 22.29 (octubre) |
| Gasohol premium | 14.99 | 22.59 | **+50.7 %** | 23.50 (octubre) |
| Diésel B5 S-50 | 14.50 | 25.00 | **+72.4 %** | 25.80 (octubre) |

- **El salto fue en marzo.** En un solo mes el precio subió 33 % en gasohol regular, 30 % en premium y 41 % en diésel.
- **Las regiones subieron distinto.** En gasohol regular subieron más Arequipa (+55 %), Cusco (+54 %) y Junín (+53 %), y menos Piura (+43 %) y Tacna (+44 %). En diésel, Madre de Dios subió 83 %. En noviembre, la brecha entre el departamento más caro y el más barato fue de S/ 1.80 en gasohol regular y S/ 2.73 en diésel.
- **Hubo coincidencia con el petróleo, sin que eso pruebe causalidad.** Entre enero y octubre el WTI subió 65 % (US$ 59.88 a 98.93) y el precio local, entre 57 % y 78 %. Ambos saltaron en marzo (WTI +42 %), pero el WTI tocó su máximo en mayo y el precio local siguió subiendo hasta octubre.

## Dashboard

El dashboard (`dashboard/precios_combustibles.pbix`) tiene cuatro páginas y un segmentador de producto sincronizado entre las tres primeras.

| Página | Qué responde |
|---|---|
| **Panorama** | Cuánto subió cada combustible, cuándo tocó su máximo y cuántos establecimientos reportan |
| **Regional** | Qué departamentos subieron más y cuáles están por encima del precio nacional |
| **Contexto externo** | Cómo se compara la variación mensual del precio local con la del petróleo WTI |
| **Hallazgos** | Conclusiones y límites del análisis |

### Panorama

| Gasohol regular | Gasohol premium | Diésel B5 S-50 |
|---|---|---|
| ![Panorama, gasohol regular](dashboard/capturas/01_panorama_Gasohol_Regular.jpg) | ![Panorama, gasohol premium](dashboard/capturas/01_panorama_Gasohol_Premium.jpg) | ![Panorama, diésel B5 S-50](dashboard/capturas/01_panorama_diesel.jpg) |

### Regional

| Gasohol regular | Gasohol premium | Diésel B5 S-50 |
|---|---|---|
| ![Regional, gasohol regular](dashboard/capturas/02_regional_Gasohol_Regular.jpg) | ![Regional, gasohol premium](dashboard/capturas/02_regional_Gasohol_Premium.jpg) | ![Regional, diésel B5 S-50](dashboard/capturas/02_regional_diesel.jpg) |

### Contexto externo

| Gasohol regular | Gasohol premium | Diésel B5 S-50 |
|---|---|---|
| ![Contexto externo, gasohol regular](dashboard/capturas/03_contexto_externo_Gasohol_Regular.jpg) | ![Contexto externo, gasohol premium](dashboard/capturas/03_contexto_externo_Gasohol_Premium.jpg) | ![Contexto externo, diésel B5 S-50](dashboard/capturas/03_contexto_externo_diesel.jpg) |

### Hallazgos

![Hallazgos y límites](dashboard/capturas/04_hallazgos.jpg)

## Datos

### Fuentes

| Fuente | Contenido | Periodo |
|---|---|---|
| Sistema PRICE de Osinergmin | Registro de precios de venta de combustibles de distribuidores mayoristas, establecimientos de venta al público, comercializadores de combustibles de aviación y de embarcaciones. Tres archivos Excel (`CL-Registro-precios-DMA-V-CCA-CCE-2026_*.xlsx`) | 01/01/2026 a 28/11/2026 |
| BCRP (BCRPData), serie `PN01660XM` | Cotización del petróleo WTI, promedio mensual, en US$ por barril (`contexto_externo.xlsx`) | Enero a octubre de 2026 |

Los archivos originales no se incluyen en el repositorio por su tamaño (más de 2,29 millones de registros). Para reproducir el análisis, descárgalos del sistema PRICE de Osinergmin: https://www.osinergmin.gob.pe/empresas/hidrocarburos/scop/documentos-scop.

Cada fila del archivo de Osinergmin es un **registro de precio** de un establecimiento (actividad, RUC, ubicación, fecha, producto, precio en soles y unidad), no una foto mensual. Un mismo local aparece varias veces al mes.

### Qué se usa

El análisis se centra en la **venta al público** (grifos y estaciones de servicio), en soles por galón, para gasohol regular, gasohol premium y diésel B5 S-50 (bajo azufre).

## Metodología

### 1. Limpieza y agregación (Python)

El script `scripts/limpieza_precios.py` realiza estos pasos:

1. **Unión** de los tres Excel (2 295 724 filas). Los archivos son tramos consecutivos de una misma exportación.
2. **Duplicados:** se eliminaron 54 registros exactamente repetidos.
3. **Estandarización:**
   - Los nombres de producto inconsistentes (por ejemplo, `DIESEL B5 S-50 UV`, `DIESEL B5 S-50`) se agrupan en una sola categoría, y el diésel de bajo azufre (S-50) se separa del de alto azufre.
   - Las actividades se agrupan en venta al público, mayorista, aviación y embarcaciones.
4. **Precios atípicos:** se descartaron 2 713 registros (0,12 %) con errores evidentes de digitación (por ejemplo, S/ 0.10 o S/ 4 500). El criterio es descartar los precios que quedan fuera del 60 % a 150 % de la mediana **del mismo día**, del mismo producto y del mismo tipo de agente, en grupos de al menos 30 registros.
   - *Decisión de diseño:* una primera versión comparaba contra la mediana mensual y eliminaba precios legítimos de comienzos de marzo, justo antes del salto de precios. La comparación diaria corrige ese sesgo.
5. **Un precio por establecimiento, producto y mes** (mediana de sus registros del mes), para que los locales que actualizan más seguido no pesen más.
6. **Agregación** por mes, departamento y producto: mediana, promedio, percentiles 25 y 75, mínimo, máximo y número de establecimientos.

Resultados en `data/processed/`:

| Archivo | Contenido |
|---|---|
| `precios_mensuales_nacional.csv` | Estadísticos mensuales a nivel nacional |
| `precios_mensuales_depto.csv` | Estadísticos mensuales por departamento |
| `precios_mensuales_tipo.csv` | Estadísticos mensuales por tipo de establecimiento |
| `calidad_datos.csv` | Registros leídos y descartados en cada control |

### 2. Modelo de datos y medidas (Power BI)

Esquema en estrella:

- **Dimensiones:** `Calendario`, `Dim_Producto`, `Dim_Departamento`.
- **Hechos:** `Hechos_Nacional`, `Hechos_Depto`, `Contexto_Externo` (WTI).
- Las relaciones son de uno a varios, con filtro en un solo sentido. Las dos tablas de hechos de precios no se relacionan entre sí.

Medidas principales:

```DAX
Precio Nacional =
IF(HASONEVALUE(Dim_Producto[producto]), AVERAGE(Hechos_Nacional[precio_mediana]))

Var vs Enero % = DIVIDE([Precio Actual] - [Precio Base], [Precio Base])

Brecha vs Nacional (S/) =
IF(ISBLANK([Precio Depto Actual]), BLANK(), [Precio Depto Actual] - [Precio Actual])
```

Los departamentos se muestran solo si tienen **al menos 30 establecimientos** reportando en el último mes.

## Estructura del repositorio

```
├── README.md
├── requirements.txt
├── .gitignore
├── scripts/
│   └── limpieza_precios.py
├── data/
│   ├── raw/                  (no se sube a GitHub: aquí se colocan los Excel de Osinergmin)
│   └── processed/            (CSV agregados y contexto_externo.xlsx)
└── dashboard/
    ├── precios_combustibles.pbix
    └── capturas/
```

## Cómo reproducirlo

1. Instala las dependencias: `pip install -r requirements.txt`.
2. Coloca los tres Excel de Osinergmin en `data/raw/`.
3. Ejecuta desde la raíz del proyecto: `python scripts/limpieza_precios.py`. La primera vez tarda varios minutos porque lee Excel; luego usa una copia en CSV.
4. Abre `dashboard/precios_combustibles.pbix` y actualiza las rutas de las fuentes de datos (**Transformar datos → Configuración de origen de datos**).

**Nota para Power BI:** los CSV usan punto como separador decimal. Si tu Windows está en español, al convertir los tipos en Power Query usa **Usar configuración regional → Inglés (Estados Unidos)**; de lo contrario, `14.50` se leerá como `1450`.

## Límites del análisis

- Los precios son **declarados por los agentes** en el sistema PRICE; no son medidos en el surtidor.
- Solo cubre **2026** (enero a noviembre); no hay comparación interanual. El WTI llega hasta octubre.
- Se usa la mediana por establecimiento y mes. Un local que no registró precio en un mes no aparece ese mes.
- Los departamentos con menos de 30 establecimientos no se muestran.
- La comparación con el petróleo es **visual** y no demuestra causalidad: influyen también impuestos, márgenes, logística y la disponibilidad de gas natural.

## Próximos pasos

- Incorporar diciembre cuando sea un mes completo.
- Analizar la dispersión de precios entre establecimientos (rango entre los percentiles 25 y 75).
- Sumar series de impuestos y precios de referencia para separar los componentes del precio.
- Comparar con 2025 para medir la variación interanual.

## Herramientas

Python (pandas, openpyxl), Power BI (Power Query, DAX), Git y GitHub.

## Autor

**Carlos Bryan Avila Acosta**, bachiller en Ingeniería Petroquímica con experiencia en instalaciones de GLP y supervisión de agentes que operan con hidrocarburos; en formación en Business Intelligence and Analytics.

- LinkedIn: (https://www.linkedin.com/in/bryan-avila-acosta-71a242186/)
- Correo: cbavilaa@gmail.com

*Los datos pertenecen a Osinergmin y al BCRP; revisa sus condiciones de uso antes de redistribuirlos.*
