"""
Limpieza y agregación de precios de combustibles (sistema PRICE de Osinergmin)
================================================================================
Proyecto: Precios de combustibles líquidos en el Perú (2026)

Entrada : archivos CL-Registro-precios-*.xlsx (o .csv) en data/raw/
Salida  : data/processed/
            - precios_limpios.csv.gz           registros válidos a nivel detalle
            - precios_descartados_atipicos.csv registros descartados por precio atípico
            - precios_mensuales_depto.csv      mes x departamento x producto (tabla para Power BI)
            - precios_mensuales_nacional.csv   mes x producto
            - precios_mensuales_tipo.csv       mes x tipo de establecimiento x producto
            - calidad_datos.csv                qué se leyó y qué se descartó

Uso (desde la raíz del proyecto):
    pip install -r requirements.txt
    python scripts/limpieza_precios.py

Nota: leer Excel es lento (1 millón de filas ~ 1-2 min). La primera vez, cada Excel se
guarda como CSV junto al original y las siguientes ejecuciones usan ese CSV.
"""
from pathlib import Path

import pandas as pd

# La raíz del proyecto es la carpeta que contiene "data" (funciona desde cualquier ruta).
AQUI = Path(__file__).resolve().parent
ROOT = AQUI if (AQUI / "data").exists() else AQUI.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

# Un precio se considera erróneo si se aleja demasiado de la mediana de su grupo
# (mismo producto, mismo tipo de agente y MISMO DÍA). Se compara contra el día y no
# contra el mes porque, en meses con alzas bruscas (p. ej. marzo de 2026), la mediana
# mensual descartaría precios legítimos de los primeros días. Ajusta los límites si quieres.
LIM_INF, LIM_SUP = 0.60, 1.50
MIN_GRUPO = 30  # no aplicar la regla en grupos con menos registros que esto

COLUMNAS = {
    "ACTIVIDAD": "actividad",
    "REGISTRO DE HIDROCARBUROS": "registro",
    "RUC": "ruc",
    "RAZÓN SOCIAL": "razon_social",
    "DEPARTAMENTO": "departamento",
    "PROVINCIA": "provincia",
    "DISTRITO": "distrito",
    "DIRECCIÓN": "direccion",
    "FECHA DE REGISTRO": "fecha",
    "PRODUCTO": "producto_original",
    "PRECIO DE VENTA (SOLES)": "precio",
    "UNIDAD": "unidad",
}

# --- Estandarización de productos (la clave se compara en MAYÚSCULAS) -----------------
PRODUCTOS = {
    "GASOHOL REGULAR": "Gasohol regular",
    "GASOHOL PREMIUM": "Gasohol premium",
    "GASOLINA REGULAR": "Gasolina regular",
    "GASOLINA 84": "Gasolina 84",
    "GASOLINA PREMIUM": "Gasolina premium",
    # Diésel bajo azufre (S-50)
    "DIESEL B5 S-50 UV": "Diésel B5 S-50 (bajo azufre)",
    "DIESEL B5 S-50": "Diésel B5 S-50 (bajo azufre)",
    "DIESEL 2 S-50 UV": "Diésel B5 S-50 (bajo azufre)",
    "DIESEL 2 S-50": "Diésel B5 S-50 (bajo azufre)",
    "DIESEL B2 S-50 UV": "Diésel B5 S-50 (bajo azufre)",
    # Diésel alto azufre
    "DIESEL B5 UV": "Diésel B5 (alto azufre)",
    "DIESEL B5": "Diésel B5 (alto azufre)",
    "DIESEL 2 UV": "Diésel B5 (alto azufre)",
    # Gas natural
    "GAS NATURAL VEHICULAR COMPRIMIDO": "GNV",
    "GAS NATURAL VEHICULAR LICUEFACTADO": "GNL vehicular",
}
# Todo lo que no esté arriba (asfaltos, petróleo industrial, turbo, etc.) queda como "Otros"


# --- Agrupación de actividades --------------------------------------------------------
def grupo_actividad(a: str) -> str:
    a = a.upper()
    if "MAYORISTA" in a:
        return "Mayorista"
    if "AVIACI" in a:
        return "Aviación"
    if "EMBARCACION" in a:
        return "Embarcaciones"
    if any(k in a for k in ("ESTACI", "GRIFO", "EE.SS", "GASOCENTRO", "VENTA AL PUBLICO")):
        return "Venta al público"
    return "Otros"


def tipo_establecimiento(a: str) -> str:
    a = a.upper()
    if "FLOTANTE" in a:
        return "Grifo flotante"
    if "RURAL" in a:
        return "Grifo rural"
    if "MAYORISTA" in a:
        return "Mayorista"
    if "GLP" in a and "GNV" in a:
        return "EE.SS. con GLP y GNV"
    if "GNV" in a:
        return "EE.SS. con GNV"
    if "GLP" in a:
        return "EE.SS. con gasocentro GLP"
    if "ESTACI" in a or "GRIFO" in a:
        return "Estación de servicio / grifo"
    return "Otros"


# --------------------------------------------------------------------------------------
def leer(ruta: Path) -> pd.DataFrame:
    """Lee un archivo; si es Excel, lo guarda como CSV para acelerar futuras corridas."""
    if ruta.suffix.lower() == ".csv":
        return pd.read_csv(ruta, parse_dates=["FECHA DE REGISTRO"])
    cache = ruta.with_suffix(".csv")
    if cache.exists():
        return pd.read_csv(cache, parse_dates=["FECHA DE REGISTRO"])
    df = pd.read_excel(ruta)
    df.to_csv(cache, index=False)
    return df


