"""Hace lista.m3u con los canales de canales.txt y las direcciones de hoy de TDTChannels.

Si la lista de origen no llega o viene rota, sale con error y deja la lista.m3u que había."""
import pathlib
import re
import sys
import urllib.request

ORIGEN = "https://www.tdtchannels.com/lists/tv.m3u8"
GUIA = "https://www.tdtchannels.com/epg/TV.xml.gz"
MINIMO_ORIGEN = 100          # con menos canales, la de origen está rota
AQUI = pathlib.Path(__file__).parent


def leer_origen(texto):
    canales, info = {}, None
    for linea in map(str.strip, texto.splitlines()):
        if linea.startswith("#EXTINF"):
            info = linea
        elif linea and not linea.startswith("#") and info:
            canales.setdefault(info.rsplit(",", 1)[-1].strip(), []).append((info, linea))
            info = None
    return canales


def leer_elegidos(texto):
    grupo, elegidos = "TDT", []
    for linea in map(str.strip, texto.splitlines()):
        if not linea or linea.startswith("#"):
            continue
        if m := re.fullmatch(r"\[(.+)\]", linea):
            grupo = m[1]
        else:
            elegidos.append((grupo, linea))
    return elegidos


def generar(origen, elegidos):
    salida, faltan = [f'#EXTM3U url-tvg="{GUIA}"'], []
    for grupo, nombre in elegidos:
        if nombre not in origen:
            faltan.append(nombre)
        for n, (info, url) in enumerate(origen.get(nombre, []), 1):
            info = re.sub(r'group-title="[^"]*"', lambda _: f'group-title="{grupo}"', info)
            visible = nombre if n == 1 else f"{nombre} (fuente {n})"
            salida += [f'{info.rsplit(",", 1)[0]},{visible}', url]
    return "\n".join(salida) + "\n", faltan


def main():
    if len(sys.argv) > 1:
        texto = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        pedido = urllib.request.Request(ORIGEN, headers={"User-Agent": "Mozilla/5.0"})
        texto = urllib.request.urlopen(pedido, timeout=60).read().decode("utf-8")
    origen = leer_origen(texto)
    elegidos = leer_elegidos((AQUI / "canales.txt").read_text(encoding="utf-8"))
    if len(origen) < MINIMO_ORIGEN:
        sys.exit(f"La lista de origen trae solo {len(origen)} canales: se queda la anterior")
    lista, faltan = generar(origen, elegidos)
    if len(faltan) * 2 > len(elegidos) or not elegidos:
        sys.exit(f"Faltan {len(faltan)} de {len(elegidos)} canales: se queda la anterior")
    (AQUI / "lista.m3u").write_text(lista, encoding="utf-8")
    print(f"{len(elegidos) - len(faltan)} canales, {lista.count('#EXTINF')} entradas")
    for nombre in faltan:
        print(f"::warning::«{nombre}» no está en TDTChannels con ese nombre")


if __name__ == "__main__":
    main()
