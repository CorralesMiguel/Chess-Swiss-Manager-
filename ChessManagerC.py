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
    """'1w16' -> (1.0, 'w', 16); 'BYE' -> (1.0, '', 0)."""
    if anotacion == "BYE":
        return 1.0, "", 0
    sep = "w" if "w" in anotacion else "b"
    i = anotacion.find(sep)
    return float(anotacion[:i]), anotacion[i], int(anotacion[i + 1:])


def marcador(res):
    return "1-0" if res == 1.0 else ("0.5-0.5" if res == 0.5 else "0-1")


@dataclass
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
        return f"{self.nombres} {self.apellidos}".strip()

    def rivales(self):
        return {parsear(h)[2] for h in self.historial} - {0}

    def colores(self):
        return "".join(parsear(h)[1] for h in self.historial)


def clave(j):
    return (-j.puntos, -j.buchholz, -j.cortado, -j.vict_negras, j.ranking_inicial)


def recalcular(jugadores):
    for j in jugadores:
        j.puntos = sum(parsear(h)[0] for h in j.historial)
    pts = {j.ranking_inicial: j.puntos for j in jugadores}
    for j in jugadores:
        riv = [pts[parsear(h)[2]] for h in j.historial if parsear(h)[2] in pts]
        j.buchholz = sum(riv)
        j.cortado = sum(riv) - min(riv) if len(riv) > 1 else sum(riv)
        j.vict_negras = sum(h.startswith("1b") for h in j.historial)


def ruta_ronda(n):
    return SALIDA / f"ronda_{n}_resultados.csv"


def ruta_mesa(n):
    return SALIDA / f"resultados_ronda_{n}_por_mesa.csv"


def cargar_lista_ordenada():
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


def cargar_ronda(n):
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


def guardar_ronda(n, jugadores):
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


def guardar_mesa(n, registros, bye_info=None):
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


def blancas_para_j1(j1, j2):
    c1, c2 = j1.colores(), j2.colores()

    def racha(col, ch):
        n = 1
        for x in reversed(col):
            if x == ch:
                n += 1
            else:
                break
        return n

    if racha(c1, "w") >= 3 or racha(c2, "b") >= 3:
        return False
    if racha(c1, "b") >= 3 or racha(c2, "w") >= 3:
        return True
    alt1 = (c1[-1] == "b") if c1 else None
    alt2 = (c2[-1] == "w") if c2 else None
    if alt1 is not None and alt2 is not None and alt1 != alt2:
        return alt1
    d1, d2 = c1.count("w") - c1.count("b"), c2.count("w") - c2.count("b")
    return (d1 < d2) if d1 != d2 else (j1.ranking_inicial % 2 != 0)


def buscar_parejas(lista):
    if not lista:
        return []
    j1, resto = lista[0], lista[1:]
    for j2 in resto:
        if j2.ranking_inicial not in j1.rivales():
            sub = buscar_parejas([x for x in resto if x is not j2])
            if sub is not None:
                return [(j1, j2)] + sub
    return None


def emparejar(jugadores, ronda):
    activos = sorted(jugadores, key=clave)
    bye = None
    if len(activos) % 2:
        bye = next((j for j in reversed(activos) if "BYE" not in j.historial), activos[-1])
        activos = [j for j in activos if j is not bye]
    if ronda == 1:
        mitad = len(activos) // 2
        arriba_b = random.random() < 0.5
        mesas = [(activos[i], activos[i + mitad]) if (i % 2 == 0) == arriba_b
                 else (activos[i + mitad], activos[i]) for i in range(mitad)]
        return mesas, bye
    parejas = buscar_parejas(activos)
    if parejas is None:
        print("Aviso: no se pueden evitar todas las repeticiones; algunas parejas repiten rival.")
        parejas = list(zip(activos[::2], activos[1::2]))
    return [(a, b) if blancas_para_j1(a, b) else (b, a) for a, b in parejas], bye


