# ============================================================================
#  CHESS SWISS MANAGER (consola)
# ============================================================================
import csv
import random
from dataclasses import dataclass, field
from pathlib import Path
import pandas as pd
import ordenar_lista as ol

CARPETA = Path(".")
SALIDA = CARPETA / "output"
ANIO_ACTUAL = 2026
ANCHO = 84


def parsear(anotacion):
    """'1w16' -> (1.0, 'w', 16); 'BYE' -> (1.0, '', 0).""" #Estructura de la cadena de caracteres en caso de un BYE
    if anotacion == "BYE":
        return 1.0, "", 0
    sep = "w" if "w" in anotacion else "b"
    i = anotacion.find(sep)
    return float(anotacion[:i]), anotacion[i], int(anotacion[i + 1:])


def marcador(res): #Formato del resultado para la tabla de resultados por mesa
    if res == 1.0:
        return "1-0"
    if res == 0.5:
        return "0.5-0.5"
    if res == 0.0:
        return "0-1"
    raise ValueError(f"Resultado invalido: {res}")


@dataclass #Decorador de Python para dar estructura a los datos por jugador
class Jugador:
    ranking_inicial: int = 0
    nombres: str = ""
    apellidos: str = ""
    federacion: str = ""
    elo: int = 0
    sexo: str = " "
    anio_nacimiento: int = 0
    puntos: float = 0.0
    historial: list = field(default_factory=list)
    buchholz: float = 0.0
    cortado: float = 0.0
    vict_negras: int = 0

    def nombre(self):
        return f"{self.nombres} {self.apellidos}".strip() #Encadena los nombres con los apellidos de cada jugador

    def rivales(self):
        return {parsear(h)[2] for h in self.historial} - {0} #Recorre la cadena de datos extrayendo el ranking inicial de los rivales

    def colores(self):
        return "".join(parsear(h)[1] for h in self.historial) #Recorre la cadena de datos extrayendo el historial del color de piezas jugado


def clave(j):
    return (-j.puntos, -j.buchholz, -j.cortado, -j.vict_negras, j.ranking_inicial) #Ordena los jugadores que tenga un mismo puntaje gracias al sistema de desempates


def recalcular(jugadores): #Recalcula los diferentes sistemas de desempates
    for j in jugadores:
        j.puntos = sum(parsear(h)[0] for h in j.historial)
    pts = {j.ranking_inicial: j.puntos for j in jugadores}
    for j in jugadores:
        riv = [pts[parsear(h)[2]] for h in j.historial if parsear(h)[2] in pts]
        j.buchholz = sum(riv)
        j.cortado = sum(riv) - min(riv) if len(riv) > 1 else sum(riv)
        j.vict_negras = sum(h.startswith("1b") for h in j.historial)


def ruta_ronda(n): #Crea y nombra la ruta de los archivos de salida
    return SALIDA / f"ronda_{n}_resultados.csv"


def ruta_mesa(n): #Crea y nombra la ruta de los archivos de salida
    return SALIDA / f"resultados_ronda_{n}_por_mesa.csv"


def cargar_lista_ordenada(): #Obtiene la lista ordenada con pandas y crea la lista de Jugador
    ruta_ord = SALIDA / "Lista_de_jugadores_ordenado.csv"
    try:
        df = ol.ordenar_jugadores() if hasattr(ol, "ordenar_jugadores") else pd.read_csv(ruta_ord)
        if df is None or df.empty:
            return None
        return [
            Jugador(
                ranking_inicial=int(f["ranking_inicial"]) if "ranking_inicial" in f and pd.notna(f["ranking_inicial"]) else i,
                nombres=str(f["nombres"]).strip(),
                apellidos=str(f["apellidos"]).strip(),
                federacion=str(f["federacion"]).strip() if "federacion" in f and pd.notna(f["federacion"]) else "",
                elo=int(f["elo"]),
                sexo=(str(f["sexo"]).strip() or " ")[0] if "sexo" in f and pd.notna(f["sexo"]) else " ",
                anio_nacimiento=int(f["anio_nacimiento"]) if "anio_nacimiento" in f and pd.notna(f["anio_nacimiento"]) else 0,
            )
            for i, (_, f) in enumerate(df.iterrows(), 1)
        ]
    except Exception as exc:
        print(f"Error al cargar lista ordenada: {exc}")
        return None


