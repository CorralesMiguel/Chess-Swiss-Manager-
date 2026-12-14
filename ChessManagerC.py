import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import ordenar_lista as ol
import random
import os 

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

def emparejar(jugadores):
    orden = sorted(jugadores, key=lambda n: (-jugadores[n]["puntos"], n))

    libre = None
    if len(orden) % 2 != 0:
        for n in reversed(orden):
            if jugadores[n]["bye"] == False:
                libre = n
                orden.remove(n)
                break

    parejas = []
    while len(orden) > 0:
        primero = orden.pop(0)

        segundo = None
        for n in orden:
            if n not in jugadores[primero]["rivales"]:
                segundo = n
                break

        if segundo is None:
            segundo = orden[0]

        orden.remove(segundo)
        parejas.append((primero, segundo))

    return parejas, libre

def asignar_colores(jugadores, a, b):
    color_a = jugadores[a]["colores"][-1:]
    color_b = jugadores[b]["colores"][-1:]

    if color_a == "N" and color_b != "N":
        return a, b
    elif color_a == "B" and color_b != "B":
        return b, a
    else:
        return random.choice([(a, b), (b, a)])

def generar_ronda(ultima_ronda):
    jugadores = leer_rondas(ultima_ronda)
    parejas, libre = emparejar(jugadores)

    lista = pd.read_csv("output/Lista_de_jugadores_ordenado.csv")
    filas = []

    for mesa, (a, b) in enumerate(parejas, start=1):
        blancas, negras = asignar_colores(jugadores, a, b)
        jugador_b = lista.iloc[blancas - 1]
        jugador_n = lista.iloc[negras - 1]

        filas.append({
            "Mesa": mesa,
            "No. B": blancas,
            "Jugador (Blancas)": jugador_b["apellidos"] + ", " + jugador_b["nombres"],
            "ELO B": jugador_b["elo"],
            "Pts. B": jugadores[blancas]["puntos"],
            "Resultado": "",
            "Pts. N": jugadores[negras]["puntos"],
            "Jugador (Negras)": jugador_n["apellidos"] + ", " + jugador_n["nombres"],
            "ELO N": jugador_n["elo"],
            "No. N": negras
        })

    if libre is not None:
        jugador = lista.iloc[libre - 1]

        filas.append({
            "Mesa": len(parejas) + 1,
            "No. B": libre,
            "Jugador (Blancas)": jugador["apellidos"] + ", " + jugador["nombres"],
            "ELO B": jugador["elo"],
            "Pts. B": jugadores[libre]["puntos"],
            "Resultado": "",
            "Pts. N": "",
            "Jugador (Negras)": "",
            "ELO N": "",
            "No. N": ""
        })

    nueva = pd.DataFrame(filas)
    nueva.to_csv(f"output/ronda_{ultima_ronda + 1}_resultados.csv", index=False)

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
if not os.path.exists("output/ronda_1_resultados.csv"):
    Ronda_1.to_csv("output/ronda_1_resultados.csv", index=False)

for ronda in range(1, 11):
    siguiente = f"output/ronda_{ronda + 1}_resultados.csv"
    if os.path.exists(siguiente):
        continue

    while True:
        input(f"Llena los resultados de la ronda {ronda}, guarda y presiona Enter...")
        tabla = pd.read_csv(f"output/ronda_{ronda}_resultados.csv")
        partidas = tabla[tabla["No. N"].notna()]

        if partidas["Resultado"].isin(["1-0", "0-1", "0.5-0.5"]).all():
            break
        print("Hay resultados vacíos o mal escritos.")

    generar_ronda(ronda)
    print(f"Ronda {ronda + 1} creada.")