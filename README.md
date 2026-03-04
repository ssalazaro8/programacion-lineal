#  Programación Lineal
## Métodos Cuantitativos

### 📌 Descripción
Este proyecto implementa un modelo de Planeación de Producción usando:

- Programación Lineal (LP - Relajación)
- Programación Lineal Entera Mixta (MILP - Con lotes)

Se busca maximizar la utilidad total considerando:
- Ingresos por ventas
- Costos de compra de materias primas
- Costos de almacenamiento

Parámetros personalizados utilizados:
- s = 2
- d = 13 (últimos dígitos 7 y 6)

---

## ⚙️ Instalación

python -m venv venv
pip install -r requirements.txt

---

## ▶️ Ejecución

python main.py

---

## 📊 Resultados

El programa genera:
- Producción por período
- Inventarios
- Compras de materias primas
- Verificación automática de restricciones
- Archivos CSV en la carpeta results/

---

## 📈 Modelos Implementados

LP (Relajación): permite producción fraccionaria.

MILP (Con lotes):
- P1 múltiplos de 5
- P2 múltiplos de 1
- P3 múltiplos de 7




