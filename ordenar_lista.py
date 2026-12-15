from pathlib import Path
import pandas as pd


def ordenar_jugadores():
    ruta_entrada = Path("input/Lista_de_jugadores_256.csv")
    carpeta_salida = Path("output")
    ruta_salida = carpeta_salida / "Lista_de_jugadores_ordenado.csv"

    inicial = pd.read_csv(ruta_entrada)
    ordenado = inicial.sort_values("elo", ascending=False).copy()
    ordenado["ranking_inicial"] = range(1, len(ordenado) + 1)

    carpeta_salida.mkdir(parents=True, exist_ok=True)
    ordenado.to_csv(ruta_salida, index=False)
    return ordenado