def cargar_ronda(n): #Carga el CSV de la ronda n, reconstruye 'jugadores' con su historial y recalcula estadísticas
    try:
        with ruta_ronda(n).open(newline="", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f)
            cols = [c for c in lector.fieldnames if c.startswith("ronda_")]
            jugadores = [
                Jugador(
                    ranking_inicial=int(r["ranking_inicial"]),
                    nombres=r["nombres"], apellidos=r["apellidos"],
                    federacion=r.get("federacion", ""), elo=int(r["elo"]),
                    sexo=(r.get("sexo", "").strip() or " ")[0],
                    anio_nacimiento=int(r.get("anio_nacimiento", 0) or 0),
                    historial=[r[c].strip() for c in cols if r[c].strip()],
                )
                for r in lector
            ]
        recalcular(jugadores)
        return jugadores
    except Exception:
        print(f"Error: no se pudo leer '{ruta_ronda(n)}'.")
        return None


def guardar_ronda(n, jugadores): #Exporta al CSV de la ronda n los datos, puntos, historial por ronda y desempates de cada jugador
    with ruta_ronda(n).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ranking_inicial", "nombres", "apellidos", "federacion", "elo", "sexo",
                    "anio_nacimiento", "puntos"] + [f"ronda_{r}" for r in range(1, n + 1)] +
                   ["desempate_buchholz", "desempate_buchholz_cortado", "victorias_negras"])
        for j in jugadores:
            hist = j.historial + [""] * (n - len(j.historial))
            w.writerow([j.ranking_inicial, j.nombres, j.apellidos, j.federacion, j.elo, j.sexo,
                        j.anio_nacimiento, f"{j.puntos:g}", *hist,
                        f"{j.buchholz:g}", f"{j.cortado:g}", j.vict_negras])


def guardar_mesa(n, registros, bye_info=None): #Guarda en CSV los emparejamientos, marcadores por mesa y el descanso (BYE) de la ronda n
    SALIDA.mkdir(parents=True, exist_ok=True)
    with ruta_mesa(n).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Mesa", "No. B", "Jugador (Blancas)", "ELO B", "Pts. B",
                    "Resultado", "Pts. N", "Jugador (Negras)", "ELO N", "No. N"])
        for m in registros:
            b, ng = m["b"], m["ng"]
            w.writerow([m["mesa"], b.ranking_inicial, f"{b.apellidos}, {b.nombres}", b.elo,
                        f"{m['pts_b']:g}", m["res"], f"{m['pts_n']:g}",
                        f"{ng.apellidos}, {ng.nombres}", ng.elo, ng.ranking_inicial])
        if bye_info:
            jb, pts_b = bye_info
            w.writerow([len(registros) + 1, jb.ranking_inicial, f"{jb.apellidos}, {jb.nombres}",
                        jb.elo, f"{pts_b:g}", "BYE", "", "", "", ""])

def solicitar_total_rondas(ultima, jugadores):  #Valida el rango de rondas según jugadores (máx. 13), sugiere impar y devuelve el total
    n_jugadores = len(jugadores)
    max_posibles = min(13, n_jugadores - 1)
    min_rondas = ultima + 1

    if max_posibles < min_rondas:
        print(
            f"No es posible disputar más rondas con {n_jugadores} jugadores "
            f"(máximo permitido {max_posibles}, siguiente ronda necesaria {min_rondas})."
        )
        return None

    while True:
        total = pedir_entero(
            f"Cantidad total de rondas ({min_rondas} a {max_posibles}, con {n_jugadores} jugadores): ",
            min_rondas,
        )
        if total > max_posibles:
            print(f"Con {n_jugadores} jugadores y límite de 13 rondas, el máximo permitido es {max_posibles}.")
            continue

        if total % 2 == 0:
            sugerida = total + 1 if total + 1 <= max_posibles else (total - 1 if total - 1 >= min_rondas else None)
            if sugerida is not None:
                if preguntar_sn(f"Se prefiere un número impar de rondas. ¿Usar {sugerida} en lugar de {total}?"):
                    total = sugerida
            else:
                print("Aviso: no hay un número impar dentro del rango permitido; se usará el valor ingresado.")
        return total

