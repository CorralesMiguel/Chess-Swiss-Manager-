import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import ordenar_lista as ol

#FUNCIONES

def leer_rondas(ultima_ronda):
    jugadores = {}

    for numero in range(1, ultima_ronda + 1):
        ronda = pd.read_csv(f"output/ronda_{numero}_resultados.csv")

        for indice, fila in ronda.iterrows():
            blancas = int(fila["No. B"])
            if blancas not in jugadores:
                jugadores[blancas] = {"puntos": 0, "colores": "", "rivales": [], "bye": False}

            if pd.isna(fila["No. N"]):
                jugadores[blancas]["bye"] = True
                jugadores[blancas]["puntos"] += 1
                continue

            jugadores[blancas]["colores"] += "B"

            negras = int(fila["No. N"])
            if negras not in jugadores:
                jugadores[negras] = {"puntos": 0, "colores": "", "rivales": [], "bye": False}
            jugadores[negras]["colores"] += "N"

            jugadores[negras]["rivales"].append(blancas)
            jugadores[blancas]["rivales"].append(negras)

            resultado = fila["Resultado"]

            if resultado == "1-0":
                jugadores[blancas]["puntos"] += 1
            elif resultado == "0-1":
                jugadores[negras]["puntos"] += 1
            elif resultado == "0.5-0.5":
                jugadores[blancas]["puntos"] += 0.5
                jugadores[negras]["puntos"] += 0.5

    return jugadores




#Ordenar lista inicial de jugadores por rating

Lista_ordenada = ol.ordenar_jugadores()

#Designar primera ronda

Cantidad_jugadores = len(Lista_ordenada)


Lista_dividida = Cantidad_jugadores // 2

grupo1 = Lista_ordenada.iloc[:Lista_dividida]       #Se dividen los jugadores en dos grupos
grupo2 = Lista_ordenada.iloc[Lista_dividida:]       #El grupo 1 tiene los jugadores con mayor elo y el grupo 2 los de menor elo     

while True:                  #Se solicita al usuario que ingrese el color inicial de los jugadores del grupo 1 (blancas o negras)
    color_inicial = input("Ingrese el color inicial de los jugadores del grupo 1 (B/N): ").upper()
    
    if color_inicial in ["B", "N"]:
        break               #Rompe el bucle si el color ingresado es válido
    else:
        print("Color inválido. Ingrese 'B' para blancas o 'N' para negras.")

parejas = []    

for Numero_mesa, ((pos1, jugador1), (pos2, jugador2)) in enumerate(zip(grupo1.iterrows(), grupo2.iterrows()), start=1):

    if Numero_mesa % 2 != 0:        #alterna color en cada mesa
        color1 = color_inicial
    else:
        color1 = "N" if color_inicial == "B" else "B"

    color2 = "N" if color1 == "B" else "B" #el segundo jugador recibe el color opuesto al primero

    if color1 == "B":
        jugador_blancas = jugador1
        jugador_negras = jugador2
        posicion_blancas = pos1
        posicion_negras = pos2
    else:                                         #identifica el color de los jugadores y asigna las variables correspondientes
        jugador_blancas = jugador2
        jugador_negras = jugador1
        posicion_blancas = pos2
        posicion_negras = pos1

    pareja = {
        "Mesa": Numero_mesa,
        "No. B": posicion_blancas + 1,
        "Jugador (Blancas)": jugador_blancas["apellidos"] + ", " + jugador_blancas["nombres"],
        "ELO B": jugador_blancas["elo"],
        "Pts. B": "",
        "Resultado": "",
        "Pts. N": "",
        "Jugador (Negras)": jugador_negras["apellidos"] + ", " + jugador_negras["nombres"],
        "ELO N": jugador_negras["elo"],
        "No. N": posicion_negras + 1
    }
    parejas.append(pareja)

    if Cantidad_jugadores % 2 != 0 and Numero_mesa == Lista_dividida:  #Si hay un número impar de jugadores, el último jugador del grupo 1 queda sin pareja
        pareja = {
            "Mesa": Numero_mesa + 1,
            "No. B": posicion_blancas + 1,
            "Jugador (Blancas)": jugador_blancas["apellidos"] + ", " + jugador_blancas["nombres"],
            "ELO B": jugador_blancas["elo"],
            "Pts. B": "",
            "Resultado": "",
            "Pts. N": "",
            "Jugador (Negras)": "",
            "ELO N": "",
            "No. N": ""
        }
        parejas.append(pareja)


Ronda_1 = pd.DataFrame(parejas, columns=["Mesa", "No. B", "Jugador (Blancas)", "ELO B", "Pts. B", "Resultado", "Pts. N", "Jugador (Negras)", "ELO N", "No. N"])
Ronda_1.to_csv("output/Ronda_1_ejemplo.csv", index=False)