def encabezado(titulo):
    print("\n" + "=" * ANCHO + "\n" + titulo.center(ANCHO) + "\n" + "=" * ANCHO)


def pedir_entero(texto, minimo):
    while True:
        try:
            n = int(input(texto))
            if n >= minimo:
                return n
        except ValueError:
            pass
        print(f"Escriba un numero entero (minimo {minimo}).")


def preguntar_sn(texto):
    while True:
        r = input(f"{texto} (s/n): ").strip().lower()
        if r in ("s", "n"):
            return r == "s"
        print("Responda s o n.")


def pedir_resultado(desc):
    while True:
        r = input(f"{desc} -> ").strip().replace(",", ".")
        if r in ("1", "0.5", ".5", "0"):
            return float(r)
        print("Resultado invalido. Escriba 1, 0.5 o 0.")


def mostrar_emparejamientos(mesas, bye):
    if bye:
        print(f">>> Descanso (BYE) automatico (+1 pt): {bye.nombre()} (Rk: {bye.ranking_inicial})\n")
    print(f"{'Mesa':<6}{'Blancas (Ptos)':<38}{'Negras (Ptos)':<38}\n" + "-" * ANCHO)
    for n, (b, ng) in enumerate(mesas, 1):
        print(f"{n:<6}{f'{b.nombre()} ({b.puntos:g})':<38}{f'{ng.nombre()} ({ng.puntos:g})':<38}")


def jugar_ronda(mesas, bye):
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


def mostrar_tabla_final(lista):
    encabezado("TABLA DE POSICIONES FINAL (TOP 25)")
    print(f"{'Pos':<5}{'Nombres':<22}{'Apellidos':<24}{'Puntos':<7}{'Buchholz':<12}{'Cortado':<10}{'Vict.Neg':<8}\n" + "-" * ANCHO)
    for i, j in enumerate(lista[:25], 1):
        print(f"{i:<5}{j.nombres:<22}{j.apellidos:<24}{j.puntos:<7g}{j.buchholz:<12g}{j.cortado:<10g}{j.vict_negras:<8}")
    if len(lista) > 25:
        print("\n... [Mostrando los primeros 25 puestos; la lista completa esta en el CSV] ...")


def mostrar_premios(lista):
    encabezado("PREMIACIONES Y RECONOCIMIENTOS")
    for titulo, j in zip(["1er Puesto (Campeon):", "2do Puesto:", "3er Puesto:"], lista):
        print(f" {titulo:<22}{j.nombre()} ({j.puntos:g} pts)")
    mujer = next((j for j in lista if j.sexo.upper() == "F"), None)
    sub20 = next((j for j in lista if j.anio_nacimiento and ANIO_ACTUAL - j.anio_nacimiento < 20), None)
    sub2600 = next((j for j in lista if j.elo < 2600), None)
    print(f" {'Mejor Jugadora:':<22}" + (f"{mujer.nombre()} ({mujer.puntos:g} pts)" if mujer else "No hubo competidoras femeninas registradas."))
    print(f" {'Mejor Sub-20:':<22}" + (f"{sub20.nombre()} (Edad: {ANIO_ACTUAL - sub20.anio_nacimiento}, {sub20.puntos:g} pts)" if sub20 else "No hubo jugadores menores de 20 anios."))
    print(f" {'Mejor Sub-2600:':<22}" + (f"{sub2600.nombre()} (Elo: {sub2600.elo}, {sub2600.puntos:g} pts)" if sub2600 else "No hubo jugadores con Elo menor a 2600."))


def main():
    ultima = pedir_entero("Ultima ronda ya disputada (0 = torneo nuevo): ", 0)
    jugadores = cargar_lista_ordenada() if ultima == 0 else cargar_ronda(ultima)
    if not jugadores or len(jugadores) < 2:
        return print("Error: se necesitan al menos 2 jugadores.")
    total = pedir_entero("Cantidad total de rondas del torneo: ", ultima + 1)

    ronda = ultima
    while ronda < total:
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