def cargar() -> pd.DataFrame:
    archivos = sorted(
        p for p in RAW.glob("CL-Registro-precios*") if p.suffix.lower() in (".xlsx", ".csv")
    )
    # si existe el CSV de un xlsx, no leer ambos
    xlsx_stems = {p.stem for p in archivos if p.suffix.lower() == ".xlsx"}
    archivos = [p for p in archivos if not (p.suffix.lower() == ".csv" and p.stem in xlsx_stems)]
    if not archivos:
        raise FileNotFoundError(f"No hay archivos CL-Registro-precios* en {RAW}")
    partes = []
    for p in archivos:
        d = leer(p)
        faltan = [c for c in COLUMNAS if c not in d.columns]
        if faltan:
            raise ValueError(f"{p.name}: faltan las columnas {faltan}")
        d["archivo_origen"] = p.name
        partes.append(d)
        print(f"  {p.name}: {len(d):,} filas")
    return pd.concat(partes, ignore_index=True).rename(columns=COLUMNAS)


def limpiar(df: pd.DataFrame):
    calidad = [("Filas leídas", len(df))]

    # Texto
    for c in ("actividad", "departamento", "provincia", "distrito", "razon_social", "direccion"):
        df[c] = df[c].astype("string").str.strip()
    df["departamento"] = df["departamento"].str.upper().replace(
        {"PROV. CONST. DEL CALLAO": "CALLAO"}
    )

    # 1) Duplicados exactos (incluye solapes entre archivos)
    n0 = len(df)
    df = df.drop_duplicates(subset=[c for c in df.columns if c != "archivo_origen"])
    calidad.append(("Duplicados exactos eliminados", n0 - len(df)))

    # 2) Estandarización
    df["producto"] = (
        df["producto_original"].astype("string").str.strip().str.upper().map(PRODUCTOS).fillna("Otros")
    )
    df["grupo_actividad"] = df["actividad"].map(grupo_actividad)
    df["tipo_establecimiento"] = df["actividad"].map(tipo_establecimiento)
    df["mes"] = df["fecha"].dt.to_period("M").dt.to_timestamp()

    # 3) Precios inválidos (cero o negativos)
    n0 = len(df)
    df = df[df["precio"] > 0]
    calidad.append(("Precios <= 0 eliminados", n0 - len(df)))

    # 4) Precios atípicos respecto a la mediana diaria de su grupo
    df["dia"] = df["fecha"].dt.normalize()
    clave = ["producto", "grupo_actividad", "dia"]
    med = df.groupby(clave)["precio"].transform("median")
    tam = df.groupby(clave)["precio"].transform("size")
    atipico = (tam >= MIN_GRUPO) & ((df["precio"] < LIM_INF * med) | (df["precio"] > LIM_SUP * med))
    calidad.append(
        (f"Precios atípicos (<{LIM_INF:.0%} o >{LIM_SUP:.0%} de la mediana diaria) eliminados", int(atipico.sum()))
    )
    atipicos = df[atipico].copy()
    df = df[~atipico].drop(columns="dia").copy()

    calidad.append(("Filas finales", len(df)))
    return df, atipicos, pd.DataFrame(calidad, columns=["control", "filas"])


def _p25(s):
    return s.quantile(0.25)


def _p75(s):
    return s.quantile(0.75)


def _resumir(est: pd.DataFrame, claves: list) -> pd.DataFrame:
    """Estadísticos por grupo a partir de un precio por establecimiento."""
    return (
        est.groupby(claves)
        .agg(
            precio_mediana=("precio", "median"),
            precio_promedio=("precio", "mean"),
            precio_p25=("precio", _p25),
            precio_p75=("precio", _p75),
            precio_min=("precio", "min"),
            precio_max=("precio", "max"),
            n_establecimientos=("registro", "nunique"),
        )
        .reset_index()
    )


def agregar(df: pd.DataFrame):
    """Un precio por establecimiento-producto-mes (mediana de sus registros del mes) para que
    los locales que actualizan más seguido no pesen más; luego estadísticos por grupo."""
    est = df.groupby(
        ["grupo_actividad", "tipo_establecimiento", "producto", "unidad", "mes", "departamento", "registro"],
        as_index=False,
    )["precio"].median()
    depto = _resumir(est, ["grupo_actividad", "producto", "unidad", "mes", "departamento"])
    nacional = _resumir(est, ["grupo_actividad", "producto", "unidad", "mes"])
    tipo = _resumir(est, ["grupo_actividad", "tipo_establecimiento", "producto", "unidad", "mes"])
    return depto, nacional, tipo


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"Proyecto: {ROOT}")
    print("Cargando archivos...")
    df = cargar()
    print("Limpiando...")
    df, atipicos, calidad = limpiar(df)
    print(calidad.to_string(index=False))

    print("Agregando...")
    depto, nacional, tipo = agregar(df)

    cols_detalle = [
        "fecha", "mes", "grupo_actividad", "tipo_establecimiento", "registro", "ruc", "razon_social",
        "departamento", "provincia", "distrito", "producto", "unidad", "precio",
    ]
    df[cols_detalle].to_csv(OUT / "precios_limpios.csv.gz", index=False, compression="gzip")
    atipicos[cols_detalle].to_csv(OUT / "precios_descartados_atipicos.csv", index=False)
    depto.to_csv(OUT / "precios_mensuales_depto.csv", index=False)
    nacional.to_csv(OUT / "precios_mensuales_nacional.csv", index=False)
    tipo.to_csv(OUT / "precios_mensuales_tipo.csv", index=False)
    calidad.to_csv(OUT / "calidad_datos.csv", index=False)
    print("Listo. Archivos en", OUT)


if __name__ == "__main__":
    main()
