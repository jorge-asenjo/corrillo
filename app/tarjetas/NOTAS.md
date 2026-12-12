# Tarjetas: notas de la prueba (sáb 12-dic)

`verificar.py`: las 10 hojas leen bien su ID y el marcador mide 12,00 cm.

`simular_angulos.py`: simula la tarjeta colgada del pecho vista por la cámara, con ángulo, distancia, desenfoque, ruido y compresión de vídeo. Distancia máxima de lectura, en metros:

| Cámara | De frente | Cámara 50° por encima | Cámara 65° por encima |
|---|---|---|---|
| Imou, flujo principal (2304×1296) | 8 | 6 | 4 |
| Imou, flujo secundario (640×360) | 2,5 | 2 | 1 |
| iPhone 1080p, lente 1x | 10 | 7 | 4 |

Con la persona girada 30° casi no cambia; con 50°, un metro menos.

- Usar siempre el flujo principal de la Imou (`subtype=0`). Con el secundario no se lee a más de 2 m.
- En una esquina alta (unos 2,5 m), a una persona a 2-5 m se la ve desde 13-30° por encima: cae en la columna buena.
- Usar el detector con `minMarkerPerimeterRate = 0.01`, como `probar.py`. Con el valor por defecto, el iPhone a 0,5x no lee a 6 m.
- La simulación no incluye la tarjeta dada la vuelta, tapada con la mano o doblada, ni la luz de la sala. Falta probarla con una hoja impresa y la Imou.
- Las tarjetas de cordón se dan la vuelta solas. Por eso `tarjetas.pdf` trae dos hojas iguales por tarjeta (20 hojas). Para imprimirlas: a doble cara, girando por el borde largo; o a una cara, pegando las dos hojas espalda con espalda. `--una-cara` da el PDF de antes.
