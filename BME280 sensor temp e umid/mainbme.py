import machine
import os
import time
import sdcard
import mpu6050
import bme280_delta

# --- CONFIGURAÇÃO ESP32 ---
spi = machine.SPI(2, baudrate=1000000, sck=machine.Pin(18), mosi=machine.Pin(23), miso=machine.Pin(19))
cs = machine.Pin(5, machine.Pin.OUT)
i2c = machine.I2C(0, sda=machine.Pin(21), scl=machine.Pin(22))

# --- INICIALIZAÇÃO SD ---
sd_montado = False
try:
    sd = sdcard.SDCard(spi, cs)
    os.mount(os.VfsFat(sd), "/sd")
    sd_montado = True
    print("Delta: Cartão SD pronto.")
except: 
    print("Delta: Erro no SD! Verifique fiação.")

# --- INICIALIZAÇÃO SENSORES ---
try:
    imu = mpu6050.accel(i2c)
    clima = bme280_delta.BME280(i2c, address=0x76)
    print("Delta: Sensores Integrados (I2C) OK.")
except Exception as e:
    print("Delta: Falha na inicialização dos sensores:", e)

# --- CRIAÇÃO DO LOG (CABEÇALHO) ---
log_name = "/sd/missao_completa.csv"
if sd_montado:
    # Verificação para não apagar dados se o satélite resetar (Cria log0, log1...)
    i = 0
    while True:
        try:
            os.stat("/sd/log{}.csv".format(i))
            i += 1
        except OSError:
            log_name = "/sd/log{}.csv".format(i)
            break

    with open(log_name, "w") as f:
        # AQUI ADICIONAMOS AS COLUNAS:
        f.write("ms,accX,accY,accZ,gyroX,gyroY,gyroZ,temp,pressao,umidade,altitude\n")
    print("Delta: Gravando em", log_name)

# --- FUNÇÃO DE ALTITUDE ---
def calcular_altitude(pressao_hpa):
    # Pressão média ao nível do mar (P0) = 1013.25 hPa
    # Fórmula barométrica simplificada
    return 44330 * (1 - (pressao_hpa / 1013.25)**(1/5.255))

# --- LOOP DE MISSÃO ---
while True:
    try:
        t = time.ticks_ms()
        
        # Leitura IMU
        v_imu = imu.get_values()
        
        # Leitura Clima (O driver agora deve retornar 3 valores)
        temp, pres, hum = clima.read_data()
        
        # Cálculo de Altitude
        alt = calcular_altitude(pres)
        
        # Montagem da linha de telemetria CSV
        linha = "{},{},{},{},{},{},{},{:.2f},{:.2f},{:.2f},{:.2f}\n".format(
            t, v_imu['AcX'], v_imu['AcY'], v_imu['AcZ'],
            v_imu['GyX'], v_imu['GyY'], v_imu['GyZ'],
            temp, pres, hum, alt
        )
        
        # Escrita de Segurança (Abre, grava e fecha)
        if sd_montado:
            with open(log_name, "a") as f:
                f.write(linha)
        
        # Monitoramento em tempo real no PC
        print("TELEMETRIA -> MS:{} | ALT:{:.1f}m | T:{:.1f}C".format(t, alt, temp))
        
    except Exception as e:
        print("Delta: Falha no ciclo de dados:", e)
    
    time.sleep(0.5) # 2Hz é excelente para balão e satélite fixo