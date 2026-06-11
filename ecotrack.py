import cv2
import sqlite3
import os
from datetime import datetime, timedelta
from ultralytics import YOLO

modelo = YOLO("yolov8n.pt")

CAMERA_ID = "CAMERA_01"
LOCAL = "Mata Norte - Ponto 1"
LATITUDE = -23.5505
LONGITUDE = -46.6333

ANIMAIS = [
    "bird", "cat", "dog", "horse", "sheep",
    "cow", "elephant", "bear", "zebra", "giraffe"
]

ESPECIES_RARAS = ["bear", "elephant", "zebra", "giraffe"]

INTERVALO_REGISTRO = 30
ultimo_registro = {}

os.makedirs("capturas", exist_ok=True)

conexao = sqlite3.connect("ecotrack.db")
cursor = conexao.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS registros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    camera_id TEXT,
    localizacao TEXT,
    local TEXT,
    latitude REAL,
    longitude REAL,
    especie TEXT,
    confianca REAL,
    quantidade INTEGER,
    data_hora TEXT,
    imagem TEXT,
    alerta TEXT
)
""")

conexao.commit()


def adicionar_coluna(nome, tipo):
    cursor.execute("PRAGMA table_info(registros)")
    colunas = [coluna[1] for coluna in cursor.fetchall()]

    if nome not in colunas:
        cursor.execute(f"ALTER TABLE registros ADD COLUMN {nome} {tipo}")
        conexao.commit()


adicionar_coluna("local", "TEXT")
adicionar_coluna("latitude", "REAL")
adicionar_coluna("longitude", "REAL")


def salvar_registro(especie, confianca, quantidade, frame, alerta):
    agora = datetime.now()
    data_hora = agora.strftime("%Y-%m-%d %H:%M:%S")
    nome_arquivo = agora.strftime("%Y%m%d_%H%M%S")

    imagem = f"capturas/{CAMERA_ID}_{especie}_{nome_arquivo}.jpg"
    cv2.imwrite(imagem, frame)

    cursor.execute("""
    INSERT INTO registros (
        camera_id,
        localizacao,
        local,
        latitude,
        longitude,
        especie,
        confianca,
        quantidade,
        data_hora,
        imagem,
        alerta
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        CAMERA_ID,
        LOCAL,
        LOCAL,
        LATITUDE,
        LONGITUDE,
        especie,
        confianca,
        quantidade,
        data_hora,
        imagem,
        alerta
    ))

    conexao.commit()

    print(
        f"[SALVO] {especie} | {confianca:.1f}% | "
        f"qtd: {quantidade} | local: {LOCAL} | alerta: {alerta}"
    )


def pode_registrar(especie):
    agora = datetime.now()

    if especie not in ultimo_registro:
        ultimo_registro[especie] = agora
        return True

    diferenca = agora - ultimo_registro[especie]

    if diferenca > timedelta(seconds=INTERVALO_REGISTRO):
        ultimo_registro[especie] = agora
        return True

    return False


camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("Erro: não foi possível abrir a câmera.")
    exit()

while True:
    sucesso, frame = camera.read()

    if not sucesso:
        print("Erro ao acessar a câmera.")
        break

    resultados = modelo(frame)

    contagem_animais = {}
    confianca_por_especie = {}

    for resultado in resultados:
        for caixa in resultado.boxes:
            classe_id = int(caixa.cls[0])
            confianca = float(caixa.conf[0]) * 100
            especie = modelo.names[classe_id]

            if especie in ANIMAIS and confianca >= 50:
                contagem_animais[especie] = contagem_animais.get(especie, 0) + 1

                if especie not in confianca_por_especie:
                    confianca_por_especie[especie] = confianca
                else:
                    confianca_por_especie[especie] = max(
                        confianca_por_especie[especie],
                        confianca
                    )

                x1, y1, x2, y2 = map(int, caixa.xyxy[0])

                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

                texto = f"{especie} {confianca:.1f}%"
                cv2.putText(
                    frame,
                    texto,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

    for especie, quantidade in contagem_animais.items():
        if pode_registrar(especie):
            alerta = "ESPECIE RARA" if especie in ESPECIES_RARAS else "NORMAL"
            confianca_final = confianca_por_especie.get(especie, 0)

            salvar_registro(
                especie,
                confianca_final,
                quantidade,
                frame,
                alerta
            )

    cv2.putText(
        frame,
        f"{CAMERA_ID} - {LOCAL}",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    cv2.imshow("EcoTrack / WildVision IoT", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
conexao.close()
cv2.destroyAllWindows()