import pandas as pd

inicial = pd.read_csv("/input/Lista_de_jugadores.csv")

ordenado = inicial.sort_values("elo", ascending=False)
ordenado.to_csv("/output/Lista_de_jugadores_ordenado.csv", index=False)