def racha_actual(col):  # Devuelve el último color jugado y su racha consecutiva actual
    if not col:
        return "", 0
    ultimo = col[-1]
    cnt = 0
    for c in reversed(col):
        if c == ultimo:
            cnt += 1
        else:
            break
    return ultimo, cnt


def color_preferido(j):  # Indica si el jugador prefiere blancas (True), negras (False) o es neutral (None)
    col = j.colores()
    if not col:
        return None
    ultimo, racha = racha_actual(col)
    if ultimo == "w" and racha >= 2:
        return False
    if ultimo == "b" and racha >= 2:
        return True
    if ultimo == "w":
        return False
    if ultimo == "b":
        return True
    return None


def colores_compatibles(j1, j2):  # Comprueba si dos jugadores tienen preferencias de color complementarias o neutrales
    p1, p2 = color_preferido(j1), color_preferido(j2)
    if p1 is None or p2 is None:
        return True
    return p1 != p2


def blancas_para_j1(j1, j2):  # Decide si j1 lleva blancas usando preferencias de color y balance histórico
    p1, p2 = color_preferido(j1), color_preferido(j2)
    if p1 is not None and p1 != p2:
        return p1
    c1, c2 = j1.colores(), j2.colores()
    d1, d2 = c1.count("w") - c1.count("b"), c2.count("w") - c2.count("b")
    return (d1 < d2) if d1 != d2 else (j1.ranking_inicial % 2 != 0)


def buscar_parejas(lista, estricto=True, permitir_repetidos=False):  # Empareja priorizando igualdad de puntos y respetando colores
    if not lista:
        return []

    j1, resto = lista[0], lista[1:]
    candidatos = sorted(
        resto,
        key=lambda r: (abs(j1.puntos - r.puntos), clave(r)),
    )

    for j2 in candidatos:
        if not permitir_repetidos and j2.ranking_inicial in j1.rivales():
            continue
        if estricto and not colores_compatibles(j1, j2):
            continue

        sub = buscar_parejas(
            [x for x in resto if x is not j2],
            estricto=estricto,
            permitir_repetidos=permitir_repetidos,
        )
        if sub is not None:
            return [(j1, j2)] + sub

    if estricto:
        return buscar_parejas(lista, estricto=False, permitir_repetidos=permitir_repetidos)

    if not permitir_repetidos:
        return buscar_parejas(lista, estricto=True, permitir_repetidos=True)

    return None


def emparejar_voraz_por_puntos(activos):  # Respaldo que empareja minimizando diferencia de puntos y evitando rivales repetidos si es posible
    disponibles = list(activos)
    parejas = []
    while len(disponibles) >= 2:
        j1 = disponibles.pop(0)
        candidatos = sorted(
            disponibles,
            key=lambda r: (
                1 if r.ranking_inicial in j1.rivales() else 0,
                abs(j1.puntos - r.puntos),
                clave(r),
            ),
        )
        j2 = candidatos[0]
        disponibles.remove(j2)
        parejas.append((j1, j2))
    return parejas


