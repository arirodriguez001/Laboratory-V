
import pyvisa as visa
import time
import numpy as np
import csv
import matplotlib.pyplot as plt

#%%
rm = visa.ResourceManager()
instrumentos = rm.list_resources()
print("Instrumentos detectados:", instrumentos)

#%%
afg = rm.open_resource(instrumentos[0])
osc = rm.open_resource(instrumentos[4])
print("AFG:", afg.query('*IDN?').strip())
print("OSC:", osc.query('*IDN?').strip())

#%%
# AFG: rampa triangular ~10 Hz, 20 mVpp, offset 10 mV -> barre corriente del diodo
afg.write('SOUR1:FUNC TRI')
afg.write('SOUR1:FREQ 10')
afg.write('SOUR1:VOLT 0.02')
afg.write('SOUR1:VOLT:OFFS 0.01')
afg.write('OUTP1 ON')

# Eco del seteo inicial del AFG (registro en consola)
print("AFG set -> Vpp=" + afg.query('SOUR1:VOLT?').strip() +
      " V, Off=" + afg.query('SOUR1:VOLT:OFFS?').strip() +
      " V, Freq=" + afg.query('SOUR1:FREQ?').strip() + " Hz")

#%%
# Osciloscopio: CH1 en DC; tiempo/div y escala; mediciones Vpp (MEAS1) y Periodo (IMMed)
osc.write('CH1:COUPling DC')
osc.write('HORizontal:MAIn:SCAle 0.1')   # ~0.1 s/div para ~10 Hz (1–2 períodos)
osc.write('CH1:SCAle 0.2')               # ajustá según nivel de señal
osc.write('MEASU:MEAS1:SOURCE CH1')
osc.write('MEASU:MEAS1:TYPE PK2pk')
osc.write('MEASU:IMMed:SOURCE CH1')
osc.write('MEASU:IMMed:TYPe PERIOD')
time.sleep(1.0)

#%%
# Adquisición continua y guardado INCREMENTAL (CSV) + impresión en tiempo real
duracion_s = 5.0      # tiempo total de captura
dt_s = 0.1            # periodo entre lecturas
t0 = time.time()

csv_name = 'medicion_osciloscopio.csv'
with open(csv_name, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['t_s', 'Vpp_V', 'Periodo_s', 'Frecuencia_Hz',
                'AFG_Vpp_V', 'AFG_Offset_V', 'AFG_Freq_Hz'])

print("Adquiriendo datos...")
T, VPP, PER, FREQ = [], [], [], []
AFG_VPP, AFG_OFF, AFG_F = [], [], []

try:
    while (time.time() - t0) < duracion_s:
        try:
            vpp = float(osc.query('MEASU:MEAS1:VAL?'))
            per = float(osc.query('MEASU:IMMed:VALue?'))
            fch = (1.0 / per) if per > 0 else np.nan

            avpp = float(afg.query('SOUR1:VOLT?'))
            aoff = float(afg.query('SOUR1:VOLT:OFFS?'))
            af   = float(afg.query('SOUR1:FREQ?'))

            t_rel = time.time() - t0
            T.append(t_rel); VPP.append(vpp); PER.append(per); FREQ.append(fch)
            AFG_VPP.append(avpp); AFG_OFF.append(aoff); AFG_F.append(af)

            # --- impresión en tiempo real ---
            print(f"t={t_rel:5.2f} s | Vpp={vpp:.4g} V | Per={per:.4g} s | f≈{fch:.3f} Hz | "
                  f"AFG Vpp={avpp:.3g} V Off={aoff:.3g} V Freq={af:.2f} Hz")

            # --- guardado incremental (append) ---
            with open(csv_name, 'a', newline='') as fa:
                wa = csv.writer(fa)
                wa.writerow([t_rel, vpp, per, fch, avpp, aoff, af])

            time.sleep(dt_s)
        except Exception as e:
            print("Lectura fallida:", e)
            break
finally:
    print(f"Guardado: {csv_name}")

#%%
# Al terminar la medición: mostrar gráficos EN PANTALLA (no se guardan imágenes)
plt.figure(figsize=(8,4))
plt.plot(T, VPP, marker='.', lw=1)
plt.xlabel('Tiempo [s]')
plt.ylabel('Vpp [V]')
plt.title('Amplitud (Vpp) vs tiempo')
plt.grid(True, alpha=0.3)
plt.tight_layout()

plt.figure(figsize=(8,4))
plt.plot(T, FREQ, marker='.', lw=1)
plt.xlabel('Tiempo [s]')
plt.ylabel('Frecuencia del barrido (1/Periodo) [Hz]')
plt.title('Frecuencia medida vs tiempo')
plt.grid(True, alpha=0.3)
plt.tight_layout()

plt.figure(figsize=(6,5))
plt.plot(FREQ, VPP, '.', ms=4)
plt.xlabel('Frecuencia del barrido [Hz]')
plt.ylabel('Vpp [V]')
plt.title('Vpp vs frecuencia del barrido')
plt.grid(True, alpha=0.3)
plt.tight_layout()

plt.show()

#%%
# Barrido de frecuencia del AFG (rampa, no óptica): 5–20 Hz, con lectura y print
freq_list = [5, 10, 15, 20]
barrido_name = 'barrido_afg_freq.csv'
with open(barrido_name, 'w', newline='') as fb:
    wb = csv.writer(fb)
    wb.writerow(['AFG_Freq_set_Hz', 'Vpp_V', 'Periodo_s', 'Frecuencia_Hz',
                 'AFG_Vpp_V', 'AFG_Offset_V', 'AFG_Freq_read_Hz'])

for fset in freq_list:
    afg.write(f'SOUR1:FREQ {fset}')
    time.sleep(0.6)  # esperar una fracción de período para estabilizar

    vpp = float(osc.query('MEASU:MEAS1:VAL?'))
    per = float(osc.query('MEASU:IMMed:VALue?'))
    fch = (1.0 / per) if per > 0 else np.nan

    avpp = float(afg.query('SOUR1:VOLT?'))
    aoff = float(afg.query('SOUR1:VOLT:OFFS?'))
    afr  = float(afg.query('SOUR1:FREQ?'))

    with open(barrido_name, 'a', newline='') as fb:
        wb = csv.writer(fb)
        wb.writerow([fset, vpp, per, fch, avpp, aoff, afr])

    print(f"AFG {fset} Hz -> Vpp={vpp:.4g} V, T={per:.4g} s, f≈{fch:.3f} Hz, "
          f"AFG_Vpp={avpp:.4g} V, AFG_Off={aoff:.4g} V, AFG_Read={afr:.2f} Hz")

print(f"Guardado: {barrido_name}")

# (opcional) mostrar un gráfico rápido del barrido del AFG
f_set, vpp_set = np.loadtxt(barrido_name, delimiter=',', skiprows=1, usecols=(0,1), unpack=True)
plt.figure(figsize=(7,4))
plt.plot(f_set, vpp_set, 'o-', lw=1)
plt.xlabel('AFG frecuencia seteada [Hz]')
plt.ylabel('Vpp [V]')
plt.title('Vpp vs frecuencia seteada del AFG (rampa)')
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()

#%%
# Cierre ordenado
try:
    osc.close()
except:
    pass
try:
    afg.close()
except:
    pass
