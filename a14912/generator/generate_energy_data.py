import os
import json  # só para o print final do "info"
import random
import csv
from datetime import datetime, timedelta
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree


# -------------------- helpers -------------------- #
def random_time_slots(start="08:00", hours=12):
    h0, m0 = map(int, start.split(":"))
    for i in range(hours):
        h = (h0 + i) % 24
        yield f"{h:02d}:{m0:02d}"


def maybe_dirty(value, kind="text"):
    """
    Introduz aleatoriamente "sujidade"/formatos inconsistentes.
    Para DATA: fixo em dd-MM-yyyy.
    """
    r = random.random()
    if kind == "num":
        if r < 0.10:
            return str(value).replace(".", ",")          # vírgula decimal
        if r < 0.18:
            return f"{value} kWh"                        # unidade colada
        if r < 0.22:
            return f"-{value}"                           # negativo espúrio
        if r < 0.27:
            return "N/A"
        if r < 0.31:
            return "null"
        return str(value)

    if kind == "hum":
        if r < 0.15:
            return f"{value}%"
        if r < 0.20:
            return "erro"
        return value

    if kind == "temp":
        if r < 0.12:
            return str(value).replace(".", ",")
        if r < 0.20:
            return f"{value} °C"
        if r < 0.24:
            return ""
        return value

    if kind == "date":
        # >>> FIXO: SEMPRE dd-MM-yyyy <<<
        dt = value
        return dt.strftime("%d-%m-%Y")

    if kind == "time":
        # Mantém alguma “sujidade” na hora
        opts = [value, value.replace(":", "h"), value, value]
        return random.choice(opts)

    if kind == "text":
        variants = [
            value,
            value.lower(),
            value.upper(),
            f" {value} ",
            value.replace("í", "i").replace("ã", "a").replace("ç", "c"),
        ]
        return random.choice(variants)

    return value


# -------------------- gerador principal -------------------- #
def generate_daily(output_root: Path, seed=None, n_csv=80, n_txt=50, n_xml=10):
    """
    Gera 3 ficheiros com a data de hoje no nome, SEM subpastas por data:
      - consumo_edificio_YYYY-MM-DD.csv
      - dados_iot_YYYY-MM-DD.txt   (PIPE | delimitado)
      - equipamentos_YYYY-MM-DD.xml

    São gravados sempre em: <output_root>/dados/
    """
    if seed is not None:
        random.seed(seed)

    today = datetime.now()
    dados_folder = output_root / "dados"
    dados_folder.mkdir(parents=True, exist_ok=True)

    # ---------- CSV: consumo_edificio_YYYY-MM-DD.csv ----------
    edificios = ["Edifício_A", "Edificio_B", "Edificio_C"]
    equipamentos = ["Iluminacao", "ArCondicionado", "Computadores"]
    horarios = list(random_time_slots("08:00", hours=10))

    csv_path = dados_folder / f"consumo_edificio_{today.strftime('%Y-%m-%d')}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Data", "Hora", "Edificio", "Equipamento", "Consumo_kWh"])
        for _ in range(n_csv):
            dt = today - timedelta(days=random.randint(0, 3))
            data = maybe_dirty(dt, "date")  # agora SEMPRE dd-MM-yyyy
            hora = maybe_dirty(random.choice(horarios), "time")
            edif = maybe_dirty(random.choice(edificios), "text")
            equip = maybe_dirty(random.choice(equipamentos), "text")
            consumo_val = round(random.uniform(3.5, 18.0), 1)
            consumo = maybe_dirty(consumo_val, "num")
            # faltas ocasionais
            if random.random() < 0.05:
                edif = ""
            if random.random() < 0.03:
                consumo = ""
            writer.writerow([data, hora, edif, equip, consumo])

    # ---------- TXT: dados_iot_YYYY-MM-DD.txt ----------
    # Estrutura: sensor_id|local|temperatura|humidade|timestamp
    sensors = ["S1", "S2", "S03", "S04", "s_5", "S6", "S07"]
    txt_path = dados_folder / f"dados_iot_{today.strftime('%Y-%m-%d')}.txt"
    with open(txt_path, "w", encoding="utf-8", newline="") as tf:
        tf.write("sensor_id|local|temperatura|humidade|timestamp\n")
        for _ in range(n_txt):
            sensor_id = random.choice(sensors)
            local = maybe_dirty(random.choice(edificios), "text")
            temperatura_val = round(random.uniform(18.0, 28.0), 1)
            temperatura = maybe_dirty(temperatura_val, "temp")
            hum_val = round(random.uniform(35.0, 65.0), 1)
            humidade = maybe_dirty(hum_val, "hum")

            dt = today - timedelta(days=random.randint(0, 3))
            hh = random.choice(horarios)
            timestamp = f"{dt.strftime('%d-%m-%Y')} {hh}"

            # Usa pipe | para não colidir com vírgulas/; e unidades
            line = f"{sensor_id}|{local}|{temperatura}|{humidade}|{timestamp}\n"
            tf.write(line)

    # ---------- XML: equipamentos_YYYY-MM-DD.xml ----------
    root = Element("equipamentos")
    equip_set = [
        ("E1", "Iluminacao", "100"),
        ("E2", "Ar Condicionado", "350"),
        ("E3", "Computadores", "200"),
        ("E4", "Iluminação", "100"),
    ]
    for _ in range(n_xml):
        id_, tipo, pot = random.choice(equip_set)
        # sujidade
        id_dirty = f" {id_} " if random.random() < 0.30 else id_
        tipo_dirty = tipo.lower() if random.random() < 0.30 else tipo
        if random.random() < 0.20:
            tipo_dirty = "arcondicionado"
        pot_dirty = (pot + " ") if random.random() < 0.25 else pot
        if random.random() < 0.15:
            pot_dirty = ""
        e = SubElement(root, "equipamento")
        SubElement(e, "id").text = id_dirty
        SubElement(e, "tipo").text = tipo_dirty
        SubElement(e, "potencia").text = pot_dirty

    xml_path = dados_folder / f"equipamentos_{today.strftime('%Y-%m-%d')}.xml"
    ElementTree(root).write(xml_path, encoding="utf-8", xml_declaration=True)

    return {
        "folder": str(dados_folder),
        "files": [str(csv_path), str(txt_path), str(xml_path)],
    }


# -------------------- execução -------------------- #
if __name__ == "__main__":
    # raiz do projeto = pasta acima deste script (ex.: .../etl-smartenergy)
    project_root = Path(__file__).resolve().parents[1]
    out_root = Path(os.environ.get("OUTPUT_ROOT", str(project_root / "landing")))

    # parâmetros opcionais por env
    seed_env = os.environ.get("SEED", None)
    n_csv_env = os.environ.get("N_CSV", None)
    n_txt_env = os.environ.get("N_TXT", None)
    n_xml_env = os.environ.get("N_XML", None)

    seed = int(seed_env) if seed_env else None
    n_csv = int(n_csv_env) if n_csv_env else 80
    n_txt = int(n_txt_env) if n_txt_env else 50
    n_xml = int(n_xml_env) if n_xml_env else 10

    info = generate_daily(out_root, seed=seed, n_csv=n_csv, n_txt=n_txt, n_xml=n_xml)
    print(json.dumps(info, ensure_ascii=False, indent=2))