def emparejar(jugadores, ronda):  # Ordena jugadores, asigna BYE si hay número impar y genera las mesas priorizando igualdad de puntaje y colores
    activos = sorted(jugadores, key=clave)
    bye = None
    if len(activos) % 2:
        bye = next((j for j in reversed(activos) if "BYE" not in j.historial), activos[-1])
        activos = [j for j in activos if j is not bye]

    if ronda == 1:
        mitad = len(activos) // 2
        arriba_b = random.random() < 0.5
        mesas = [
            (activos[i], activos[i + mitad]) if (i % 2 == 0) == arriba_b
            else (activos[i + mitad], activos[i])
            for i in range(mitad)
        ]
        return mesas, bye

    parejas = buscar_parejas(activos, estricto=True, permitir_repetidos=False)
    if parejas is None:
        parejas = buscar_parejas(activos, estricto=False, permitir_repetidos=True)
    if parejas is None:
        print("Aviso: no se pueden evitar todas las repeticiones; se empareja por menor diferencia de puntos.")
        parejas = emparejar_voraz_por_puntos(activos)

    mesas = [(a, b) if blancas_para_j1(a, b) else (b, a) for a, b in parejas]
    mesas.sort(key=lambda m: (-max(m[0].puntos, m[1].puntos), -(m[0].puntos + m[1].puntos)))
    return mesas, bye

def encabezado(titulo): #Imprime la lineas horizontale de los titulos
    print("\n" + "=" * ANCHO + "\n" + titulo.center(ANCHO) + "\n" + "=" * ANCHO)


def pedir_entero(texto, minimo): #Solicita al usuario un numero entero positivo 
    while True:
        try:
            n = int(input(texto))
            if n >= minimo:
                return n
        except ValueError:
            pass
        print(f"Escriba un numero entero (minimo {minimo}).")


def preguntar_sn(texto): #Solicita al usuario confirmar si desea o no continuar
    while True:
        r = input(f"{texto} (s/n): ").strip().lower()
        if r in ("s", "n"):
            return r == "s"
        print("Responda s o n.")


def pedir_resultado(desc): #Solicita al usuario el resultado en la mesa a evaluar, 1 para victoria con piezas blancas, 0.5 para empate o 0 para victoria de piezas negras
    while True:
        r = input(f"{desc} -> ").strip().replace(",", ".")
        if r in ("1", "0.5", ".5", "0"):
            return float(r)
        print("Resultado invalido. Escriba 1, 0.5 o 0.")


def mostrar_emparejamientos(mesas, bye): #Imprime en consola el jugador con BYE (si aplica) y la tabla formateada de mesas con blancas, negras y puntos
    if bye:
        print(f">>> Descanso (BYE) automatico (+1 pt): {bye.nombre()} (Rk: {bye.ranking_inicial})\n")
    print(f"{'Mesa':<6}{'Blancas (Ptos)':<38}{'Negras (Ptos)':<38}\n" + "-" * ANCHO)
    for n, (b, ng) in enumerate(mesas, 1):
        print(f"{n:<6}{f'{b.nombre()} ({b.puntos:g})':<38}{f'{ng.nombre()} ({ng.puntos:g})':<38}")


def jugar_ronda(mesas, bye): #Algoritmo para simular los resultados de cada mesa, registra el historial de partidas y BYE, y devuelve los registros de la ronda
    simular = preguntar_sn("\nDesea simular los resultados de esta ronda?")
    if not simular:
        print("Resultado desde BLANCAS: 1 = ganan blancas, 0.5 = tablas, 0 = ganan negras")
    registros = []
    for n, (b, ng) in enumerate(mesas, 1):
        res = random.choice([1.0, 0.5, 0.0]) if simular else pedir_resultado(f"Mesa {n}: {b.nombre()} (B) vs {ng.nombre()} (N)")
        pb, pn = b.puntos, ng.puntos
        b.historial.append(f"{res:g}w{ng.ranking_inicial}")
        ng.historial.append(f"{1 - res:g}b{b.ranking_inicial}")
        registros.append({"mesa": n, "b": b, "ng": ng, "res": marcador(res), "pts_b": pb, "pts_n": pn})
    bye_info = None
    if bye:
        bye_info = (bye, bye.puntos)
        bye.historial.append("BYE")
    return registros, bye_info


