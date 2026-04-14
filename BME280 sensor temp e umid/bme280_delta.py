from machine import Pin, I2C
import time
import ustruct

class BME280:
    def __init__(self, i2c, address=0x76):
        self.i2c = i2c
        self.address = address
        try:
            # Lendo coeficientes de calibração (necessário para alta precisão)
            self.dig_T1 = ustruct.unpack('<H', self.i2c.readfrom_mem(self.address, 0x88, 2))[0]
            self.dig_T2 = ustruct.unpack('<h', self.i2c.readfrom_mem(self.address, 0x8A, 2))[0]
            self.dig_T3 = ustruct.unpack('<h', self.i2c.readfrom_mem(self.address, 0x8C, 2))[0]
            
            # Configuração do Sensor (Oversampling e Modo Normal)
            self.i2c.writeto_mem(self.address, 0xF4, b'\x2F') # temp/press x2, normal mode
            self.t_fine = 0
        except Exception as e:
            print("Delta: Erro ao calibrar BME280:", e)

    def read_data(self):
        try:
            # Lê temperatura bruta
            data = self.i2c.readfrom_mem(self.address, 0xFA, 3)
            adc_T = (data[0] << 12) | (data[1] << 4) | (data[2] >> 4)
            
            # Cálculo de compensação para Temperatura Real
            var1 = ((((adc_T >> 3) - (self.dig_T1 << 1))) * (self.dig_T2)) >> 11
            var2 = (((((adc_T >> 4) - (self.dig_T1)) * ((adc_T >> 4) - (self.dig_T1))) >> 12) * (self.dig_T3)) >> 14
            self.t_fine = var1 + var2
            temp = (self.t_fine * 5 + 128) >> 8
            
            # Lê umidade e pressão (valores simplificados para telemetria leve)
            raw_hum = self.i2c.readfrom_mem(self.address, 0xFD, 2)
            adc_H = (raw_hum[0] << 8) | raw_hum[1]
            hum = adc_H / 1024.0 # Estimativa de umidade relativa
            
            return temp / 100.0, hum
        except:
            return 0.0, 0.0