import pandas as pd

numero = int(input("Número del jugador: "))
partidas = []

for ronda in range(1, 12):
    tabla = pd.read_csv(f"output/ronda_{ronda}_resultados.csv")
    partida = tabla[(tabla["No. B"] == numero) | (tabla["No. N"] == numero)].copy()
    partida.insert(0, "Ronda", ronda)
    partidas.append(partida)

pd.concat(partidas).to_csv(f"output/rivales_jugador_{numero}.csv", index=False)
print("Archivo guardado en output")