def mostrar_tabla_final(lista): #Imprime en consola el top 25 tras finalizar la ultima ronda, o en caso que el usuario no desee continuar. Imprimira el top 25 hasta la ultima ronda disputada
    encabezado("TABLA DE POSICIONES FINAL (TOP 25)")
    print(f"{'Pos':<5}{'Nombres':<22}{'Apellidos':<24}{'Puntos':<7}{'Buchholz':<12}{'Cortado':<10}{'Vict.Neg':<8}\n" + "-" * ANCHO)
    for i, j in enumerate(lista[:25], 1):
        print(f"{i:<5}{j.nombres:<22}{j.apellidos:<24}{j.puntos:<7g}{j.buchholz:<12g}{j.cortado:<10g}{j.vict_negras:<8}")
    if len(lista) > 25:
        print("\n... [Mostrando los primeros 25 puestos; la lista completa esta en el CSV] ...")


def mostrar_premios(lista): #Imprime el cuadro de ganadores, correspodiente al podio, la mejor jugadora, el mejor sub-20 y mejor sub-2600
    encabezado("PREMIACIONES Y RECONOCIMIENTOS")
    for titulo, j in zip(["1er Puesto (Campeon):", "2do Puesto:", "3er Puesto:"], lista):
        print(f" {titulo:<22}{j.nombre()} ({j.puntos:g} pts)")
    mujer = next((j for j in lista if j.sexo.upper() == "F"), None)
    sub20 = next((j for j in lista if j.anio_nacimiento and ANIO_ACTUAL - j.anio_nacimiento < 20), None)
    sub2600 = next((j for j in lista if j.elo < 2600), None)
    print(f" {'Mejor Jugadora:':<22}" + (f"{mujer.nombre()} ({mujer.puntos:g} pts)" if mujer else "No hubo competidoras femeninas registradas."))
    print(f" {'Mejor Sub-20:':<22}" + (f"{sub20.nombre()} (Edad: {ANIO_ACTUAL - sub20.anio_nacimiento}, {sub20.puntos:g} pts)" if sub20 else "No hubo jugadores menores de 20 anios."))
    print(f" {'Mejor Sub-2600:':<22}" + (f"{sub2600.nombre()} (Elo: {sub2600.elo}, {sub2600.puntos:g} pts)" if sub2600 else "No hubo jugadores con Elo menor a 2600."))


def main(): #Inicia un torneo nuevo o retoma desde la última ronda disputada, valida que haya al menos 2 jugadores y solicita el total de rondas
    ultima = pedir_entero("Ultima ronda ya disputada (0 = torneo nuevo): ", 0)
    jugadores = cargar_lista_ordenada() if ultima == 0 else cargar_ronda(ultima)
    if not jugadores or len(jugadores) < 2:
        return print("Error: se necesitan al menos 2 jugadores.")
    total = solicitar_total_rondas(ultima, jugadores)
    if total is None:
        return

    ronda = ultima
    while ronda < total: #Ciclo que empareja, juega, recalcula puntajes/desempates y guarda resultados de cada ronda desde la siguiente a la última disputada hasta el total
        ronda += 1
        encabezado(f"GESTOR SUIZO - EMPAREJAMIENTOS RONDA {ronda} de {total}")
        mesas, bye = emparejar(jugadores, ronda)
        mostrar_emparejamientos(mesas, bye)
        registros, bye_info = jugar_ronda(mesas, bye)
        recalcular(jugadores)
        jugadores.sort(key=clave)
        guardar_ronda(ronda, jugadores)
        guardar_mesa(ronda, registros, bye_info)
        print(f"\nArchivo generado: {ruta_ronda(ronda)}\nArchivo de mesas generado: {ruta_mesa(ronda)}")
        if ronda < total:
            if not preguntar_sn(f"\nContinuar con la ronda {ronda + 1} de {total}?"):
                break
            jugadores = cargar_ronda(ronda)
            if jugadores is None:
                break

    recalcular(jugadores)
    jugadores.sort(key=clave)
    mostrar_tabla_final(jugadores)
    mostrar_premios(jugadores)
    print(f"\nTodos los registros y desempates finales estan guardados en: {ruta_ronda(ronda)}")


if __name__ == "__main__":
    main()