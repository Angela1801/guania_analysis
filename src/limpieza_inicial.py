import pandas as pd
import unicodedata
import pandas.api.types as ptypes
from pathlib import Path

RAW_FILE = Path(r"C:/Users/Mary1/OneDrive/Documents/proyecto_guania/data/raw/data_unificada_votos_camara_2010-2018.xlsx")
OUT_FILE = Path(r"C:/Users/Mary1/OneDrive/Documents/proyecto_guania/data/clean/data_unificada_votos_camara_2010-2018_limpio.csv")

# FUNCIONES
def blanks_to_na(df: pd.DataFrame) -> pd.DataFrame:
    """Reemplaza strings vacíos o solo espacios por NA en columnas object."""
    obj_cols = df.select_dtypes(include="object").columns
    df[obj_cols] = df[obj_cols].apply(lambda s: s.replace(r"^\s*$", pd.NA, regex=True))
    return df

def to_int_nullable(df: pd.DataFrame, numeric_cols: list[str]) -> pd.DataFrame:
    """
    Convierte columnas numéricas a enteros 'Int64' (nullable):
    - Si ya son numéricas: coerciona, redondea y castea.
    - Si vienen como texto: limpia separadores y convierte.
    """
    for c in numeric_cols:
        if c not in df.columns:
            continue

        # Si ya es numérica
        if ptypes.is_numeric_dtype(df[c]):
            df[c] = pd.to_numeric(df[c], errors="coerce").round().astype("Int64")
            continue

        # Viene como texto → limpiar y convertir
        s = (
            df[c].astype(str)
                .str.replace("\u00a0", "", regex=False)      # espacio no separable
                .str.replace(r"[,\s]", "", regex=True)       # comas/espacios
                .str.replace(r"[^\d\-\.\+]", "", regex=True) # deja dígitos/signo/punto
        )
        s = s.replace(r"^\s*$", pd.NA, regex=True)
        s = pd.to_numeric(s, errors="coerce").round()
        df[c] = s.astype("Int64")

    return df

def normalize_text(text):
    """Quita tildes y pone MAYÚSCULAS; deja NA si viene vacío."""
    if pd.isna(text):
        return text
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join([c for c in text if not unicodedata.combining(c)])
    return text.upper().strip()

def check_strange_chars(s: pd.Series) -> pd.Series:
    """Marca filas con caracteres fuera de A-Z/Ñ/ÁÉÍÓÚ/0-9/espacio/-/."""
    return s.str.contains(r"[^A-ZÑÁÉÍÓÚ0-9\s\-\.]", regex=True, na=False)

# PROCESO
def main():
    df = pd.read_excel(RAW_FILE)

    before = len(df)
    df = df.drop_duplicates()
    print(f"Duplicados eliminados: {before - len(df)}")

    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()

    df = blanks_to_na(df)

    text_cols = [
        "departamento", "municipio", "circunscripcion",
        "primer_apellido", "segundo_apellido", "nombres", "tipo_eleccion"
    ]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].apply(normalize_text)

    # Avisar si quedaron caracteres extraños
    for col in text_cols:
        if col in df.columns:
            bad = df[check_strange_chars(df[col])]
            if not bad.empty:
                print(f"Caracteres extraños en '{col}': {len(bad)} filas")

    # Normalizar numéricas a enteros (nullable)
    numeric_cols = [
        "id_electoral", "ano", "coddpto", "codmpio",
        "codigo_partido", "codigo_lista", "votos", "curules"
        # Agrega otras si aplican: "inscritos", "blancos", "nulos", etc.
    ]
    df = to_int_nullable(df, numeric_cols)

    # Guardar
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_FILE, index=False, encoding="utf-8-sig")
    print(f"Archivo limpio guardado en: {OUT_FILE}")

if __name__ == "__main__":
    main()

